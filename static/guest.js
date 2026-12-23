// The page guests use on their phones: search, up next, recap, and comments for the TV.
let myName=OPT.name||'',Q=null,view='s',tid=0,pendingAdd=null;
const T={};                 // the songs behind the buttons on the page
const added=new Map();      // uri -> when, so a song can be added again once it's been played
const nth=n=>n+(n%100>10&&n%100<14?'th':['th','st','nd','rd'][n%10]||'th');
/* "Wonderwall - Remastered" reads better as Wonderwall, with the rest small */
function title(s){const m=/^(.+?)\s+-\s+(.+)$/.exec(s||'');return !m?esc(s):/remaster/i.test(m[2])?esc(m[1]):`${esc(m[1])} <small>${esc(m[2])}</small>`}
function wait(s){if(s==null)return '';const m=Math.round(s/60);return m<1?'now':m<60?m+'m':Math.floor(m/60)+'h'+(m%60?' '+m%60:'')}
function waitWords(s){if(s==null)return '';const m=Math.round(s/60);return m<1?'any moment now':m===1?'in about a minute':m<60?`in about ${m} minutes`:`in about ${Math.floor(m/60)}h ${m%60}m`}

/* ---------- name ---------- */
function renderHello(){const h=$('#hello');if(h)h.innerHTML=myName?`<i>${esc([...myName][0].toUpperCase())}</i><span>${esc(myName)}</span>`:'<span>Add your name</span>'}
function askName(cb){pendingAdd=typeof cb==='function'?cb:null;$('#nameinput').value=myName;openSheet('#sheet',()=>{pendingAdd=null});setTimeout(()=>$('#nameinput').focus(),60)}
async function saveName(n){const f=pendingAdd;let d;try{d=await api('/api/name',{name:n})}catch(e){toast("Couldn't reach the jukebox. Try again.");return}
  myName=d.name||'';closeSheet();renderHello();if(f)f()}
$('#nameform').onsubmit=e=>{e.preventDefault();saveName($('#nameinput').value.trim())};

/* ---------- is it already playing or queued? ---------- */
/* The same song can be on Spotify several times, so compare names too */
function plain(s){return String(s||'').toLowerCase().replace(/[(\[][^)\]]*\b(feat|ft|with|remaster(ed)?)\b[^)\]]*[)\]]/g,'').replace(/[(\[](from|single version|radio edit|original mix)\b[^)\]]*[)\]]/g,'').replace(/\s+-\s+[^-]*\bremaster(ed)?\b.*$/,'').replace(/\s+-\s+(from\b|single version|radio edit|original mix).*$/,'').replace(/[^\p{L}\p{N}_]/gu,'')}
function names(s){return String(s||'').toLowerCase().split(/,|&|\bfeat\b|\bfeaturing\b/).map(x=>x.replace(/[^\p{L}\p{N}_]/gu,''))}
function same(a,b){if(a.uri&&a.uri===b.uri)return true;const p=plain(a.name);if(!p||p!==plain(b.name||b.title))return false;
  const x=names(a.artists),y=names(b.artists||b.artist);return !!(x[0]&&y[0]&&(x.includes(y[0])||y.includes(x[0])))}
function queued(t){if(!Q||Q.error)return '';
  if(Q.party){if(Q.now&&Q.now.title&&same(t,Q.now))return 'Playing';return Q.upcoming.some(u=>same(t,u))?'Queued ✓':''}
  return (Q.tracks||[]).some(u=>same(t,u))?'Queued ✓':''}

/* ---------- rows and buttons ---------- */
function addBtn(t){const id=++tid;T[id]=t;return `<span class=ab data-id=${id}>${btnFor(id)}</span>`}
function btnFor(id){const t=T[id],on=queued(t),tile=t.tile,small=(text,ic)=>`<button class="added small" disabled${tile?` aria-label="${esc(t.name)}: ${text}"`:''}>${tile?icon(ic):text}</button>`;
  if(on&&on!=='Playing'&&Q.party){const u=Q.upcoming.find(u=>same(t,u));if(u&&u.uri)return bumpBtn(u)}
  if(on&&OPT.noRepeats)return small(on,'check');
  if(OPT.noExplicit&&t.explicit)return '<button class="ghost small" disabled>Explicit</button>';
  if(Date.now()-(added.get(t.uri)||0)<15000)return small('Added ✓','check');
  return `<button class="small${t.again?' again':''}" onclick="add(${id},this)" aria-label="${t.again?'Play again:':'Add'} ${esc(t.name)}">${idle(t)}</button>`}
