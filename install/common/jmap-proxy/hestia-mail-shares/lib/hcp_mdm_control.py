#!/usr/bin/python3
"""The firewall and the USB drives of the organization's Windows PCs. The device policy says what
holds for all of them (FIREWALL_IN, USB_STORAGE, NO_USB_RUN, NO_USB_PHONES); beside it stand the
firewall rules somebody made here, each for every such PC or for one, and the PCs that may use USB
drives for a while although the policy says no. hcp_mdm_windows gives all of it to the PCs at their
next call. A personal PC is never given any of this, and its USB drives are never listed."""
import ipaddress
import json
import os
import re
import socket
import time

import hcp_mdm as mdm
import hcp_security as sec
from hcp_mdm import Fail

NODE = './Vendor/MSFT/Firewall/MdmStore/'
PROFILES = (('Domain', 'domain', 'work', 1), ('Private', 'private', 'private', 2), ('Public', 'public', 'public', 4))
REMOVABLE = './Device/Vendor/MSFT/Policy/Config/ADMX_RemovableStorage/'
WHO = {'org': "every PC of the organization", 'own': "the administrator's own PCs", 'cope': 'the PCs handed out'}
WORDS = ('LocalSubnet', 'Internet', 'Intranet')
MAX_RULES = 50
MAX_PORTS = 20
MAX_ADDRESSES = 50
MAX_HOURS = 30 * 24
MAX_USB = 400
# what Windows' own management client runs as: without the network it never hears from this server again
LIFELINE = ('omadmclient.exe', 'deviceenroller.exe', 'dmcertinst.exe', 'svchost.exe', 'lsass.exe', 'services.exe', 'system')
SHELLS = ('powershell.exe', 'pwsh.exe')


def tables(db):
    db.execute('''CREATE TABLE IF NOT EXISTS fw_rules (id INTEGER PRIMARY KEY, rev INTEGER DEFAULT 1, name TEXT, way TEXT, act TEXT,
                  proto TEXT, ports TEXT, addresses TEXT, program TEXT, networks TEXT, who TEXT, live TEXT DEFAULT 'yes',
                  made INTEGER, changed INTEGER, actor TEXT)''')
    db.execute('CREATE TABLE IF NOT EXISTS usb_allow (device TEXT PRIMARY KEY, until INTEGER, made INTEGER, actor TEXT)')
    db.execute('''CREATE TABLE IF NOT EXISTS usb_seen (device TEXT, ref TEXT, kind TEXT, name TEXT, first INTEGER, last INTEGER,
                  seen INTEGER, PRIMARY KEY (device, ref))''')
    return db


def connect():
    return tables(mdm.connect())


def ours(dev):
    """Whether this is a PC the organization may set up: a Windows one, not personal, still in use."""
    return bool(dev) and dev['platform'] == 'windows' and dev['ownership'] in ('own', 'cope') and dev['state'] != 'retired'


# ------------------------------------------------------------------ this server, as a PC reaches it

_here = [0, None, 0]


def _server():
    """(this server's addresses, the panel's port): what a PC has to reach to be managed at all."""
    if _here[1] is not None and time.time() - _here[0] < 300:
        return _here[1], _here[2]
    found = set()
    try:
        for name in os.listdir(os.path.join(mdm.HESTIA, 'data', 'ips')):
            found.update((name, mdm._conf(os.path.join(mdm.HESTIA, 'data', 'ips', name)).get('NAT', '')))
    except OSError:
        pass
    for look in (lambda: [i[4][0] for i in socket.getaddrinfo(socket.getfqdn(), None)],
                 lambda: [i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None)]):
        try:
            found.update(look())
        except OSError:
            pass
    ips = set()
    for a in found:
        try:
            ip = ipaddress.ip_address(str(a).split('%')[0])
            if not ip.is_loopback:
                ips.add(ip)
        except ValueError:
            pass
    port = str(mdm._conf(os.path.join(mdm.HESTIA, 'conf', 'hestia.conf')).get('BACKEND_PORT') or '8083')
    _here[:] = [time.time(), ips, int(port) if port.isdigit() else 8083]
    return _here[1], _here[2]


# ------------------------------------------------------------------ a rule: read, checked, in words

