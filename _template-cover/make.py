# Root ad template "الغلاف" (cover), adopted by the owner on 2026-12-27. Canvas 1080x1440 (3:4).
# Run in the build folder: python3 scene.py <photo> && python3 make.py && node shot.js
#   data.json + laptop_lit/shadow/refl.png (from scene.py) -> ad.html, caption.txt ; shot.js -> out/ad.png
# The layout follows the device's shape by itself: tall (tower, software box) = words on both sides,
# wide (laptop, monitor, mini PC) = the condition line under the device. Long names, prices and specs shrink to fit;
# shot.js fails when any text drops under 26px, leaves its box or meets another block.
import json, math, os, re, sys
import numpy as np
from PIL import Image, ImageFilter
B = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
T = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(B, 'data.json'), encoding='utf-8')); L = D.get('layout', {})
def fonts():
    d = B
    while not os.path.isdir(os.path.join(d, 'node_modules', '@fontsource', 'poppins')):
        if os.path.dirname(d) == d: raise SystemExit('fonts missing: npm i @fontsource/cairo @fontsource/poppins @fontsource/montserrat playwright-core')
        d = os.path.dirname(d)
    return 'file://' + os.path.join(d, 'node_modules', '@fontsource')
FS = fonts()
FF = ''.join(f"@font-face{{font-family:'{fam}';font-weight:{w};src:url({FS}/{f}/files/{f}-{sub}-{w}-normal.woff2) format('woff2');{ur}}}"
    for fam, f, sub, ws, ur in [('Poppins', 'poppins', 'latin', [500, 600, 700, 800], ''), ('Montserrat', 'montserrat', 'latin', [700, 800, 900], ''),
      ('Cairo', 'cairo', 'arabic', [600, 700, 800, 900], 'unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF;')] for w in ws)
ICON = {
 'wa': '<path d="M3.5 20.5l1.3-4.2A8.6 8.6 0 1 1 8 19.4z"/><path d="M9 8.2c.3-.6.9-.5 1.1 0l.6 1.5c.1.3 0 .6-.2.8l-.5.5c.6 1.2 1.6 2.2 2.8 2.8l.5-.5c.2-.2.5-.3.8-.2l1.5.6c.5.2.6.8 0 1.1-1 .7-2.4.8-4.6-1-2.2-1.9-2.8-3.6-2-5.6z" fill="currentColor" stroke="none"/>',
 'phone': '<path d="M5 3h3.5l1.8 4.6-2.3 1.6a11 11 0 0 0 6.8 6.8l1.6-2.3L21 15.5V19a2 2 0 0 1-2.2 2A17 17 0 0 1 3 5.2 2 2 0 0 1 5 3z"/>'}
def ic(n): return f'<svg style="width:46px;color:var(--cyan)" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICON[n]}</svg>'

# ---------- device: fitted into its box, resting on a fixed floor line ----------
lw, lh = Image.open(os.path.join(B, 'laptop_lit.png')).size
tall = L.get('shape', 'tall' if lw / lh < .85 else 'wide') == 'tall'
# Windows/Office (or macOS) + gift under every laptop, the owner's choice of 2026-12-27. Monitors and licenses have no such perks, so no line.
perks_line = not tall and D.get('perks_line', any(re.search('Windows|Office|macOS', q) for q in D.get('perks', [])))
# rows under the device; the bar was slimmed from 232 to 176 on 2026-12-27 (owner's edit) and the device got the room
K, O, BAR, BAR_H = 992, 1152, 1232, 176
FLOOR = L.get('floor', 960 if tall else (835 if perks_line else 879)); TOP = 352 if tall else 362
mw, mh = (390, FLOOR - TOP) if tall else (720, FLOOR - TOP)
s = min(mw / lw, mh / lh) * L.get('scale', 1); w, h = lw * s, lh * s
x, y = L.get('cx', 537 if tall else 545) - w / 2, FLOOR - h
p = 220 * s; box = f'left:{x-p:.1f}px;top:{y-p:.1f}px;width:{(lw+440)*s:.1f}px'
dev = (f'<img class="abs" src="refl.png" style="{box}"><img class="abs" src="shadow.png" style="{box};mix-blend-mode:multiply">'
       f'<img class="abs" src="laptop_lit.png" style="left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px">')