const idle=t=>t.tile?icon('plus'):t.again?icon('again')+'Again':'Add';
function row(t,opts={}){
  const left=opts.num?`<div class=num>${t.number||''}</div>`:cover(t.image,'loading=lazy');
  const sub=opts.num?t.artists:(t.artists+(t.album?' · '+t.album:''));
  return `<div class=track>${left}<div class=meta><div class=t>${title(t.name)}${t.explicit?' <small class=exp title=Explicit>E</small>':''}</div><div class=a>${esc(sub)}</div></div>${addBtn(t)}</div>`}
function albumTile(a){return `<button class=album onclick="openAlbum('${esc(a.id)}')">${cover(a.image,'loading=lazy')}<span class=t>${esc(a.name)}</span><span class=a>${esc(a.year)}</span></button>`}
function skeleton(n){return '<div class=card aria-hidden=true>'+'<div class=skel></div>'.repeat(n)+'</div>'}
/* votes that move a song up the queue */
function bumpBtn(t){const id=++tid;T[id]=t;
  return `<button class="bump${t.voted?' on':''}" onclick="event.stopPropagation();vote(${id},this)" aria-pressed="${!!t.voted}" aria-label="${t.voted?'Take back your vote for':'Vote to bump'} ${esc(t.name)}"><span>👍${t.votes?`<b>${t.votes}</b>`:''}</span><em>${t.voted?'Bumped':'Bump'}</em></button>`}

/* ---------- playing soon, and buttons that keep up with the queue ---------- */
let soonSig;
function renderSoon(){const el=$('#soon');if(!Q||Q.error)return;
  const list=Q.party?Q.upcoming.slice(0,8):(Q.tracks||[]).slice(-8).reverse();
  const all=Q.party?Q.upcoming.concat(Q.now||[]):Q.tracks||[];
  const sig=JSON.stringify([Q.party,all.map(t=>[t.uri,t.votes,t.voted]),list.map(t=>t.by),Q.upcoming_total]);if(sig===soonSig)return;soonSig=sig;
  const x=el.querySelector('.soon'),left=x?x.scrollLeft:0;
  el.innerHTML=list.length?`<div class=soonhead><h2>${Q.party?'Playing soon':'Already on the playlist'}</h2><button class=link onclick="show('p')">See all</button></div>
   <div class=soon>${list.map((t,i)=>`<div class=s><div class=go role=button tabindex=0 onclick="show('p')">${cover(t.image)}<div class=meta><div class=t>${title(t.name)}</div><div class=a>${esc(t.artists)}</div><div class=w>${Q.party&&i===0?'<b>Next</b>':''}${Q.party&&i===0&&t.by?' · ':''}${t.by?'<span class=by>'+esc(t.by)+'</span>':''}</div></div></div>${Q.party?bumpBtn(t):''}</div>`).join('')}</div>`:'';
  if(left)el.querySelector('.soon').scrollLeft=left;refreshButtons()}
function refreshButtons(){document.querySelectorAll('.ab').forEach(s=>{const b=s.firstElementChild;if(b&&!b.classList.contains('busy')){const h=btnFor(+s.dataset.id);if(s.innerHTML!==h)s.innerHTML=h}})}

/* ---------- before anyone's searched: songs that went down well here ---------- */
let loved=null;
async function loadLoved(){try{const d=await api('/api/loved');if(d.songs){loved=d;if(!$('#q').value.trim())renderHome()}}catch(e){}}
function renderHome(){const L=loved&&loved.songs||[];
  $('#results').innerHTML=L.length?`<h2>${loved.loved?'❤️ Loved at your parties':'Played here before'}</h2><div class=tiles>${L.map(t=>`<div class=tile><div class=pic>${cover(t.image,'loading=lazy')}${addBtn(Object.assign({tile:true},t))}</div><div class=t>${title(t.name)}</div><div class=a>${esc(t.artists)}</div></div>`).join('')}</div>`
   :loved?'<div class=empty><span class=big>🎶</span>Search for a song, tap <b>Add</b>, and it’s in the queue.</div>':''}

/* ---------- ask Claude ---------- */
const IDEAS=['80s songs everyone can sing','Christmas party classics','Fill the dance floor','90s guilty pleasures','Chilled songs for later on'];
function renderAsk(q){const el=$('#ask');if(!OPT.claude)return;
  el.innerHTML=q?`<button class="ghost askbtn" onclick="askClaude(this.dataset.q)" data-q="${esc(q)}">✨ Ask Claude for ideas: “${esc(q)}”</button>`
   :`<div class=chips>${(Theme.ideas()||IDEAS).map(i=>`<button class="ghost small" onclick="askClaude(this.textContent.slice(2).trim())">✨ ${i}</button>`).join('')}</div>`}
