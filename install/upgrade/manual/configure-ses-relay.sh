#!/bin/bash
# info: route all outgoing mail (mailboxes + websites) through Amazon SES
# options: NONE
#
# example: configure-ses-relay.sh
#
# Interactive. Asks for the SES region and SES SMTP credentials (the password
# is read without echo and never written to shell history), checks them,
# enables the system-wide Hestia SMTP relay, restarts Exim, retries the queue
# and optionally sends a test message. Run as root on the Hestia server.
#
# Before running: verify every sending domain in SES (Easy DKIM) and get the
# account out of the SES sandbox. SES answers mail from an unverified sender,
# or to an unverified recipient while in the sandbox, with a permanent 554,
# so Exim bounces it instead of retrying.

set -u

RELAY_PORT="587"

# shellcheck source=/etc/hestiacp/hestia.conf
source /etc/hestiacp/hestia.conf
BIN="$HESTIA/bin"

if [ "$(id -u)" -ne 0 ]; then
	echo "Run this as root." >&2
	exit 1
fi

echo "Amazon SES console > SMTP settings > Create SMTP credentials."
echo "Use the SMTP user name (starts with AKIA) and SMTP password it shows,"
echo "not your AWS access key secret."
echo
read -r -p "SES region [us-east-1]: " region
region="${region:-us-east-1}"
if ! [[ "$region" =~ ^[a-z]{2}(-[a-z]+)+-[0-9]$ ]]; then
	echo "That doesn't look like an AWS region (e.g. us-east-1, eu-west-1)." >&2
	exit 1
fi
RELAY_HOST="email-smtp.${region}.amazonaws.com"

read -r -p "SES SMTP user name: " relay_user
read -r -s -p "SES SMTP password (hidden): " relay_pass
echo

if [ -z "$relay_user" ] || [ -z "$relay_pass" ]; then
	echo "User name and password are both required." >&2
	exit 1
fi

read -r -p "Is the SES account out of the sandbox (production access granted)? [y/N]: " prod
if [ "${prod,,}" != "y" ]; then
	echo
	echo "While in the sandbox SES only delivers to verified addresses, and every"
	echo "other message would bounce permanently. Request production access first"
	echo "(SES console > Account dashboard > Request production access)."
	read -r -p "Enable the relay anyway? [y/N]: " anyway
	[ "${anyway,,}" == "y" ] || exit 1
fi

# Check the credentials before touching Exim: AUTH LOGIN over STARTTLS
if command -v swaks > /dev/null 2>&1; then
	echo "Checking the credentials with $RELAY_HOST..."
	if ! swaks --server "$RELAY_HOST" --port "$RELAY_PORT" --tls --quit-after AUTH \
		--auth LOGIN --auth-user "$relay_user" --auth-password "$relay_pass" > /dev/null 2>&1; then
		echo "SES refused the login. Check the region, SMTP user name and SMTP password; nothing was changed." >&2
		exit 1
	fi
	echo "Credentials OK."
fi

"$BIN/v-add-sys-smtp-relay" "$RELAY_HOST" "$relay_user" "$relay_pass" "$RELAY_PORT" || exit 1
unset relay_pass

systemctl restart exim4
echo "System relay enabled: $RELAY_HOST:$RELAY_PORT"

# Per-domain relays override the system one; list any so they're not a surprise
overrides=$(ls /etc/exim4/domains/*/smtp_relay.conf 2> /dev/null)
if [ -n "$overrides" ]; then
	echo
	echo "These domains have their own relay and will NOT use SES:"
	echo "$overrides" | sed 's#/etc/exim4/domains/##; s#/smtp_relay.conf##; s#^#  #'
fi

echo
read -r -p "Send a test message? Enter an address (blank to skip): " test_to
if [ -n "$test_to" ]; then
	read -r -p "From address (must be on a domain verified in SES): " test_from
	printf 'Subject: SES relay test from %s\nFrom: %s\nTo: %s\n\nRelay test sent %s.\n' \
		"$(hostname -f)" "$test_from" "$test_to" "$(date -R)" |
		/usr/sbin/sendmail -f "$test_from" "$test_to"
	sleep 5
	echo
	echo "Last Exim log lines for $test_to:"
	grep -F "$test_to" /var/log/exim4/mainlog | tail -n 5
	echo
	echo "Look for 'T=smtp_relay_smtp' and 'H=$RELAY_HOST' on the => line."
fi

echo
echo "Queued mail ($(exim -bpc) messages) will go out through SES on Exim's next"
echo "queue run. To send it now: exim -qff"
echo
echo "To undo: $BIN/v-delete-sys-smtp-relay && systemctl restart exim4"