def _ports(text):
    out = []
    for w in re.split(r'[\s,;]+', str(text or '').strip()):
        if not w:
            continue
        m = re.fullmatch(r'(\d{1,5})(?:-(\d{1,5}))?', w)
        a, b = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else (0, 0)
        if not 1 <= a <= b <= 65535:
            raise Fail(sec.E_INVALID, 'not a port: %s (use numbers from 1 to 65535, such as 3389 or 5000-5010)' % mdm._text(w, 30))
        p = str(a) if a == b else '%d-%d' % (a, b)
        if p not in out:
            out.append(p)
    if len(out) > MAX_PORTS:
        raise Fail(sec.E_INVALID, 'at most %d ports or ranges of ports' % MAX_PORTS)
    return ','.join(out)


def _addresses(text):
    out = []
    for w in re.split(r'[\s,;]+', re.sub(r'\s*-\s*', '-', str(text or '').strip())):
        if not w:
            continue
        word = next((x for x in WORDS if x.lower() == w.lower()), '')
        try:
            if word:
                a = word
            elif w == '*':
                return ''
            elif '-' in w:
                x, y = (ipaddress.ip_address(p) for p in w.split('-', 1))
                if x.version != y.version or x > y:
                    raise ValueError
                a = '%s-%s' % (x, y)
            elif '/' in w:
                net = ipaddress.ip_network(w, strict=False)
                if not net.prefixlen:
                    return ''
                a = str(net)
            else:
                a = str(ipaddress.ip_address(w))
        except ValueError:
            raise Fail(sec.E_INVALID, 'not an address: %s (use 192.168.1.20, 192.168.1.0/24, 10.0.0.1-10.0.0.9, LocalSubnet or Internet)' % mdm._text(w, 60))
        if a not in out:
            out.append(a)
    if len(out) > MAX_ADDRESSES:
        raise Fail(sec.E_INVALID, 'at most %d addresses' % MAX_ADDRESSES)
    return ','.join(out)


def _program(text):
    p = str(text or '').strip().strip('"').replace('/', '\\')
    if not p:
        return ''
    if len(p) > 250 or not re.fullmatch(r'([A-Za-z]:|%[A-Za-z][A-Za-z0-9_()]*%)(\\[^\\<>:"|?*\x00-\x1f]+)+', p) or '..' in p.split('\\') \
            or not p.lower().endswith('.exe'):
        raise Fail(sec.E_INVALID, 'the program is its full path, such as C:\\Program Files\\Example\\example.exe')
    return p


def clean(f, db):
    """A rule as somebody typed it, checked. What would open a PC to everybody, or cut it off from
    this server for good, is refused."""
    if not isinstance(f, dict):
        raise Fail(sec.E_INVALID, 'a rule is a set of fields')
    get = lambda k: str(f.get(k) if f.get(k) is not None else '').strip()
    r = {'name': mdm._text(' '.join(re.sub(r'[<>|]+', ' ', get('name')).split()), 60), 'way': get('way'), 'act': get('act'), 'proto': get('proto') or 'any',
         'ports': _ports(get('ports')), 'addresses': _addresses(get('addresses')), 'program': _program(get('program')), 'who': get('who') or 'org'}
    if not r['name']:
        raise Fail(sec.E_INVALID, 'give the rule a name')
    if r['way'] not in ('in', 'out') or r['act'] not in ('allow', 'block') or r['proto'] not in ('any', 'tcp', 'udp'):
        raise Fail(sec.E_INVALID, 'a rule is in or out, allow or block, for any, tcp or udp')
    if r['ports'] and r['proto'] == 'any':
        raise Fail(sec.E_INVALID, 'ports belong to TCP or UDP: choose one of them')
    nets = [w for w in re.split(r'[\s,;]+', get('networks')) if w]
    if not set(nets) <= {p[1] for p in PROFILES}:
        raise Fail(sec.E_INVALID, 'the networks are domain, private and public')
    r['networks'] = '' if len(set(nets)) in (0, len(PROFILES)) else ','.join(p[1] for p in PROFILES if p[1] in nets)
    if r['who'] not in WHO:
        dev = mdm._rows(db, 'WHERE id = ?', (r['who'],))
        if not dev or not ours(dev[0]):
            raise Fail(sec.E_INVALID, 'a rule is for the PCs of the organization, or for one of them')
    if r['act'] == 'allow' and r['way'] == 'in' and not (r['ports'] or r['addresses'] or r['program']):
        raise Fail(sec.E_INVALID, 'that would open the PC to everybody: name a port, a program or who may come in')
    why = cuts_off(r)
    if why:
        raise Fail(sec.E_INVALID, why)
    return r


