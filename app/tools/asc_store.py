# App Store Connect über die API: neue Version vorbereiten (ohne Einreichen).
# Aufruf: python3 tools/asc_store.py APP_ID VERSION BUILD BILDER_ORDNER
#   - legt VERSION an, falls es sie noch nicht gibt
#   - ersetzt die iPhone-Screenshots (Dateien BILDER_ORDNER/<de|en>/<iphone|iphone65|iphone69>/*.png)
#   - schreibt "Neues in dieser Version" (WHATS_NEW_DE / WHATS_NEW_EN)
#   - wartet auf BUILD und hängt ihn an die Version
# Eingereicht wird nur mit EINREICHEN=1. Braucht ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8.
import os, re, sys, time, hashlib, glob, jwt, requests
_e = os.environ
KID = _e.get('ASC_KEY_ID') or _e['APP_STORE_CONNECT_KEY_IDENTIFIER']; ISS = _e.get('ASC_ISSUER_ID') or _e['APP_STORE_CONNECT_ISSUER_ID']; P8 = _e.get('ASC_KEY_P8') or _e['APP_STORE_CONNECT_PRIVATE_KEY']
# Codemagic gibt den Schlüssel als Text, als Verweis (@file:/@env:) oder mit \\n statt Zeilenumbrüchen
P8 = P8.strip().strip('"')
if P8.startswith('@file:'): P8 = open(os.path.expanduser(P8[6:])).read()
elif P8.startswith('@env:'): P8 = os.environ[P8[5:]]
elif '-----' not in P8 and os.path.isfile(P8): P8 = open(P8).read()
P8 = P8.replace('\\r', '').replace('\\n', '\n').replace('\r', '')
if P8.startswith('-----') and '\n' not in P8.strip():
    k = P8.split('-----'); P8 = '-----' + k[1] + '-----\n' + ''.join(k[2].split()) + '\n-----' + k[3] + '-----\n'
P8 = '\n'.join(z.strip() for z in P8.strip().split('\n')) + '\n'
# TEXTE=store/store-texte.md trägt Beschreibung, Werbetext, Schlüsselwörter und „Neu in“ aus dieser Datei ein
ASC_LOC = {'en': 'en-US', 'fr': 'fr-FR', 'es': 'es-ES', 'pt': 'pt-BR', 'it': 'it', 'ja': 'ja', 'ko': 'ko', 'zh-Hant': 'zh-Hant', 'nl': 'nl-NL', 'pl': 'pl', 'tr': 'tr', 'sv': 'sv', 'id': 'id', 'vi': 'vi', 'th': 'th'}
ZUSATZ = {l: c for l, c in ASC_LOC.items() if os.path.isfile(f'store/texte/{l}.txt')} if _e.get('SPRACHEN') == '1' else {}
def zusatz(lang):
    d = {}; k = None
    for z in open(f'store/texte/{lang}.txt', encoding='utf-8').read().split('\n'):
        if re.match(r'^@[a-z]+$', z): k = z[1:]; d[k] = []
        else: d[k].append(z)
    return {k: '\n'.join(v).strip('\n') for k, v in d.items()}
def sprache(loc):
    if loc.startswith('de'): return 'de'
    return next((l for l, c in ZUSATZ.items() if c == loc), 'en')
def texte(lang):
    if lang in ZUSATZ:
        d = zusatz(lang); return {'description': d['beschreibung'], 'promotionalText': d['werbetext'], 'keywords': d['schluesselwoerter'], 'whatsNew': d['neu']}
    t = open(_e['TEXTE'], encoding='utf-8').read(); de = lang == 'de'
    teil = t.split('## Deutsch')[1].split('## English')[0] if de else t.split('## English')[1].split('## Links')[0]
    feld = lambda k: re.search(r'\*\*' + k + r'[^*]*\*\* (.+)', teil).group(1).strip()
    neu = re.search(r'## Neu in ' + re.escape(NEWV) + r'\s.*?\*\*' + ('Deutsch' if de else 'English') + r':\*\* (.+)', t, re.S).group(1).split('\n')[0].strip()
    a = {'description': teil.split('**Beschreibung:**' if de else '**Description:**')[1].strip(), 'promotionalText': feld('Werbetext' if de else 'Promotional text'), 'keywords': feld('Schlüsselwörter' if de else 'Keywords'), 'whatsNew': neu}
    assert len(a['promotionalText']) <= 170 and len(a['keywords']) <= 100 and len(a['description']) <= 4000, {k: len(x) for k, x in a.items()}
    return a
