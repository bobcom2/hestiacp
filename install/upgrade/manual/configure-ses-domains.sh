#!/bin/bash
# info: set up Amazon SES sending for every Hestia mail domain, end to end
# options: [--dry-run]
#
# example: configure-ses-domains.sh
#
# Run as root on the Hestia server. Safe to run again: every step checks what
# already exists and only does what is missing. Run it once now, then again
# after SES shows the domains verified and production access is granted.
#
# For every mail domain in /etc/exim4/domains it:
#   1. creates the SES domain identity (Easy DKIM, RSA 2048) if missing
#      (a subdomain whose parent is also a mail domain uses the parent's)
#   2. adds the 3 DKIM CNAMEs to the domain's Hestia DNS zone
#   3. sets custom MAIL FROM bounce.<domain> and adds its MX + SPF records
#   4. once the identity is verified AND the account has production access:
#      creates a send-only IAM user ses-smtp-<domain>, an access key, turns it
#      into an SES SMTP password and enables the Hestia per-domain relay.
#      The key and password go straight into Hestia; they are never printed.
#   5. once every mail domain relays through SES: does the same for the
#      system-wide relay (website and system mail), user ses-smtp-system.
#
# Mail domains that are not ready keep sending directly, so nothing bounces
# at SES while DNS or the sandbox request is still pending.
#
# AWS admin credentials: uses whatever the AWS CLI already has (profile, env),
# otherwise asks for an access key and keeps it in memory only.

set -u -o pipefail

REGION="us-east-1"
SMTP_HOST="email-smtp.${REGION}.amazonaws.com"
SMTP_PORT="587"
MAIL_FROM_LABEL="bounce"
IAM_PREFIX="ses-smtp-"
IAM_PATH="/ses-smtp/"
# Mail domains to leave out entirely (their mail is hosted elsewhere).
# They don't hold back the system relay.
SKIP_DOMAINS="mpc2000.com"
H=/usr/local/hestia/bin

DRY=0
[ "${1:-}" == "--dry-run" ] && DRY=1

if [ "$(id -u)" -ne 0 ]; then
	echo "Run this as root (sudo)." >&2
	exit 1
fi
for c in aws jq python3; do
	command -v "$c" > /dev/null || {
		echo "Missing: $c" >&2
		exit 1
	}
done

export AWS_DEFAULT_REGION="$REGION" AWS_PAGER=""
# Each Hestia DNS change reloads the local BIND, which is also this server's
# resolver; lookups can fail for a moment afterwards. Retry instead of failing.
export AWS_RETRY_MODE=standard AWS_MAX_ATTEMPTS=10

# ---------------------------------------------------------------- AWS login
if ! aws sts get-caller-identity > /dev/null 2>&1; then
	echo "AWS admin credentials (IAM user with SES + IAM rights). Kept in memory only."
	read -r -p "AWS access key ID: " AWS_ACCESS_KEY_ID
	read -r -s -p "AWS secret access key (hidden): " AWS_SECRET_ACCESS_KEY
	echo
	export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY
	if ! aws sts get-caller-identity > /dev/null 2>&1; then
		echo "AWS refused those credentials." >&2
		exit 1
	fi
fi
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
echo "AWS account $ACCOUNT, region $REGION$([ $DRY -eq 1 ] && echo ', DRY RUN: no changes')"

run() {
	if [ $DRY -eq 1 ]; then
		echo "    [dry-run] $*" | sed -E 's/(AKIA[A-Z0-9]{4})[A-Z0-9]+/\1…/g'
	else
		"$@"
	fi
}

# ------------------------------------------------------ SMTP password helper
# AWS's documented derivation of an SES SMTP password from an IAM secret key.
# The secret is passed on stdin so it never shows up in the process list.
smtp_password() {
	python3 -c '
import sys, hmac, hashlib, base64
secret = sys.stdin.read().strip()
region = sys.argv[1]
def sign(key, msg): return hmac.new(key, msg.encode(), hashlib.sha256).digest()
sig = sign(("AWS4" + secret).encode(), "11111111")
for part in (region, "ses", "aws4_request", "SendRawEmail"):
    sig = sign(sig, part)
print(base64.b64encode(bytes([0x04]) + sig).decode())
' "$REGION"
}