addEventListener('themechange',()=>{if(!$('#q').value.trim())renderAsk('')});
async function askClaude(q){clearTimeout(typing);const my=++searchSeq;searching(true);$('#q').value=q;$('#q').blur();
  $('#ask').innerHTML='<p class="sub thinking">✨ Claude is thinking of songs…</p>';$('#results').innerHTML=skeleton(6);
  let d;try{d=await api('/api/ask',{q})}catch(e){d={error:LOST}}if(my!==searchSeq)return;
  $('#ask').innerHTML=`<button class="ghost askbtn" onclick="search($('#q').value.trim())">Normal search for “${esc(q)}”</button>`;
  if(d.error){$('#results').innerHTML=sorry(d.error);return}
  $('#results').innerHTML=`<h2>✨ Claude's ideas</h2>${d.songs.length?`<div class=card>${d.songs.map(t=>row(t)).join('')}</div>`:'<div class=empty>No ideas for that one. Try describing a mood, an era or an artist.</div>'}`}

/* ---------- search ---------- */
const LOST="Can't reach the jukebox. Check you're on the Wi-Fi, then try again.",sorry=m=>`<div class="card pad">${esc(m)}</div>`;
let lastSearch=null,songState=null,searchSeq=0,typing;
/* while searching, everything above the search box gets out of the way */
function searching(on){if(document.body.classList.contains('searching')===on)return;document.body.classList.toggle('searching',on);scrollTo(0,0)}
function leaveSearch(){clearTimeout(typing);searchSeq++;$('#q').value='';$('#q').blur();lastSearch=null;searching(false);renderAsk('');renderHome()}
function renderSearch(d){
  let h=d.note?`<p class=sub>${esc(d.note)}</p>`:'';
  if(d.artist)h+=`<div class=artist>${cover(d.artist.image)}<div><div class=n>${esc(d.artist.name)}</div><small>Artist</small></div></div>`;
  if(d.popular.length)h+=`<h2>${d.artist?'Popular':'Best matches'}</h2><div class=card>${d.popular.map(t=>row(t)).join('')}</div>`;
  for(const [k,name] of [['albums','Albums'],['compilations','Compilations'],['singles','Singles &amp; EPs']])if((d[k]||[]).length)h+=`<h2>${name}</h2><div class=albums>${d[k].map(albumTile).join('')}</div>`;
  if(d.songs.length)h+=`<h2>${d.popular.length?'More songs':'Songs'}</h2><div class=card id=songs>${d.songs.map(t=>row(t)).join('')}</div>`;
  else if(!d.popular.length)h+=`<div class=empty><span class=big>🤷</span>Nothing found for “${esc(songState.q)}”.<br>Check the spelling, or try the artist's name.</div>`;
  if(d.next_offset&&d.songs.length)h+='<button class="ghost more" id=morebtn onclick="moreSongs()">Show more songs</button>';
  $('#results').innerHTML=h}
async function search(q){const my=++searchSeq;searching(true);renderAsk(q);$('#results').innerHTML=skeleton(6);
  let d;try{d=await api('/api/search?q='+encodeURIComponent(q))}catch(e){d={error:LOST}}
  if(my!==searchSeq)return;  // a newer search has started
  if(d.error){$('#results').innerHTML=sorry(d.error);return}
  lastSearch=d;songState={q,offset:d.next_offset};renderSearch(d)}
async function moreSongs(){const b=$('#morebtn');b.disabled=true;b.textContent='Loading…';
  let d;try{d=await api(`/api/more-songs?q=${encodeURIComponent(songState.q)}&offset=${songState.offset}`)}catch(e){d={next_offset:songState.offset,songs:null}}
  if(d.songs&&d.songs.length){const have=new Set(lastSearch.songs.map(t=>t.uri)),fresh=d.songs.filter(t=>!have.has(t.uri));
    lastSearch.songs.push(...fresh);$('#songs').insertAdjacentHTML('beforeend',fresh.map(t=>row(t)).join(''))}
  if(d.next_offset&&(!d.songs||d.songs.length)){songState.offset=d.next_offset;b.disabled=false;b.textContent=d.songs?'Show more songs':'Try again'}else b.remove()}
async function openAlbum(id){const y=scrollY,my=++searchSeq;$('#results').innerHTML=skeleton(8);
  let d;try{d=await api('/api/album/'+id)}catch(e){d={error:LOST}}if(my!==searchSeq)return;
  const back=`<button class=back onclick="backToSearch(${y})">← Back to results</button>`;
  if(d.error){$('#results').innerHTML=back+sorry(d.error);return}
  const a=d.album;$('#results').innerHTML=`${back}<div class=albhead>${cover(a.image)}<div><div class=n>${esc(a.name)}</div><small>${esc(a.artists)} · ${esc(a.year)} · ${d.tracks.length} songs</small></div></div>
   <div class=card>${d.tracks.map(t=>row(t,{num:true})).join('')}</div>`;scrollTo(0,0)}