APP, NEWV, BUILD, DIR = sys.argv[1:5]
B = 'https://api.appstoreconnect.apple.com/v1'
def tok(): return jwt.encode({'iss': ISS, 'iat': int(time.time()), 'exp': int(time.time()) + 1100, 'aud': 'appstoreconnect-v1'}, P8, algorithm='ES256', headers={'kid': KID})
def api(m, path, **kw):
    u = path if path.startswith('http') else B + path
    r = requests.request(m, u, headers={'Authorization': 'Bearer ' + tok()}, **kw)
    if r.status_code >= 400: print('FEHLER', m, path, r.status_code, r.text[:800]); r.raise_for_status()
    return r.json() if r.text else {}

vs = api('GET', f'/apps/{APP}/appStoreVersions?filter[platform]=IOS&limit=10')['data']
for v in vs: print('Version', v['attributes']['versionString'], v['attributes']['appStoreState'])
v = next((x for x in vs if x['attributes']['versionString'] == NEWV), None)
if not v:
    v = api('POST', '/appStoreVersions', json={'data': {'type': 'appStoreVersions', 'attributes': {'platform': 'IOS', 'versionString': NEWV, 'releaseType': 'AFTER_APPROVAL'}, 'relationships': {'app': {'data': {'type': 'apps', 'id': APP}}}}})['data']
    print('Neue Version angelegt', NEWV)
print('Bearbeite', NEWV, v['attributes'].get('appStoreState'))

def folder_for(dt):
    if '67' in dt or '69' in dt: return 'iphone69'
    if '65' in dt: return 'iphone65'
    if dt in ('APP_IPHONE_61', 'APP_IPHONE_63') or '61' in dt or '63' in dt: return 'iphone'
    return None

locs = api('GET', f"/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']
# SPRACHEN=1: fehlende Sprachen aus store/texte/ anlegen, dazu Name und Untertitel in den App-Informationen
if ZUSATZ:
    da = {l['attributes']['locale'] for l in locs}; en = next((l for l in locs if l['attributes']['locale'].startswith('en')), locs[0])
    for l, c in ZUSATZ.items():
        if c not in da: api('POST', '/appStoreVersionLocalizations', json={'data': {'type': 'appStoreVersionLocalizations', 'attributes': {'locale': c, 'supportUrl': en['attributes'].get('supportUrl')}, 'relationships': {'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': v['id']}}}}}); print('Sprache angelegt', c)
    locs = api('GET', f"/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']
    for inf in api('GET', f'/apps/{APP}/appInfos')['data']:
        if inf['attributes'].get('appStoreState') in ('READY_FOR_SALE', 'READY_FOR_DISTRIBUTION'): continue
        il = {x['attributes']['locale']: x for x in api('GET', f"/appInfos/{inf['id']}/appInfoLocalizations")['data']}; url = next((x['attributes'].get('privacyPolicyUrl') for x in il.values() if x['attributes'].get('privacyPolicyUrl')), None)
        for l, c in ZUSATZ.items():
            d = zusatz(l); at = {'name': d['name'], 'subtitle': d['untertitel'], 'privacyPolicyUrl': url}
            if c in il: api('PATCH', f"/appInfoLocalizations/{il[c]['id']}", json={'data': {'type': 'appInfoLocalizations', 'id': il[c]['id'], 'attributes': at}})
            else: api('POST', '/appInfoLocalizations', json={'data': {'type': 'appInfoLocalizations', 'attributes': dict(at, locale=c), 'relationships': {'appInfo': {'data': {'type': 'appInfos', 'id': inf['id']}}}}})
# Hat eine Sprache noch keine eigenen iPhone-Bilder, bekommt sie dieselben Bildgrößen wie die anderen Sprachen (nur wenn es einen Ordner dafür gibt).
_alle = {}
for lo in locs:
    _alle[lo['id']] = [x['attributes']['screenshotDisplayType'] for x in api('GET', f"/appStoreVersionLocalizations/{lo['id']}/appScreenshotSets")['data']]
_typen = sorted({t for ts in _alle.values() for t in ts if folder_for(t)})
for lo in locs:
    lang = sprache(lo['attributes']['locale'])
    if not os.path.isdir(os.path.join(DIR, lang)): continue
    for t in _typen:
        if t not in _alle[lo['id']]:
            api('POST', '/appScreenshotSets', json={'data': {'type': 'appScreenshotSets', 'attributes': {'screenshotDisplayType': t}, 'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': lo['id']}}}}})
            print(' Bildsatz angelegt', lo['attributes']['locale'], t)
