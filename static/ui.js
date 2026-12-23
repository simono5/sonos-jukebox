// The bits every page shares: icons, pop-ups, sheets that slide up, and lists that glide into their new order.
const $=s=>document.querySelector(s);
const CALM=matchMedia('(prefers-reduced-motion: reduce)');
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function fmt(s){s=Math.max(0,Math.floor(s||0));return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')}
function buzz(p){try{navigator.vibrate&&navigator.vibrate(p)}catch(e){}}
function toast(m){const t=$('#toast');t.textContent=m;t.classList.add('show');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove('show'),2800)}
async function api(url,body){const r=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
  let d={};try{d=await r.json()}catch(e){d={error:'Something went wrong'}}return d}
const ICONS={search:'<circle cx="11" cy="11" r="7"/><path d="m20.500 20.500-4.400-4.400"/>',list:'<path d="M4 6h11M4 12h11M4 18h7"/><path d="M19 20V9m0 0-3 3m3-3 3 3"/>',
  heart:'<path d="M12 20.300C5.500 15.800 3 12.400 3 8.900A4.900 4.900 0 0 1 12 6.200a4.900 4.900 0 0 1 9 2.700c0 3.500-2.500 6.900-9 11.400z"/>',plus:'<path d="M12 5v14M5 12h14"/>',check:'<path d="m5 12.500 4.500 4.500L19 7.500"/>',
  x:'<path d="M6 6l12 12M18 6 6 18"/>',again:'<path d="M20 11a8 8 0 1 0-1.200 5"/><path d="M20.500 5v6h-6"/>',talk:'<path d="M20 5H4a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3v4l5-4h8a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1z"/>',
  play:'<path class=f d="M7 4.500v15l12.500-7.500z"/>',pause:'<path class=f d="M6.500 5h4v14h-4zM13.500 5h4v14h-4z"/>',next:'<path class=f d="M5 5v14l10-7z"/><path d="M18.500 5v14"/>',prev:'<path class=f d="M19 5v14L9 12z"/><path d="M5.500 5v14"/>',
  back:'<path class=f d="M11.500 5.500v13L3 12zM21 5.500v13L12.500 12z"/>',fwd:'<path class=f d="M12.500 5.500v13L21 12zM3 5.500v13L11.500 12z"/>',vol:'<path class=f d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500z"/><path d="M15.500 9a4.200 4.200 0 0 1 0 6M18 6.500a7.800 7.800 0 0 1 0 11"/>'};
const icon=n=>`<svg class=ic viewBox="0 0 24 24" aria-hidden=true>${ICONS[n]}</svg>`;
document.querySelectorAll('[data-icon]').forEach(e=>e.insertAdjacentHTML('afterbegin',icon(e.dataset.icon)));

/* a cover that won't load becomes a musical note, not a broken picture */
const NOTE='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" fill="#262b38"/><path d="M19 33V15l13-3v18" fill="none" stroke="#8b93a7" stroke-width="2.500"/><circle cx="15.500" cy="33" r="3.500" fill="#8b93a7"/><circle cx="28.500" cy="30" r="3.500" fill="#8b93a7"/></svg>');
addEventListener('error',e=>{const i=e.target;if(i&&i.tagName==='IMG'&&i.src!==NOTE&&i.id!=='snimg')i.src=NOTE},true);
/* a cover as a CSS background. The address is used exactly as it is: encoding it again breaks the ones that come from Sonos */
const backdrop=url=>url?`url("${String(url).replace(/["\\\n]/g,encodeURIComponent)}")`:'';
const cover=(url,more='')=>`<img src="${esc(url||NOTE)}" alt="" ${more}>`;

/* anything marked as a button works from the keyboard too */
document.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key===' ')&&e.target.matches&&e.target.matches('[role=button]')){e.preventDefault();e.target.click()}});

/* redraw a list and let each row glide from where it was to where it is now. Rows are recognised by data-k */
function glide(box,draw){const was=new Map();box.querySelectorAll('[data-k]').forEach(e=>was.set(e.dataset.k,e.getBoundingClientRect().top));draw();
  if(!was.size||CALM.matches&&!document.body.classList.contains('tv')||!box.animate||document.hidden)return;
  box.querySelectorAll('[data-k]').forEach(e=>{const y=was.get(e.dataset.k);
    if(y===undefined){e.animate([{opacity:0,transform:'translateY(14px)'},{opacity:1,transform:'none'}],{duration:380,easing:'ease-out'});return}
    const d=y-e.getBoundingClientRect().top;if(Math.abs(d)>1){e.style.position='relative';e.style.zIndex=d>0?2:1;const a=e.animate([{transform:`translateY(${d}px)`},{transform:'none'}],{duration:620,easing:'cubic-bezier(.22,1,.3,1)'});a.onfinish=()=>{e.style.position=e.style.zIndex=''}}})}
const keyed=list=>{const n={};return list.map(t=>{const u=t.uri||t.name;n[u]=(n[u]||0)+1;return u+'#'+n[u]})};

/* ---------- sheets ---------- */
let sheetOpen=null;
function openSheet(id,onclose){const s=$(id);sheetOpen={s,onclose,back:document.activeElement};s.classList.add('show');document.body.style.overflow='hidden';document.querySelectorAll('#wrap,#dock').forEach(e=>e.inert=true)}
function closeSheet(){if(!sheetOpen)return;const {s,onclose,back}=sheetOpen;sheetOpen=null;s.classList.remove('show');s.firstElementChild.style.transform='';document.body.style.overflow='';
  document.querySelectorAll('#wrap,#dock').forEach(e=>e.inert=false);if(onclose)onclose();if(back&&back.focus&&back.isConnected)back.focus({preventScroll:true})}
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeSheet()});
document.querySelectorAll('.sheet').forEach(s=>{const box=s.firstElementChild;let y0=null,dy=0;
  s.addEventListener('click',e=>{if(e.target===s)closeSheet()});
  // pull it down by the handle to put it away
  box.addEventListener('touchstart',e=>{y0=box.scrollTop<=0&&!e.target.closest('input,textarea,.chips,.gsteps')?e.touches[0].clientY:null;dy=0},{passive:true});
  box.addEventListener('touchmove',e=>{if(y0===null)return;dy=Math.max(0,e.touches[0].clientY-y0);if(dy>6&&box.scrollTop<=0){box.style.transition='none';box.style.transform=`translateY(${dy}px)`}},{passive:true});
  box.addEventListener('touchend',()=>{if(y0===null)return;box.style.transition='';if(dy>110)closeSheet();else box.style.transform='';y0=null})});
