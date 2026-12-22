// The party screen: what's playing, what's next, the QR code, comments and emoji.
let base=null,lastTrack=null,lastArt=null,flip=false,first=true;const seen=new Set();
function title(s){const m=/^(.+?)\s+-\s+(.+)$/.exec(s||'');return !m?esc(s):/remaster/i.test(m[2])?esc(m[1]):`${esc(m[1])} <small>${esc(m[2])}</small>`}
/* paint the cover, blurred and darkened, onto a tiny canvas, then fade it in over the last one */
function setBg(url){if(!url||url===lastArt)return;lastArt=url;if(bub)bub.tint(url);const im=new Image();
  im.onload=()=>{if(url!==lastArt)return;const c=flip?$('#bg'):$('#bg2'),old=flip?$('#bg2'):$('#bg'),g=c.getContext('2d'),w=c.width,h=c.height,k=im.height/im.width;flip=!flip;
    g.globalAlpha=1;g.fillStyle='#07080b';g.fillRect(0,0,w,h);g.imageSmoothingQuality='high';
    if('filter' in g)g.filter='blur(3.500px) saturate(1.500) brightness(.550)';
    else{const s=document.createElement('canvas');s.width=s.height=7;s.getContext('2d').drawImage(im,0,0,7,7);g.drawImage(s,-12,(h-(w+24))/2,w+24,w+24);g.fillStyle='rgba(5,6,10,.45)';g.fillRect(0,0,w,h);c.style.opacity=1;old.style.opacity=0;return}
    g.drawImage(im,-12,(h-(w+24)*k)/2,w+24,(w+24)*k);g.filter='none';c.style.opacity=1;old.style.opacity=0};
  im.src=url}
function say(h){const t=$('#toast');t.innerHTML=h;t.classList.add('show');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove('show'),5000)}
let coming=null,told=null;
function tick(){if(!base||!base.dur)return;const p=Math.min(base.dur,base.pos+(base.playing?(Date.now()-base.at)/1000:0));
  const b=$('#bar');if(b)b.style.transform=`scaleX(${(p/base.dur).toFixed(4)})`;const c=$('#cur');if(c)c.textContent=fmt(p);
  // a few seconds from the end: whose song is it next?
  if(base.playing&&coming&&base.dur-p<14&&base.dur-p>4&&told!==lastTrack){told=lastTrack;say(`Coming up: <b>${title(coming.name)}</b>${coming.by?' for '+esc(coming.by):''}`)}}
setInterval(tick,1000);

/* a guest's comment: centre stage, then bouncing and shrinking, then parked bottom right until the song ends.
   Up next gives up a couple of rows to make room for it */
let bubSecs=20,bub=null,bubKey='',trialT=0;
function message(key,text,by,on=true){if(trialT)return;if(key===bubKey){if(bub)bub.speed=on?1:.12;return}
  bubKey=key;if(bub){bub.stop();bub=null}if(!key)return;show(text,by)}
function show(text,by){bub=new Bubble($('#bubbles'),{still:!Theme.moving(),art:lastArt,scale:.72,bounce:bubSecs,slot:(W,H)=>({right:W*.955,bottom:H*.965,w:W*.385,h:H*.175}),corner:()=>Theme.celebrate(5)});bub.set(text,by);bub.reveal()}
function trial(t){if(!t||t.t===trialT)return;clearTimeout(window._tt);trialT=t.t;if(bub)bub.stop();show(t.msg,t.by);load();
  window._tt=setTimeout(()=>{trialT=0;if(bub)bub.stop();bub=null;bubKey='';load()},(bubSecs+65)*1000)}
let lastTrial=null;

function tally(emoji){const box=$('#tally');if(!box)return;const list=Object.entries(emoji||{}).sort((a,b)=>b[1]-a[1]).slice(0,5),was=box._was||{};
  if(JSON.stringify(list)===box._sig)return;box._sig=JSON.stringify(list);
  box.innerHTML=list.map(([e,n])=>`<span class="${n>(was[e]||0)?'pop':''}">${esc(e)} ${n}</span>`).join('');box._was=Object.fromEntries(list)}
