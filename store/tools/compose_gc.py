# Store-Grafiken Grading Café: python3 compose_gc.py SPRACHE GERAET  (iphone|ipad|play)
import asyncio,sys,base64,os
from playwright.async_api import async_playwright as AP
from PIL import Image
L=sys.argv[1];D=sys.argv[2];W,H={'iphone':(1206,2622),'ipad':(2064,2752),'play':(1080,1920)}[D]
SRC=f'/home/claude/gradingcafe-web/store/{L}/iphone63/'
FONTS=open('/home/claude/pflanzenstube/tools/store/fonts.css',encoding='utf-8').read()
T={'de':[
 ('1_cafe','3D-Café-Simulator','Dein eigenes <em>Karten-Café</em>','Kaffee kochen, Gäste bedienen, Sammelkarten verkaufen'),
 ('2_tresen','','Bediene deine <em>Gäste</em>','Vom Espresso bis zur Kartenhülle'),
 ('3_booster','','Öffne <em>Booster</em>','Ziehe seltene Karten für deine Sammlung'),
 ('4_karten','','Prüfe und <em>grade</em> deine Karten','Eine 10 vervielfacht den Wert'),
 ('5_gasse','','Dein Laden in der <em>Altstadt</em>','Du entscheidest, wann geöffnet ist'),
 ('6_grosshandel','','Kauf im <em>Großhandel</em> ein','Display-Boxen, Kaffee und Zubehör')],
'en':[
 ('1_cafe','3D café simulator','Your own <em>card café</em>','Brew coffee, serve guests, sell trading cards'),
 ('2_tresen','','Serve your <em>guests</em>','From espresso to card sleeves'),
 ('3_booster','','Open <em>boosters</em>','Pull rare cards for your collection'),
 ('4_karten','','Inspect and <em>grade</em> your cards','A 10 multiplies the value'),
 ('5_gasse','','Your shop in the <em>old town</em>','You decide when it is open'),
 ('6_grosshandel','','Stock up at the <em>wholesaler</em>','Display boxes, coffee and supplies')]}
BG=['#3a2618,#241710 55%,#130c08','#2a1d14,#1b120c 55%,#0f0a07','#2b1b33,#1b1122 55%,#0f0a14','#3a2618,#241710 55%,#130c08','#1f2a2a,#141c1c 55%,#0a0f0f','#2a1d14,#1b120c 55%,#0f0a07']
GL=['rgba(224,160,70,.42)','rgba(224,160,70,.34)','rgba(170,110,230,.36)','rgba(224,160,70,.40)','rgba(90,190,180,.30)','rgba(224,160,70,.34)']
def b64(p):return 'data:image/jpeg;base64,'+base64.b64encode(open(p,'rb').read()).decode()
def page(i,x):
    name,kick,h,p=x;img=SRC+name+'.jpg';iw,ih=Image.open(img).size;a=iw/ih;tab=D=='ipad';sc=W/1080
    ph=int(H*(0.66 if tab else 0.72));pw=int(ph*a)
    if pw>W*0.84:pw=int(W*0.84);ph=int(pw/a)
    bez=int(pw*0.035);rad=int(pw*0.15);fs=int((94 if not tab else 84)*sc*(0.9 if D=='play' else 1))
    return f'''<!doctype html><html><head><meta charset=utf-8><style>{FONTS}
*{{margin:0;box-sizing:border-box}}html,body{{width:{W}px;height:{H}px;overflow:hidden}}
body{{background:radial-gradient(120% 60% at 50% 0%,{GL[i]} 0%,transparent 62%),linear-gradient(170deg,{BG[i]} 100%);font-family:Figtree,sans-serif;position:relative}}
.ring{{position:absolute;border-radius:50%;border:{int(26*sc)}px solid rgba(255,235,200,.05)}}
.r1{{width:{int(760*sc)}px;height:{int(760*sc)}px;left:{int(-300*sc)}px;top:{int(H*.5)}px}}.r2{{width:{int(520*sc)}px;height:{int(520*sc)}px;right:{int(-220*sc)}px;top:{int(H*.26)}px}}
.head{{position:absolute;left:0;right:0;top:{int(H*0.042)}px;text-align:center;padding:0 {int(64*sc)}px}}
.kick{{display:inline-block;font-weight:800;letter-spacing:.14em;text-transform:uppercase;font-size:{int(30*sc)}px;color:#241710;background:#e0a046;border-radius:999px;padding:{int(10*sc)}px {int(28*sc)}px;margin-bottom:{int(24*sc)}px}}
h1{{font-family:"Young Serif",serif;font-weight:400;color:#fbf2e2;font-size:{fs}px;line-height:1.08;letter-spacing:-.01em;text-shadow:0 4px 30px rgba(0,0,0,.3)}}h1 em{{font-style:normal;color:#f0b85a}}
p{{color:#e2d3bd;font-size:{int(40*sc*(0.9 if D=='play' else 1))}px;line-height:1.3;margin-top:{int(20*sc)}px;font-weight:500}}
.phone{{position:absolute;left:50%;bottom:{int(-H*0.035) if not tab else int(H*0.03)}px;transform:translateX(-50%);width:{pw}px;height:{ph}px;background:#06080f;border-radius:{rad}px;padding:{bez}px;box-shadow:0 {int(40*sc)}px {int(110*sc)}px rgba(0,0,0,.55),0 0 0 {max(2,int(3*sc))}px rgba(255,235,200,.16)}}
.phone img{{width:100%;height:100%;object-fit:cover;object-position:top;border-radius:{rad-bez}px;display:block}}
</style></head><body><div class="ring r1"></div><div class="ring r2"></div>
<div class="head">{'<div class="kick">'+kick+'</div>' if kick else ''}<h1>{h}</h1><p>{p}</p></div>
<div class="phone"><img src="{b64(img)}"></div></body></html>'''
async def main():
    os.makedirs('final',exist_ok=True)
    async with AP() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={'width':W,'height':H})
        for i,x in enumerate(T[L]):
            await pg.set_content(page(i,x));await pg.wait_for_timeout(500)
            await pg.screenshot(path='tmp.png');Image.open('tmp.png').convert('RGB').save(f'final/{D}-{L}-{i+1}-{x[0][2:]}.jpg',quality=92)
        await b.close()
    print(D,L,'ok')
asyncio.run(main())