tm = lambda t: t.replace('™', '<sup>™</sup>')
# on the image the perks are English and short (owner's edit): Bag, Mouse, macOS. The caption keeps the full Arabic words.
gift_en = [e for a, e in (('شنطة', 'Bag'), ('ماوس', 'Mouse')) if a in D.get('gift', '')]
perks_en = ['macOS' if 'macOS' in q else q for q in D.get('perks', [])]
# a laptop is a wide device that comes with the bag (data.json "laptop": true/false overrides). On laptops only, the owner's edits of
# 2026-12-27: the offer pill sits on the screen's top right corner and the three big specs are smaller. Everything else keeps the old look.
laptop = D.get('laptop', not tall and 'Bag' in gift_en)
def screen_corner():  # top right corner of the lid, found in the photo itself, so it follows any angle
    import numpy as np
    a = np.asarray(Image.open(os.path.join(B, 'laptop_lit.png')).convert('RGBA'))[:, :, 3] > 127
    ys, xs = np.nonzero(a[:int(lh * .5)]); i = int((xs - ys).argmax())
    return x + xs[i] * s, y + ys[i] * s
V, VI, VBOX = (76, 34, 'height:78px;margin-top:6px') if laptop else (90, 40, 'height:90px')
def fit(cls, inner, maxw, tag='div', st=''): return f'<{tag} class="fit {cls}" data-w="{maxw}" style="{st}">{inner}</{tag}>'
def col(b, mw_): return f'<div>{fit("v", "<span>" + tm(b["v"]) + "<i>" + b.get("u", "") + "</i></span>", mw_)}{fit("s", b["s"], mw_)}</div>'
brand = re.sub(r'height:[0-9.]+px;width:[0-9.]+px', 'height:30px;width:30px', D['brand']); brand = re.sub(r'(?<![-\w])height:[0-9.]+px(?!;width)', 'height:30px', brand)
none = D.get('brand_bg') in (None, 'none')
line = fit('line', D['line'], 520) if D.get('line') else ''
cond, war = D['cond'], D['war']
if tall:
    side = f'<div class="abs col b" style="left:40px">' + ''.join(fit('pk' + ('' if q.isascii() else ' ar'), q, 292) for q in perks_en) + (''.join(fit('pk gt', q, 292) for q in gift_en) or (fit('gift ar', D['gift'], 300) if D.get('gift') else '')) + '</div>'
    side += f'<div class="abs col b" style="left:756px;top:582px"><div class="cond ar">{cond.replace(" ", "<br>", 1)}</div><div class="war ar">{war}</div></div>'
else:
    side = f'<div class="abs one b" style="top:{FLOOR+31}px">' + fit('ar', f'{cond} · <span style="color:var(--teal)">{war}</span>', 1000) + '</div>'
    if perks_line: side += f'<div class="abs one b" style="top:{FLOOR+88}px">' + fit('pl', ' <em>·</em> '.join(perks_en + gift_en), 1000) + '</div>'
offer = f'<div class="abs offer"><span class="ar">{D["offer"]}</span></div>' if D.get('offer') else ''
OFFER = f'left:0;right:0;top:{BAR-30}px;display:flex;justify-content:center'
if offer and laptop:
    cx_, cy_ = screen_corner(); offer = offer.replace('abs offer', 'abs offer b')
    OFFER = f'left:{cx_+9:.0f}px;top:{cy_-7:.0f}px;transform:translateX(-50%)'
badge = f'<div class="brand" style="{"zoom:1.35" if none else "background:" + D["brand_bg"] + ";padding:10px 16px"}">{brand}</div>'

# light glass touches, the owner's choice of 2026-12-30 (same feel as rootjo.com): lit edge on the price bar, a thin glass
# panel around the specs, faint code signs beside the device. Signs that would touch the device are dropped here, text is checked in the page.
# data.json "touch": [x, y] = a hand touching the screen at that point of the ad (touchscreen laptops; owner's request 2027-01-01, instead of a "touch screen" badge)
def touch(tx, ty, k=.43, rot=26):
    hd = Image.open(os.path.join(B, 'hand.png')).convert('RGBA'); px, py = 396, 326; S = 2
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot)); f = 1 / (k * S)
    m = (c*f, -sn*f, px - (c*tx - sn*ty)*S*f, sn*f, c*f, py - (sn*tx + c*ty)*S*f)
    o = hd.transform((1080*S, 1440*S), Image.AFFINE, m, Image.BICUBIC)
    xc, xe = tx + 905*k, tx + 1195*k   # the sleeve is lengthened so that it runs off the right edge of the ad
    if xe < 1080: o.paste(o.crop((round(xc*S), 0, round(xe*S), 1440*S)).resize((1080*S-round(xc*S), 1440*S), Image.BICUBIC), (round(xc*S), 0))
    o = o.resize((1080, 1440), Image.LANCZOS)
    dv = Image.new('L', (1080, 1440)); dv.paste(Image.open(os.path.join(B, 'laptop_lit.png')).convert('RGBA').getchannel('A').resize((round(w), round(h)), Image.LANCZOS), (round(x), round(y)))
    al = np.asarray(o.getchannel('A')).astype(float) / 255; yy, xx = np.mgrid[0:1440, 0:1080]; out = np.zeros((1440, 1080))
    for dx, dy, r, q in ((3, 5, 4, .42), (14, 24, 16, .34)):   # contact shadow, then the soft one; they fall only on the laptop
        out = np.maximum(out, q * np.asarray(Image.fromarray((np.roll(al, (dy, dx), (0, 1)) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))) / 255)
    out *= np.asarray(dv) / 255.; sh = np.zeros((1440, 1080, 4), 'uint8'); sh[..., :3] = (10, 18, 38); sh[..., 3] = (out * 255).astype('uint8')
    im = Image.alpha_composite(Image.fromarray(sh), o); im.save(os.path.join(B, 'touch.png')); return o.getchannel('A')
