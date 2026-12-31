# Reicht eine fertig vorbereitete Version samt neuen Käufen bei Apple zur Prüfung ein.
# Aufruf: python3 tools/asc_einreichen.py APP_ID VERSION BUILD  (Workflow ios-einreichen in codemagic.yaml, nur nach Jasons Ja)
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
APP, NEWV, BUILD = sys.argv[1:4]
H = 'https://api.appstoreconnect.apple.com'
def tok(): return jwt.encode({'iss': ISS, 'iat': int(time.time()), 'exp': int(time.time()) + 900, 'aud': 'appstoreconnect-v1'}, P8, algorithm='ES256', headers={'kid': KID})
def api(m, p, ok=(), **kw):
    for n in range(6):
        r = requests.request(m, p if p.startswith('http') else H + p, headers={'Authorization': 'Bearer ' + tok()}, timeout=60, **kw)
        if r.status_code in (429, 500, 502, 503): time.sleep(10 * (n + 1)); continue
        break
    if r.status_code >= 400:
        print('FEHLER', m, p, r.status_code, r.text[:900], flush=True)
        if r.status_code in ok: return None
        r.raise_for_status()
    return r.json() if r.text else {}
def alle(p):
    out = []
    while p: j = api('GET', p); out += j['data']; p = j.get('links', {}).get('next')
    return out
v = next(x for x in api('GET', f'/v1/apps/{APP}/appStoreVersions?filter[platform]=IOS&limit=10')['data'] if x['attributes']['versionString'] == NEWV)
b = api('GET', f"/v1/appStoreVersions/{v['id']}/build")['data']
print('Version', NEWV, v['attributes']['appStoreState'], 'Build', b and b['attributes']['version'], flush=True)
assert b and b['attributes']['version'] == BUILD, 'falscher Build angehängt'
for rs in alle(f'/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS&limit=50'): print(' Einreichung', rs['id'], rs['attributes']['state'], rs['attributes'].get('submittedDate'))
# Anmerkungen für die Prüfung aus app/store/apple-anmerkungen.txt, solange die Version im Entwurf ist
if os.environ.get('EINREICHEN') == '1' and v['attributes']['appStoreState'] == 'PREPARE_FOR_SUBMISSION' and os.path.isfile('app/store/apple-anmerkungen.txt'):
    n = open('app/store/apple-anmerkungen.txt', encoding='utf-8').read().strip(); assert len(n.encode()) <= 4000, 'Anmerkungen zu lang'
    d = api('GET', f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")['data']
    api('PATCH', f"/v1/appStoreReviewDetails/{d['id']}", json={'data': {'type': 'appStoreReviewDetails', 'id': d['id'], 'attributes': {'notes': n}}}); print('Anmerkungen aktualisiert', flush=True)
kauf = alle(f'/v1/apps/{APP}/inAppPurchasesV2?limit=200')
stand = lambda l: {s: sum(1 for x in l if x['attributes']['state'] == s) for s in sorted({x['attributes']['state'] for x in l})}
print('Käufe vorher:', stand(kauf), flush=True)
if v['attributes']['appStoreState'] not in ('PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED'): print('Version ist nicht (mehr) im Entwurf'); 
elif os.environ.get('EINREICHEN') == '1':
    offen = [r for r in alle(f'/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS&filter[state]=READY_FOR_REVIEW&limit=50')]
    rs = offen[0] if offen else api('POST', '/v1/reviewSubmissions', json={'data': {'type': 'reviewSubmissions', 'attributes': {'platform': 'IOS'}, 'relationships': {'app': {'data': {'type': 'apps', 'id': APP}}}}})['data']
    if not api('GET', f"/v1/reviewSubmissions/{rs['id']}/items")['data']:
        api('POST', '/v1/reviewSubmissionItems', json={'data': {'type': 'reviewSubmissionItems', 'relationships': {'reviewSubmission': {'data': {'type': 'reviewSubmissions', 'id': rs['id']}}, 'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': v['id']}}}}})
    schlecht = 0
    for x in kauf:
        if x['attributes']['state'] != 'READY_TO_SUBMIT': continue
        if api('POST', '/v1/inAppPurchaseSubmissions', ok=(403, 409, 422), json={'data': {'type': 'inAppPurchaseSubmissions', 'relationships': {'inAppPurchaseV2': {'data': {'type': 'inAppPurchases', 'id': x['id']}}}}}) is None:
            schlecht += 1
            if schlecht >= 3: break
        else: print(' Kauf eingereicht', x['attributes']['productId'], flush=True)
    if schlecht: print('ABBRUCH: Käufe ließen sich nicht einreichen, Version bleibt im Entwurf'); sys.exit(4)
    api('PATCH', f"/v1/reviewSubmissions/{rs['id']}", json={'data': {'type': 'reviewSubmissions', 'id': rs['id'], 'attributes': {'submitted': True}}})
    print('Version zur Prüfung eingereicht', flush=True); time.sleep(20)
print('Käufe nachher:', stand(alle(f'/v1/apps/{APP}/inAppPurchasesV2?limit=200')))
print('Version nachher:', api('GET', f"/v1/appStoreVersions/{v['id']}")['data']['attributes']['appStoreState'])
