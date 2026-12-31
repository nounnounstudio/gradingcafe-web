import http.server,threading,functools,json
from playwright.sync_api import sync_playwright
R='/home/claude/gradingcafe-web/app/www'
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=R,**k)
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8123),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
NAT="""window.__log=[];const ok=n=>new Proxy({},{get:(t,k)=>k==='then'?undefined:(a)=>{ if(n==='FirebaseAnalytics')__log.push([k,a]); return Promise.resolve({canRequestAds:false}) }});
window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'%s',Plugins:{FirebaseAnalytics:ok('FirebaseAnalytics'),AdMob:ok('AdMob'),App:{addListener:(n,f)=>{window.__back=f},minimizeApp(){__log.push(['min'])},exitApp(){}},InAppReview:ok('r')}};"""
SZ=[(320,568),(360,640),(360,740),(390,844),(412,915),(430,932),(768,1024),(844,390),(667,375),(568,320)]
fehl=[]
def ck(b,t):
    if not b: fehl.append(t); print('FEHLER',t)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    for lang in __import__('sys').argv[1].split(','):
      for i,(w,h) in enumerate(eval(__import__('sys').argv[2]) if len(__import__('sys').argv)>2 else SZ):
        ctx=b.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=1,locale='de-DE')
        pg=ctx.new_page(); er=[]; pg.on('pageerror',lambda e:er.append(str(e))); pg.on('console',lambda m:er.append(m.text) if m.type=='error' else None)
        pg.add_init_script(NAT%('ios' if i%2 else 'android'))
        pg.add_init_script("if(!localStorage.gc_settings)localStorage.gc_settings='{\"lang\":\"%s\",\"quality\":\"niedrig\"}'"%lang)
        pg.goto('http://127.0.0.1:8123/index.html'); pg.wait_for_timeout(2500); T=f'{lang} {w}x{h}'
        ck(not pg.is_visible('#ov.show'),T+' Frage zu früh')
        L=pg.evaluate('__log'); ck(['setEnabled',{'enabled':False}] in L,T+' nicht aus'); ck(not any(x[0]=='logEvent' for x in L),T+' Ereignis ohne Ja')
        if h<500 or (w,h)==(390,844): pg.screenshot(path=f'/tmp/gc-{lang}-menu{w}.png')
        r=pg.evaluate("[...document.querySelectorAll('#menu .mlogo,#menu button,#mReal,.mfoot a')].filter(e=>{const b=e.getBoundingClientRect();return b.width&&(b.top<0||b.left<0||b.bottom>innerHeight||b.right>innerWidth||e.scrollWidth>e.clientWidth+1&&e.tagName=='BUTTON')}).map(e=>e.id||e.className)"); ck(not r,T+' Menü raus '+str(r))
        pg.click('#mNew'); pg.wait_for_timeout(1200)
        key=pg.evaluate("Object.keys(localStorage).filter(k=>{try{return JSON.parse(localStorage[k]).started!==undefined||JSON.parse(localStorage[k]).day}catch(e){}})")
        pg.evaluate("k=>{Storage.prototype.__s=Storage.prototype.setItem;const d=JSON.parse(localStorage[k]);d.day=2;const v=JSON.stringify(d);localStorage.setItem(k,v);localStorage.setItem(k+'_bak',v);Storage.prototype.setItem=function(a,c){if(!a.startsWith(k))this.__s(a,c)}}",key[0])
        pg.reload(); pg.wait_for_timeout(2500)
        ck(pg.is_visible('#statJa'),T+' Frage fehlt'); 
        o=pg.evaluate("()=>{const p=document.getElementById('ovPanel').getBoundingClientRect(),x=document.getElementById('ovPanel');return [p.left>=0&&p.right<=innerWidth+1&&p.top>=-1&&p.bottom<=innerHeight+1,x.scrollHeight<=x.clientHeight+1,x.innerText]}")
        ck(o[0] and o[1],T+' Frage passt nicht'); 
        if lang=='en': ck(not any(z in o[2] for z in('Dürfen','Ohne','Nein','gern','Hilfst')),T+' deutsch: '+o[2])
        if (w,h)==(390,844): pg.screenshot(path=f'/tmp/gc-{lang}-frage.png')
        pg.evaluate('__back()'); pg.wait_for_timeout(200); ck(not pg.is_visible('#statJa'),T+' Zurück'); ck(not pg.evaluate("JSON.parse(localStorage.gc_settings).stat"),T+' Zurück entscheidet')
        pg.reload(); pg.wait_for_timeout(2500); ck(pg.is_visible('#statJa'),T+' Frage kommt nicht wieder')
        pg.click('#statJa' if i%2 else '#statNein'); pg.wait_for_timeout(200)
        an=bool(i%2); ck(pg.evaluate("JSON.parse(localStorage.gc_settings).stat")==(1 if an else 2),T+' Wahl'); ck(['setEnabled',{'enabled':an}] in pg.evaluate('__log'),T+' setEnabled')
        pg.click('#mSettings'); pg.wait_for_timeout(200); ck(pg.is_checked('#statT')==an,T+' Schalter')
        ck(pg.evaluate("document.getElementById('ovPanel').scrollWidth<=document.getElementById('ovPanel').clientWidth+1"),T+' Einstellungen breit')
        pg.locator('#statT').scroll_into_view_if_needed()
        if (w,h)==(390,844): pg.screenshot(path=f'/tmp/gc-{lang}-set.png')
        pg.click('#statT'); pg.click('#statT'); pg.click('[data-close]'); pg.wait_for_timeout(200)
        pg.click('#mPriv'); pg.wait_for_timeout(200); t=pg.inner_text('#ovPanel'); ck(('Freiwillige Statistik' if lang=='de' else 'Optional statistics') in t,T+' Datenschutz')
        if (w,h)==(390,844): pg.screenshot(path=f'/tmp/gc-{lang}-ds.png'); print(t[:900])
        pg.evaluate('__back()'); pg.reload(); pg.wait_for_timeout(2300); ck(not pg.is_visible('#statJa'),T+' fragt nochmal')
        ck(['setEnabled',{'enabled':an}] in pg.evaluate('__log'),T+' Neustart')
        er=[x for x in er if 'favicon' not in x and '404' not in x]; ck(not er,T+' '+str(er[:3])); print('ok',T); ctx.close()
    for ja in (1,2):
        ctx=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True); pg=ctx.new_page(); er=[]; pg.on('pageerror',lambda e:er.append(str(e))); pg.add_init_script(NAT%'android')
        pg.goto('http://127.0.0.1:8123/index.html'); pg.wait_for_timeout(1500); pg.click('#mNew'); pg.wait_for_timeout(800)
        pg.evaluate("([k,j])=>{Storage.prototype.__s=Storage.prototype.setItem;const d=JSON.parse(localStorage[k]);d.day=3;d.minute=1438;d.tut=null;const v=JSON.stringify(d);localStorage.setItem(k,v);localStorage.setItem(k+'_bak',v);localStorage.setItem('gc_settings',JSON.stringify({lang:'de',quality:'niedrig',stat:j}));Storage.prototype.setItem=function(){}}",[key[0],ja])
        pg.reload(); pg.wait_for_timeout(1500); pg.click('#mPlay')
        for _ in range(60):
            pg.wait_for_timeout(500)
            if pg.inner_text('#hDay')=='4': break
        ev=[x[1] for x in pg.evaluate('__log') if x[0]=='logEvent']; print('Tag',pg.inner_text('#hDay'),ja,ev,er); ck((len(ev)>0)==(ja==1),'Tagesereignis '+str(ja)); pg.screenshot(path=f'/tmp/gc-tag{ja}.png'); ctx.close()
    # Browser: keine Statistik
    pg=b.new_page(); pg.goto('http://127.0.0.1:8123/index.html'); pg.wait_for_timeout(2000); pg.click('#mSettings'); ck(pg.locator('#statT').count()==0,'Web-Schalter'); 
print('Fehler:',len(fehl))