def _covers_port(r, port):
    return not r['ports'] or any(int(a) <= port <= int(b or a) for a, _, b in (p.partition('-') for p in r['ports'].split(',')))


def _covers(r, ip):
    for a in r['addresses'].split(','):
        if '-' in a:
            x, y = (ipaddress.ip_address(p) for p in a.split('-'))
            if x.version == ip.version and x <= ip <= y:
                return True
        elif a and a not in WORDS and ip in ipaddress.ip_network(a):
            return True
    return False


def cuts_off(r):
    """Why a rule would keep a PC from ever reaching this server again, or ''. Such a rule could not
    be taken back from here: the PC would never call in to hear of it."""
    if r['act'] != 'block' or r['way'] != 'out':
        return ''
    if r['program']:
        name = r['program'].rsplit('\\', 1)[-1].lower()
        return '' if name not in LIFELINE else ('%s is part of Windows itself and carries its management: without the network the PC could not '
                                                'be reached from here any more' % name)
    ips, port = _server()
    # who the words stand for is only known on the PC: this server may be among them
    wide = not r['addresses'] or any(a in WORDS for a in r['addresses'].split(','))
    if r['proto'] in ('any', 'tcp') and _covers_port(r, port) and (wide or any(_covers(r, ip) for ip in ips)):
        return ('that would cut the PC off from this server (port %d), and the rule could never be taken back from here: '
                'name other ports, other addresses or a program' % port)
    if r['proto'] in ('any', 'udp') and wide and any(_covers_port(r, p) for p in (53, 67)):
        return ('that would keep the PC from finding this server by name (DNS, UDP port 53) or from getting an address (DHCP, UDP port 67), '
                'and the rule could never be taken back from here: name other ports')
    return ''


def note(r):
    """What to look out for with a rule that is allowed."""
    if r['act'] != 'block' or r['way'] != 'out':
        return ''
    if r['program'].rsplit('\\', 1)[-1].lower() in SHELLS:
        return 'The computer check and the program updates run in PowerShell: on a PC with this rule they can no longer reach this server.'
    if not r['program'] and r['proto'] in ('any', 'udp') and _covers_port(r, 53) and r['addresses']:
        for a in r['addresses'].split(','):
            if a not in WORDS and ipaddress.ip_network(a.split('-')[0], strict=False).is_private:
                return ("If the PC's DNS server (often its router) is among these addresses, it can no longer find this server, and the rule "
                        'could not be taken back from here.')
    return ''


def words(r):
    what = {'any': 'everything', 'tcp': 'TCP', 'udp': 'UDP'}[r['proto']] + (' ' + r['ports'].replace(',', ', ') if r['ports'] else '')
    if r['proto'] != 'any' and not r['ports']:
        what = 'all ' + what
    where = {'LocalSubnet': "the PC's own network", 'Internet': 'the internet', 'Intranet': 'the intranet'}
    places = [where.get(a, a) for a in r['addresses'].split(',') if a]
    place = ', '.join(places[:4]) + (' and %d more' % (len(places) - 4) if len(places) > 4 else '') if places else 'anywhere'
    nets = [p[2] for p in PROFILES if p[1] in r['networks'].split(',')]
    return '%s %s %s %s %s%s%s' % (
        'Allows' if r['act'] == 'allow' else 'Blocks', what, 'coming in' if r['way'] == 'in' else 'going out', 'from' if r['way'] == 'in' else 'to', place,
        ', for %s' % r['program'].rsplit('\\', 1)[-1] if r['program'] else '', ', on %s networks' % ' and '.join(nets) if nets else '')


# ------------------------------------------------------------------ the rules kept here

COLS = ('id', 'rev', 'name', 'way', 'act', 'proto', 'ports', 'addresses', 'program', 'networks', 'who', 'live', 'made', 'changed', 'actor')
FIELDS = ('name', 'way', 'act', 'proto', 'ports', 'addresses', 'program', 'networks', 'who')


def _rules(db):
    return [dict(zip(COLS, r)) for r in db.execute('SELECT %s FROM fw_rules ORDER BY id' % ', '.join(COLS))]


def _rule(db, rid):
    r = next((x for x in _rules(db) if str(x['id']) == str(rid)), None)
    if not r:
        raise Fail(sec.E_NOTEXIST, 'no such firewall rule')
    return r