function backToSearch(y){if(lastSearch){renderSearch(lastSearch);scrollTo(0,y||0)}}
$('#f').onsubmit=e=>{e.preventDefault();clearTimeout(typing);const q=$('#q').value.trim();if(q){$('#q').blur();search(q)}};
$('#q').addEventListener('focus',()=>searching(true));
// left empty: go back to normal, but only once whatever was tapped has had its tap
$('#q').addEventListener('blur',()=>setTimeout(()=>{if(!$('#q').value.trim()&&document.activeElement!==$('#q'))searching(false)},250));
$('#q').addEventListener('input',e=>{clearTimeout(typing);const q=e.target.value.trim();
  if(!q){searchSeq++;lastSearch=null;renderAsk('');renderHome();return}
  if(q.length>=3)typing=setTimeout(()=>search(q),700)});

/* ---------- add / remove / vote ---------- */
async function add(id,b){const t=T[id];b.disabled=true;b.classList.add('busy');b.innerHTML='<i class=spin></i>';
  let d;try{d=await api('/api/add',{uri:t.uri,name:t.name,artists:t.artists,image:t.image,explicit:t.explicit})}catch(e){d={error:LOST}}
  b.classList.remove('busy');
  if(d.ok){Theme.burst(b);added.set(t.uri,Date.now());b.className='added small';b.innerHTML=t.tile?icon('check'):'Added ✓';snack(t,d.warning);buzz(30)}
  else{b.disabled=false;b.innerHTML=idle(t);toast(d.error||'Something went wrong')}
  loadQueue()}
async function removeMine(id,b){const t=T[id];if(!confirm('Remove “'+t.name+'”?'))return;b.disabled=true;
  let d;try{d=await api('/api/remove',{uri:t.uri})}catch(e){d={error:LOST}}
  if(d.ok){added.delete(t.uri);toast('Removed '+t.name);loadQueue()}else{b.disabled=false;toast(d.error||'Something went wrong')}}
async function vote(id,b){const t=T[id];b.disabled=true;b.classList.toggle('on',!t.voted);
  let d;try{d=await api('/api/vote',{uri:t.uri})}catch(e){d={error:LOST}}
  if(d.ok){toast(!d.voted?'Vote taken back':d.place===1?'👍 '+(d.moved?'Bumped! It’s next':'It’s already next, and now it’s harder to beat'):d.moved?'🚀 Bumped up to '+nth(d.place)+' in the queue':'👍 Voted! A few more and it’ll move up');
    if(d.voted){Theme.burst(b);buzz(d.moved?[20,40,20]:20)}}
  else{toast(d.error||'Something went wrong');b.disabled=false;b.classList.toggle('on',!!t.voted)}
  loadQueue()}

/* ---------- comments for the TV ---------- */
let msgSong=null,msgBub=null;
const QUICK=['🎂 Happy birthday!','❤️ This one’s for you','💃 Everybody up!','🥂 Cheers, everyone!','🎤 Sing it loud!'];
const canMsg=t=>OPT.comments&&t&&t.uri&&(t.mine||OPT.admin);
function quote(t){return t.msg?`<div class=dmsg>${esc(t.msg)}${t.msg_by?` <b>${esc(t.msg_by)}</b>`:''}</div>`:''}
function openMsg(t){if(!t)return;closeSheet();msgSong=t;hideSnack();const now=Q&&Q.now&&Q.now.uri===t.uri,g=Theme.greet&&Theme.greet();
  $('#mfor').innerHTML=`It bounces around the TV ${now?'while':'when'} <b>${esc(t.name||t.title)}</b> ${now?'is on':'plays'}.`;
  $('#mchips').innerHTML=(g?[g]:[]).concat(QUICK).map(q=>`<button type=button class="ghost small">${esc(q)}</button>`).join('');
  $('#mbg').style.backgroundImage=$('#mart').style.backgroundImage=backdrop(t.image);
  $('#mtext').value=t.msg||'';$('#mname').value=myName;$('#mdel').style.display=t.msg?'':'none';
  openSheet('#msheet',()=>{if(msgBub){msgBub.stop();msgBub=null}msgSong=null});drawMsg();
  setTimeout(()=>{if(msgSong!==t)return;if(msgBub)msgBub.stop();msgBub=new Bubble($('#mtv'),{still:CALM.matches,art:t.image});drawMsg();msgBub.start();if(msgBub.o.still)msgBub.centre()},260);
  if(matchMedia('(hover:hover)').matches)setTimeout(()=>$('#mtext').focus(),60)}
function drawMsg(){const v=$('#mtext').value.trim(),left=80-[...$('#mtext').value].length;
  if(msgBub)msgBub.set(v||'Your comment here',$('#mname').value.trim());
  $('#mleft').textContent=left<=25?left:'';$('#msend').textContent=msgSong&&msgSong.msg?'Update comment':'Send to the big screen';$('#msend').disabled=!v}
