# Nur lesen: Stand der Versionen, Käufe und neuesten Builds bei Apple. Ändert nichts.
import os, sys, time, jwt, requests
_e = os.environ; P8 = _e['APP_STORE_CONNECT_PRIVATE_KEY'].strip().strip('"')
if P8.startswith('@file:'): P8 = open(os.path.expanduser(P8[6:])).read()
elif P8.startswith('@env:'): P8 = _e[P8[5:]]
elif '-----' not in P8 and os.path.isfile(P8): P8 = open(P8).read()
P8 = P8.replace('\\n', '\n').replace('\r', '')
if P8.startswith('-----') and '\n' not in P8.strip():
    k = P8.split('-----'); P8 = '-----' + k[1] + '-----\n' + ''.join(k[2].split()) + '\n-----' + k[3] + '-----\n'
P8 = '\n'.join(z.strip() for z in P8.strip().split('\n')) + '\n'
A = sys.argv[1]; H = 'https://api.appstoreconnect.apple.com'
def g(p):
    t = jwt.encode({'iss': _e['APP_STORE_CONNECT_ISSUER_ID'], 'iat': int(time.time()), 'exp': int(time.time()) + 900, 'aud': 'appstoreconnect-v1'}, P8, algorithm='ES256', headers={'kid': _e['APP_STORE_CONNECT_KEY_IDENTIFIER']})
    r = requests.get(p if p.startswith('http') else H + p, headers={'Authorization': 'Bearer ' + t}); r.raise_for_status(); return r.json()
for v in g(f'/v1/apps/{A}/appStoreVersions?filter[platform]=IOS&limit=5')['data']: print('Version', v['attributes']['versionString'], v['attributes']['appStoreState'])
for b in g(f'/v1/builds?filter[app]={A}&sort=-uploadedDate&limit=3')['data']: print('Build', b['attributes']['version'], b['attributes']['processingState'], b['attributes']['uploadedDate'])
n = {}; u = f'/v1/apps/{A}/inAppPurchasesV2?limit=200'
while u:
    d = g(u); u = d.get('links', {}).get('next')
    for p in d['data']: n[p['attributes']['state']] = n.get(p['attributes']['state'], 0) + 1
print('Käufe', n)
# Entwurf im Einzelnen: Build, Sprachen, Texte, Bilder, Anmerkungen für die Prüfung
for v in g(f'/v1/apps/{A}/appStoreVersions?filter[platform]=IOS&limit=5')['data']:
    if v['attributes']['appStoreState'] == 'READY_FOR_SALE': continue
    b = g(f"/v1/appStoreVersions/{v['id']}/build")['data']; print('Entwurf', v['attributes']['versionString'], 'Build', b and b['attributes']['version'], v['attributes'].get('releaseType'))
    for l in sorted(g(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")['data'], key=lambda l: l['attributes']['locale']):
        a = l['attributes']; s = g(f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?include=appScreenshots&limit=20")
        z = {}
        for x in s.get('included', []): k = (x['attributes'].get('assetDeliveryState') or {}).get('state'); z[k] = z.get(k, 0) + 1
        print(' ', a['locale'], 'Beschr', len(a['description'] or ''), 'Schl', len(a['keywords'] or ''), 'Hilfe', bool(a['supportUrl']), z, [x['attributes']['screenshotDisplayType'][4:] for x in s['data']], '|', (a['whatsNew'] or 'FEHLT')[:32])
    for i in g(f'/v1/apps/{A}/appInfos')['data']:
        if i['attributes'].get('appStoreState') != 'READY_FOR_SALE': print(' Namen', [(x['attributes']['locale'], x['attributes']['name'], bool(x['attributes']['privacyPolicyUrl'])) for x in g(f"/v1/appInfos/{i['id']}/appInfoLocalizations?limit=50")['data']])
    r = g(f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")['data']; print(' Anmerkungen:', r and (r['attributes']['notes'] or '')[:3000])

# Texte auf veraltete Aussagen zur Werbung prüfen
for v in g(f'/v1/apps/{A}/appStoreVersions?filter[platform]=IOS&limit=2')['data']:
    for l in g(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']:
        for z in (l['attributes']['description'] or '').split('\n'):
            if any(w in z.lower() for w in ('werbung', 'ads', 'video', 'tracking', 'analy', 'daten', 'data')): print('Text', v['attributes']['versionString'], l['attributes']['locale'], '|', z)
    r = g(f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")['data']; print('Anmerkungen', v['attributes']['versionString'], ':', r and (r['attributes']['notes'] or '')[:3000])
