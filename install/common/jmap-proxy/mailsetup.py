"""Mail apps that set themselves up (Hestia's kit: v-manage-mail-setup), on the proxy's side.

Someone types an address and a password into a mail app; the app asks the address's domain how
to reach its mail. nginx sends these questions here, on every name of a mail domain's webmail
(webmail., mail., autoconfig. and autodiscover.<domain>):

  /mail/config-v1.1.xml, /.well-known/autoconfig/mail/config-v1.1.xml
      -> /setup/autoconfig    Thunderbird, eM Client and others (Mozilla's autoconfig)
  /autodiscover/autodiscover.xml (any case)
      -> /setup/autodiscover  Outlook (Autodiscover, POX)
  /setup/                     a page with the settings, and the profile for Apple devices
  /setup/apple.mobileconfig   -> /setup/apple   that profile for one address

Every answer is about the domain the question came to (its name with the first label taken off),
never one named in the question. None holds a password or says whether a mailbox exists: an
address that has none gets the same answer an address that has one does.

Mail is IMAP at mail.<domain>:993 (TLS) and SMTP at mail.<domain>:587 (STARTTLS); calendars and
the address book are CalDAV and CardDAV at https://mail.<domain>/jmap/dav/, as the profiles
Hestia's device management sends (hcp_mdm_apple.account_profile) have them.
"""
import html
import plistlib
import re
import uuid

from starlette.responses import Response