const closeMsg=()=>closeSheet();
async function saveMsg(v){if(!msgSong)return;const b=$('#msend');b.disabled=true;b.textContent=v?'Sending…':'Removing…';
  let d;try{d=await api('/api/dedicate',{uri:msgSong.uri,name:msgSong.name||msgSong.title,artists:msgSong.artists||msgSong.artist,msg:v,from:$('#mname').value.trim()})}catch(e){d={error:"Couldn't reach the jukebox. Your comment is still here, so try again."}}
  if(!d.ok){toast(d.error||'Something went wrong');drawMsg();return}
  myName=d.name||'';renderHello();closeSheet();if(v)buzz([20,40,20]);
  toast(!v?'Comment removed':d.playing?'📺 Look at the TV!':'📺 It’ll be on the TV when your song plays');loadQueue()}
$('#mform').onsubmit=e=>{e.preventDefault();const v=$('#mtext').value.trim();if(v)saveMsg(v)};
$('#mtext').addEventListener('input',drawMsg);$('#mname').addEventListener('input',drawMsg);
$('#mtext').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();$('#mform').requestSubmit()}});
$('#mchips').onclick=e=>{const b=e.target.closest('button');if(!b)return;$('#mtext').value=b.textContent;drawMsg();b.classList.add('picked');setTimeout(()=>b.classList.remove('picked'),350)};
// keep sheets above the phone's keyboard
if(window.visualViewport){const vv=visualViewport,fit=()=>{const k=Math.max(0,innerHeight-vv.height-vv.offsetTop);document.querySelectorAll('.sheet').forEach(s=>{s.style.paddingBottom=k+'px';s.classList.toggle('typing',k>120)});document.body.classList.toggle('keys',k>120)};vv.addEventListener('resize',fit);vv.addEventListener('scroll',fit)}
/* after adding a song: a gentle offer that goes away by itself */
let snackT;
function snack(t,warning){const s=$('#snack'),offer=OPT.comments&&Q&&Q.party;
  $('#snimg').src=t.image||NOTE;$('#sntitle').innerHTML=title(t.name);$('#snsub').textContent=warning||'In the queue ✓';
  $('#snbtn').style.display=offer?'':'none';$('#snbtn').onclick=()=>openMsg(Object.assign({},t,{mine:true}));
  s.classList.toggle('wrap2',!!warning);s.classList.add('show');clearTimeout(snackT);snackT=setTimeout(hideSnack,offer?10000:warning?6000:3000);s.style.setProperty('--ms',offer?'10s':warning?'6s':'3s');const b=$('#sntime');b.style.animation='none';void b.offsetWidth;b.style.animation=''}
function hideSnack(){clearTimeout(snackT);$('#snack').classList.remove('show')}
{ // touching it or tabbing to it stops the clock
  const s=$('#snack'),hold=()=>{clearTimeout(snackT);s.classList.add('held')},go=()=>{s.classList.remove('held');clearTimeout(snackT);snackT=setTimeout(hideSnack,4000)};
  s.addEventListener('pointerdown',hold);s.addEventListener('pointerup',go);s.addEventListener('mouseenter',hold);s.addEventListener('mouseleave',go);$('#snbtn').addEventListener('focus',hold);$('#snbtn').addEventListener('blur',go)}

/* ---------- now playing ---------- */
let npBase=null,npSig;
function renderNow(){renderAdmin();const el=$('#np'),n=Q&&Q.party&&Q.now&&Q.now.title?Q.now:null;
  if(!n){el.innerHTML='';npSig=null;npBase=null;$('#mini').innerHTML='';dock();return}
  npBase={pos:n.position,dur:n.duration,at:Date.now(),playing:n.playing};
  const sig=JSON.stringify([n.title,n.artist,n.image,n.by,n.msg,n.msg_by,canMsg(n)]);
  if(sig!==npSig){npSig=sig;  // only redrawn when the song or its comment changes, so nothing flickers
    el.innerHTML=`<div class=np><div class=bg style="background-image:url('${esc(n.image)}')"></div>
     <div class=nprow>${cover(n.image)}<div class=meta><div class=lbl><span class=eq><b></b><b></b><b></b></span><span id=npstate></span></div>
     <div class=t>${title(n.title)}</div><div class=a>${esc(n.artist)}</div>${n.by?`<div class=a>added by <span class=by>${esc(n.by)}</span></div>`:''}</div></div>
     ${n.msg||canMsg(n)?`<div class=npmsg>${quote(n)}${canMsg(n)?`<button class=ded onclick="openMsg(Object.assign({},Q.now,{name:Q.now.title,artists:Q.now.artist}))">💬 ${n.msg?'Edit comment':'Leave a comment'}</button>`:''}</div>`:''}
     <div class=bar><i id=npbar></i></div>
     <div class=fun>${OPT.emoji.map(e=>`<button data-e="${e}" onclick="react(this)" aria-label="Send ${e} to the TV"><span>${e}</span><b></b></button>`).join('')}</div></div>
     <button class="ghost skip" id=skipbtn onclick="skipVote()"></button>`;
    $('#mini').innerHTML=`${cover(n.image)}<span class=meta><span class=t>${title(n.title)}</span><span class=a>${esc(n.artist)}</span></span><span class=eq><b></b><b></b><b></b></span><i id=minibar></i>`}
  document.querySelectorAll('.np,#mini').forEach(e=>e.classList.toggle('paused',!n.playing));$('#npstate').textContent=n.playing?'Now playing':'Paused';
  el.querySelectorAll('.fun button').forEach(b=>count(b,(n.emoji||{})[b.dataset.e]||0));
  const s=OPT.admin?null:Q.skip,b=$('#skipbtn');  // the host has a proper Next button
  b.style.display=s?'':'none';if(s){b.innerHTML=`${icon('next')}<span>${s.mine?'You voted to skip':'Vote to skip'}</span><b>${s.have} of ${s.need}</b>`;b.classList.toggle('on',s.mine)}
  dock();tick()}
