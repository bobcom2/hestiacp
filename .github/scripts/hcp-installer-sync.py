#!/usr/bin/env python3
"""Copy the kit (install/common/jmap-proxy of this repository) into the installer repository
bobcom2/hestia-mailcraft, where each piece has its place on the server (files/...).

    hcp-installer-sync.py SOURCE KIT [--report FILE] [--official DIR]

SOURCE is install/common/jmap-proxy of a checkout of this repository, KIT a checkout of
hestia-mailcraft. Files are copied when their content or their executable bit differs; a file
the kit folder no longer has is removed from the folders mirrored as a whole. Pieces the
installer cannot take from here (the JMAP proxy ships patched, MailCraft ships built) are only
reported when they differ, for a person to bring over.

DIR is HestiaCP's own source at the version this fork is on. With it, the HestiaCP files this
fork changed (bin/, func/, web/) go to the same place at the top of KIT, with the version they
are for: the panel's update manager (lib/hcp_kitupdate.py) puts them in from there. Only files
HestiaCP has itself, and not those the kit's reapply.py names by their path: it edits those.
"""
import filecmp
import os
import re
import shutil
import stat
import sys

# Folders mirrored as a whole: source folder -> installer folder, and what stays out of them
MIRRORS = [
    ('hestia-mail-shares', 'files/opt/hestia-mail-shares',
     {'android-app', '99hestia-mail-shares', 'hestia-mail-shares.service', 'hestia-mail-shares.timer'}),
    ('hestia-mail-shares/android-app', 'android-app', set()),
]
# Single files: source -> installer
FILES = {
    'hestia-mail-shares/99hestia-mail-shares': 'files/etc/apt/apt.conf.d/99hestia-mail-shares',
    'hestia-mail-shares/hestia-mail-shares.service': 'files/etc/systemd/system/hestia-mail-shares.service',
    'hestia-mail-shares/hestia-mail-shares.timer': 'files/etc/systemd/system/hestia-mail-shares.timer',
    'crowdsec/cs-nginx-ban.sh': 'files/usr/local/bin/cs-nginx-ban.sh',
    'crowdsec/cs-nginx-ban-apply': 'files/usr/local/bin/cs-nginx-ban-apply',
    'dovecot-00-shared-mailboxes-plugins.conf': 'files/etc/dovecot/conf.d/00-shared-mailboxes-plugins.conf',
    'dovecot-99-shared-mailboxes.conf': 'files/etc/dovecot/conf.d/99-shared-mailboxes.conf',
    'dovecot-virtual-All': 'files/etc/dovecot/virtual/All/dovecot-virtual',
    'fail2ban-action-nginx-jmap-ban.conf': 'files/etc/fail2ban/action.d/nginx-jmap-ban.conf',
    'fail2ban-filter-jmap-proxy.conf': 'files/etc/fail2ban/filter.d/jmap-proxy.conf',
    'fail2ban-jail-jmap-proxy.local': 'files/etc/fail2ban/jail.d/jmap-proxy.local',
    'jmap-folder-share': 'files/usr/local/sbin/jmap-folder-share',
    'jmap-share.socket': 'files/etc/systemd/system/jmap-share.socket',
    'jmap-share@.service': 'files/etc/systemd/system/jmap-share@.service',
    'logrotate-jmap-proxy': 'files/etc/logrotate.d/jmap-proxy',
    'mailcraft-account.js': 'files/opt/mailcraft-web/mailcraft-account.js',
    'mailcraft-index.html': 'files/opt/mailcraft-web/index.html',
    'mailcraft-mfa.js': 'files/opt/mailcraft-web/mfa.js',
    'mailcraft-security.html': 'files/opt/mailcraft-web/security.html',
    'mailcraft-security.js': 'files/opt/mailcraft-web/security.js',
    'hestia-mail-shares/web/js/hcp-qr.js': 'files/opt/mailcraft-web/qr.js',
    'mfa.py': 'files/opt/jmap-proxy/mfa.py',
    'sso.py': 'files/opt/jmap-proxy/sso.py',
    'nginx.conf.d-jmap-proxy.conf': 'files/etc/nginx/conf.d/jmap-proxy.conf',
    'radicale/config': 'files/etc/radicale/config',
    'radicale/radicale_hestia_auth.py': 'files/usr/local/lib/python3.10/dist-packages/radicale_hestia_auth.py',
}
# Reported only: the installer has these as a built or patched result, not as this file
BY_HAND = {
    'mailcraft-hestia.patch': ('patches/mailcraft-hestia.patch',
                               'MailCraft must be built again with it (files/opt/mailcraft-web)'),
}
SKIP_NAMES = {'__pycache__', '.DS_Store'}


def executable(path):
    return bool(os.stat(path).st_mode & stat.S_IXUSR)


def same(a, b):
    return os.path.isfile(b) and filecmp.cmp(a, b, shallow=False) and executable(a) == executable(b)


