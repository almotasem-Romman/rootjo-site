"""Stage a finished ad: ads-tools copy, WhatsApp story image, draft post. usage: social.py <slug> <FileName> [date]"""
import sys,os,shutil,json,glob,subprocess
from PIL import Image
slug,name=sys.argv[1:3];date=sys.argv[3]
b=f'/home/claude/ads-out/c_{slug}';a=f'/home/claude/ads-tools/ads/{slug}';os.makedirs(a,exist_ok=True)
cap=open((glob.glob(b+'/caption.txt')+glob.glob(b+'/out/caption.txt'))[0],encoding='utf-8').read().strip().replace('www.rootjo.com',f'rootjo.com/p/{slug}')
shutil.copy(b+'/out/ad.png',f'{a}/Root-{name}-1080x1440.png');[shutil.copy(f'{b}/{f}',a) for f in('data.json','cut.png')];open(a+'/caption.txt','w',encoding='utf-8').write(cap+'\n')
im=Image.open(b+'/out/ad.png').convert('RGB');top='rgb%s'%(im.getpixel((540,2)),);bot='rgb%s'%(im.getpixel((540,1436)),)
h=f'''<meta charset=utf-8><link rel=stylesheet href="file:///home/claude/ads-tools/node_modules/@fontsource/cairo/900.css"><link rel=stylesheet href="file:///home/claude/ads-tools/node_modules/@fontsource/montserrat/800.css"><style>*{{margin:0}}body{{width:1080px;height:1920px;background:linear-gradient({top} 0,{top} 220px,{bot} 1600px);position:relative;text-align:center}}img{{position:absolute;left:0;top:200px}}div{{position:absolute;left:0;right:0;top:1660px;color:#1A2C50;font:900 52px/1.3 Cairo}}b{{display:block;font:800 60px/1.3 Montserrat;color:#0c97a6;direction:ltr}}</style><img src="file://{b}/out/ad.png"><div dir=rtl>التفاصيل والطلب على<b>rootjo.com</b></div>'''
open(b+'/story.html','w').write(h)
open(b+'/story.mjs','w').write(f"import {{chromium}} from '/opt/npm-tools/node_modules/playwright/index.mjs';const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1080,height:1920}}}});await p.goto('file://{b}/story.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({{path:'{a}/Root-{name}-Story-1080x1920.png'}});await b.close()")
subprocess.run(['node',b+'/story.mjs'],check=True)
d=f'/home/claude/social/posts/{date}-{slug}';os.makedirs(d,exist_ok=True);im.save(d+'/image.jpg',quality=95,subsampling=0)
Image.open(f'{a}/Root-{name}-Story-1080x1920.png').convert('RGB').save(d+'/story.jpg',quality=95,subsampling=0)
json.dump(dict(status='draft',caption=cap,image='image.jpg',targets=['instagram','facebook','instagram_story','facebook_story']),open(d+'/post.json','w',encoding='utf-8'),ensure_ascii=False,indent=1);print(cap)