async function load(){let d;try{d=await (await fetch('/api/queue')).json()}catch(e){return}
  if(d.error&&lastTrack)return;  // a blip: leave the screen as it is
  if(d.theme)Theme.apply(d.theme);if(d.comment_secs!=null)bubSecs=d.comment_secs;
  let ups=[];
  if(d.party&&d.now&&d.now.title){const n=d.now,key=n.title+'|'+n.artist;
    base={pos:n.position,dur:n.duration,at:Date.now(),playing:n.playing};
    if(key!==lastTrack){lastTrack=key;const box=$('#now');
      box.innerHTML=`${cover(n.image,'class=art')}<div class=lbl id=lbl><span class=eq><b></b><b></b><b></b></span><span id=state></span></div>
        <div class=title>${title(n.title)}</div><div class=artist>${esc(n.artist)}</div><div class=who>${n.by?`<span>${n.by==='Auto DJ'?'🤖 picked by the auto DJ':'🎧 added by '+esc(n.by)}</span>`:''}<div class=tally id=tally></div></div>
        <div class=bar><i id=bar></i></div><div class=times><span id=cur>0:00</span><span>${fmt(n.duration)}</span></div>`;
      if(!first){box.classList.remove('enter');void box.offsetWidth;box.classList.add('enter')}setBg(n.image)}
    $('#now').classList.toggle('nolength',!n.duration);$('#lbl').className='lbl'+(n.playing?'':' paused');$('#state').textContent=n.playing?'Now playing':'Paused';tally(n.emoji);
    message(n.msg?n.uri+n.msg+n.msg_by:'',n.msg,n.msg_by,n.playing);ups=d.upcoming||[];
  }else if(!d.party&&d.tracks){lastTrack=null;base=null;message('');$('#now').innerHTML=`<div class=idle>${esc(d.playlist_name||'Jukebox')}</div><div class=artist style="margin-top:2vh;white-space:normal">The party starts soon. Scan the code to add your songs!</div>`;ups=d.tracks}
  if(d.party!==window._party){window._party=d.party;first=true}  // the party's just started or stopped: nothing on the list is news
  coming=d.party?ups[0]:null;
  const S=$('#side').classList,wasQuiet=S.contains('quiet');S.toggle('quiet',ups.length<3);S.toggle('nobody',!ups.length);
  const ask=ups.length?'Scan to add songs and 👍 bump them up':'The next song is yours.<br>Scan to pick it';if($('#ask')._t!==ask){$('#ask')._t=ask;$('#ask').innerHTML=ask}
  // only redraw "Up next" when it actually changes. Rows slide to their new places
  const top=ups.slice(0,(document.querySelector('.tgreet')?5:6)-(bub?2:0)),sig=JSON.stringify([top.map(t=>[t.uri,t.by]),ups.map(t=>t.votes)]);
  if(sig!==window._upSig){const was=window._votes||{},bumped=window._upSig===undefined?null:ups.find(t=>t.votes>(was[t.uri]??1e9));window._votes=Object.fromEntries(ups.map(t=>[t.uri,t.votes||0]));window._upSig=sig;
    if(bumped)say(`👍 <b>${title(bumped.name)}</b> just got bumped!`);const keys=keyed(top);
    glide($('#up'),()=>{$('#up').innerHTML=top.map((t,i)=>`<div class="q${bumped&&bumped.uri===t.uri?' up':''}" data-k="${esc(keys[i])}"><div class=n>${i+1}</div>${cover(t.image)}<div class=m><div class=t>${title(t.name)}</div><div class=a>${t.by?'<b>'+esc(t.by)+'</b> · ':''}${esc(t.artists)}</div></div>${t.votes?`<div class=v>👍 ${t.votes}</div>`:''}</div>`).join('')})}
  if(d.alert&&d.alert.t!==window._alertT){if(window._alertT!==undefined||Date.now()/1000-d.alert.t<6)say(esc(d.alert.msg));window._alertT=d.alert.t}
  // announce new songs as they arrive
  for(const t of ups)if(!seen.has(t.uri)){seen.add(t.uri);if(!first){Theme.passBy();if(t.by)say(`<b>${esc(t.by)}</b> added ${title(t.name)}`)}}
  first=false;tick()}
load();setInterval(load,4000);

/* emoji sent from phones float up the screen */
let pulse=-1;
async function beat(){if(document.hidden)return;let d;try{d=await (await fetch('/api/pulse?after='+pulse)).json()}catch(e){return}
  if(d.id==null)return;pulse=d.id;if(d.trial&&d.trial.t!==lastTrial){lastTrial=d.trial.t;trial(d.trial)}
  d.items.slice(0,25).forEach((e,i)=>setTimeout(()=>{const f=document.createElement('div');f.className='float';f.textContent=e;
    f.style.left=4+Math.random()*88+'vw';f.style.setProperty('--dx',(Math.random()*16-8)+'vw');f.style.setProperty('--r',(Math.random()*50-25)+'deg');
    document.body.appendChild(f);setTimeout(()=>f.remove(),5100)},i*110))}
setInterval(beat,1500);

/* New Year's Eve: a countdown from ten to midnight. /tv?countdown=20 rehearses the last 20 seconds */
const rehearse=+new URLSearchParams(location.search).get('countdown')||0,rehearseAt=Date.now()+rehearse*1000;
let partied=false;
function newYear(){const c=$('#count'),now=new Date();let left;
  if(rehearse)left=(rehearseAt-Date.now())/1000;
  else{const y=now.getMonth()===11?now.getFullYear()+1:now.getFullYear();left=(new Date(y,0,1)-now)/1000}
  if(left>600||left<-90){if(c.style.display!=='none'&&c.style.display)c.style.display='none';return}
  c.style.display='flex';
  if(left<=0){if(!partied){partied=true;c.className='done';c.textContent='Happy New Year!';Theme.celebrate(60)}}
  else{const s=Math.ceil(left);c.className=s<=10?'big':'small';document.body.classList.toggle('counting',s>10);c.textContent=s<=10?s:'🎆 '+Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+' to midnight'}}
setInterval(newYear,200);

/* nudge everything by a few pixels now and then, so a screen left on all night doesn't wear unevenly */
let step=0;setInterval(()=>{const a=++step*2.4;$('#stage').style.transform=`translate(${(Math.cos(a)*.35).toFixed(2)}vw,${(Math.sin(a)*.5).toFixed(2)}vh)`},90000);
/* hide the mouse pointer after 3 seconds without movement; show it again when it moves */
let mouseT;function wake(){document.body.classList.remove('idle-mouse');clearTimeout(mouseT);mouseT=setTimeout(()=>document.body.classList.add('idle-mouse'),3000)}
['mousemove','mousedown','wheel','touchstart'].forEach(e=>document.addEventListener(e,wake,{passive:true}));wake();