function count(b,n){b.dataset.n=n;b.lastElementChild.textContent=n||''}
function tick(){if(!npBase||!npBase.dur)return;const p=Math.min(1,(npBase.pos+(npBase.playing?(Date.now()-npBase.at)/1000:0))/npBase.dur);
  for(const id of ['#npbar','#minibar']){const b=$(id);if(b)b.style.transform=`scaleX(${p.toFixed(4)})`}}
setInterval(()=>{if(!document.hidden)tick()},1000);
let reactT=0;
function react(b){const e=b.dataset.e,f=document.createElement('div'),r=b.getBoundingClientRect();
  f.className='float';f.textContent=e;f.style.left=r.left+r.width/2-14+'px';f.style.top=r.top-6+'px';f.style.setProperty('--dx',Math.random()*50-25+'px');document.body.appendChild(f);setTimeout(()=>f.remove(),1300);
  buzz(12);count(b,+b.dataset.n+1);api('/api/react',{e}).then(d=>{if(d.error){count(b,Math.max(0,+b.dataset.n-1));if(Date.now()-reactT>3000){reactT=Date.now();toast(d.error)}}}).catch(()=>{})}
async function skipVote(){const b=$('#skipbtn');b.disabled=true;let d;try{d=await api('/api/skip',{uri:Q.now.uri})}catch(e){d={error:LOST}}b.disabled=false;
  if(d.error)toast(d.error);else if(d.skipped)toast('⏭ Skipped!');else{Q.skip=d.skip;renderNow()}setTimeout(loadQueue,d.skipped?900:0)}

/* the little player in the bottom bar: there whenever the big one has scrolled away */
let npSeen=true;
function dock(){$('#dock').classList.toggle('hasmini',!!npBase&&!npSeen)}
if('IntersectionObserver' in window)new IntersectionObserver(e=>{npSeen=e[0].isIntersecting;dock()},{rootMargin:'-60px 0px 0px'}).observe($('#np'));
function toNow(){if(view!=='s')show('s');if(document.body.classList.contains('searching'))leaveSearch();scrollTo({top:0,behavior:CALM.matches?'auto':'smooth'})}

/* ---------- controls for the host ---------- */
const fill=r=>r.style.setProperty('--v',r.value+'%');
function renderAdmin(){const a=$('#adminbar');if(!a)return;
  if(!Q||!Q.party||!Q.now){a.style.display='none';return}a.style.display='';
  const k=Q.now.playing?'pause':'play';if($('#pp').dataset.k!==k){$('#pp').dataset.k=k;$('#pp').innerHTML=icon(k)}
  if(document.activeElement!==$('#vol')&&Q.now.volume!=null){$('#vol').value=Q.now.volume;$('#volv').textContent=Q.now.volume;fill($('#vol'))}}
async function ctl(action,value){let d;try{d=await api('/admin/api/control',{action,value})}catch(e){d={error:LOST}}
  if(d.error){toast(d.error);return}
  if(Q&&Q.now&&d.now){Object.assign(Q.now,{playing:d.now.playing,volume:d.now.volume,position:d.now.position});renderNow()}
  setTimeout(loadQueue,800)}
async function restartApp(){if(!confirm('Restart the jukebox app? It takes about 10 seconds and nothing is lost.'))return;
  await api('/admin/api/restart',{});toast('Restarting… back in a few seconds');setTimeout(()=>location.reload(),9000)}

