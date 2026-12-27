# MailCraft webmail and mailbox sharing for HestiaCP

This fork of HestiaCP 1.10.10 adds two things to the mail side of the panel:

- **MailCraft as a webmail client.** [MailCraft](https://github.com/UCSLabs/mailcraft) runs in the
  browser and talks JMAP, so it is served together with a small JMAP-to-IMAP proxy. Once added, a
  mail domain can pick it under *Mail › edit domain › Webmail Client*, and `webmail.<domain>` opens it.
- **Shared mailboxes, shared folders and an organization contact list**, managed from the panel's
  mail account pages and usable from MailCraft.

It was built and tested on one server (Ubuntu 22.04, HestiaCP 1.10.10, Dovecot 2.3, Exim 4.95, nginx
in front of Apache), and runs on Ubuntu 26.04 too (Dovecot 2.4, Exim 4.99, Python 3.14, PHP 8.5; see
*Ubuntu 26.04* below). The files here are the pieces, as they run on a server; the installer is
[bobcom2/hestia-mailcraft `main`](https://github.com/bobcom2/hestia-mailcraft/tree/main).
Treat a second server as a test.

## What is in the panel

| Where | What |
| --- | --- |
| Add / Edit Mail Account | **Name** of the mailbox's owner, **Show in the organization's contact list**, **Send mail under this name** |
| Edit Mail Account › Shared with | Give another account of the domain *Read only* or *Read and manage*, and *Send as* |
| Edit Mail Account › Shared folders | Share one folder (and what is in it) with another account; make a new folder |
| Edit Mail Domain › Webmail Client | `mailcraft`, after `v-add-sys-mailcraft` |
| Server settings › Mail | **Allow personal accounts in MailCraft**, for the whole server (administrators) |
| Edit User, Edit Mail Domain, Edit Mail Account | **Personal accounts in MailCraft**: Default (what the level above says), Allowed or Not allowed (administrators) |
| Edit User | **Email alerts**: what about and how often (every user for themselves, administrators for anyone; the server's checks for administrators) |
| Edit User | **Enable two-factor authentication by email** (every user for themselves, administrators for anyone) |
| Login | The code sent by email after a correct password; **Email me a code** / **Send a new code** |
| SECURITY (main menu, where CrowdSec is installed) | CrowdSec bans, alerts, allowlist and status (administrators); alerts, bans and a per-domain web firewall for one's own domains (every user) |

## Commands (`bin/`)

| Command | Does |
| --- | --- |
| `v-add-mail-account-share`, `v-delete-mail-account-share`, `v-list-mail-account-shares` | Share a whole mailbox (read, manage, send) |
| `v-add-mail-account-folder-share`, `v-delete-mail-account-folder-share`, `v-list-mail-account-folder-shares` | Share a single folder |
| `v-add-mail-account-folder` | Make a folder in a mailbox on the server |
| `v-rebuild-mail-account-shares` | Apply the shares: Dovecot ACLs, the proxy's list, the virtual mailboxes |
| `v-change-mail-account-name`, `v-list-mail-account-name`, `v-rebuild-mail-directory` | Owner's name, contact list, From name |
| `v-add-sys-mailcraft`, `v-delete-sys-mailcraft` | MailCraft among the webmail clients |
| `v-check-alerts` | Check the server and its users every hour (cron) and email the problems each user asked about; `--dry-run` shows what would be sent |
| `v-list-user-alerts`, `v-change-user-alerts` | A user's email alerts: what about (certificates, backups, disk quota, websites; for administrators the server and every user's problems) and how often |
| `v-change-user-2fa-email`, `v-list-user-2fa-email` | Two-factor authentication by email for a user of the panel: turn it on or off, and say which second factors the user has |
| `v-send-user-2fa-email-code`, `v-check-user-2fa-email` | Email a one-time login code to the user's contact address, and check it (used by the login page) |
| `v-list-crowdsec-decisions`, `v-add-crowdsec-decision`, `v-delete-crowdsec-decision`, `v-list-crowdsec-ip` | CrowdSec bans: list (all, or those on a user's domains), ban, unban, look up one IP |
| `v-list-crowdsec-alerts`, `v-list-crowdsec-status` | CrowdSec alerts (all, or on a user's domains) and its status |
| `v-list-crowdsec-map` | Where the alerts of the last 7 days came from (places, countries, kinds of attack) and where this server is, for the threat map |
| `v-list-crowdsec-allowlist`, `v-add-crowdsec-allowlist`, `v-delete-crowdsec-allowlist` | The server's CrowdSec allowlist (`hestia`) |
| `v-list-web-firewall`, `v-add-web-firewall-rule`, `v-delete-web-firewall-rule`, `v-rebuild-web-firewall` | A user's block and allow lists per web domain, applied in nginx |
| `v-change-mailcraft-accounts`, `v-list-mailcraft-accounts`, `v-rebuild-mailcraft-accounts` | Personal accounts in MailCraft: allowed or not, for the server, a user, a mail domain or a mailbox |
| `v-add-sys-tachyon`, `v-delete-sys-tachyon` | The Tachyon webmail client (separate from the above) |
| `v-update-sys-public-ip` | Follow a new public IP address from the internet provider (every 5 minutes, cron): when Cloudflare and ipify agree on a new address, replace the exact old address (nothing that only contains it) in Hestia's NAT address, web.conf, the DNS zones (serials go up), the firewall rules and vsftpd's passive address; rebuild them with Hestia's commands, update Cloudflare and the CrowdSec allowlist, log to `/var/log/ip-change.log` and email the administrator. `--dry-run [NEW_IP]` shows what would change |

Sharing works between accounts of the same mail domain. The Inbox is not shared by itself: Dovecot
gives what is granted on the Inbox to every folder without a list of its own
(`acl_defaults_from_inbox`), so the whole mailbox would come with it.

## Personal accounts

MailCraft in a browser reaches no mail server, so an account at another provider (Gmail with an app
password, Yahoo, any IMAP mailbox) is relayed by the JMAP proxy (`relay.py`, part of
`jmap-proxy-shared-mailboxes.patch`). Add Account in MailCraft is a form of the page; the proxy
signs in to the account's IMAP and SMTP servers before it keeps it, and the account is then one more
JMAP account of its owner's, at `/jmap/relay/<own address>/`.

`v-change-mailcraft-accounts yes|no|default [USER] [DOMAIN] [ACCOUNT]` says who may have them: what
is said for a mailbox comes before its mail domain's, that before its user's, that before the
server's, and with nothing said they are off. `v-rebuild-mailcraft-accounts` writes the proxy's copy
(`/etc/jmap-proxy/relay-policy`).

## Email alerts

Every user can be emailed when something is wrong, at their contact address: on Edit User, **Email
alerts** has what about and how often. `v-check-alerts` runs every hour (Hestia's system crontab, kept
there by the update repair).

| Alert | When |
|---|---|
| Certificates | a website or mail certificate expires within 14 days (with "renewal is failing" for Let's Encrypt ones) |
| Backups | the last local or offsite (incremental) backup is over 36 hours old, or can't be read |
| Disk quota | over 90% of the quota is used |
| Websites | a site doesn't answer, or answers with a server error (5xx), checked from the server |
| Server (administrators) | disk space, memory and swap, stopped or failed services (with a list to ignore), the firewall and CrowdSec's link to it, security updates and a pending reboot, the public IP address no longer being Hestia's, the mail queue |
| Every user's problems (administrators) | a copy of all users' problems, whatever they chose |

A new problem is sent at the next check; one that is still there is sent again after the user's
chosen time (1 hour to 1 week); an "all clear" is sent once when all is fixed. Users start with alerts
off, and so do other administrators; the main administrator (ROOT_USER) starts with everything on.
A failed send is tried again at the next check, and one check failing doesn't stop the others.

## Two-factor authentication by email

Hestia's own two-factor authentication needs an authenticator app. This adds a second way, optional
and per user: with **Enable two-factor authentication by email** ticked on Edit User (by the user, or
an administrator for any user), the login asks, after a correct password, for a 6-digit code sent to
the account's contact email address. A user with an authenticator app too can use either.

- A code is good for one login, for 10 minutes and for 5 tries; only its salted hash is kept
  (`/var/lib/hestia-2fa-email`). A new code can be sent once a minute and 5 times an hour.
- The two-factor step only ever acts for the account whose password was checked: another user name
  sent on that step ends it.
- It fails closed: when a user's second factors can't be read, the login is refused. When a Hestia
  update has changed the login page so that the change can't be put back, the update repair says so
  and the administrator gets a notification naming the users who then log in with their password alone.
- The codes are sent with the panel's mail settings (Hestia's own mail, or the SMTP server set under
  Server settings); test the delivery before turning it on for an account.

## CrowdSec in the panel

Where CrowdSec is installed (`cscli`), the panel has a **SECURITY** menu (`/list/crowdsec/`) for every user.

- Administrators: CrowdSec's active bans (unban, or ban an IP or range for a time), the alerts of the last
  7 days with the domain they hit, the server's allowlist, and the status of CrowdSec, its bouncers and
  collections, with a threat map: a dark world map where an arc flies from each place attacks came from
  (the last 24 hours or 7 days, by CrowdSec's GeoLite2 lookup) to this server. Banning the server's own addresses, private ranges or Cloudflare's ranges is refused.
- Every user, for their own web domains only: the alerts and bans on them, and a block list and an allow
  list per domain. Those are applied in nginx to that domain alone, with the visitor's real address (behind
  Cloudflare too); an allow entry is an exception within the user's own block ranges and never lifts a
  CrowdSec ban. A user whose own address CrowdSec banned (by a scenario, not by an administrator) can lift
  that ban from the page.

The per-domain lists are `geo` variables in `/etc/nginx/conf.d/hestia-web-firewall.conf` and an
`if (...) { return 403; }` in each domain's `nginx.conf_hcpfirewall.conf`: no `allow`/`deny` at server
level, which would stop the http-level deny list of CrowdSec's nginx bouncer from applying to that domain.
Mail is not split per domain: all mail domains share the same ports.

CrowdSec's bans also reach visitors behind Cloudflare through an nginx deny list,
`/etc/nginx/conf.d/crowdsec-bans.conf`, kept by `crowdsec/cs-nginx-ban.sh` (the hook of
`crowdsec-custom-bouncer`, which calls it as `<add|del> <ip> <ttl> <scenario> <json>`; community-list bans are
left out) and `crowdsec/cs-nginx-ban-apply`, which makes the changes noted about every 10 seconds with one check
and one reload of nginx (`journalctl -t cs-nginx-ban-apply`). An address on CrowdSec's allowlist `hestia` (the server's own addresses, enrolled devices, the ones added in the panel) is never denied there, and a deny already there for one is taken out: the allowlist reaches nginx too. When CrowdSec doesn't answer, the bans go in as they are; `cs-nginx-ban-apply --sweep` takes allowlisted addresses out at once.

## The calendar on the server

MailCraft's calendar is kept in the browser; this server keeps a copy of it, so every browser one
signs in on has the same calendar. Radicale (CalDAV, the distribution's package) listens on
127.0.0.1:5232 and is reached only through the proxy (`POST /jmap/calendar`, `calendar_store.py`,
part of `jmap-proxy-shared-mailboxes.patch`), one calendar per mailbox at `/<address>/calendar/`.
The proxy signs in to Radicale for the mailbox whose password or token it checked, with a password
made from a secret only it and Radicale can read (`radicale/radicale_hestia_auth.py`), so nothing
else on the server can open someone's calendar.

MailCraft sends each event up as an `.ics` (with its own record of the event beside the iCalendar
text) a moment after it changes, and brings what another browser changed down every half minute;
a change made in two places at once ends as the server's. Meetings are still answered, sent and
called off by mail, as for any calendar kept in MailCraft. A shared mailbox's calendar isn't kept.

A calendar app on a phone or computer reaches the same calendar (CalDAV) at
`https://webmail.<domain>/jmap/dav/`, found from `https://webmail.<domain>/.well-known/caldav` too,
signed in with the mailbox's address and password (`dav.py`, part of
`jmap-proxy-shared-mailboxes.patch`): the same sign-in, log of wrong passwords and limits as
MailCraft's. Only that one calendar is reachable; the app can't make other calendars or delete
this one. What the app makes gets MailCraft's name for it (the SHA-256 of its UID) at MailCraft's
next sync, and the app finds it there. On an iPhone: Settings › Apps › Calendar › Calendar
Accounts › Add Account › Other › Add CalDAV Account, with `webmail.<domain>` as the server.

```
apt install radicale
install -m 644 radicale/radicale_hestia_auth.py /usr/local/lib/python3.$(python3 -c 'import sys; print(sys.version_info[1])')/dist-packages/
install -g radicale -m 640 radicale/config /etc/radicale/config
head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' > /etc/radicale/hestia-secret
cp /etc/radicale/hestia-secret /etc/jmap-proxy/radicale-secret
chown root:radicale /etc/radicale/hestia-secret; chmod 440 /etc/radicale/hestia-secret
chown root:jmapproxy /etc/jmap-proxy/radicale-secret; chmod 440 /etc/jmap-proxy/radicale-secret
chown radicale:radicale /var/lib/radicale/collections; chmod 750 /var/lib/radicale/collections
systemctl enable --now radicale
```

## Devices and assets (security dashboard)

The security dashboard (BezearOps) has a **Devices** section: phones, tablets and computers
enrolled with a one-time code, whether each keeps to the device policy, and how each fact is known.
Windows, Apple (iPhone, iPad, Mac) and Android management each stay off until the administrator
turns them on. `hestia-mail-shares/android-app/` is the source of the Hestia app for Android
(plain Java). Its signing key and `keystore.properties` are never in this repository: build with
your own.

The **Assets** part keeps what the business knows about the devices it owns:
- status, who has it, where it is kept, cost, vendor and warranty
- check-out and check-in, with an optional acceptance the person signs on a one-time link
  (`/mdm/accept.php`)
- straight-line depreciation
- audits on an interval
- repair and maintenance records
- printable labels with a QR code and a Code 128 barcode

These follow [Snipe-IT](https://github.com/grokability/snipe-it) (AGPL-3.0), kept as the fork
[bobcom2/snipe-it](https://github.com/bobcom2/snipe-it) (branch `bezearops`). The features are
written anew in this kit's Python and PHP: no Snipe-IT code is copied. Commands:
`v-add-mdm-asset-checkout`, `v-add-mdm-asset-checkin`, `v-add-mdm-asset-audit`,
`v-add-mdm-asset-repair`, `v-change-mdm-asset-repair`, `v-delete-mdm-asset-repair`,
`v-change-mdm-asset-settings`, `v-list-mdm-asset-settings`, `v-list-mdm-asset-acceptance`,
`v-change-mdm-asset-acceptance` and `v-change-mdm-asset`.

## Mailbox authenticator

A mailbox's owner sets up an authenticator app (TOTP), a personal email, a phone number and
security questions on the Security page next to MailCraft (`https://webmail.<domain>/security.html`),
linked from MailCraft's sign-in and from Roundcube's settings (plugin `hestia_security`). Once an app
or a personal email is there, a webmail sign-in from an address the mailbox has not used, a new
country, a VPN or hosting network, or after travel that is not possible asks for a code besides the
password. A browser can be trusted for 30 days: it then skips the code when only the address is new.
Wrong codes count for fail2ban like wrong passwords. A mailbox with neither is let in as before, and
mail apps (IMAP, POP3, SMTP, CalDAV) are not asked for a code (see Held sign-ins below for what
they are checked for).

Lost phone: staff whose role has "Reset authenticators" ask for a reset in the security dashboard
(Authenticators). It waits 24 hours; the owner is told and can stop it on the Security page. Staff
with "Lift reset wait" end the wait after checking the owner (a call back to the number on file, a
code to the personal email, security questions only on top of one of these), with a reason that is
recorded. With the two-person rule (per organization, on by default; the main administrator can keep
it on for all) the person who asked cannot lift the wait.

Secrets are kept sealed (AES-256-GCM) in `/var/lib/hestia-mfa/mfa.db` under the key
`/usr/local/hestia/conf/mfa.key`: keep that key in the server's backups, without it no secret can be
read. The proxy asks a root helper over a socket (`hestia-mfa.socket`, `v-ask-mailbox-security`),
which `reapply.py` installs. That helper's unit and the installer's own
(`hestia-mail-shares.service`) have `KillMode=process`: a note handed to the mail server as their
last act is delivered, where systemd would otherwise end the delivery with the unit and leave the
note for the next queue run. Commands: `v-list-mailbox-mfa`, `v-reset-mailbox-mfa`,
`v-delete-mailbox-mfa-reset`, `v-lift-mailbox-mfa-wait`, `v-send-mailbox-identity-code`,
`v-change-org-mfa-setting`, `v-change-mailbox-recovery` and `v-delete-mailbox-trusted-device`.

## Held sign-ins

A sign-in with the right password from the wrong place is stopped, and the mailbox's owner is asked
"This was me" or "Not me" somewhere other than that mailbox (`lib/hcp_hold.py`).

- **A held sign-in**: a mail or calendar app (IMAP, POP3, sending, CalDAV) from a network the
  mailbox never used, in a country it knows. Only that network is refused; everything else on the
  mailbox keeps working. Apps are approved per network (provider and country), not per address.
- **A mailbox hold**: a sign-in from a new country, after travel that is not possible, from a VPN or
  hosting network, or from an address in the security history. Until the owner or an administrator
  answers, only the mailbox's usual places sign in. Mail keeps arriving; nothing is deleted.
- **The notice** goes to the personal email (never only to the mailbox), with both answers as links
  to the Security page; a link does nothing by itself, the owner still presses the button there. A
  mailbox with nothing on file is held only on the strong signals, and its organization's
  administrator is told and answers in the security dashboard (**Held sign-ins**, permission
  "Release held sign-ins"); a new network in the same country is let in and shown to the owner.
- **This was me** approves the network (a new country: for a trip of some days, or for good).
- **Not me** bans the address (for the whole server only when no mailbox here uses its network; never
  the address the answer comes from), blocks the network for that mailbox, ends every session, and
  lets only the usual places sign in until the password is changed. The Security page has **Change
  your password**; it asks for the current password too.
- **Guessing**: 10 failed sign-ins from 5 or more addresses in 24 hours on one mailbox ban those
  addresses for 7 days. Failures from networks the mailbox itself uses are not counted: that is an
  app with an old password, and the owner is told so.

Three modes, for the server (`v-change-sys-hold-setting MODE off|watch|on`) and per organization
(`v-change-org-hold-setting ACCOUNT MODE off|watch|on|default`): `off`, `watch` (the default:
everything is decided and recorded, nothing is refused and nobody is told; what would have been
held is listed in the dashboard) and `on`. Watch for a week before turning it on. The server's `off`
turns it off for everybody at the next sign-in.

How each door asks:

- **Mail apps**: Dovecot's auth policy (2.2.27 to 2.4; 2.4 has its own wording of the settings) asks `hestia-policy.service`
  (`lib/hcp_policy.py`, 127.0.0.1:8793) after the password was right; Exim's sign-ins go through
  Dovecot, so sending is covered. `reapply.py` writes `/etc/dovecot/conf.d/99-zz-hestia-policy.conf`
  and, for Dovecot and root only, `/etc/dovecot/hestia-policy.conf.ext` with the secret, checks that
  Dovecot still reads its settings and takes both files back if it does not. With no answer in
  2 seconds a sign-in goes through as before.
  With the question goes the SHA-1 of the password (webmail signs in through Dovecot too): the root
  helper looks it up in this server's own list of leaked passwords (`v-change-sys-password-list on
  FOLDER`, about 17 GB) and tells the owner once when it is there. The sign-in is never stopped by it.
  New passwords on that list, or the same as the one in use, are not taken (`v-check-sys-password`).
- **MailCraft and calendars**: the JMAP proxy (`mfa.py`, `jmap-proxy-mfa.patch`).
- **Roundcube**: the plugin `hestia_security`, which also ends a session within a minute after
  "Not me" or a new password.
- **Tachyon**: the plugin `tachyon/hestia-security`, which `reapply.py` puts among Tachyon's plugins
  and turns on. Tachyon has no page that takes a code: a sign-in that owes one is told to sign in
  once at MailCraft from the same place. Its remembered sessions end when the password changes.

Addresses on the server's allow list, private addresses and the server itself are never held. The
data is kept with the authenticator's (`/var/lib/hestia-mfa/mfa.db`). Commands:
`v-list-mailbox-holds`, `v-change-mailbox-hold`, `v-list-mailbox-networks`,
`v-delete-mailbox-network`, `v-change-sys-hold-setting`, `v-change-org-hold-setting`,
`v-list-guessing-bans` and `v-delete-guessing-ban`.

## One mailbox at a time

An administrator can act on one mailbox and leave the other mailboxes of its account alone
(`hcp_hold.staff_act`; `v-change-mailbox-state MAILBOX end|hold|password|release|unask REASON`):

- **End its sessions** (`end`): every webmail session, mail app and calendar app of the mailbox is
  signed out. The password stays, so whoever has it signs in again.
- **Hold the mailbox** (`hold`): nobody signs in to it, from anywhere, until `release`. Mail sent to
  it keeps arriving. Every door says why: "This mailbox is held by its administrator".
- **Ask for a new password** (`password`): the mailbox is signed out, and until the password changes
  only the places it usually signs in from can sign in. MailCraft shows a bar that stays, Roundcube
  opens on **Change your password**, a mail app elsewhere is told to change it in webmail. It ends
  by itself once the owner or an administrator sets a password, or with `unask`.

It works whatever the holds' mode is (off, watching only, on). A reason of a few words is asked for
and recorded with who did it. The owner is told at the personal email on file and by a note in the
mailbox (a hold leaves no note there: nobody could open it), without the reason; the account and
the main administrator are told with it. In the security dashboard a mailbox's panel has the
buttons, how the mailbox stands and what was done to it before. They need the permission "Act on a
mailbox" (`mailbox_act`), and somebody who is not an administrator acts only on the mailboxes of
their own account.
`v-list-mailbox-state [MAILBOX]` shows how one mailbox stands, or every mailbox held or asked.

The automatic response uses the same: an attacker's address found signed in to a mailbox gets that
mailbox alone signed out and asked for a new password, and
`v-change-sys-response release-one ID MAILBOX` lets one mail account an incident held back in and
leaves the others held.

How fast: a mail app is dropped, refused or let back in at once. An open MailCraft or Roundcube
session ends within a minute, Tachyon's at its next request. For up to a minute after a hold, an
address that had just signed in to MailCraft can still open a session there (it ends with the
others); after a release MailCraft can refuse for 20 seconds more at an address that tried while
held.

## A lost or rooted device

A device marked lost or compromised, a retired one, and a phone or tablet found rooted where the
device policy does not allow it lose everything that trusted them, in one place
(`hcp_mdm_watch.untrust`): the passkeys, the computer registration, the trusted browsers (the ones
that skip the second factor) and the sign-in certificate. The account's panel sessions are closed.
A trusted browser that another active device of the account also uses is kept, like a shared
passkey.

- **Rooted for sure and not allowed:** untrusted once, not at every check. The device stays
  enrolled and is not watched by itself.
- **"Suspected":** told once, nothing is removed.
- **Allowed** by the policy or for that one device: left alone. Computers are not judged for this.

**The watch list.** Marking a device lost puts it on the watch list, unless the box beside "Mark
lost" is unticked (`v-change-mdm-device USER ID lost nowatch`). Any device can be put on or taken
off on its page in the dashboard, with the administrator's password, or with
`v-change-mdm-device USER ID signout yes|no`. Marking it found takes it off; what was removed comes
back only by adding it again. A watched device is noticed when it is used again:

- its enrolled browser comes to the panel
- a trusted-device cookie that was taken away is shown at sign-in
- its sign-in certificate is presented, revoked or not
- the computer check runs, also with a registration that was removed
- the Hestia app for Android, Windows management or Apple management checks in

Each time, the account's panel sessions from that address are closed (all of them when the address
is not known), a line goes to the device's history, the account's log and the event log, and the
account and the main administrator are told, once an hour per device at most. The notice names the
account's mailboxes with a mail app connected from that address, or signed in to from it in the
last day, each with a link to its panel in the dashboard; nothing is done to them. The enrolled
browser gets a page, "This device was signed out", with the reason. It is answered with 401: the
panel's web server replaces a 403 with its own error page. An administrator's own watched device is
signed out too. A personal device's address is used to close the sessions and is not kept.

Limits: a panel session records the address it was opened from, not the browser, so whoever shares
an address with a watched device is signed out of that account's panel with it; other accounts are
not touched. At the sign-in page itself a sighting alerts and closes the sessions already open, but
does not refuse the sign-in: the second factor is asked, as for any untrusted browser, and the
enrolled browser is signed out on its first page.

## The server backup

Hestia's backups hold the accounts: their websites, mail, DNS zones and databases. The server
backup (`lib/hcp_serverbackup.py`) holds the rest, so that the server can be built again as it
was. It is set up where incremental (restic) backups are (`v-add-backup-host-restic`), goes to the
same place as one more repository beside the accounts' (`_server`, a name no account can have)
and has a key of its own. It runs every night at 06:20 (`v-backup-sys-server`, in Hestia's system
crontab, kept there by the update repair).

| Taken | How |
| --- | --- |
| `/etc`, the panel's `conf`, `ssl` and `data`, the crontabs, root's home | as files |
| `/opt`, `/usr/local`, `/srv`, `/var/www`, the homes of people who are not panel accounts | as files |
| The kit's records (`/var/lib/hestia-*`), the webmails, calendars, Samba, Redis, CrowdSec, fail2ban, the spam filter, Docker's named volumes | as files |
| SQLite files under `/var/lib`, `/opt` and `/srv` | copied through SQLite and checked, so a file in use is whole |
| MariaDB and PostgreSQL databases that belong to no account, PostgreSQL's roles, MariaDB's sign-ins | dumped; a stopped PostgreSQL cluster is taken as it lies |
| MongoDB | dumped when the backup has a sign-in (`v-change-sys-server-backup mongo FILE`, a `mongodump --config` file); without one its data folder is copied while it runs, with a warning |
| Docker | what each container was started with, the networks, the compose files; images are downloaded again |
| Inventory | lists of what is installed and switched on |

Left out: the accounts (they have their own backups), caches in the homes (`.cache`, `.npm`,
`.cargo/registry` and the like), the panel's own PHP and web server, open sessions, the offline
map and what is downloaded again. Every backup carries a manifest of what was taken and what was
not. `v-backup-sys-server plan` shows the list and the sizes and sends nothing.
`v-change-sys-server-backup add PATH` takes one more folder, `skip PATH` leaves one out.

The upload is limited to 10 MB a second and runs at low priority. How many backups are kept
follows the accounts' setting (`restic.conf`).

**The recovery sheet.** The key of this repository is on the server only
(`conf/server-backup.key`), and the accounts' backup keys are inside the backup: without it
nothing can be opened once the server is gone. `v-list-sys-server-backups recovery` prints, on a
terminal only, where the backup is and its key. Keep that somewhere else, then say so
(`v-change-sys-server-backup key-saved yes`, or **I have stored it** in the dashboard). Until then
every test warns and the main administrator is alerted. The dashboard never shows the key.

**Tested every week.** The restore test (`v-check-restore-test`) tests the server backup after
the account whose turn it is, or alone with `v-check-restore-test now _server`: the collected
part and a sample of 200 other files are restored into a folder of their own and compared, every
SQLite file is opened, every dump is read to its end. A warning from the night it was made (a
database taken while running) is repeated there.

**Alerts** (Backups, for the main administrator): the last run failed, no good backup for 50
hours, the restore test failed, the recovery sheet is not kept somewhere else.

**Bringing something back.** `v-restore-sys-server-backup SNAPSHOT FOLDER [PATH...]` writes into
a folder under `/var/tmp`, `/tmp`, `/mnt` or `/media`, never over the live server; from there it
is put in place by hand. `v-list-sys-server-backups snapshots` lists what there is.

In the dashboard (Restore tests): the state of the server backup, its last run, **Back up now**,
**Test it now**, on and off.

Limits: a dump is as good as the moment it was made, and a restore test opens the dumps, it does
not start the services from them. Rebuilding a whole server from this backup is a job by hand,
with the inventory lists as the guide.

## The directory

Every mail domain becomes an organization in a Samba domain controller, and every mailbox a
person in it (`lib/hcp_directory.py`). It is the ground for signing in elsewhere with a mailbox
(Phase 2) and for joining Windows PCs (Phase 4). In this phase nobody can sign in with a person
made here: each gets a long random password that is never kept.

**Setting it up**, one stage at a time (`v-setup-directory`):

| Stage | What it does |
| --- | --- |
| `bridge` | The LAN card goes into a bridge `br0` with the card's hardware address, so the router gives the server the same address. Applied with `netplan try`: it goes back by itself after 120 seconds unless Enter is pressed. Run it at the machine. A copy of the network files and an `undo.sh` go to `/root/backup-directory-bridge-TIME`. |
| `incus` | Incus from Ubuntu's repository, a storage pool on the system disk and a profile `lan` on `br0`. |
| `dc ADDRESS/PREFIX GATEWAY` | The container `dc` (1.5 GB, 2 CPUs) with Samba as the domain controller of `WINDOWS_NAME.MAIN_DOMAIN`, answering the LAN only. Then the two folders the sync keeps (`OU=Organizations`, `OU=Removed`), the sync's account `hcp-sync` with rights on those two folders and nothing else, and the settings. The administrator's password goes to `conf/directory-admin.key`, the sync's to `conf/directory-sync.key` (0600; never printed). |
| `lab`, `lab-remove` | A test domain controller `lab-dc` (realm `LAB.TEST`) on a network of its own with no way to the LAN, for `v-test-directory-lab`. |

Set `MAIN_DOMAIN` and `WINDOWS_NAME` first (`v-change-directory-setting`): the Windows domain's
name is not changed once the sync has made something. The update repair then puts a forward
into BIND, so the server finds the domain (`/etc/bind/named.conf.hcp-directory`; nothing is
published). LAN PCs that use the domain ask the domain controller directly.

**What is kept in step:** an organization per mail domain (`OU=example.com`; the Hestia account
that holds the domain is its owner), a person per mailbox (the
email address to sign in with, a short Windows name made once and never given again, the
mailbox's Name), a service entry for the role mailboxes (postmaster, webmaster, abuse, noreply,
clamav), and groups: everyone at each mail domain, each shared mailbox with the people it is
shared with, each alias with its mailboxes, and the role groups Organization admins, Help desk and
Auditors. The owning account's contact email, in its own domain's organization, is an
Organization admin by itself; the rest are picked in BezearOps (`v-change-directory-role`). A suspended mailbox, domain or account disables
its people. A deleted mailbox disables its person and moves it to `OU=Removed`; it is deleted
after 30 days (`GRACE_DAYS`) and comes back as the same person if the mailbox does.

**What the sync never does:** it changes only objects carrying its mark (`adminDescription`
`hcp-directory:...`) inside its two folders. Groups made by hand (`v-add-directory-group`) are
left alone; the role groups' members are the sync's (one added in the directory itself is taken
out again). A mark found twice, or outside the two folders, is left
alone and reported. A domain moved to another account (its mailboxes still there) keeps its
organization, people, role picks and units. A domain deleted and then added again by another
account starts afresh: a person still in `OU=Removed` becomes a new person (the old one is retired
with no group, sign-in name or mail address left), and the old role picks and units are dropped. Hestia's files that cannot be read stop the run. A run that
would remove at least 5 people and more than a quarter of them, or everyone, changes nothing
until `v-sync-directory now force`.

**Units:** each organization can have units, folders of its own for its people such as Sales or IT
(`v-add-directory-unit`, `v-change-directory-unit`, `v-delete-directory-unit`;
`v-list-directory-organizations` lists them with the role picks). A person in a unit stays the
same person. The panel's certificate request offers the units of the account's domains as its Organization Unit
(which it now asks for; "IT" as before when left alone).

**Running it:** `v-change-directory-setting SYNC plan`, then `v-sync-directory plan` lists what
would be made and changes nothing. `SYNC on` lets it run by itself: a watcher on Hestia's command
log starts it within seconds of a change, and a timer every minute looks for what was missed
(and every 15 minutes at the directory itself). `v-list-directory-status` shows the last run and
its failures; `v-list-directory-people` and `v-list-directory-groups` what is there;
`v-change-directory-person` the profile fields (title, department, phone, manager in the same
organization, a JPEG photo of at most 100 KB). Every change goes into the event log.

**In BezearOps** (Directory, administrators only): the sync's state and last failures, **See
what it would do**, **Sync now** (and past the brake, under the plan), the sync off, plan only or
on, the settings, the backup with **Back up now**, the people with their profile fields and photo,
and the groups.

**On the Security page** (beside MailCraft), once the sync is on, each mailbox owner sees their
entry in the directory and changes their own work phone and photo (questions `profile` and
`set_profile` of `v-ask-mailbox-security`). The name, title, department and manager stay with
the administrator.

**Backup:** each night at 05:50 `v-backup-directory` runs `samba-tool domain backup offline` in the
container and brings the file to `/var/lib/hestia-directory/backup` (the newest 7), where the
server backup takes it. The weekly restore test opens the newest one and checks it holds the
directory.

**The way back:** `v-change-directory-setting SYNC off`, `incus stop dc`, and the bridge's
`undo.sh`. Hestia and mail do not depend on the directory.

Limits: the members of
groups the sync keeps are the sync's (anyone added by hand is taken out again); the directory's
database is not encrypted on disk until the drives are (ZFS, later).

## Ubuntu 26.04

The kit runs on Ubuntu 26.04 as well as on 22.04, from the same branches: here `mailcraft-sharing`,
bobcom2/hestia-mailcraft `main` (the installer; `hcp-update-installer.yml` copies the kit there),
bobcom2/mailcraft `hestia`. What differs is found on the server, as below. Until 18 December 2026
26.04 had branches of its own (`mailcraft-sharing-26.04`, `main-26.04`, `hestia-26.04`); they were
merged in, and a server still set to one of them is told to change its source (or to delete
`/usr/local/hestia/conf/kit-update.conf` and so use the default, these branches).

- **Dovecot 2.4** wants its settings in new words. `hestia-mail-shares/dovecot-2.4/` holds the
  shared mailboxes (ACL plugin, `shared/` namespace, the list of shares) and the JMAP proxy's
  all-mail views (same file names as the installer's 2.3 ones) in 2.4's form. `reapply.py` (step `dovecot24`) puts them in place on a 2.4 server
  only and takes them back if `doveconf` refuses them; on 2.3 nothing changes. Mail, ACL files
  and `.shared-mailboxes` stay where they are, so shares carry over. `sso-dovecot-setup.sh` and the
  mail app check (`99-zz-hestia-policy.conf`) write the 2.4 form on 2.4.
- **Logs:** failed mail sign-ins (2.4: "Login aborted") and SSH sign-ins (`sshd-session`) are read
  in both wordings; `doveadm who` is read by its header.
- **Radicale 3.6** calls `_login()`; the plugin works with 3.0 and 3.6.
- **Python 3.14:** an app's `.venv` made by another Python is made again on its next deploy;
  clock and certificate dates are read the current way.
- **PHP 8.5:** the mail app plugins read the response headers the 8.4+ way; kit updates check panel
  files with Hestia's own PHP.

Still to check on the first 26.04 server: PostgreSQL 19 from PostgreSQL's repository (Ubuntu has 18),
the JMAP proxy's own venv made again on 3.14, Exim's sign-in through Dovecot 2.4, Windows devices
importing their certificate file, the relay's stricter certificate checks, the CrowdSec iptables
bouncer, and `apt list --upgradable` for the patch manager.

## The pieces in this directory

| File | Goes to | For |
| --- | --- | --- |
| `dovecot-00-shared-mailboxes-plugins.conf`, `dovecot-99-shared-mailboxes.conf` | `/etc/dovecot/conf.d/` | ACL plugin and the `shared/` namespace (Dovecot 2.3) |
| `hestia-mail-shares/dovecot-2.4/` | `/etc/dovecot/conf.d/`, `/etc/dovecot/virtual/All/` (put there by `reapply.py` on Dovecot 2.4) | The same for Dovecot 2.4 (Ubuntu 26.04), and the proxy's views, under the same file names |
| `dovecot-virtual-All` | `/etc/dovecot/virtual/All/dovecot-virtual` | The proxy's view of a mailbox, without other people's |
| `jmap-proxy-hestia.patch`, then `jmap-proxy-shared-mailboxes.patch` | the JMAP proxy's source | Sign-in, limits, sharing, pictures, contact list, the calendar (see below) |
| `jmap-proxy.service.d-auth-log.conf`, `logrotate-jmap-proxy` | systemd drop-in, logrotate | The proxy's log of wrong passwords |
| `fail2ban-*` | `/etc/fail2ban/` | Bans after wrong passwords at the proxy |
| `nginx.conf.d-jmap-proxy.conf` | `/etc/nginx/conf.d/jmap-proxy.conf` | Rate limit, ban list and cache rules the mail templates use |
| `jmap-folder-share`, `jmap-share.socket`, `jmap-share@.service` | `/usr/local/sbin/`, systemd | Lets a mailbox owner share a folder from MailCraft (the proxy has no rights of its own) |
| `mailcraft-account.js`, `mailcraft-index.html` | `/opt/mailcraft-web/` | MailCraft's page: sign-in, sharing, folders, pictures, contact list, calendar, storage |
| `mailcraft-mfa.js`, `mailcraft-security.html`, `mailcraft-security.js` | `/opt/mailcraft-web/` as `mfa.js`, `security.html`, `security.js`, with `hestia-mail-shares/web/js/hcp-qr.js` as `qr.js` | The mailbox authenticator: the code prompt at sign-in and the mailbox's Security page |
| `jmap-proxy-calendars.patch` | the JMAP proxy's source (after `jmap-proxy-shared-mailboxes.patch`) | The calendars shared with a mailbox (rooms, equipment, the organization's shared calendars; `/etc/jmap-proxy/calendars.json`, written by `v-manage-calendars`) shown in its calendar home for phones and computers; Radicale's rights decide what each may do |
| `jmap-proxy-addressbook.patch` | the JMAP proxy's source (after `jmap-proxy-shared-mailboxes.patch`) | The organization's address book (`/etc/jmap-proxy/addressbook/<domain>.json`, written by `v-manage-calendars`) in MailCraft's contact list: titles, departments and phones, and its groups, rooms and equipment. Phones and computers read the same address book over CardDAV at `/jmap/dav/` (`calendars@<domain>/directory`, read-only for the organization's own people) |
| `jmap-proxy-mailsetup.patch`, `mailsetup.py` | the JMAP proxy's source (after `jmap-proxy-addressbook.patch`) | Mail apps that set themselves up: Thunderbird and eM Client (autoconfig, `/mail/config-v1.1.xml`), Outlook (Autodiscover, `/autodiscover/autodiscover.xml`), and `/setup/`, a page with the settings and a profile for an iPhone, iPad or Mac, on every name of the webmail. `v-manage-mail-setup enable` adds autoconfig. and autodiscover.<domain> to DNS, the webmail and its Let's Encrypt certificate (the fork's `add_webmail_config` and `v-add-letsencrypt-domain`, with `MAIL_SETUP_NAMES='yes'`), and SRV records for Outlook and RFC 6186. No answer says whether a mailbox exists |
| `jmap-proxy-mfa.patch`, `mfa.py` | the JMAP proxy's source (after the other patches) | The mailbox authenticator and the holds at the proxy: a webmail sign-in that owes a code or is held is refused, and `/jmap/security` |
| `mailcraft-hestia.patch` | MailCraft's source | The changes MailCraft itself needs (see below) |
| `radicale/` | `/etc/radicale/config`, `/usr/local/lib/python3.X/dist-packages/` (3.10 on Ubuntu 22.04, 3.14 on 26.04) | The calendar on the server: Radicale's settings and its sign-in for the proxy |
| `crowdsec/cs-nginx-ban.sh`, `crowdsec/cs-nginx-ban-apply` | `/usr/local/bin/`; the custom bouncer's `bin_path` is `cs-nginx-ban.sh` | CrowdSec's bans in nginx, never on an allowlisted address |
| `hestia-mail-shares/` | `/opt/hestia-mail-shares/` | Keeps all of this in place across HestiaCP's own updates; also the security dashboard and its Devices section, the held sign-ins (`lib/hcp_hold.py`, `lib/hcp_policy.py`), the server backup (`lib/hcp_serverbackup.py`) and the Roundcube and Tachyon plugins |
| `hestia-mail-shares/android-app/` | built on your own computer | The Hestia app for Android (Devices); bring your own signing key |

### The JMAP proxy

A Python (asyncio) JMAP server over IMAP and SMTP, MIT licensed (copyright 2020 Ringier Axel
Springer SK). It is not included; the two patches are applied to its source in order. It runs as
its own user behind nginx (`/jmap/`), with `BASEURL=https://webmail.<a domain>/jmap` as a fallback;
requests are answered for whichever `webmail.<domain>` they came to.
A late answer from Dovecot to a command that timed out is dropped (it used to close the connection),
a sign-in whose IMAP connection closed is signed in again on its next request, and IMAP commands
give up after 90 s, before a proxy in front of it (Cloudflare: 100 s) ends the request.

### MailCraft

MailCraft is not included either. `mailcraft-hestia.patch` applies to
[UCSLabs/mailcraft](https://github.com/UCSLabs/mailcraft) at commit `acc15a9` (0.16.0; the patch also carries the later SEC-1 display fix), built with
`trunk build --release` in `apps/mailcraft-web`. The built page then gets `mailcraft-account.js`
loaded before the program, which waits for `window.mailcraftSignedIn` (see `mailcraft-index.html`).
The patch adds: Share Folder (Folder tab), shared-folder mailboxes that list only what was shared,
pictures on the web through the server, the organization's Address Book and Check Names, the From
name from the panel, Internal and Confidential tags, a Confidential toggle when writing, and a
phone layout (one screen at a time, 44-point touch rows, a tab bar) on screens under 700 points wide,
and the calendar kept on the server (`crates/ui-egui/src/server_calendar.rs`).

### Staying in place across HestiaCP updates

An update of the `hestia` package puts its own panel files and `v-delete-mail-account` back.
`hestia-mail-shares/reapply.py` restores the additions (an apt hook after every package
installation, and a timer every two minutes), from the copies it keeps:

```
/opt/hestia-mail-shares/reapply.py --status
```

When a newer HestiaCP has changed a page so that an addition no longer fits, the page is left as
HestiaCP has it and the log (`/var/log/hestia-mail-shares.log`) says so.

`hestia-mail-shares/exim-internal.py` adds rules to Exim that mark mail a signed-in mailbox sent
from its own domain (`X-Hestia-Internal`) and remove that mark from all other mail; MailCraft's
Internal tag relies on it.

`hestia-mail-shares/exim-spam-rules.py` leaves an address listed by SpamCop to the spam score: such a
message is rejected only when it also scores as spam (Spamhaus still rejects by itself). It adds
SpamAssassin rules for who a message says it is from and for canned scam text, and, where Spamhaus
refuses the server's lookups (a shared resolver), sends the blocklists' names to the server's own
BIND (systemd 258 or later). `--remove` undoes it, but while the kit is installed the update
repair puts it back.

## Limits to know

- When incremental (restic) backups are set up (`v-add-backup-host-restic`), the update repair also
  keeps their nightly run (`v-backup-users-restic`, 05:40) in Hestia's system crontab: Hestia doesn't
  schedule it itself.
- CrowdSec's own bans apply to the whole server. A user's per-domain lists don't reach mail, and the panel
  page reads CrowdSec at each visit (alerts: the newest 300 of 7 days).
- Personal accounts are mailboxes at other providers that this server signs in to for their
  owner (IMAP and SMTP, always encrypted, to public addresses only). They are off until an
  administrator allows them. Each account's password is kept on the server, sealed with a key
  made from its owner's own mailbox password: after that password changes the account is added
  again. They were tested against a Dovecot and Exim server only, not against Gmail or other
  large providers; Microsoft's accounts take no password sign-in and are refused by Microsoft.
- A shared mailbox opened only to read keeps the read and flag marks made in it in the browser:
  the mailbox itself is unchanged, and Send/Receive says it is up to date. A move or a deletion
  there is refused for that message and put back.
- Send-as is enforced by the JMAP proxy, not by Exim: another mail program signed in to the same
  server is not held to it.
- The Internal tag says who sent a message, not that the server checked SPF or DMARC.
- Confidential is a label (the `Sensitivity` header). It does not encrypt anything.
