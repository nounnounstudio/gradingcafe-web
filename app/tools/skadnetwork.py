# Trägt vor dem iOS-Bau Unitys aktuelle SKAdNetwork-Liste (dieselbe wie im Unity-Dashboard) in die Info.plist ein.
# Unity pflegt die Liste unter dieser Adresse und empfiehlt, sie bei jedem Bau neu zu laden. Läuft in Codemagic (ios-release).
import json, plistlib, re, sys, urllib.request
URL = 'https://skan.mz.unity3d.com/v3/partner/skadnetworks.plist.json'; F = 'ios/App/App/Info.plist'
q = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
t = json.dumps(json.load(urllib.request.urlopen(q, timeout=30)))
ids = set(re.findall(r'\b[a-z0-9]{10}\.skadnetwork\b', t))
if len(ids) < 20: sys.exit(f'Liste unvollständig ({len(ids)}), Bau abgebrochen')
p = plistlib.load(open(F, 'rb')); alt = {d['SKAdNetworkIdentifier'] for d in p.get('SKAdNetworkItems', [])}
p['SKAdNetworkItems'] = [{'SKAdNetworkIdentifier': i} for i in sorted(ids | alt)]
plistlib.dump(p, open(F, 'wb'), sort_keys=False)
print('SKAdNetwork-Kennungen in der Info.plist:', len(ids | alt)); print(' '.join(sorted(ids | alt)))