/* ---------- up next ---------- */
function qRow(t,i,party,key){const id=++tid;T[id]=t;
  const btns=(party?bumpBtn(t):'')+(t.mine?`<button class="danger rm" onclick="removeMine(${id},this)" aria-label="Remove ${esc(t.name)}">${icon('x')}</button>`:'');
  const by=t.mine?'<span class=tag>You</span>':t.by?`<span class=by>${esc(t.by)}</span> · `:'',w=party?wait(t.wait):'';
  return `<div class="track${t.mine?' mine':''}" data-k="${esc(key)}"><div class=num>${i+1}${w?`<small>${w}</small>`:''}</div>${cover(t.image,'loading=lazy')}<div class=meta><div class=t>${title(t.name)}</div><div class=a>${by}${esc(t.artists)}</div></div><div class=actions>${btns}</div>${t.msg||(party&&canMsg(t))?`<div class=xtra>${quote(t)}${party&&canMsg(t)?`<button class="ded${t.mine?'':' quiet'}" onclick="openMsg(T[${id}])">💬 ${t.msg?'Edit comment':'Leave a comment'}</button>`:''}</div>`:''}</div>`}
let qSig;
function renderQueue(force){const el=$('#plist');if(!Q)return;
  const list=Q.upcoming||Q.tracks||[],sig=JSON.stringify([Q.error,Q.party,list.map(t=>[t.uri,t.votes,t.voted,t.mine,t.by,t.msg,t.msg_by,wait(t.wait)])]);
  if(!force&&sig===qSig&&el.querySelector('.track,.empty'))return;qSig=sig;
  if(Q.error){el.innerHTML=`<div class=empty>${esc(Q.error)}</div>`;return}
  const mine=Q.party&&list.findIndex(t=>t.mine),m=mine>=0?list[mine]:null;
  const mins=Math.round(list.reduce((a,t)=>a+(t.duration||0),0)/60),head=list.length?`<div class=rtop><div><h2>Up next</h2><p><b>${Q.upcoming_total||list.length}</b> song${(Q.upcoming_total||list.length)===1?'':'s'}${mins&&Q.party?`<i>·</i><b>${mins}</b> min of music`:''}</p></div></div>`:'<div class=rtop><h2>Up next</h2></div>';
  $('#pnote').innerHTML=head+(!Q.party?'<p class=sub>Everything on the playlist, in play order. You can remove songs you added.</p>':!list.length?''
   :`<div class=bumpnote><span>👍</span><div><b>Bump your favourites</b>The songs with the most votes play first.${m?`<div class=yours>🎧 Yours: <b>${title(m.name)}</b> ${mine===0?'is next':'is '+nth(mine+1)}${m.wait!=null?', '+waitWords(m.wait):''}</div>`:''}</div></div>`);
  const keys=keyed(list);
  glide(el,()=>{el.innerHTML=list.length?list.map((t,i)=>qRow(t,i,Q.party,keys[i])).join(''):`<div class=empty><span class=big>🪩</span>${Q.party?'The queue is empty, so the next song is yours.':'Nothing yet. Be the first!'}<br><button onclick="show('s');$('#q').focus()">Find a song</button></div>`})}

/* ---------- recap: what the room loved, and asking for it again ---------- */
let R=null,recapAll=false;
async function loadRecap(back){if(!R)$('#viewR').innerHTML=skeleton(5);
  let d;try{d=await api('/api/recap?back='+back)}catch(e){return}
  if(d.error){if(!R)$('#viewR').innerHTML=sorry(d.error);return}
  const same=JSON.stringify(d)===JSON.stringify(R);if(same&&$('#viewR .rtop, #viewR .empty'))return;if(!R||R.back!==d.back)recapAll=false;R=d;renderRecap()}