for lo in locs:
    loc = lo['attributes']['locale']; lang = sprache(loc)
    wn = os.environ.get('WHATS_NEW_' + lang.upper())
    if wn:
        api('PATCH', f"/appStoreVersionLocalizations/{lo['id']}", json={'data': {'type': 'appStoreVersionLocalizations', 'id': lo['id'], 'attributes': {'whatsNew': wn}}})
    # Veraltete Aussage zur Werbung in der Beschreibung berichtigen (nur diese Zeile)
    d0 = lo['attributes'].get('description') or ''
    d1 = d0.replace('• Kostenlos, ohne Werbung und ohne In-App-Käufe', '• Kostenlos und ohne In-App-Käufe, Werbung nur als freiwilliges Video').replace('• Free, no ads and no in-app purchases', '• Free, no in-app purchases, ads only as optional videos')
    if d1 != d0:
        api('PATCH', f"/appStoreVersionLocalizations/{lo['id']}", json={'data': {'type': 'appStoreVersionLocalizations', 'id': lo['id'], 'attributes': {'description': d1}}}); print(' Werbezeile berichtigt', loc)
    if _e.get('TEXTE'):
        api('PATCH', f"/appStoreVersionLocalizations/{lo['id']}", json={'data': {'type': 'appStoreVersionLocalizations', 'id': lo['id'], 'attributes': texte(lang)}}); print(' Texte eingetragen', loc)
    src = os.path.join(DIR, lang)
    if not os.path.isdir(src): src = os.path.join(DIR, 'de')
    sets = api('GET', f"/appStoreVersionLocalizations/{lo['id']}/appScreenshotSets?include=appScreenshots")
    print(' Sprache', loc, [s['attributes']['screenshotDisplayType'] for s in sets['data']])
    for s in sets['data']:
        dt = s['attributes']['screenshotDisplayType']; sub = folder_for(dt)
        files = sorted(glob.glob(f'{src}/{sub}/*.png') + glob.glob(f'{src}/{sub}/*.jpg')) if sub else []
        if not files: print('  bleibt wie es ist:', dt); continue
        for sh in s['relationships']['appScreenshots']['data']: api('DELETE', f"/appScreenshots/{sh['id']}")
        ids = []
        for f in files:
            data = open(f, 'rb').read(); name = os.path.basename(f)
            r = api('POST', '/appScreenshots', json={'data': {'type': 'appScreenshots', 'attributes': {'fileName': name, 'fileSize': len(data)}, 'relationships': {'appScreenshotSet': {'data': {'type': 'appScreenshotSets', 'id': s['id']}}}}})
            sid = r['data']['id']
            for op in r['data']['attributes']['uploadOperations']:
                part = data[op['offset']:op['offset'] + op['length']]
                requests.request(op['method'], op['url'], data=part, headers={h['name']: h['value'] for h in op['requestHeaders']}).raise_for_status()
            api('PATCH', f'/appScreenshots/{sid}', json={'data': {'type': 'appScreenshots', 'id': sid, 'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(data).hexdigest()}}})
            ids.append(sid); print('  hochgeladen', dt, name)
        api('PATCH', f"/appScreenshotSets/{s['id']}/relationships/appScreenshots", json={'data': [{'type': 'appScreenshots', 'id': i} for i in ids]})

if BUILD:
    b = None
    for i in range(50):
        q = '' if BUILD == 'latest' else f'&filter[version]={BUILD}'
        bs = api('GET', f"/builds?filter[app]={APP}{q}&filter[preReleaseVersion.version]={NEWV}&sort=-uploadedDate&limit=1")['data']
        if bs and bs[0]['attributes']['processingState'] == 'VALID': b = bs[0]; break
        print('warte auf Build', BUILD, bs and bs[0]['attributes']['processingState']); time.sleep(60)
    if not b: print('Build nicht fertig'); sys.exit(3)
    try: api('PATCH', f"/builds/{b['id']}", json={'data': {'type': 'builds', 'id': b['id'], 'attributes': {'usesNonExemptEncryption': False}}})
    except Exception: print('Export-Angabe schon gesetzt')
    api('PATCH', f"/appStoreVersions/{v['id']}/relationships/build", json={'data': {'type': 'builds', 'id': b['id']}})
    print('Build angehaengt', BUILD)
if os.environ.get('EINREICHEN') == '1':
    rs = api('POST', '/reviewSubmissions', json={'data': {'type': 'reviewSubmissions', 'attributes': {'platform': 'IOS'}, 'relationships': {'app': {'data': {'type': 'apps', 'id': APP}}}}})['data']
    api('POST', '/reviewSubmissionItems', json={'data': {'type': 'reviewSubmissionItems', 'relationships': {'reviewSubmission': {'data': {'type': 'reviewSubmissions', 'id': rs['id']}}, 'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': v['id']}}}}})
    api('PATCH', f"/reviewSubmissions/{rs['id']}", json={'data': {'type': 'reviewSubmissions', 'id': rs['id'], 'attributes': {'submitted': True}}})
    print('FERTIG, zur Pruefung eingereicht')
else:
    print('FERTIG, nichts eingereicht')
