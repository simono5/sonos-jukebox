// The comment that bounces round the TV. It is dressed by the seasonal look (themes.js) and tinted by the album cover behind it.
// The phone's preview uses exactly the same code, so what you see is what they get.
(function(){
// what each look adds to the card. cap: what sits on the top edge. The lights or bunting, characters and colours come from the look itself
const CAPS={christmas:['snow','#ffffff','#cfe3f7'],halloween:['drip','#b6e63c','#86b81f'],easter:['grass','#63c76a','#3f9f4c'],stpatricks:['grass','#2fbf5b','#178a3c'],
  pancake:['drip','#e8962e','#b96a12'],birthday:['drip','#ffd3e4','#ff9ec0']};
const PLAIN={name:'',accent:'#1ed760',gold:'#f5c451',glow:['#10402a','#20304a'],line:['','#1ed760','#f5c451','#6fd0ff','#ff9ec4']};
const CSS=`
.bub{position:absolute;left:0;top:0;will-change:transform;z-index:4;pointer-events:none;opacity:0;transition:opacity .35s;color:#fff;font-family:inherit}
.bub.on{opacity:1}
.bub .in{padding-top:1.62em;transform-origin:50% 50%;transition:transform .9s cubic-bezier(.3,1.35,.5,1)}
.bub .sq{position:relative;min-width:4.6em}
.bub .card{position:relative;will-change:transform;border-radius:.52em;padding:.62em .9em .74em;background:linear-gradient(150deg,var(--t1),var(--t2));box-shadow:0 .4em 1.3em rgba(0,0,0,.5),0 0 0 .05em var(--b)}
.bub.capped .card{padding-top:.86em}.bub.bunt .card{padding-top:.92em}.bub.lit .card{box-shadow:0 .4em 1.3em rgba(0,0,0,.5),0 0 0 .03em rgba(255,255,255,.22)}
.bub .clip{position:absolute;left:0;top:0;right:0;bottom:0;border-radius:inherit;overflow:hidden}
.bub .clip::before{content:"";position:absolute;left:0;top:0;right:0;bottom:0;background:radial-gradient(ellipse at 100% 110%,var(--g),transparent 62%),linear-gradient(rgba(255,255,255,.16),rgba(255,255,255,0) 38%)}
.bub .tx{position:relative;display:block;font-weight:900;line-height:1.16;letter-spacing:-.02em;text-align:center;text-wrap:balance;overflow-wrap:anywhere;text-shadow:0 .04em .14em rgba(0,0,0,.45)}
.bub svg{position:absolute;overflow:visible}
.bub .pk{position:absolute;will-change:transform;left:.6em;bottom:100%;width:2.1em;height:2.1em;margin-bottom:-.5em}.bub .pk svg{left:0;top:0;width:100%;height:100%;transform-origin:50% 100%}
.bub.go .pk{transform-origin:50% 100%;animation:bpk 1.5s ease-in-out infinite alternate}@keyframes bpk{from{transform:rotate(-6deg)}to{transform:rotate(6deg) translateY(-5%)}}
.bub .eqz{position:absolute;left:.8em;bottom:100%;height:1.05em;margin-bottom:-.05em;display:flex;align-items:flex-end}.bub .eqz i{width:.2em;height:100%;margin-right:.1em;border-radius:.07em .07em 0 0;background:var(--c);transform-origin:50% 100%;transform:scaleY(.5)}
.bub.go .eqz i{animation:beq .7s ease-in-out infinite alternate}@keyframes beq{from{transform:scaleY(.2)}to{transform:scaleY(1)}}
.bub.go:not(.tw) .lta,.bub.go.tw .ltb{opacity:.45}
.bub .by{position:absolute;right:.75em;bottom:-.92em;max-width:86%;background:var(--gold);color:#17131f;font-size:.54em;font-weight:800;line-height:1.2;padding:.4em .95em;border-radius:2em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;box-shadow:0 .25em .7em rgba(0,0,0,.4)}
.bub .by:empty{display:none}.bub .by b{font-weight:900}
.bub.hx .sq{animation:bhx .34s ease-out}.bub.hy .sq{animation:bhy .34s ease-out}
@keyframes bhx{0%{transform:scale(1)}35%{transform:scale(.88,1.09)}70%{transform:scale(1.04,.98)}100%{transform:scale(1)}}
@keyframes bhy{0%{transform:scale(1)}35%{transform:scale(1.08,.85)}70%{transform:scale(.98,1.04)}100%{transform:scale(1)}}
.bdim{position:absolute;left:0;top:0;right:0;bottom:0;background:rgba(5,5,12,.72);z-index:3;opacity:0;transition:opacity .7s;pointer-events:none}.bdim.on{opacity:1}
.bdot{position:absolute;z-index:4;pointer-events:none;animation:bdot .9s cubic-bezier(.15,.7,.4,1) forwards}.bdot svg{display:block;width:100%;height:100%}
@keyframes bdot{60%{opacity:1}to{transform:translate3d(var(--x),var(--y),0) rotate(var(--r)) scale(.6);opacity:0}}`;
const look=()=>window.Theme&&Theme.now&&Theme.now()||PLAIN,pick=a=>a[Math.floor(Math.random()*a.length)];
const wob=i=>[.62,1,.4,.8,.52,.92,.7][i%7];  // the same uneven edge every time, so nothing jumps when the text changes
/* a soft closed line through some points */
function smooth(p){const n=p.length,f=v=>v.toFixed(1);let d=`M${f(p[0][0])} ${f(p[0][1])}`;for(let i=0;i<n;i++){const a=p[(i+n-1)%n],b=p[i],c=p[(i+1)%n],e=p[(i+2)%n];
  d+=`C${f(b[0]+(c[0]-a[0])/6)} ${f(b[1]+(c[1]-a[1])/6)} ${f(c[0]-(e[0]-b[0])/6)} ${f(c[1]-(e[1]-b[1])/6)} ${f(c[0])} ${f(c[1])}`}return d}
/* what sits on the top edge: snow, drips or grass. w: card width, u: one em, in pixels */
function cap([kind,c,shade],w,u){let d='',e='';const f=v=>v.toFixed(1);
  if(kind==='snow'){const n=Math.max(4,Math.round(w/(u*.8))),x0=-u*.13,s=(w-2*x0)/n,top=[],low=[],back=[];
    for(let i=0;i<=n;i++){const x=x0+s*i,end=i===0||i===n;if(!end){top.push([x,-u*(.09+.17*wob(i*3))]);const k=u*(.2+(i%2?.3:.06)*wob(i+1)+.04);low.unshift([x,k]);back.unshift([x,k+u*.07])}}
    const L=[[x0+u*.05,u*.22],[x0,u*.04]],R=[[w-x0,u*.04],[w-x0-u*.05,u*.22]];d=smooth([...L,...top,...R,...low]);e=smooth([...L,...top,...R,...back])}
  else if(kind==='drip'){const n=Math.max(5,Math.round(w/(u*.52))),s=w/n;d=`M0 0H${f(w)}V${f(u*.16)}`;e=`M0 0H${f(w)}V${f(u*.2)}`;
    for(let i=n-1;i>=0;i--){const long=u*(i%2?.1:.16+.42*wob(i)),x=s*i,b=[.16,.21];[0,1].forEach(q=>{const y=u*b[q],k=y+long+q*u*.05,p=`C${f(x+s*.98)} ${f(k)} ${f(x+s*.02)} ${f(k)} ${f(x)} ${f(y)}`;q?e+=p:d+=p})}}
  else{const n=Math.round(w/(u*.17)),s=w/n;const g=(o,h)=>{let p=`M0 ${f(u*.17)}V0`;for(let i=0;i<n;i++)p+=`L${f(s*(i+.5)+u*.05*(wob(i+o)-.7))} ${f(-u*h*(.5+.5*wob(i+o)))}L${f(s*(i+1))} 0`;return p+`V${f(u*.17)}Q${f(w/2)} ${f(u*.27)} 0 ${f(u*.17)}Z`};e=g(3,.36);d=g(0,.24)}
  return `<path d="${e}Z" fill="${shade}"/><path d="${d}Z" fill="${c}"/>`}
/* fairy lights round the card. The two halves take turns to be bright. They switch rather than fade: a fade makes the TV
   redraw the card for every frame, which halves how smoothly it moves */
let uid=0;
function lights(cols,w,h,u,open){const id='bub'+(++uid)+'_';const r=u*.52,o=u*.02,out=[[],[]],pts=[],arc=Math.PI*r/2;
  const segs=[['r',h-2*r],['c',0],['b',w-2*r],['c',1],['l',h-2*r]];if(!open)segs.push(['c',2],['t',w-2*r],['c',3]);
  const total=segs.reduce((a,[k,v])=>a+(k==='c'?arc:v),0),n=Math.max(8,Math.round(total/(u*.74)));
  for(let i=0;i<n;i++){let p=total*(i+.5)/n;for(const [k,v] of segs){const L=k==='c'?arc:v;if(p>L){p-=L;continue}
      if(k==='r')pts.push([w+o,r+p,0]);else if(k==='b')pts.push([w-r-p,h+o,90]);else if(k==='l')pts.push([-o,h-r-p,180]);else if(k==='t')pts.push([r+p,-o,270]);
      else{const a=v*90+p/arc*90,q=a*Math.PI/180,cx=v===0||v===3?w-r:r,cy=v<2?h-r:r;pts.push([cx+Math.cos(q)*(r+o),cy+Math.sin(q)*(r+o),a])}break}}
  pts.forEach(([x,y,a],i)=>{const c=cols[i%cols.length];out[i%2].push(`<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${a.toFixed(0)})"><circle cx="${u*.1}" r="${u*.4}" fill="url(#${id}${i%cols.length})"/><rect x="${-u*.045}" y="${-u*.05}" width="${u*.08}" height="${u*.1}" fill="#1c2420"/><ellipse cx="${u*.13}" rx="${u*.145}" ry="${u*.1}" fill="${c}"/><ellipse cx="${u*.12}" cy="${-u*.035}" rx="${u*.055}" ry="${u*.022}" fill="#fff" opacity=".75"/></g>`)});
  const defs=cols.map((c,i)=>`<radialGradient id="${id}${i}"><stop offset="0" stop-color="${c}" stop-opacity=".8"/><stop offset=".45" stop-color="${c}" stop-opacity=".25"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient>`).join('');
  const m=u*.6,W=w+2*m,H=h+2*m;return `<svg style="left:${-m}px;top:${-m}px" width="${W}" height="${H}" viewBox="${-m} ${-m} ${W} ${H}"><defs>${defs}</defs><g class=lta>${out[0].join('')}</g><g class=ltb>${out[1].join('')}</g></svg>`}
function bunting(cols,w,u){const n=Math.max(5,Math.round(w/(u*.5))),s=w/n;let p='';for(let i=0;i<n;i++)p+=`<path d="M${(s*(i+.08)).toFixed(1)} 0H${(s*(i+.92)).toFixed(1)}L${(s*(i+.5)).toFixed(1)} ${(u*.44).toFixed(1)}Z" fill="${cols[i%cols.length]}"/>`;
  return p+`<path d="M0 0H${w}" stroke="rgba(255,255,255,.55)" stroke-width="${u*.07}"/>`}
/* the main colour of an album cover, as [hue, saturation]; null for black and white ones */
const seen={};
function coverColour(url){return seen[url]||(seen[url]=new Promise(done=>{const im=new Image();im.crossOrigin='anonymous';im.onerror=()=>done(null);
  im.onload=()=>{try{const c=document.createElement('canvas');c.width=c.height=24;const g=c.getContext('2d');g.drawImage(im,0,0,24,24);const p=g.getImageData(0,0,24,24).data,bin=new Array(24).fill(0),X=new Array(24).fill(0),Y=new Array(24).fill(0);let all=0;
    for(let i=0;i<p.length;i+=4){const r=p[i]/255,q=p[i+1]/255,b=p[i+2]/255,M=Math.max(r,q,b),m=Math.min(r,q,b),d=M-m;if(d<.08||M<.12)continue;
      let h=M===r?(q-b)/d%6:M===q?(b-r)/d+2:(r-q)/d+4;h=(h*60+360)%360;const k=Math.floor(h/15),w=Math.sqrt(d);bin[k]+=w;all+=w;X[k]+=Math.cos(h*Math.PI/180)*w;Y[k]+=Math.sin(h*Math.PI/180)*w}
    if(all<18)return done(null);const near=(a,k)=>a[(k+23)%24]+a[k]+a[(k+1)%24],sum=bin.map((v,k)=>near(bin,k)),k=sum.indexOf(Math.max(...sum));done([Math.round((Math.atan2(near(Y,k),near(X,k))*180/Math.PI+360)%360),Math.min(62,Math.round(30+all/576*70))])}catch(e){done(null)}};im.src=/^https:\/\/[\w.-]+\.scdn\.co\//.test(url)?'/art?u='+encodeURIComponent(url):url}))}  // by way of the jukebox: a page may only read pixels from its own server
class Bubble{
  /* box: the screen it lives in. opts.still: no movement. opts.art: the cover behind it. opts.corner: called when it hits a corner dead on.
     opts.bounce: seconds to bounce, shrinking on the way, before it parks in opts.slot. No slot: it bounces for ever. opts.scale: text size */
  constructor(box,opts={}){this.box=box;this.o=opts;this.live=true;this.want=this.rate=1;this.c=0;this.k=1;
    if(!document.getElementById('bubcss')){const s=document.createElement('style');s.id='bubcss';s.textContent=CSS;document.head.appendChild(s)}
    this.dim=document.createElement('div');this.dim.className='bdim';this.el=document.createElement('div');this.el.className='bub';
    this.el.innerHTML='<div class=in><div class=sq><div class=top></div><div class=card><div class=clip><svg class=fr></svg></div><svg class=ov></svg><div class=lts></div><span class=tx></span><div class=by></div></div></div></div>';box.append(this.dim,this.el);
    this.inner=this.el.querySelector('.in');this.card=this.el.querySelector('.card');this.el.addEventListener('animationend',e=>{if(/^bh/.test(e.animationName))this.el.classList.remove('hx','hy')});
    this.onlook=()=>{this.dress();this.fit()};addEventListener('themechange',this.onlook);if(!opts.still){this.el.classList.add('go');this.tw=setInterval(()=>this.el.classList.toggle('tw'),850)}this.dress();this.tint(opts.art);
    if(window.ResizeObserver){this.ro=new ResizeObserver(()=>{if(this.box.clientWidth!==this.W||this.box.clientHeight!==this.H)this.fit()});this.ro.observe(box)}}
  /* a new size, look or text: carry on from the same place */
  fit(){const [x,y]=this.here(),old=this.run;this.size();if(this.parked)return this.park(true);if(!this.vx)return;this.run=null;this.x=x;this.y=y;this.leg();if(old)old.cancel()}
  /* put on the current look */
  dress(){const t=this.t0=look(),kind=t.line[0],L=this.el.classList;this.cap=CAPS[t.name];this.cols=t.line.slice(1);
    L.toggle('capped',!!this.cap);L.toggle('lit',kind==='lights');L.toggle('bunt',kind==='bunting'&&!this.cap);this.kind=kind;
    this.el.style.setProperty('--gold',t.gold);this.el.style.setProperty('--g',t.glow[1]);
    this.el.querySelector('.top').innerHTML=t.chars?`<div class=pk>${Theme.pic(pick(t.chars))}</div>`:'<div class=eqz>'+this.cols.concat(this.cols[0]).map((c,i)=>`<i style="--c:${c};animation-delay:${-i*.37}s;animation-duration:${.55+.13*wob(i)}s"></i>`).join('')+'</div>';
    this.colour();this.paint()}
  colour(){this.c=(this.c+1)%this.cols.length;this.el.style.setProperty('--b',this.cols[this.c])}
  /* glass the colour of the cover behind it; a black and white cover takes the season's colour instead */
  paint(){const s=this.el.style,h=this.hue;s.setProperty('--t1',h?`hsla(${h[0]},${h[1]}%,25%,1)`:this.t0.glow[0]);s.setProperty('--t2',h?`hsla(${h[0]},${h[1]}%,11%,1)`:'#10131a')}
  tint(url){this.art=url;if(!url){this.hue=null;return this.paint()}coverColour(url).then(h=>{if(this.art===url){this.hue=h;this.paint()}})}
  set(text,by){this.el.querySelector('.tx').textContent=text;const b=this.el.querySelector('.by');b.textContent='';
    if(by){b.append('from ');const n=document.createElement('b');n.textContent=by;b.append(n)}
    this.len=[...text].length;this.fit()}
  size(){const W=this.box.clientWidth,H=this.box.clientHeight,n=this.len||1,u=H*(n<=18?.074:n<=40?.06:.05)*(this.o.scale||1);
    this.el.style.fontSize=u+'px';this.el.style.width='max-content';this.el.style.maxWidth=W*(n<=40?.44:.48)+'px';
    const w=this.card.offsetWidth,h=this.card.offsetHeight,fr=this.el.querySelector('.fr'),ov=this.el.querySelector('.ov'),k=this.cap&&this.cap[0];
    fr.innerHTML=k==='drip'?cap(this.cap,w,u):this.kind==='bunting'&&!k?bunting(this.cols,w,u):'';ov.innerHTML=k&&k!=='drip'?cap(this.cap,w,u):'';
    this.el.querySelector('.lts').innerHTML=this.kind==='lights'?lights(this.cols,w,h,u,!!k):'';
    for(const s of [fr,ov]){s.style.left=s.style.top=0;s.setAttribute('width',w);s.setAttribute('height',h)}
    this.W=W;this.H=H;this.w=this.el.offsetWidth;this.h=this.el.offsetHeight+u*.5;
    const s=this.o.slot&&this.o.slot(W,H);this.end=s?Math.min(.85,s.w/this.w,s.h/this.h):1}
  scale(k){this.k=k;this.inner.style.transform=k===1?'':`scale(${k.toFixed(3)})`}
  /* how far in from its full-size box the shrunken card really starts */
  inset(){return [this.w*(1-this.k)/2,this.el.offsetHeight*(1-this.k)/2]}
  /* glide to the corner and stay there */
  park(now){const from=this.here(),s=this.o.slot(this.W,this.H),old=this.run;this.run=null;this.vx=this.vy=0;this.parked=true;this.scale(this.end);
    const [ix,iy]=this.inset(),x=s.right-this.w+ix,y=s.bottom-this.h+iy+(this.h-this.el.offsetHeight)*(1-this.k),r=this.tilt||0;this.at(x,y);if(old)old.cancel();
    if(!now&&this.el.animate)this.el.animate([{transform:`translate3d(${from[0].toFixed(1)}px,${from[1].toFixed(1)}px,0) rotate(${r}deg)`},{transform:this.el.style.transform}],{duration:1500,easing:'cubic-bezier(.45,0,.2,1)'})}
  at(x,y,r=0){this.x=x;this.y=y;this.el.style.transform=`translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) rotate(${r}deg)`}
  centre(){this.at((this.W-this.w)/2,(this.H-this.h)/2)}
  /* straight in: for the preview */
  start(){this.size();this.at(this.W*.12,this.H*.14);this.el.classList.add('on');this.go()}
  /* centre stage first, then off it goes */
  reveal(ms=3500){this.size();this.centre();const big=Math.min(this.o.slot?1.6:1.8,this.W*.86/this.w,this.H*.76/this.h);
    this.inner.style.transition='none';this.inner.style.transform='scale(.3)';void this.el.offsetWidth;this.inner.style.transition='';
    this.dim.classList.add('on');this.el.classList.add('on');this.inner.style.transform=`scale(${big})`;
    if(!this.o.still)setTimeout(()=>{if(this.live)this.throw(this.W/2,this.H/2,18,()=>Math.random()*6.283,.42)},180);
    this.t=setTimeout(()=>{if(!this.live)return;this.dim.classList.remove('on');this.inner.style.transform='';
      if(this.o.slot&&(this.o.still||!this.o.bounce||!this.el.animate))this.park();else if(this.o.still)this.at((this.W-this.w)/2,this.H-this.h-this.H*.03);else this.go()},ms)}
  go(){if(this.o.still||this.vx||!this.el.animate)return;this.vx=this.W*.15*(Math.random()<.5&&this.x>this.W*.2?-1:1);this.vy=this.W*.098;
    if(this.o.slot){this.t1=Date.now();this.t=setTimeout(()=>{if(this.live)this.park()},this.o.bounce*1000)}this.leg()}
  /* one straight run from here to the next wall. The browser moves it by itself, so nothing on the page has to run in between.
     Moving it from a script made the TV work out every snowflake and light 60 times a second as well */
  leg(){if(!this.live)return;if(this.t1)this.scale(1-(1-this.end)*Math.min(1,(Date.now()-this.t1)/this.o.bounce/1000));  // a little smaller at every wall
    const [ix,iy]=this.inset(),nx=-ix,ny=-iy,mx=Math.max(nx,this.W-this.w+ix),my=Math.max(ny,this.H-this.h+iy),x=Math.min(mx,Math.max(nx,this.x)),y=Math.min(my,Math.max(ny,this.y));
    const tx=mx>nx?(this.vx>0?mx-x:x-nx)/Math.abs(this.vx):1/0,ty=my>ny?(this.vy>0?my-y:y-ny)/Math.abs(this.vy):1/0,t=Math.min(tx,ty);if(t===1/0)return;
    const r=this.tilt=this.vx>0?1.2:-1.2,go=(x,y)=>({transform:`translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) rotate(${r}deg)`}),ex=mx>nx?x+this.vx*t:x,ey=my>ny?y+this.vy*t:y;
    this.at(x,y,r);const a=this.run=this.el.animate([go(x,y),go(ex,ey)],{duration:Math.max(1,t*1000),fill:'forwards'});a.playbackRate=this.rate;
    a.onfinish=()=>{if(!this.live||a!==this.run)return;const hx=tx-t<.02?Math.sign(this.vx):0,hy=ty-t<.02?Math.sign(this.vy):0;if(hx)this.vx*=-1;if(hy)this.vy*=-1;
      this.at(ex,ey,r);this.hit(hx,hy,nx,ny,mx,my);this.leg();a.cancel()}}
  /* where it's got to in the middle of a run */
  here(){const t=this.run&&this.run.currentTime||0;return [this.x+(this.vx||0)*t/1000,this.y+(this.vy||0)*t/1000]}
  /* 1 is normal; a paused song slows it to a drift. It eases rather than jerks */
  get speed(){return this.want}
  set speed(v){if(v===this.want)return;this.want=v;clearInterval(this.easing);this.easing=setInterval(()=>{this.rate+=(v-this.rate)*.3;if(Math.abs(v-this.rate)<.02){this.rate=v;clearInterval(this.easing)}if(this.run)this.run.playbackRate=this.rate},120)}
  hit(hx,hy,nx,ny,mx,my){this.colour();this.el.classList.remove('hx','hy');requestAnimationFrame(()=>this.el.classList.add(hx?'hx':'hy'));
    const near=this.H*.03,corner=(this.x<nx+near||this.x>mx-near)&&(this.y<ny+near||this.y>my-near);if(corner&&this.o.corner)this.o.corner();
    const px=hx<0?0:hx>0?this.W:this.x+this.w/2,py=hy<0?0:hy>0?this.H:this.y+this.h/2;
    this.throw(px,py,8,()=>hx?(hx<0?0:Math.PI)+(Math.random()-.5)*2.4:(hy<0?1:-1)*Math.PI/2+(Math.random()-.5)*2.4,.12)}
  /* a handful of whatever falls in this look: snowflakes, eggs, hearts... Plain: musical notes */
  throw(px,py,n,angle,far){const t=this.t0;for(let i=0;i<n;i++){const d=document.createElement('div');d.className='bdot';const s=this.H*(.026+Math.random()*.02),k=this.H*far*(.6+Math.random()),a=angle();
      d.style.cssText=`left:${px-s/2}px;top:${py-s/2}px;width:${s}px;height:${s}px;--x:${Math.cos(a)*k}px;--y:${Math.sin(a)*k}px;--r:${Math.random()*360-180}deg`;
      d.innerHTML=t.fall?Theme.pic(pick(t.fall)):`<svg viewBox="0 0 100 100"><path d="M38 76V20l44-10v54" fill="none" stroke="${pick(this.cols)}" stroke-width="10"/><ellipse cx="26" cy="78" rx="16" ry="12" fill="${this.cols[this.c]}"/><ellipse cx="70" cy="66" rx="16" ry="12" fill="${this.cols[this.c]}"/></svg>`;
      this.box.appendChild(d);setTimeout(()=>d.remove(),920)}}
  stop(){this.live=false;clearInterval(this.tw);if(this.ro)this.ro.disconnect();removeEventListener('themechange',this.onlook);clearTimeout(this.t);clearInterval(this.easing);if(this.run){const [x,y]=this.here();this.at(x,y,this.vx>0?1.2:-1.2);this.run.cancel();this.run=null}this.el.classList.remove('on');this.dim.classList.remove('on');const e=this.el,d=this.dim;setTimeout(()=>{e.remove();d.remove()},700)}
}
window.Bubble=Bubble;
})();