function renderRecap(){const el=$('#viewR'),n=(x,w)=>`<b>${x}</b> ${w}${x===1?'':'s'}`;
  if(R.empty){el.innerHTML='<div class=empty><span class=big>❤️</span>Songs show up here once they’ve been played.<br>Tap the emojis during a song you love, and it climbs the chart.</div>';return}
  const facts=[n(R.count,'song'),R.minutes?`<b>${R.minutes}</b> min`:'',R.guests>1?`<b>${R.guests}</b> people`:'',R.reactions?n(R.reactions,'reaction'):''].filter(Boolean).join('<i>·</i>');
  const stars=[R.dj?`<div><span>🎧</span><p><b>${esc(R.dj[0])}</b>DJ of the night</p></div>`:'',R.artist?`<div><span>🎤</span><p><b>${esc(R.artist[0])}</b>Most played</p></div>`:''].join('');
  const again=t=>addBtn(Object.assign({},t,{again:true,mine:false}));
  const heat=t=>`<div class=heat>${t.emoji.map(([e,k])=>`<span>${esc(e)} ${k}</span>`).join('')}${t.votes?`<span>👍 ${t.votes}</span>`:''}${!t.emoji.length&&t.reactions?`<span>🎉 ${t.reactions}</span>`:''}</div>`;
  const list=recapAll?R.songs:R.songs.slice(0,6),[top,...rest]=R.favourites;
  el.innerHTML=`<div class=rtop><div><h2>${esc(R.day)}</h2><p>${facts}</p></div>${OPT.admin?'<button class="ghost small" onclick="saveRecap(this)">Save to Spotify</button>':''}</div>
   ${top?`<div class=champ><div class=bg style="background-image:url('${esc(top.image)}')"></div>${cover(top.image)}<div class=meta><div class=lbl>🥇 Song of the night</div><div class=t>${title(top.name)}</div><div class=a>${esc(top.artists)}</div>${heat(top)}${again(top)}</div></div>`
     :'<p class=sub>No favourites yet. Tap the emojis during a song you love, and it’ll appear here.</p>'}
   ${rest.length?`<h2>❤️ Crowd favourites</h2><div class="card chart">${rest.map((t,i)=>`<div class=track><div class=rank>${['🥈','🥉'][i]||i+2}</div>${cover(t.image,'loading=lazy')}<div class=meta><div class=t>${title(t.name)}</div><div class=a>${esc(t.artists)}</div>${heat(t)}</div>${again(t)}</div>`).join('')}</div>`:''}
   ${stars?`<div class=stars>${stars}</div>`:''}
   <h2>Everything we played</h2><div class="card played">${list.map(t=>`<div class=track>${cover(t.image,'loading=lazy')}<div class=meta><div class=t>${title(t.name)}</div><div class=a>${t.at} · ${t.by?`<span class=by>${esc(t.by)}</span> · `:''}${esc(t.artists)}</div>${quote(t)}</div>${again(t)}</div>`).join('')}</div>
   ${R.songs.length>6&&!recapAll?`<button class="ghost more" onclick="recapAll=true;renderRecap()">Show all ${R.songs.length} songs</button>`:''}
   ${R.older||R.back?`<div class=rnav>${R.older?`<button class="ghost small" onclick="loadRecap(${R.back+1})">← Earlier party</button>`:'<span></span>'}${R.back?`<button class="ghost small" onclick="loadRecap(${R.back-1})">Later party →</button>`:''}</div>`:''}`}
async function saveRecap(b){b.disabled=true;b.textContent='Saving…';let d;try{d=await api('/admin/api/recap/save',{back:R.back})}catch(e){d={error:LOST}}b.disabled=false;b.textContent=d.ok?'Saved ✓':'Save to Spotify';toast(d.ok?`Saved to Spotify as “${d.name}”`:d.error||'Something went wrong')}

/* ---------- moving between the three pages ---------- */
const places={s:0,p:0,r:0};
function show(v){const top=v===view;if(top&&v==='s'&&document.body.classList.contains('searching')){leaveSearch();return}
  if(!top)places[view]=scrollY;view=v;
  for(const [k,s,t] of [['s','#viewS','#tabS'],['p','#viewP','#tabP'],['r','#viewR','#tabR']]){$(s).hidden=k!==v;$(t).classList.toggle('on',k===v);k===v?$(t).setAttribute('aria-current','page'):$(t).removeAttribute('aria-current')}
  document.body.dataset.view=v;
  if(v==='p'){renderQueue(true);loadQueue()}if(v==='r')loadRecap(R?R.back||0:0);
  scrollTo({top:top?0:places[v],behavior:top&&!CALM.matches?'smooth':'auto'})}
let alertT,missed=0,wasOn=null;
async function loadQueue(){let n;try{n=await api('/api/queue')}catch(e){return}
  if(n.error&&Q&&!Q.error&&++missed<8)return;  // a blip: keep showing what we had
  if(!n.error)missed=0;
  if(Q&&n.party_id!==undefined&&Q.party_id!==undefined&&n.party_id!==Q.party_id){R=null;added.clear();loadLoved();if(view==='r')loadRecap(0)}  // a brand new party
  Q=n;if(Q.theme)Theme.apply(Q.theme);renderNow();renderSoon();
  const on=Q.now&&Q.now.uri;if(wasOn!==null&&on!==wasOn&&view==='s'&&!document.body.classList.contains('searching'))loadLoved();wasOn=on||null;
  if(view==='r'&&R&&!R.back)loadRecap(0);
  if(Q.alert&&Q.alert.t!==alertT){if(alertT!==undefined)toast(Q.alert.msg);alertT=Q.alert.t}else if(!Q.alert&&alertT===undefined)alertT=null;
  if(view==='p')renderQueue();const k=Q.party?Q.upcoming_total:(Q.tracks||[]).length;if(!Q.error)$('#pcount').textContent=k||''}

renderHello();renderAsk('');loadLoved();loadQueue();setInterval(()=>{if(!document.hidden)loadQueue()},5000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)loadQueue()});
if(new URLSearchParams(location.search).get('view')==='recap')show('r');