def copy(a, b, done):
    if same(a, b):
        return
    os.makedirs(os.path.dirname(b), exist_ok=True)
    new = not os.path.exists(b)
    shutil.copyfile(a, b)
    os.chmod(b, 0o755 if executable(a) else 0o644)
    done.append(('added' if new else 'changed', b))


def walk(root, leave_out=()):
    for d, dirs, files in os.walk(root):
        rel_d = os.path.relpath(d, root)
        dirs[:] = sorted(x for x in dirs if x not in SKIP_NAMES
                         and not (rel_d == '.' and x in leave_out))
        for f in sorted(files):
            if f in SKIP_NAMES or f.endswith('.pyc') or (rel_d == '.' and f in leave_out):
                continue
            yield os.path.normpath(os.path.join(rel_d, f))


CONTROL = 'src/deb/hestia/control'


def version(root):
    with open(os.path.join(root, CONTROL), encoding='utf-8') as f:
        return re.search(r'^Version:\s*(\S+)', f.read(), re.M).group(1)


def core(src, kit, official, done):
    """HestiaCP's own files as this fork has them, for the update manager. Returns why not, or ''."""
    root = os.path.normpath(os.path.join(src, '..', '..', '..'))
    if not os.path.isfile(os.path.join(official, CONTROL)):
        return "HestiaCP's own source at %s could not be fetched" % version(root)
    if version(root) != version(official):
        return 'the fork is on HestiaCP %s, the source to compare with is %s' % (version(root), version(official))
    with open(os.path.join(src, 'hestia-mail-shares', 'reapply.py'), encoding='utf-8') as f:
        steps = f.read()
    named = lambda path: re.search(r'(?<![\w/-])%s(?![\w-])' % re.escape(path), steps)
    for top in ('bin', 'func', 'web'):
        have = set()
        for rel in walk(os.path.join(root, top)):
            path = '%s/%s' % (top, rel.replace(os.sep, '/'))
            a, theirs = os.path.join(root, path), os.path.join(official, path)
            if path.startswith('web/inc/vendor/') or named(path) or not os.path.isfile(theirs):
                continue
            if not filecmp.cmp(a, theirs, shallow=False):
                have.add(rel)
                copy(a, os.path.join(kit, path), done)
        if os.path.isdir(os.path.join(kit, top)):
            for rel in list(walk(os.path.join(kit, top))):
                if rel not in have:
                    os.unlink(os.path.join(kit, top, rel))
                    done.append(('removed', os.path.join(kit, top, rel)))
    copy(os.path.join(root, CONTROL), os.path.join(kit, CONTROL), done)
    return ''


def main():
    args = sys.argv[1:]
    report = official = None
    if '--official' in args:
        i = args.index('--official')
        official = args[i + 1]
        del args[i:i + 2]
    if '--report' in args:
        i = args.index('--report')
        report = args[i + 1]
        del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    src, kit = args
    done, by_hand, missing = [], [], []

    for s_dir, k_dir, leave_out in MIRRORS:
        s_root, k_root = os.path.join(src, s_dir), os.path.join(kit, k_dir)
        if not os.path.isdir(s_root):
            missing.append(s_dir)
            continue
        have = set(walk(s_root, leave_out))
        for rel in sorted(have):
            copy(os.path.join(s_root, rel), os.path.join(k_root, rel), done)
        if os.path.isdir(k_root):
            for rel in walk(k_root, leave_out if k_dir != 'android-app' else ()):
                if rel not in have:
                    os.unlink(os.path.join(k_root, rel))
                    done.append(('removed', os.path.join(k_root, rel)))

    for s_rel, k_rel in FILES.items():
        a = os.path.join(src, s_rel)
        if os.path.isfile(a):
            copy(a, os.path.join(kit, k_rel), done)
        else:
            missing.append(s_rel)

    for s_rel, (k_rel, what) in BY_HAND.items():
        a = os.path.join(src, s_rel)
        if not os.path.isfile(a):
            continue
        if not same(a, os.path.join(kit, k_rel)):
            by_hand.append('%s: %s' % (s_rel, what))

    if official:
        why = core(src, kit, official, done)
        if why:
            by_hand.append("HestiaCP's own files: not copied, %s" % why)

    lines = ['## Kit into hestia-mailcraft', '']
    if done:
        lines += ['%d file(s):' % len(done), ''] + ['- %s `%s`' % (how, os.path.relpath(p, kit).replace(os.sep, '/'))
                                                       for how, p in done]
    else:
        lines.append('The installer already has this kit.')
    if by_hand:
        lines += ['', '**By hand:**', ''] + ['- ' + t for t in by_hand]
    if missing:
        lines += ['', 'Not in the kit folder (left alone in the installer): ' + ', '.join(missing)]
    text = '\n'.join(lines) + '\n'
    print(text)
    if report:
        with open(report, 'w') as f:
            f.write(text)


if __name__ == '__main__':
    main()