MAILBOX = re.compile(r'[a-z0-9._%+-]{1,64}@[a-z0-9.-]{1,253}')
LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')
PROFILE_ID = 'org.hestiacp.mailsetup'
HEADERS = {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'}
MOST_BODY = 65536


def domain_of(request):
    """The mail domain a question came to: its host name with the first label taken off."""
    host = (request.headers.get('host') or '').strip().lower().split(':')[0].rstrip('.')
    first, _, rest = host.partition('.')
    labels = rest.split('.')
    if not LABEL.fullmatch(first) or len(labels) < 2 or len(rest) > 253 or not all(LABEL.fullmatch(x) for x in labels):
        return ''
    if not re.search(r'[a-z]', labels[-1]):
        return ''  # an address, not a name
    return rest


def mailbox_in(domain, value):
    """VALUE as an address of DOMAIN ('' when it is not one)."""
    value = (value or '').strip().lower()
    if not MAILBOX.fullmatch(value) or value.rsplit('@', 1)[1] != domain:
        return ''
    return value


def _x(value):
    return html.escape(value, quote=True)


def autoconfig_xml(domain):
    host = 'mail.' + domain
    dav = 'https://%s/jmap/dav/' % host
    return '''<?xml version="1.0" encoding="UTF-8"?>
<clientConfig version="1.1">
  <emailProvider id="{d}">
    <domain>{d}</domain>
    <displayName>{d}</displayName>
    <displayShortName>{d}</displayShortName>
    <incomingServer type="imap">
      <hostname>{h}</hostname>
      <port>993</port>
      <socketType>SSL</socketType>
      <authentication>password-cleartext</authentication>
      <username>%EMAILADDRESS%</username>
    </incomingServer>
    <outgoingServer type="smtp">
      <hostname>{h}</hostname>
      <port>587</port>
      <socketType>STARTTLS</socketType>
      <authentication>password-cleartext</authentication>
      <username>%EMAILADDRESS%</username>
    </outgoingServer>
  </emailProvider>
  <addressBook type="carddav">
    <username>%EMAILADDRESS%</username>
    <authentication system="http">http-basic</authentication>
    <serverURL>{dav}</serverURL>
  </addressBook>
  <calendar type="caldav">
    <username>%EMAILADDRESS%</username>
    <authentication system="http">http-basic</authentication>
    <serverURL>{dav}</serverURL>
  </calendar>
</clientConfig>
'''.format(d=_x(domain), h=_x(host), dav=_x(dav))


def autodiscover_xml(domain, mailbox):
    host = 'mail.' + domain
    return '''<?xml version="1.0" encoding="utf-8"?>
<Autodiscover xmlns="http://schemas.microsoft.com/exchange/autodiscover/responseschema/2006">
  <Response xmlns="http://schemas.microsoft.com/exchange/autodiscover/outlook/responseschema/2006a">
    <User>
      <DisplayName>{m}</DisplayName>
    </User>
    <Account>
      <AccountType>email</AccountType>
      <Action>settings</Action>
      <Protocol>
        <Type>IMAP</Type>
        <Server>{h}</Server>
        <Port>993</Port>
        <DomainRequired>off</DomainRequired>
        <LoginName>{m}</LoginName>
        <SPA>off</SPA>
        <SSL>on</SSL>
        <AuthRequired>on</AuthRequired>
      </Protocol>
      <Protocol>
        <Type>SMTP</Type>
        <Server>{h}</Server>
        <Port>587</Port>
        <DomainRequired>off</DomainRequired>
        <LoginName>{m}</LoginName>
        <SPA>off</SPA>
        <Encryption>TLS</Encryption>
        <AuthRequired>on</AuthRequired>
        <UsePOPAuth>off</UsePOPAuth>
        <SMTPLast>off</SMTPLast>
      </Protocol>
    </Account>
  </Response>
</Autodiscover>
'''.format(h=_x(host), m=_x(mailbox))


AUTODISCOVER_ERROR = '''<?xml version="1.0" encoding="utf-8"?>
<Autodiscover xmlns="http://schemas.microsoft.com/exchange/autodiscover/responseschema/2006">
  <Response>
    <Error Id="1">
      <ErrorCode>600</ErrorCode>
      <Message>Invalid Request</Message>
      <DebugData />
    </Error>
  </Response>
</Autodiscover>
'''


def apple_profile(mailbox):
    """The profile for an iPhone, iPad or Mac: MAILBOX's mail, calendar and the organization's
    address book, with no password in it (the device asks for it once)."""
    domain = mailbox.split('@')[1]
    host = 'mail.' + domain
    ident = PROFILE_ID + '.' + domain
    stable = lambda part: str(uuid.uuid5(uuid.NAMESPACE_DNS, ident + part + mailbox)).upper()
    principal = 'https://%s/jmap/dav/%s/' % (host, mailbox)
    mail = {'PayloadType': 'com.apple.mail.managed', 'PayloadVersion': 1, 'PayloadIdentifier': ident + '.mail',
            'PayloadUUID': stable('mail'), 'PayloadDisplayName': mailbox,
            'EmailAccountDescription': mailbox, 'EmailAccountName': mailbox, 'EmailAccountType': 'EmailTypeIMAP',
            'EmailAddress': mailbox,
            'IncomingMailServerHostName': host, 'IncomingMailServerPortNumber': 993, 'IncomingMailServerUseSSL': True,
            'IncomingMailServerUsername': mailbox, 'IncomingMailServerAuthentication': 'EmailAuthPassword',
            'OutgoingMailServerHostName': host, 'OutgoingMailServerPortNumber': 587, 'OutgoingMailServerUseSSL': True,
            'OutgoingMailServerUsername': mailbox, 'OutgoingMailServerAuthentication': 'EmailAuthPassword',
            'OutgoingPasswordSameAsIncomingPassword': True, 'SMIMEEnabled': False}
    cal = {'PayloadType': 'com.apple.caldav.account', 'PayloadVersion': 1, 'PayloadIdentifier': ident + '.calendar',
           'PayloadUUID': stable('calendar'), 'PayloadDisplayName': 'Calendar',
           'CalDAVAccountDescription': mailbox, 'CalDAVHostName': host, 'CalDAVPort': 443, 'CalDAVUseSSL': True,
           'CalDAVUsername': mailbox, 'CalDAVPrincipalURL': principal}
    book = {'PayloadType': 'com.apple.carddav.account', 'PayloadVersion': 1, 'PayloadIdentifier': ident + '.contacts',
            'PayloadUUID': stable('contacts'), 'PayloadDisplayName': 'Contacts',
            'CardDAVAccountDescription': domain + ' directory', 'CardDAVHostName': host, 'CardDAVPort': 443,
            'CardDAVUseSSL': True, 'CardDAVUsername': mailbox, 'CardDAVPrincipalURL': principal}
    prof = {'PayloadType': 'Configuration', 'PayloadVersion': 1, 'PayloadIdentifier': ident,
            'PayloadUUID': stable('profile'), 'PayloadDisplayName': 'Mail, calendar and contacts: ' + mailbox,
            'PayloadDescription': 'Your mail, calendar and the address book of %s. You type your password once.' % domain,
            'PayloadOrganization': domain, 'PayloadRemovalDisallowed': False, 'PayloadContent': [mail, cal, book]}
    return plistlib.dumps(prof, fmt=plistlib.FMT_XML)


PAGE = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Set up {d} mail</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;margin:0;padding:2rem 1rem;color:#1d2430;background:#f6f7f9}}
@media (prefers-color-scheme:dark){{body{{color:#e6e8eb;background:#15181d}}.card{{background:#1e232a!important;border-color:#2c333c!important}}input{{background:#15181d;color:inherit;border-color:#3a424d!important}}}}
main{{max-width:40rem;margin:0 auto}}h1{{font-size:1.5rem;margin:0 0 1rem}}h2{{font-size:1.1rem;margin:0 0 .5rem}}
.card{{background:#fff;border:1px solid #dde1e6;border-radius:10px;padding:1.25rem;margin-bottom:1rem}}
form{{display:flex;gap:.5rem;flex-wrap:wrap}}input{{flex:1 1 14rem;font:inherit;padding:.55rem .7rem;border:1px solid #c4cad2;border-radius:8px}}
button{{font:inherit;padding:.55rem 1rem;border:0;border-radius:8px;background:#2563eb;color:#fff;cursor:pointer}}
table{{border-collapse:collapse;width:100%}}td{{padding:.3rem .5rem .3rem 0;vertical-align:top}}td:first-child{{white-space:nowrap;opacity:.75}}
code{{font-size:.95em;word-break:break-all}}p{{margin:.25rem 0 .75rem}}
</style></head><body><main>
<h1>Set up {d} mail</h1>
<div class="card"><h2>Thunderbird, eM Client, Outlook</h2>
<p>Add an account with your email address and password. The app finds the rest by itself.</p></div>
<div class="card"><h2>iPhone, iPad or Mac</h2>
<p>Type your email address and download the profile. It adds your mail, calendar and the {d} address book. You type your password once, when you install it.</p>
<form method="get" action="/setup/apple.mobileconfig"><input type="email" name="email" required placeholder="you@{d}" autocomplete="email" aria-label="Email address"><button type="submit">Download profile</button></form></div>
<div class="card"><h2>Settings to type in by hand</h2><table>
<tr><td>User name</td><td>Your full email address</td></tr>
<tr><td>Incoming (IMAP)</td><td><code>{h}</code>, port 993, SSL/TLS</td></tr>
<tr><td>Outgoing (SMTP)</td><td><code>{h}</code>, port 587, STARTTLS, sign-in required</td></tr>
<tr><td>Calendar and contacts</td><td><code>https://{h}/jmap/dav/</code> (CalDAV and CardDAV)</td></tr>
</table></div>
</main></body></html>
'''
PAGE_HEADERS = dict(HEADERS, **{'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
                                'Referrer-Policy': 'no-referrer'})


async def autoconfig(request):
    domain = domain_of(request)
    if not domain:
        return Response('', 404, headers=HEADERS)
    return Response(autoconfig_xml(domain), media_type='application/xml', headers=HEADERS)


async def autodiscover(request):
    domain = domain_of(request)
    if not domain:
        return Response('', 404, headers=HEADERS)
    body = b''
    if request.method == 'POST':
        body = await request.body()
    text = body[:MOST_BODY].decode('utf-8', 'replace')
    asked = re.search(r'<(?:\w+:)?EMailAddress>\s*([^<\s]{1,320})\s*</(?:\w+:)?EMailAddress>', text, re.I)
    schema = re.search(r'<(?:\w+:)?AcceptableResponseSchema>([^<]{1,300})<', text, re.I)
    mailbox = mailbox_in(domain, asked.group(1) if asked else '')
    if not mailbox or (schema and 'outlook/responseschema' not in schema.group(1).lower()):
        return Response(AUTODISCOVER_ERROR, media_type='application/xml', headers=HEADERS)
    return Response(autodiscover_xml(domain, mailbox), media_type='application/xml', headers=HEADERS)


async def apple(request):
    domain = domain_of(request)
    if not domain:
        return Response('', 404, headers=HEADERS)
    mailbox = mailbox_in(domain, request.query_params.get('email'))
    if not mailbox:
        return Response('This is not an address of %s. Go back and type your own.' % domain, 400,
                        media_type='text/plain; charset=utf-8', headers=HEADERS)
    return Response(apple_profile(mailbox), media_type='application/x-apple-aspen-config',
                    headers=dict(HEADERS, **{'Content-Disposition': 'attachment; filename="%s.mobileconfig"' % domain}))


async def page(request):
    domain = domain_of(request)
    if not domain:
        return Response('', 404, headers=HEADERS)
    return Response(PAGE.format(d=_x(domain), h=_x('mail.' + domain)), media_type='text/html; charset=utf-8', headers=PAGE_HEADERS)
