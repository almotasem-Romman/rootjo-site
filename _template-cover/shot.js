// node shot.js [folder ...]: renders ad.html to out/ad.png (1080x1440) and checks it. Exit code 1 and "FAIL" when something is wrong.
const {chromium}=require('playwright-core'),fs=require('fs'),path=require('path');
function chrome(){if(process.env.CHROME)return process.env.CHROME;const r='/opt/pw-browsers';if(!fs.existsSync(r))return undefined;
 for(const d of fs.readdirSync(r).filter(n=>n.startsWith('chromium-')).sort().reverse())for(const s of['chrome-linux64','chrome-linux']){const p=path.join(r,d,s,'chrome');if(fs.existsSync(p))return p}}
(async()=>{const b=await chromium.launch({executablePath:chrome(),args:['--font-render-hinting=none','--no-sandbox','--allow-file-access-from-files']});
await Promise.all((process.argv.slice(2).length?process.argv.slice(2):[__dirname]).map(async f=>{f=path.resolve(f);const p=await b.newPage({viewport:{width:1080,height:1440}});
 await p.goto('file://'+f+'/ad.html');await p.evaluate(()=>window.ready);
 const r=await p.evaluate(()=>{const o=[];let min=999;
  for(const x of['700 40px Poppins','900 40px Montserrat','800 40px Cairo'])if(!document.fonts.check(x,x.includes('Cairo')?'ر':'R'))o.push('font missing '+x);
  for(const i of document.images)if(!i.naturalWidth)o.push('image missing '+i.src);
  const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){if(!n.data.trim()||n.parentElement.closest('script,sup,.brand,.sg'))continue;
   const s=parseFloat(getComputedStyle(n.parentElement).fontSize),g=document.createRange();g.selectNodeContents(n);const q=g.getBoundingClientRect();min=Math.min(min,s);
   if(s<26)o.push('text under 26px ('+s.toFixed(1)+'): '+n.data);if(q.left<24||q.right>1056)o.push('near the edge: '+n.data)}
  const B=[...document.querySelectorAll('.b')].flatMap(e=>{const g=document.createRange();g.selectNodeContents(e);return[[e.className,g.getBoundingClientRect()]]});
  B.forEach(([a,q],i)=>B.slice(i+1).forEach(([c,z])=>{const X=Math.min(q.right,z.right)-Math.max(q.left,z.left),Y=Math.min(q.bottom,z.bottom)-Math.max(q.top,z.top);if(X>2&&Y>8)o.push('overlap: '+a+' / '+c+' '+Math.round(Y)+'px')}));
  return{o,min,cover:parseFloat(getComputedStyle(document.querySelector('.big')).fontSize)}});
 fs.mkdirSync(f+'/out',{recursive:true});await p.screenshot({path:f+'/out/ad.png'});if(r.o.length)process.exitCode=1;
 console.log(path.basename(f),r.o.length?'FAIL '+r.o.join(' | '):'ok','min',r.min.toFixed(1),'cover',r.cover.toFixed(0))}));await b.close()})();