def add(fields, actor=''):
    db = connect()
    r, now = clean(fields, db), int(time.time())
    with db:
        if db.execute('SELECT COUNT(*) FROM fw_rules').fetchone()[0] >= MAX_RULES:
            raise Fail(sec.E_INVALID, 'at most %d firewall rules' % MAX_RULES)
        rid = db.execute('INSERT INTO fw_rules (%s, made, changed, actor) VALUES (%s)' % (', '.join(FIELDS), ', '.join('?' * (len(FIELDS) + 3))),
                         [r[k] for k in FIELDS] + [now, now, mdm._text(actor, 40)]).lastrowid
        mdm._event(db, '', None, 'policy', 'firewall rule “%s” made: %s' % (r['name'], words(r)), actor)
    return {'ID': rid, 'NOTE': note(r)}


def change(rid, fields, actor=''):
    db = connect()
    was, now = _rule(db, rid), int(time.time())
    r = clean(dict({k: was[k] for k in FIELDS}, **(fields if isinstance(fields, dict) else {})), db)
    if any(r[k] != was[k] for k in FIELDS):
        with db:
            # a changed rule is a new one to the PC: nothing of the old one can be left standing in it
            db.execute('UPDATE fw_rules SET rev = rev + 1, changed = ?, actor = ?, %s WHERE id = ?' % ', '.join(k + ' = ?' for k in FIELDS),
                       [now, mdm._text(actor, 40)] + [r[k] for k in FIELDS] + [was['id']])
            mdm._event(db, '', None, 'policy', 'firewall rule “%s” changed: %s' % (r['name'], words(r)), actor)
    return {'ID': was['id'], 'NOTE': note(r)}


def switch(rid, on, actor=''):
    db = connect()
    r = _rule(db, rid)
    if on:
        clean({k: r[k] for k in FIELDS}, db)
    if (r['live'] == 'yes') != bool(on):
        with db:
            db.execute('UPDATE fw_rules SET live = ?, changed = ?, actor = ? WHERE id = ?', ('yes' if on else 'no', int(time.time()), mdm._text(actor, 40), r['id']))
            mdm._event(db, '', None, 'policy', 'firewall rule “%s” switched %s' % (r['name'], 'on' if on else 'off'), actor)
    return {'ID': r['id']}


def delete(rid, actor=''):
    db = connect()
    r = _rule(db, rid)
    with db:
        db.execute('DELETE FROM fw_rules WHERE id = ?', (r['id'],))
        mdm._event(db, '', None, 'policy', 'firewall rule “%s” deleted' % r['name'], actor)
    return {'ID': r['id']}


# ------------------------------------------------------------------ USB drives