HAND = touch(*D['touch']) if D.get('touch') else None
if HAND: dev += '<img class="abs" src="touch.png" style="left:0;top:0;width:1080px">'
def signs():
    a = Image.open(os.path.join(B, 'laptop_lit.png')).convert('RGBA').getchannel('A').point(lambda q: 255 if q > 20 else 0); out = []
    for q, sx, sy, z in [('>_',70,300,46),('1',120,445,36),('#',52,560,40),(';',66,760,44),('{ }',960,250,44),('0',1010,430,38),('&lt;/&gt;',935,610,42),('$',985,780,40),
                         ('{ }',60,400,42),('0',70,505,38),('$',84,840,40),('1',1000,500,36),('#',985,860,40)]:
        n = 1 if len(q) == 1 else 3 if q == '{ }' or '&' in q else 2; r = [(sx-24-x)/s, (sy-24-y)/s, (sx+n*z*.6+24-x)/s, (sy+z+24-y)/s]
        if r[2] > 0 and r[3] > 0 and r[0] < lw and r[1] < lh and a.crop([int(max(0, r[0])), int(max(0, r[1])), int(min(lw, r[2]))+1, int(min(lh, r[3]))+1]).getbbox(): continue
        if HAND and HAND.crop((int(sx-12), int(sy-12), int(sx+n*z*.6+12), int(sy+z+12))).getbbox(): continue
        out.append(f'<div class="abs sg" style="left:{sx}px;top:{sy}px;font-size:{z}px">{q}</div>')
    return ''.join(out)
MASK = '-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude'

