(()=>{const LS=['zh-Hans','zh-Hant','vi','th','tr','id','ru','ja'],H=document.documentElement,done=()=>H.classList.remove('i18n');let l=null;try{const q=new URLSearchParams(location.search).get('lang');if(q==='en')localStorage.removeItem('kbd-lang');else if(LS.includes(q))localStorage.setItem('kbd-lang',q);l=localStorage.getItem('kbd-lang')}catch(e){}
if(!LS.includes(l)){done();return}
document.querySelectorAll('.lgs select').forEach(s=>s.value=l);
const N=s=>s.replace(/\s+/g,' ').trim(),SK='script,style,svg,.lgs,noscript',
blk=e=>{for(const c of e.children){if(c.tagName==='BR'||c instanceof SVGElement)continue;const d=getComputedStyle(c).display;if(d!=='inline'&&d!=='inline-block')return true;if(blk(c))return true}return false};
fetch('/assets/i18n/'+l+'.json').then(r=>r.json()).then(({d:D,c:C,t:T})=>{
const tx=n=>{const v=n.data.trim();if(!v)return;const r=D[v]??C[v];if(r!=null)n.data=n.data.replace(v,r)},
leaf=e=>{for(const n of e.childNodes){if(n.nodeType===3)tx(n);else if(n.nodeType===1&&!n.matches(SK)&&!n.matches('.bl b'))walk(n)}},
walk=e=>{if(e.matches(SK))return;if(!blk(e)){const k=N(e.innerHTML);if(D[k]!=null){e.innerHTML=D[k];return}}leaf(e)};
walk(document.body);
document.querySelectorAll('svg text').forEach(e=>{if(e.closest('svg[aria-label^="Map of the"]'))return;const k=N(e.textContent);if(D[k]!=null&&!e.children.length)e.textContent=D[k];else e.childNodes.forEach(n=>n.nodeType===3&&tx(n))});
['placeholder','aria-label','title','alt'].forEach(a=>document.querySelectorAll('['+a+']').forEach(e=>{if(e.closest('.lgs'))return;const r=D[N(e.getAttribute(a))];if(r!=null)e.setAttribute(a,r)}));
const t=D[N(document.title)];if(t)document.title=t;const m=document.querySelector('meta[name=description]');if(m&&D[N(m.content)])m.content=D[N(m.content)];
H.lang=l;document.querySelectorAll('img[data-limg]').forEach(i=>{i.src=i.dataset.limg.replace('{l}',l);if(i.parentElement.tagName==='A')i.parentElement.href=i.src});
document.querySelectorAll('a[href*="/catalog/"]').forEach(a=>{const u=new URL(a.href,location.href);if(!u.searchParams.has('lang')){u.searchParams.set('lang',l);a.href=u.href}});
const bn=e=>{const x=/^(\d+) buyer companies(?: interested in (.+))?$/.exec(e.textContent);if(x)e.textContent=x[2]?T.bci.replace('{n}',x[1]).replace('{i}',x[2]):T.bc.replace('{n}',x[1])},
rs=e=>{const r=D[N(e.textContent)];if(r!=null)e.textContent=r};
[['.bn',bn],['.iqf .rs',rs]].forEach(([q,f])=>document.querySelectorAll(q).forEach(e=>{f(e);new MutationObserver(()=>f(e)).observe(e,{childList:true,characterData:true,subtree:true})}));
done();dispatchEvent(new Event('resize'))}).catch(done)})()