def allow_usb(user, did, hours, actor=''):
    """USB drives on one PC for so many hours, whatever the policy says; 0 ends it."""
    db = connect()
    dev = mdm._one(db, mdm._user(user), did)
    if not ours(dev):
        raise Fail(sec.E_INVALID, "that is not one of the organization's Windows PCs")
    if not re.fullmatch(r'\d{1,4}', str(hours)) or int(hours) > MAX_HOURS:
        raise Fail(sec.E_INVALID, 'a number of hours, %d at most (0 ends it)' % MAX_HOURS)
    now, hours = int(time.time()), int(hours)
    with db:
        had = db.execute('DELETE FROM usb_allow WHERE device = ?', (did,)).rowcount
        if hours:
            db.execute('INSERT INTO usb_allow (device, until, made, actor) VALUES (?,?,?,?)', (did, now + hours * 3600, now, mdm._text(actor, 40)))
            mdm._event(db, user, dev, 'changed', 'may use USB drives for %s' % ('%d days' % (hours // 24) if hours >= 48 else '%d hours' % hours), actor)
        elif had:
            mdm._event(db, user, dev, 'changed', 'USB drives are back to what the policy says', actor)
    return {'UNTIL': now + hours * 3600 if hours else 0}


def usb_until(db, did):
    r = db.execute('SELECT until FROM usb_allow WHERE device = ?', (did,)).fetchone()
    return int(r[0]) if r and r[0] > time.time() else 0


def keep_usb(db, dev, items):
    """The USB drives, and the phones and cameras, a computer check found: what was ever plugged in."""
    tables(db)
    if not ours(dev) or not isinstance(items, list):
        return 0
    now, new = int(time.time()), {}

    def when(v):
        return int(v) if re.fullmatch(r'\d{9,10}', str(v or '')) and int(v) <= now + 86400 else 0
    for i in items[:MAX_USB]:
        if isinstance(i, dict) and mdm._text(i.get('r'), 200):
            new[mdm._text(i.get('r'), 200)] = ('phone' if i.get('k') == 'phone' else 'drive', ' '.join(mdm._text(i.get('n'), 120).split()) or 'USB drive', when(i.get('f')), when(i.get('l')))
    known = {r[0] for r in db.execute('SELECT ref FROM usb_seen WHERE device = ?', (dev['id'],))}
    fresh = [v[1] for ref, v in new.items() if ref not in known]
    with db:
        for ref, (kind, name, first, last) in new.items():
            db.execute('INSERT INTO usb_seen (device, ref, kind, name, first, last, seen) VALUES (?,?,?,?,?,?,?) ON CONFLICT(device, ref) DO UPDATE SET '
                       'kind = excluded.kind, name = excluded.name, last = MAX(last, excluded.last), seen = excluded.seen, '
                       'first = CASE WHEN first = 0 THEN excluded.first ELSE first END', (dev['id'], ref, kind, name, first, last, now))
        # Windows forgets what was plugged in when somebody clears it: kept here for a year all the same
        db.execute('DELETE FROM usb_seen WHERE device = ? AND seen < ?', (dev['id'], now - 365 * 86400))
        if fresh and known:
            mdm._event(db, dev['user'], dev, 'changed', 'plugged in for the first time: %s' % (', '.join(fresh[:5]) + (' and %d more' % (len(fresh) - 5) if len(fresh) > 5 else '')))
    return len(new)


def forget(db, did):
    """A record is gone: what was set and listed for that PC alone goes too."""
    tables(db)
    with db:
        for t, col in (('usb_allow', 'device'), ('usb_seen', 'device'), ('fw_rules', 'who')):
            db.execute('DELETE FROM %s WHERE %s = ?' % (t, col), (did,))


def tidy(db):
    """Nothing stays of a PC that is a personal one now."""
    tables(db)
    for (did,) in db.execute("SELECT id FROM devices WHERE ownership = 'byod' AND (id IN (SELECT device FROM usb_seen) "
                             'OR id IN (SELECT device FROM usb_allow) OR id IN (SELECT who FROM fw_rules))').fetchall():
        forget(db, did)


# ------------------------------------------------------------------ as Windows settings

def _applies(r, dev):
    return r['live'] == 'yes' and r['who'] in ('org', dev['ownership'], dev['id'])


def _leaves(r):
    """A firewall rule as the fields Windows keeps it in: (field, format, value). One left out is
    'any' to Windows. The protocol comes before the ports, which need it."""
    ports = 'LocalPortRanges' if r['way'] == 'in' else 'RemotePortRanges'
    nets = sum(p[3] for p in PROFILES if p[1] in r['networks'].split(','))
    out = [('Name', 'chr', 'HestiaCP: ' + r['name']), ('Direction', 'chr', r['way'].upper()), ('Action/Type', 'int', '1' if r['act'] == 'allow' else '0')]
    if r['proto'] != 'any':
        out.append(('Protocol', 'int', {'tcp': '6', 'udp': '17'}[r['proto']]))
    if r['ports']:
        out.append((ports, 'chr', r['ports']))
    if r['addresses']:
        out.append(('RemoteAddressRanges', 'chr', r['addresses']))
    if r['program']:
        out.append(('App/FilePath', 'chr', r['program']))
    if nets:
        out.append(('Profiles', 'int', str(nets)))
    return out


def _key(r):
    return 'fwr_%d_%d' % (r['id'], r['rev'])


def windows_rules(db, dev, p):
    """What a PC is given, P being its policy: (key, label, where, format, value, how it is taken
    back: True deleted, False left as it is, a value put in its place). Format 'rule': the fields of one firewall rule, which Windows takes together or not at all."""
    tables(db)
    if not ours(dev):
        return []
    out, on, off = [], '<enabled/>', True
    mode = p.get('FIREWALL_IN')
    if mode:
        for profile, _, word, _ in PROFILES:
            # Windows has no "undo" for these; blocking is also what it starts with
            out.append(('fwin_' + profile.lower(), 'Coming in only what a rule allows (%s networks)' % word,
                        NODE + profile + 'Profile/DefaultInboundAction', 'int', '1', False))
            if mode == 'all' or (mode == 'public' and profile == 'Public'):
                # this one has to be set back: a PC left with it would stay closed for good
                out.append(('fwshield_' + profile.lower(), 'Everything coming in blocked (%s networks)' % word,
                            NODE + profile + 'Profile/Shielded', 'bool', 'true', 'false'))
    if not usb_until(db, dev['id']):
        usb = p.get('USB_STORAGE')
        if usb == 'block':
            out.append(('usb_block', 'USB drives and other removable storage blocked', REMOVABLE + 'RemovableStorageClasses_DenyAll_Access_2', 'chr', on, off))
        elif usb == 'readonly':
            out.append(('usb_readonly', 'USB drives can be read, not written to', './Device/Vendor/MSFT/Policy/Config/Storage/RemovableDiskDenyWriteAccess', 'int', '1', off))
        elif usb == 'encrypted':
            out.append(('usb_encrypted', 'USB drives can be written to only when encrypted (BitLocker)', './Device/Vendor/MSFT/BitLocker/RemovableDrivesRequireEncryption',
                        'chr', on + '<data id="RDVCrossOrg" value="false"/>', off))
        if p.get('NO_USB_RUN') == 'yes' and usb != 'block':
            out.append(('usb_run', 'No programs started from USB drives', REMOVABLE + 'RemovableDisks_DenyExecute_Access_2', 'chr', on, off))
        if p.get('NO_USB_PHONES') == 'yes' and usb != 'block':
            for key, word, leaf in (('read', 'from', 'WPDDevices_DenyRead_Access_2'), ('write', 'to', 'WPDDevices_DenyWrite_Access_2')):
                out.append(('usb_phones_' + key, 'Nothing copied %s phones and cameras' % word, REMOVABLE + leaf, 'chr', on, off))
    for r in _rules(db):
        # looked at again each time: this server may have another address since the rule was made
        if _applies(r, dev) and not cuts_off(r):
            out.append((_key(r), 'Firewall rule: ' + r['name'], '%sFirewallRules/HestiaCP-%d-%d' % (NODE, r['id'], r['rev']), 'rule',
                        json.dumps(_leaves(r)), off))
    return out


# ------------------------------------------------------------------ for the dashboard

def overview():
    """Every firewall rule and what each PC said to it, the USB drives seen, and who may use them."""
    import hcp_mdm_windows as windows
    db = tables(windows.connect())
    scope, one = windows._scope()
    names = {r[0]: r[1] for r in db.execute('SELECT id, number FROM devices')}
    pcs, said = [], {}
    managed = {r[0] for r in db.execute('SELECT mdm FROM win_devices')}
    for dev in mdm._rows(db):
        if not ours(dev):
            continue
        pcs.append({'ID': dev['id'], 'NAME': dev['name'] or dev['model'] or 'PC', 'USER': dev['user'], 'NUMBER': names.get(dev['id']) or 0,
                    'OWNERSHIP': dev['ownership'], 'MANAGED': 'yes' if dev['id'] in managed else 'no',
                    'GETS': 'yes' if dev['id'] in managed and (scope == 'all' or (scope == 'one' and one == dev['id'])) else 'no', 'USB_UNTIL': usb_until(db, dev['id'])})
        for key, state in windows.answers(db, dev['id']).items():
            said[dev['id'], key] = state
    rules = []
    for r in _rules(db):
        on = [p for p in pcs if r['live'] == 'yes' and r['who'] in ('org', p['OWNERSHIP'], p['ID'])]
        rules.append(dict({k.upper(): r[k] for k in COLS if k != 'rev'}, WORDS=words(r), NOTE=note(r), HELD=cuts_off(r),
                          PCS=[{'ID': p['ID'], 'NAME': p['NAME'], 'STATE': said.get((p['ID'], _key(r)), 'waiting' if p['GETS'] == 'yes' else 'not sent')} for p in on]))
    here = {p['ID']: p for p in pcs}
    seen = [dict(zip(('DEVICE', 'REF', 'KIND', 'NAME', 'FIRST', 'LAST'), r)) for r in db.execute(
        'SELECT device, ref, kind, name, first, last FROM usb_seen ORDER BY last DESC') if r[0] in here]
    pol = mdm.policy(db)['windows']
    return {'SCOPE': scope, 'LOST': windows.lost(db), 'PCS': pcs, 'RULES': rules, 'USB': seen,
            'POLICY': {o: {k: pol[o][k] for k in mdm.ORG_KEYS + ('FIREWALL',)} for o in ('own', 'cope')}}