HTML = f'''<!doctype html><html><head><meta charset="utf-8"><style>{FF}
*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:1080px;height:1440px;overflow:hidden}}
body{{--navy:#1A2C50;--deep:#0F1C38;--cyan:#1ABDCC;--mute:#5B6B85;--teal:#0E8C99;position:relative;font-family:Poppins,Cairo,sans-serif;color:var(--navy);text-rendering:geometricPrecision;
 background:linear-gradient(180deg,#DFF3F6 0%,#F4F9FB 38%,#FFFFFF 62%,#FFFFFF 100%)}}
.abs{{position:absolute}}.ar{{font-family:Cairo,Poppins!important;direction:rtl}}svg{{display:block}}.fit{{white-space:nowrap}}
sup{{font:700 .32em/0 Poppins;vertical-align:baseline;position:relative;top:-1.25em;letter-spacing:0;margin:0 -.35em 0 .06em}}
.old{{position:relative;display:inline-block;font-family:Montserrat;font-weight:700;white-space:nowrap}}
.old:after{{content:"";position:absolute;left:-5%;right:-5%;top:50%;height:4px;border-radius:2px;background:#E2231A;transform:rotate(-8deg)}}
.brand{{display:inline-flex;align-items:center;color:#fff;border-radius:8px;flex:none;gap:8px}}
.nm{{right:40px;top:56px;display:flex;justify-content:flex-end;align-items:center;gap:20px}}.line{{font:800 50px/1 Montserrat;letter-spacing:-.02em}}
.big{{left:0;right:0;text-align:center;font:900 330px/1 Montserrat;letter-spacing:{-.06 if len(D['cover']) < 5 else -.04}em;white-space:nowrap}}
.big span{{display:inline-block;padding:0 .05em;background:linear-gradient(180deg,#1ABDCC,#7FDCE4 80%);-webkit-background-clip:text;color:transparent}}
.col{{top:594px;width:290px;text-align:center;display:flex;flex-direction:column;align-items:center}}
.pk{{font:700 35px/1.35 Poppins;letter-spacing:-.03em}}.pk.ar{{letter-spacing:0;font-weight:800}}.gt{{color:var(--teal)}}.gift{{font:800 32px/1.6 Cairo,Poppins;color:var(--teal)}}
.cond{{font:900 44px/1.25 Cairo,Poppins}}.war{{font:800 36px/1.5 Cairo,Poppins;color:var(--teal);text-wrap:balance}}
.one{{left:40px;right:40px;display:flex;justify-content:center;font:900 40px/1.3 Cairo,Poppins}}.pl{{font:600 34px/1.3 Poppins;letter-spacing:-.02em}}.pl em,.o em{{font-style:normal;color:var(--cyan);font-weight:800;margin:0 .1em}}
.k{{left:40px;right:40px;top:{K}px;display:grid;grid-template-columns:350px 300px 350px;text-align:center}}
.k>div{{border-left:2px solid #DCE5EE;height:139px;display:flex;flex-direction:column;align-items:center}}.k>div:first-child{{border:0}}
.v{{font:900 {V}px/1 Montserrat;letter-spacing:-.035em;{VBOX};display:flex;align-items:center;justify-content:center}}.v i{{font:800 {VI}px/1 Montserrat;letter-spacing:0;color:var(--teal);margin-left:5px}}
.s{{font:600 31px/1.2 Poppins;color:var(--mute);margin-top:10px;letter-spacing:-.02em}}
.o{{left:30px;right:30px;top:{O}px;display:flex;justify-content:center}}.o .fit{{font:600 34px/1 Poppins;letter-spacing:-.02em}}
.bar{{left:32px;right:32px;top:{BAR}px;height:{BAR_H}px;border-radius:36px;background:linear-gradient(120deg,#27447A,#1A2C50 50%,#0F1C38);color:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 44px}}
.n{{display:flex;align-items:center}}.n .pr{{font:900 124px/1 Montserrat;letter-spacing:-.02em}}.jd{{padding-left:26px}}.jd i{{display:block;font:800 38px/1 Montserrat;color:var(--cyan)}}
.ph{{display:flex;flex-direction:column;gap:16px;font:700 38px/1 Poppins}}.ph span{{display:flex;gap:14px;align-items:center;white-space:nowrap}}
.offer{{{OFFER}}}.offer.b>span{{display:block}}.offer>span{{background:#E2231A;color:#fff;font:800 34px/1 Cairo,Poppins;padding:11px 28px 15px;border-radius:30px;white-space:nowrap}}
.bar{{box-shadow:0 0 0 1px rgba(26,189,204,.25),0 9px 28px -7px rgba(26,189,204,.6),0 4px 12px rgba(15,28,56,.22)}}.bar>*{{position:relative}}
.bar:before{{content:"";position:absolute;inset:0;border-radius:inherit;background:radial-gradient(420px 150px at 92% 110%,rgba(56,226,242,.30),transparent 70%)}}
.bar:after{{content:"";position:absolute;inset:0;border-radius:inherit;padding:4px;background:linear-gradient(115deg,rgba(255,255,255,.75) 0%,rgba(255,255,255,.12) 20%,rgba(26,189,204,.10) 48%,rgba(56,226,242,.85) 78%,#7DF3FF 92%,#38E2F2 100%);{MASK};filter:drop-shadow(0 0 5px rgba(56,226,242,.9))}}
.glass{{left:32px;right:32px;top:{K-12}px;height:228px;border-radius:32px;background:linear-gradient(180deg,rgba(255,255,255,.75),rgba(240,250,252,.55));box-shadow:0 14px 34px -14px rgba(26,44,80,.22)}}
.glass:after{{content:"";position:absolute;inset:0;border-radius:inherit;padding:2.5px;background:linear-gradient(115deg,#fff 0%,rgba(26,44,80,.10) 25%,rgba(26,44,80,.10) 55%,rgba(26,189,204,.75) 90%,#1ABDCC 100%);{MASK}}}
.sg{{font-family:"JetBrains Mono","DejaVu Sans Mono",monospace;font-weight:600;line-height:1;white-space:pre;color:var(--navy);opacity:.17}}
</style></head><body>
{signs()}<div class="abs big" data-w="{L.get("cover_w", 990)}" data-top="{y:.0f}" data-over="{84 if tall else -18}" data-cap="{200 if tall else 185}"><span>{D["cover"]}</span></div>
<img class="abs" src="logo.png" style="left:40px;top:40px;height:84px"><div class="abs nm b">{line}{badge}</div>{dev}{side}
<div class="abs glass"></div><div class="abs k b">{col(D["big"][0], 308)}{col(D["big"][1], 276)}{col(D["big"][2], 308)}</div>
<div class="abs o b">{fit("", " <em>·</em> ".join(D["more"]), 1016)}</div>
<div class="abs bar"><div class="n b"><div class="fit pr" data-w="380">{D["price"]}</div><div class="jd"><i>JD</i><span class="old" style="font-size:46px;line-height:1;color:#AFC0DA;margin-top:12px;display:block">{D["old"]}</span></div></div>
<div class="ph b"><span>{ic("wa")}{D.get("wa", "0799167971")}</span><span>{ic("phone")}{D.get("tel", "0791851390")}</span></div></div>{offer}
<script>
// text that is wider than its box shrinks to it; then the cover word is sized and centred in the space above the device
window.ready=document.fonts.ready.then(async()=>{{
 await Promise.all(['900 90px Montserrat','800 40px Montserrat','700 40px Montserrat','700 40px Poppins','600 40px Poppins','800 40px Poppins'].map(f=>document.fonts.load(f,'R')).concat(['900 40px Cairo','800 40px Cairo','700 40px Cairo'].map(f=>document.fonts.load(f,'ر'))));
 for(const e of document.querySelectorAll('.fit')){{const w=e.scrollWidth,m=+e.dataset.w,f=parseFloat(getComputedStyle(e).fontSize);if(w>m){{const k=m/w;e.style.fontSize=f*k+'px';e.querySelectorAll('i').forEach(i=>i.style.fontSize=parseFloat(getComputedStyle(i).fontSize)*k+'px')}}}}
 const q=document.querySelector('.offer.b');if(q){{const r=q.getBoundingClientRect(),d=Math.max(0,r.right-1040);q.style.left=parseFloat(getComputedStyle(q).left)-d+'px'}}
 const b=document.querySelector('.big'),t=b.firstChild,cap=+b.dataset.cap,lim=+b.dataset.top+ +b.dataset.over;
 let f=Math.min(330,330*b.dataset.w/t.getBoundingClientRect().width,(lim-cap)/.7);
 b.style.fontSize=f+'px';const free=+b.dataset.top-20-cap-.7*f;b.style.top=(cap+Math.max(0,free/2)-.1455*f)+'px';
 // code signs: never closer than 22px to a word or to each other, at most 4 on each side
 const R=e=>{{const g=document.createRange();g.selectNodeContents(e);return g.getBoundingClientRect()}},no=[...document.querySelectorAll('.b,.big span,.offer')].map(R),k=[0,0];
 for(const e of document.querySelectorAll('.sg')){{const q=R(e),d=q.left>540?1:0;if(k[d]>3||no.some(z=>q.left<z.right+22&&z.left<q.right+22&&q.top<z.bottom+22&&z.top<q.bottom+22))e.remove();else{{k[d]++;no.push(q)}}}}
}});
</script></body></html>'''
open(os.path.join(B, 'ad.html'), 'w', encoding='utf-8').write(HTML)

