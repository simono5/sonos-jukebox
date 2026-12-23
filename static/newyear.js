// New Year on the party screen: a digital clock along the bottom, a countdown from ten, and at midnight the clock blows up into a minute of fireworks.
// /tv?preview=newyear&countdown=20 rehearses the last 20 seconds. The clock then shows the pretend time, and says so.
(function(){
const SHOW=60,rehearse=+new URLSearchParams(location.search).get('countdown')||0,rehearseAt=Date.now()+rehearse*1000;
const css=document.createElement('style');css.textContent=`
#dclock{position:fixed;left:50%;bottom:3vh;transform:translateX(-50%);z-index:7;display:none;align-items:center;gap:.75vh;padding:1.3vh 2vh;border-radius:1.8vh;background:rgba(6,7,16,.86);border:1px solid rgba(255,209,102,.4);box-shadow:0 0 4vh rgba(255,209,102,.22);pointer-events:none}
#dclock.on{display:flex}#dclock svg{display:block;height:6.6vh;width:auto;overflow:visible}#dclock svg.sec{height:6.6vh}
#dclock .s{fill:#ffd166;opacity:.07}#dclock .s.l{opacity:1}#dclock.bang{background:none;border-color:transparent;box-shadow:none}#dclock.bang .s:not(.l),#dclock.bang small{opacity:0}
#dclock small{position:absolute;left:0;right:0;bottom:100%;text-align:center;font-size:1.8vh;font-weight:800;color:#8ee3ff;margin-bottom:.6vh}
#sky{position:fixed;left:0;top:0;width:100%;height:100%;z-index:6;pointer-events:none;background:rgba(4,5,14,.72);opacity:0;transition:opacity 1.2s}#sky.on{opacity:1}`;document.head.appendChild(css);

/* ---------- the clock: seven bars for each figure, like the real thing ---------- */
const H=(x,y)=>`M${x+3} ${y}l4-4h16l4 4l-4 4h-16z`,V=(x,y)=>`M${x} ${y+3}l4 4v14l-4 4l-4-4v-14z`;
const BARS=[H(3,5),V(33,6),V(33,36),H(3,65),V(5,36),V(5,6),H(3,35)],LIT=['abcdef','bc','abged','abgcd','fgbc','afgcd','afgedc','abc','abcdefg','abcfgd'];
const digit='<svg viewBox="0 0 38 70">'+BARS.map(d=>`<path class=s d="${d}"/>`).join('')+'</svg>',colon='<svg viewBox="0 0 12 70"><circle class="s l" cx=6 cy=23 r=4.500 /><circle class="s l" cx=6 cy=47 r=4.500 /></svg>';
const clock=document.createElement('div');clock.id='dclock';clock.innerHTML=[0,0,1,0,0,1,0,0].map(c=>c?colon:digit).join('')+(rehearse?'<small>Rehearsal</small>':'');document.body.appendChild(clock);
const figs=[...clock.querySelectorAll('svg')].filter(s=>s.querySelectorAll('.s').length===7);let shown='';
function draw(t){const p=n=>String(n).padStart(2,'0'),s=p(t.getHours())+p(t.getMinutes())+p(t.getSeconds());if(s===shown)return;
  [...s].forEach((c,i)=>{if(c!==shown[i])figs[i].querySelectorAll('.s').forEach((b,k)=>b.classList.toggle('l',LIT[c].includes('abcdefg'[k])))});shown=s}
/* every lit bar flies off on its own */
function explode(){clock.classList.add('bang');if(!clock.animate)return;
  clock.querySelectorAll('.s.l').forEach(b=>{const a=-Math.PI*Math.random(),r=120+Math.random()*420;b.style.transformBox='fill-box';b.style.transformOrigin='center';
    b.animate([{transform:'none',opacity:1},{transform:`translate(${Math.cos(a)*r}px,${Math.sin(a)*r}px) rotate(${Math.random()*1400-700}deg) scale(.4)`,opacity:0}],{duration:1500+Math.random()*900,easing:'cubic-bezier(.1,.7,.4,1)',fill:'forwards'})})}
function mend(){clock.classList.remove('bang');clock.querySelectorAll('.s').forEach(b=>b.getAnimations&&b.getAnimations().forEach(a=>a.cancel()))}

/* ---------- the fireworks: drawn on one canvas at reduced size, so a TV can keep up ---------- */
const COL=['#ff5d73','#ffd166','#5cc8ff','#7ae582','#c77dff','#ffffff','#ff9f43'],pick=a=>a[Math.floor(Math.random()*a.length)],R=(a,b)=>a+Math.random()*(b-a);
function fireworks(secs){const c=document.createElement('canvas');c.id='sky';c.height=Math.min(540,innerHeight);c.width=Math.round(c.height*innerWidth/innerHeight);document.querySelector('#count').before(c);
  const g=c.getContext('2d'),W=c.width,HH=c.height,u=HH/540;let parts=[],rockets=[],next=.9,last=performance.now(),t=0,slow=0,load=1,fade=0;requestAnimationFrame(()=>c.classList.add('on'));
  function burst(x,y,size,kind){const a=pick(COL),b=Math.random()<.5?a:pick(COL),n=Math.round((kind==='willow'?60:kind==='ring'?44:80)*Math.min(1.6,size)*load),flat=R(.35,1),tilt=R(0,3);
    for(let i=0;i<n;i++){const q=i/n*6.283+R(-.04,.04),v=(kind==='ring'?1:Math.sqrt(R(.04,1)))*(kind==='willow'?150:215)*size*u;let vx=Math.cos(q)*v,vy=Math.sin(q)*v*(kind==='ring'?flat:1);
      if(kind==='ring'){const k=vx;vx=k*Math.cos(tilt)-vy*Math.sin(tilt);vy=k*Math.sin(tilt)+vy*Math.cos(tilt)}
      parts.push({x,y,vx,vy,c:kind==='willow'?'#ffd98a':i%2?a:b,age:0,life:kind==='willow'?R(2,3):R(1.1,1.9),w:kind==='willow'?1.500:2.200,spark:kind==='crackle'})}
    parts.push({x,y,vx:0,vy:0,c:'#fff',age:0,life:.16,w:22*size,flash:1})}
  const kinds=['ball','ball','ring','willow','crackle'];
  function rocket(){const x=R(.06,.94)*W,y=R(.1,.55)*HH,T=R(.6,.95);rockets.push({x:x+R(-.05,.05)*W,y:HH,tx:x,ty:y,x0:0,T,age:0,c:pick(COL)});rockets[rockets.length-1].x0=rockets[rockets.length-1].x}
  burst(W/2,HH*.9,1.900,'ball');burst(W/2,HH*.9,1.300,'crackle');setTimeout(()=>{burst(W*.22,HH*.42,1.300,'ball');burst(W*.78,HH*.42,1.300,'ball')},420);
  function frame(now){const real=(now-last)/1000,dt=Math.min(.05,real);last=now;t+=real;
    slow=slow*.95+real*.05;if(t>2)load=slow>.045?Math.max(.35,load-.01):Math.min(1,load+.002);  // a TV that can't keep up gets fewer sparks
    if(t<secs-1.500&&(next-=real)<0){const end=t>secs-9;rocket();if(end||Math.random()<.35)rocket();if(end)rocket();next=end?R(.12,.3):R(.3,.75)}
    if((fade+=dt)>.045){g.globalCompositeOperation='destination-out';g.globalAlpha=1;g.fillStyle=`rgba(0,0,0,${1-Math.pow(.015,fade)})`;g.fillRect(0,0,W,HH);fade=0}  // in bigger steps: tiny ones round to nothing and leave grey streaks
    g.globalCompositeOperation='lighter';g.lineCap='round';
    for(const r of rockets){const px=r.x,py=r.y;r.age+=dt;const k=Math.min(1,r.age/r.T),e=1-(1-k)*(1-k);r.x=r.x0+(r.tx-r.x0)*e;r.y=HH+(r.ty-HH)*e;g.globalAlpha=.9;g.strokeStyle='#ffe2a8';g.lineWidth=2.200*u;g.beginPath();g.moveTo(px,py);g.lineTo(r.x,r.y);g.stroke();if(k>=1)burst(r.tx,r.ty,R(.7,1.250),pick(kinds))}
    rockets=rockets.filter(r=>r.age<r.T);const drag=Math.pow(.28,dt);
    for(const p of parts){p.age+=dt;const f=1-p.age/p.life;if(f<=0)continue;
      if(p.flash){g.globalAlpha=f*.35;const q=g.createRadialGradient(p.x,p.y,0,p.x,p.y,p.w*u*2);q.addColorStop(0,'#fff');q.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=q;g.fillRect(p.x-p.w*u*2,p.y-p.w*u*2,p.w*u*4,p.w*u*4);continue}
      const px=p.x,py=p.y;p.vx*=drag;p.vy=p.vy*drag+62*u*dt;p.x+=p.vx*dt;p.y+=p.vy*dt;
      g.globalAlpha=p.spark&&f<.5?(Math.random()<.4?1:.1):Math.min(1,f*1.700);g.strokeStyle=p.spark&&f<.5?'#fff':p.c;g.lineWidth=p.w*u;g.beginPath();g.moveTo(px,py);g.lineTo(p.x,p.y);g.stroke()}
    parts=parts.filter(p=>p.age<p.life);
    if(t<secs+1.800)requestAnimationFrame(frame);else{c.classList.remove('on');setTimeout(()=>c.remove(),1300)}}
  requestAnimationFrame(frame)}

/* ---------- the night itself ---------- */
let partied=false,over=false;
function tick(){const c=document.querySelector('#count'),now=new Date(),look=window.Theme&&Theme.now&&Theme.now(),on=!!look&&look.name==='newyear';let left,midnight;
  if(rehearse)midnight=new Date(rehearseAt);else{midnight=new Date(now.getMonth()===11?now.getFullYear()+1:now.getFullYear(),0,1)}
  left=(midnight-now)/1000;clock.classList.toggle('on',on);
  // in a rehearsal, pretend the countdown really does end at midnight
  if(on&&!(left<=0&&left>-SHOW)){if(partied&&!over){over=true;mend()}draw(rehearse?new Date(new Date(2027,0,1)-left*1000):now)}
  if(left>600||left<-SHOW-2){if(c.style.display!=='none'&&c.style.display)c.style.display='none';return}
  c.style.display='flex';
  if(left<=0){if(!partied){partied=true;c.className='done';c.textContent='Happy New Year!';draw(new Date(2027,0,1));const secs=Math.max(3,SHOW+left);explode();Theme.moving()?fireworks(secs):Theme.celebrate(secs)}}
  else{const s=Math.ceil(left);c.className=s<=10?'big':'small';document.body.classList.toggle('counting',s>10);c.textContent=s<=10?s:'🎆 '+Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+' to midnight'}}
tick();setInterval(tick,200);
})();