# --------------------------------------------------------- Hestia lookups
declare -A MAIL_OWNER DNS_OWNER
for u in $($H/v-list-users plain | cut -f1); do
	while read -r d; do [ -n "$d" ] && MAIL_OWNER[$d]=$u; done < <($H/v-list-mail-domains "$u" plain | cut -f1)
	while read -r d; do [ -n "$d" ] && DNS_OWNER[$d]=$u; done < <($H/v-list-dns-domains "$u" plain | cut -f1)
done

# Mail domains Exim actually serves
DOMAINS=()
for p in /etc/exim4/domains/*/; do
	d=$(basename "$p")
	[[ " $SKIP_DOMAINS " == *" $d "* ]] && continue
	[ -n "${MAIL_OWNER[$d]:-}" ] && DOMAINS+=("$d")
done

# SES identity for a domain: itself, or the closest parent that is also a mail domain
identity_for() {
	local d=$1 p=$1
	while [[ "$p" == *.*.* ]]; do
		p=${p#*.}
		[ -n "${MAIL_OWNER[$p]:-}" ] && {
			echo "$p"
			return
		}
	done
	echo "$d"
}

# Hestia DNS zone for a name: the longest zone suffix we host
zone_for() {
	local n=$1
	while [[ "$n" == *.* ]]; do
		[ -n "${DNS_OWNER[$n]:-}" ] && {
			echo "$n"
			return
		}
		n=${n#*.}
	done
}

# Add a record unless that name already has one of that type
DNS_CHANGED=()
ensure_record() { # fqdn type value [priority]
	local fqdn=$1 type=$2 value=$3 prio=${4:-} zone rec owner
	zone=$(zone_for "$fqdn")
	if [ -z "$zone" ]; then
		echo "    ! no Hestia DNS zone for $fqdn, add $type $value by hand"
		return 1
	fi
	owner=${DNS_OWNER[$zone]}
	rec=${fqdn%.$zone}
	[ "$rec" == "$fqdn" ] && rec="@"
	if $H/v-list-dns-records "$owner" "$zone" json |
		jq -e --arg r "$rec" --arg t "$type" 'to_entries[] | select(.value.RECORD==$r and .value.TYPE==$t)' > /dev/null; then
		return 0
	fi
	run $H/v-add-dns-record "$owner" "$zone" "$rec" "$type" "$value" "$prio" '' no &&
		echo "    + DNS $type $fqdn" && DNS_CHANGED+=("$owner")
}

# ------------------------------------------------------- 1-3 identities + DNS
declare -A ID_READY
echo
echo "== SES identities and DNS"
for id in $(for d in "${DOMAINS[@]}"; do identity_for "$d"; done | sort -u); do
	echo "  $id"
	if ! info=$(aws sesv2 get-email-identity --email-identity "$id" 2> /dev/null); then
		run aws sesv2 create-email-identity --email-identity "$id" \
			--dkim-signing-attributes NextSigningKeyLength=RSA_2048_BIT > /dev/null &&
			echo "    + SES identity created"
		info=$(aws sesv2 get-email-identity --email-identity "$id" 2> /dev/null || echo '{}')
	fi

	for t in $(jq -r '.DkimAttributes.Tokens[]?' <<< "$info"); do
		ensure_record "$t._domainkey.$id" CNAME "$t.dkim.amazonses.com."
	done

	mf="$MAIL_FROM_LABEL.$id"
	if [ "$(jq -r '.MailFromAttributes.MailFromDomain // empty' <<< "$info")" != "$mf" ]; then
		run aws sesv2 put-email-identity-mail-from-attributes --email-identity "$id" \
			--mail-from-domain "$mf" --behavior-on-mx-failure USE_DEFAULT_VALUE &&
			echo "    + MAIL FROM set to $mf"
	fi
	ensure_record "$mf" MX "feedback-smtp.$REGION.amazonses.com." 10
	ensure_record "$mf" TXT "v=spf1 include:amazonses.com ~all"

	dkim=$(jq -r '.DkimAttributes.Status // "PENDING"' <<< "$info")
	sending=$(jq -r '.VerifiedForSendingStatus // false' <<< "$info")
	mfs=$(jq -r '.MailFromAttributes.MailFromDomainStatus // "PENDING"' <<< "$info")
	echo "    DKIM $dkim, sending verified $sending, MAIL FROM $mfs"
	[ "$sending" == "true" ] && [ "$dkim" == "SUCCESS" ] && ID_READY[$id]=1
done

if [ ${#DNS_CHANGED[@]} -gt 0 ]; then
	run $H/v-restart-dns > /dev/null
fi

# ------------------------------------------------------- 4-5 IAM + relays
PROD=$(aws sesv2 get-account --query ProductionAccessEnabled --output text 2> /dev/null)
echo
echo "== SMTP relays (production access: $PROD)"

POLICY='{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":"ses:SendRawEmail","Resource":"*"}]}'

# Make an IAM user with a fresh key; prints "KEYID SMTPPASSWORD" on stdout
new_smtp_credential() { # iam-user-name
	local name=$1 k
	if ! aws iam get-user --user-name "$name" > /dev/null 2>&1; then
		aws iam create-user --user-name "$name" --path "$IAM_PATH" \
			--tags Key=purpose,Value=hestia-ses-smtp > /dev/null || return 1
	fi
	aws iam put-user-policy --user-name "$name" --policy-name ses-send-only \
		--policy-document "$POLICY" || return 1
	# Keys on a user whose relay isn't set are unused leftovers of a failed run
	for k in $(aws iam list-access-keys --user-name "$name" --query 'AccessKeyMetadata[].AccessKeyId' --output text); do
		aws iam delete-access-key --user-name "$name" --access-key-id "$k"
	done
	aws iam create-access-key --user-name "$name" --output json |
		jq -r '.AccessKey | .AccessKeyId + " " + .SecretAccessKey' |
		{
			read -r id secret
			echo "$id $(smtp_password <<< "$secret")"
		}
}

relay_host_of() { # file
	[ -f "$1" ] && awk -F: '$1=="host"{print $2}' "$1"
}

ALL_ON_SES=1
for d in "${DOMAINS[@]}"; do
	id=$(identity_for "$d")
	cur=$(relay_host_of "/etc/exim4/domains/$d/smtp_relay.conf")
	if [ "$cur" == "$SMTP_HOST" ]; then
		echo "  $d: already on SES"
		continue
	fi
	if [ -n "$cur" ]; then
		echo "  $d: has its own relay ($cur), left alone"
		continue
	fi
	if [ "$PROD" != "True" ] || [ -z "${ID_READY[$id]:-}" ]; then
		echo "  $d: waiting ($([ "$PROD" != "True" ] && echo 'sandbox' || echo "$id not verified yet")), sends directly for now"
		ALL_ON_SES=0
		continue
	fi
	name="${IAM_PREFIX}${d//./-}"
	if [ $DRY -eq 1 ]; then
		echo "  $d: [dry-run] would create IAM user $name and enable the SES relay"
		continue
	fi
	cred=$(new_smtp_credential "$name") || {
		echo "  $d: IAM step failed" >&2
		ALL_ON_SES=0
		continue
	}
	read -r kid pass <<< "$cred"
	$H/v-add-mail-domain-smtp-relay "${MAIL_OWNER[$d]}" "$d" "$SMTP_HOST" "$kid" "$pass" "$SMTP_PORT" &&
		echo "  $d: SES relay enabled (IAM user $name)"
	unset cred kid pass
done

echo
cur=$(relay_host_of /etc/exim4/smtp_relay.conf)
if [ "$cur" == "$SMTP_HOST" ]; then
	echo "System relay: already on SES"
elif [ -n "$cur" ]; then
	echo "System relay: points at $cur, left alone"
elif [ $ALL_ON_SES -eq 1 ] && [ "$PROD" == "True" ]; then
	if [ $DRY -eq 1 ]; then
		echo "System relay: [dry-run] would create IAM user ${IAM_PREFIX}system and enable it"
	else
		cred=$(new_smtp_credential "${IAM_PREFIX}system") && read -r kid pass <<< "$cred" &&
			$H/v-add-sys-smtp-relay "$SMTP_HOST" "$kid" "$pass" "$SMTP_PORT" &&
			systemctl restart exim4 && echo "System relay: SES enabled (website + system mail)"
		unset cred kid pass
	fi
else
	echo "System relay: waiting until every mail domain is on SES (website mail sends directly for now)"
fi

echo
echo "Queue: $(exim -bpc) messages. Run 'exim -qff' to send them once their domains are on SES."
echo "Run this script again after SES verifies more domains or grants production access."