# ---------- caption: carries what the cover leaves out (all specs, delivery, payment, website, e-mail) ----------
plain = lambda t: re.sub(r'<[^>]+>', '', t)
name = plain(D.get('name') or ' '.join(q for q in [D.get('line', ''), D['cover']] if q))
extra = [q + ' نسخة أصلية' if q in ('Windows 11 Pro', 'Office Pro Plus') else q for q in D.get('perks', [])] + ([D['gift']] if D.get('gift') else [])
C = [f'💻 {name}' if not D.get('emoji') else f'{D["emoji"]} {name}', f'✨ {cond} · {plain(war)}', '', *['▪️ ' + q for q in D.get('specs', [])], '',
     f'💰 السعر: {D["price"]} دينار بدل {D["old"]}']
if D.get('offer'): C.append(f'⏳ {plain(D["offer"])}')
if extra: C.append('🎁 ' + ' + '.join(extra))
C += D.get('caption_extra', ['🚚 توصيل لكل المملكة، والدفع بعد الاستلام والمعاينة'])
C += ['', f'📲 واتساب: {D.get("wa", "0799167971")}', f'📞 اتصال: {D.get("tel", "0791851390")}', '🌐 www.rootjo.com', '✉️ info@rootjo.com', '', ' '.join(['#Root', '#rootcomputers', '#YourTechPartner'] + D.get('tags', []) + ['#عمان', '#الأردن'])]
open(os.path.join(B, 'caption.txt'), 'w', encoding='utf-8').write('\n'.join(C) + '\n')
print('shape', 'tall' if tall else 'wide', f'device {w:.0f}x{h:.0f} at {x:.0f},{y:.0f}')
