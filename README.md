> **This is a fork of [HestiaCP](https://github.com/hestiacp/hestiacp) 1.10.10, not the official project.**
> It is a modified version, changed since 29 November 2026 (each change is dated in the commit history),
> and released, like HestiaCP, under the GNU General Public License version 3 (`LICENSE`).
> This branch, `mailcraft-sharing-26.04`, is the **Ubuntu 26.04** version of `mailcraft-sharing` (Dovecot 2.4,
> Python 3.14, PHP 8.5; not yet tried on a real 26.04 server; for Ubuntu 22.04 use `mailcraft-sharing`).
> It adds, on the mail side of the panel:
>
> - [MailCraft](https://github.com/UCSLabs/mailcraft) as a webmail client (`v-add-sys-mailcraft`), served with a JMAP-to-IMAP proxy at `webmail.<domain>`;
> - shared mailboxes and shared single folders between the accounts of a mail domain (read, manage, send as);
> - the owner's name of a mail account: an organization contact list, and optionally the From name;
> - in MailCraft, an account panel: Sign out, Open another mailbox (one shared with you), Sign in with a different account, and switching between mailboxes;
> - personal accounts in MailCraft (a mailbox at another provider, relayed by the server), off by default and allowed per server, user, mail domain or mailbox (`v-change-mailcraft-accounts`);
> - a SECURITY page for CrowdSec: bans, alerts, allowlist and status for administrators, and for every user the alerts on their own domains and a block and allow list per domain;
> - two-factor authentication by email: a login code sent to the account's contact address, optional per user, next to the authenticator app (`v-change-user-2fa-email`);
> - email alerts: each user chooses what to be emailed about (certificates, backups, disk quota, websites; administrators also the server) and how often (`v-change-user-alerts`).
>
> What was added and its limits: [install/common/jmap-proxy/README.md](install/common/jmap-proxy/README.md).
> To install it on a server: [Installing this fork on Ubuntu 26.04](#installing-this-fork-on-ubuntu-2604), just below. The kit's 26.04 branch is
> [bobcom2/hestia-mailcraft `main-26.04`](https://github.com/bobcom2/hestia-mailcraft/tree/main-26.04), and MailCraft's matching branch is [bobcom2/mailcraft `hestia-26.04`](https://github.com/bobcom2/mailcraft/tree/hestia-26.04).
> Everything after that section is HestiaCP's own README.

## Installing this fork on Ubuntu 26.04

A new server takes three steps, all as root on it. **Not yet tried on a real 26.04 server**: do it
first on a test server, and keep a backup. For Ubuntu 22.04, use the branch `mailcraft-sharing` and
the kit's `main` instead.

### 1. HestiaCP

HestiaCP's own package, installed with this fork's copy of HestiaCP's Ubuntu installer. Start that
script directly: HestiaCP's usual `hst-install.sh` downloads the official one, which leaves out this
fork's one change to it (the host's system mail stays on the server, and postmaster, webmaster and
abuse get mailboxes on the server's mail domain once it is added). HestiaCP 1.10.10's installer
takes Ubuntu 26.04, and every package source it uses serves it.

```
wget https://raw.githubusercontent.com/bobcom2/hestiacp/mailcraft-sharing-26.04/install/hst-install-ubuntu.sh
bash hst-install-ubuntu.sh --apache yes --phpfpm yes --named yes --exim yes --dovecot yes \
    --mysql yes --postgresql yes --vsftpd yes --iptables yes --fail2ban yes
```

It asks for the server's name, the administrator's email address and password, and takes 20 to
30 minutes, most of it installing packages.

- PostgreSQL comes from PostgreSQL's own repository, in its newest version (Ubuntu's own is 18).
  Dumps from an older PostgreSQL, such as a 22.04 server's 19, load into it.
- The script compares itself with HestiaCP's current release and stops when they differ. It is
  1.10.10 on both sides today; after a new HestiaCP release, this fork's copy needs that release
  first.
- Ubuntu's WSL image has an empty `admin` group, and the installer then refuses the user name
  `admin`: `groupdel admin` first, or pick another name.

Then add one of the server's mail domains in the panel (*Mail › Add Mail Domain*): the kit needs one.

### 2. The kit

MailCraft, the mail proxy, shared mailboxes and folders, the contact list, the security dashboard
and the rest, from [bobcom2/hestia-mailcraft `main-26.04`](https://github.com/bobcom2/hestia-mailcraft/tree/main-26.04)
(its README has the options):

```
git clone --branch main-26.04 https://github.com/bobcom2/hestia-mailcraft
cd hestia-mailcraft
./install.sh --check            # says whether the server can take it; changes nothing
./install.sh example.com        # example.com: the mail domain added in step 1
```

Then, in the HestiaCP panel: *Mail › edit a mail domain › Webmail Client › MailCraft*.

### 3. This fork's own HestiaCP changes

This fork also changes some of HestiaCP's own commands and pages beyond the kit. They come with
the kit's updates, from this branch. On Ubuntu 26.04 those updates take only a branch with 26.04
in its name, so that an update can't put the 22.04 kit back. Set their source once:

```
v-change-sys-patches kit-source bobcom2/hestiacp mailcraft-sharing-26.04 install/common/jmap-proxy
```

Then, in the security dashboard: *Patches*, and install the newest commit. From then on the
dashboard shows each new commit on this branch, and installs it when asked.

<h1 align="center"><a href="https://www.hestiacp.com/">Hestia Control Panel</a></h1>

![HestiaCP Web Interface screenshot](https://storage.hestiacp.com/hestiascreen.png)

<h2 align="center">Lightweight and powerful control panel for the modern web</h2>

<p align="center"><strong>Latest stable release:</strong> Version 1.10.10 | <a href="https://github.com/hestiacp/hestiacp/blob/release/CHANGELOG.md">View Changelog</a></p>

<p align="center">
	<a href="https://hestiacp.com/">HestiaCP.com</a> |
	<a href="https://hestiacp.com/docs/introduction/getting-started">Documentation</a> |
	<a href="https://forum.hestiacp.com/">Forum</a>
	<br/><br/>
	<a href="https://github.com/hestiacp/hestiacp/actions/workflows/lint.yml">
		<img src="https://github.com/hestiacp/hestiacp/actions/workflows/lint.yml/badge.svg" alt="Lint Status"/>
	</a>
	<a href="https://gurubase.io/g/hestia">
		<img src="https://img.shields.io/badge/Gurubase-Ask%20Hestia%20Guru-006BFF" alt="Gurubase"/>
	</a>
</p>

## **Welcome!**

Hestia Control Panel is designed to provide administrators an easy to use web and command line interface, enabling them to quickly deploy and manage web domains, mail accounts, DNS zones, and databases from one central dashboard without the hassle of manually deploying and configuring individual components or services.

## Donate

[![paypal](https://www.paypalobjects.com/en_US/i/btn/btn_donateCC_LG.gif)](https://www.paypal.com/cgi-bin/webscr?cmd=_s-xclick&hosted_button_id=ST87LQH2CHGLA)<br /><br />
Bitcoin : bc1q48jt5wg5jaj8g9zy7c3j03cv57j2m2u5anlutu<br>
Ethereum : 0xfF3Dd2c889bd0Ff73d8085B84A314FC7c88e5D51<br>
Binance: bnb1l4ywvw5ejfmsgjdcx8jn5lxj7zsun8ktfu7rh8<br>
Smart Chain: 0xfF3Dd2c889bd0Ff73d8085B84A314FC7c88e5D51<br>

Project infrastructure is partly provided by [infrahost](https://infrahost.ch/en/).

## Features and Services

- Apache2 and NGINX with PHP-FPM
- Multiple PHP versions (5.6 - 8.5, 8.5 as default)
- DNS Server (Bind) with clustering capabilities
- POP/IMAP/SMTP mail services with Anti-Virus, Anti-Spam, and Webmail (ClamAV, SpamAssassin, Sieve, Roundcube)
- MariaDB/MySQL and/or PostgreSQL databases
- Let's Encrypt SSL support with wildcard certificates
- Firewall with brute-force attack detection and IP lists (iptables, fail2ban, and ipset).

## Supported platforms and operating systems

- **Debian:** 13, 12
- **Ubuntu:** 26.04 LTS, 24.04 LTS, 22.04 LTS

**NOTES:**

- Hestia Control Panel does not support 32 bit operating systems!
- Hestia Control Panel in combination with OpenVZ 7 or lower might have issues with DNS and/or firewall. If you use a Virtual Private Server we strongly advice you to use something based on KVM or LXC!

## Installing Hestia Control Panel

> **On this fork:** to install this fork, follow [Installing this fork on Ubuntu 26.04](#installing-this-fork-on-ubuntu-2604)
> at the top instead. The steps below install the official HestiaCP.

- **NOTE:** You must install Hestia Control Panel on top of a fresh operating system installation to ensure proper functionality.

While we have taken every effort to make the installation process and the control panel interface as friendly as possible (even for new users), it is assumed that you will have some prior knowledge and understanding in the basics how to set up a Linux server before continuing.

### Step 1: Log in

To start the installation, you will need to be logged in as **root** or a user with super-user privileges. You can perform the installation either directly from the command line console or remotely via SSH:

```bash
ssh root@your.server
```

### Step 2: Download

Download the installation script for the latest release:

```bash
wget https://raw.githubusercontent.com/hestiacp/hestiacp/release/install/hst-install.sh
```

If the download fails due to an SSL validation error, please be sure you've installed the ca-certificate package on your system - you can do this with the following command:

```bash
apt-get update && apt-get install ca-certificates
```

### Step 3: Run

To begin the installation process, simply run the script and follow the on-screen prompts:

```bash
bash hst-install.sh
```

You will receive a welcome email at the address specified during installation (if applicable) and on-screen instructions after the installation is completed to log in and access your server.

### Custom installation

You may specify a number of various flags during installation to only install the features in which you need. To view a list of available options, run:

```bash
bash hst-install.sh -h
```

Alternatively, You can use <https://hestiacp.com/install.html> which allows you to easily generate the installation command via GUI.

## How to upgrade an existing installation

Automatic Updates are enabled by default on new installations of Hestia Control Panel and can be managed from **Server Settings > Updates**. To manually check for and install available updates, use the apt package manager:

```bash
apt-get update
apt-get upgrade
```

## Issues & Support Requests

> **On this fork:** please don't report problems with what this fork adds (MailCraft, mailbox and folder
> sharing, the contact list, web apps, and the other changes on the branches `mailcraft-sharing` and `mailcraft-sharing-26.04`) to the
> HestiaCP project, its forum or its issue tracker: they aren't theirs and they can't fix them. Report a
> problem there only if it also happens on an official HestiaCP release.

- If you encounter a general problem while using Hestia Control Panel and need help, please [visit our forum](https://forum.hestiacp.com/) to search for potential solutions or post a new thread where community members can assist.
- Bugs and other reproducible issues should be filed via GitHub by [creating a new issue report](https://github.com/hestiacp/hestiacp/issues) so that our developers can investigate further. Please note that requests for support will be redirected to our forum.

**IMPORTANT: We _cannot_ provide support for requests that do not describe the troubleshooting steps that have already been performed, or for third-party applications not related to Hestia Control Panel (such as WordPress). Please make sure that you include as much information as possible in your forum posts or issue reports!**

## Contributions

If you would like to contribute to the project, please [read our Contribution Guidelines](https://github.com/hestiacp/hestiacp/blob/release/CONTRIBUTING.md) for a brief overview of our development process and standards.

## Copyright

"Hestia Control Panel", "HestiaCP", and the Hestia logo are original copyright of hestiacp.com and the following restrictions apply:

**You are allowed to:**

- use the names "Hestia Control Panel", "HestiaCP", or the Hestia logo in any context directly related to the application or the project. This includes the application itself, local communities and news or blog posts.

**You are not allowed to:**

- sell or redistribute the application under the name "Hestia Control Panel", "HestiaCP", or similar derivatives, including the use of the Hestia logo in any brand or marketing materials related to revenue generating activities,
- use the names "Hestia Control Panel", "HestiaCP", or the Hestia logo in any context that is not related to the project,
- alter the name "Hestia Control Panel", "HestiaCP", or the Hestia logo in any way.

## License

Hestia Control Panel is licensed under [GPL v3](https://github.com/hestiacp/hestiacp/blob/release/LICENSE) license, and is based on the [VestaCP](https://vestacp.com/) project.<br>
