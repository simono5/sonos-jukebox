// The message that bounces round the TV. The phone's preview uses exactly the same code, so what you see is what they get.
(function(){
const COLOURS=['#ffd166','#7ae582','#6fd0ff','#ff9ec4','#cdb0ff','#ffab73'];
const CSS=`
.bub{position:absolute;left:0;top:0;will-change:transform;z-index:4;pointer-events:none;opacity:0;transition:opacity .35s}
.bub.on{opacity:1}
.bub .in{transform-origin:50% 50%;transition:transform .9s cubic-bezier(.3,1.35,.5,1)}
.bub .sq{position:relative;background:var(--b);color:#17131f;border-radius:1.1em;padding:.62em .95em .68em;font-weight:900;line-height:1.16;letter-spacing:-.012em;text-align:center;overflow-wrap:anywhere;box-shadow:0 .5em 1.6em rgba(0,0,0,.45),inset 0 -.14em 0 rgba(0,0,0,.13),inset 0 .1em 0 rgba(255,255,255,.45);transition:background .25s}
.bub .sq::after{content:"";position:absolute;left:1.5em;bottom:-.52em;border:.56em solid transparent;border-top-color:var(--b);border-bottom:0;border-left-width:.2em;transition:border-color .25s}
.bub .by{position:absolute;right:.7em;bottom:-1.02em;max-width:86%;background:#17131f;color:#fff;font-size:.52em;font-weight:800;line-height:1.2;letter-spacing:0;padding:.42em .85em;border-radius:2em;transform:rotate(-3deg);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;box-shadow:0 .3em .8em rgba(0,0,0,.4)}
.bub .by:empty{display:none}.bub .by b{color:var(--b)}
.bub.hx .sq{animation:bhx .34s ease-out}.bub.hy .sq{animation:bhy .34s ease-out}
@keyframes bhx{0%{transform:scale(1)}35%{transform:scale(.84,1.12)}70%{transform:scale(1.05,.97)}100%{transform:scale(1)}}
@keyframes bhy{0%{transform:scale(1)}35%{transform:scale(1.1,.8)}70%{transform:scale(.97,1.05)}100%{transform:scale(1)}}
.bdim{position:absolute;left:0;top:0;right:0;bottom:0;background:rgba(5,5,12,.72);z-index:3;opacity:0;transition:opacity .7s;pointer-events:none}.bdim.on{opacity:1}
.bdot{position:absolute;z-index:4;border-radius:50%;pointer-events:none;animation:bdot .6s ease-out forwards}
@keyframes bdot{to{transform:translate3d(var(--x),var(--y),0) scale(.2);opacity:0}}`;
class Bubble{
  /* box: the screen it lives in. opts.still: no movement. opts.corner: called when it hits a corner dead on */
  constructor(box,opts={}){this.box=box;this.o=opts;this.live=true;this.speed=1;this.c=Math.floor(Math.random()*COLOURS.length);
    if(!document.getElementById('bubcss')){const s=document.createElement('style');s.id='bubcss';s.textContent=CSS;document.head.appendChild(s)}
    this.dim=document.createElement('div');this.dim.className='bdim';this.el=document.createElement('div');this.el.className='bub';
    this.el.innerHTML='<div class=in><div class=sq><span class=tx></span><div class=by></div></div></div>';box.append(this.dim,this.el);
    this.inner=this.el.querySelector('.in');this.el.addEventListener('animationend',()=>this.el.classList.remove('hx','hy'));this.colour()}
  colour(){this.c=(this.c+1)%COLOURS.length;this.el.style.setProperty('--b',COLOURS[this.c])}
  set(text,by){this.el.querySelector('.tx').textContent=text;const b=this.el.querySelector('.by');b.textContent='';
    if(by){b.append('from ');const n=document.createElement('b');n.textContent=by;b.append(n)}
    this.len=[...text].length;this.size()}
  size(){const W=this.box.clientWidth,H=this.box.clientHeight,n=this.len||1;
    this.el.style.fontSize=H*(n<=18?.078:n<=40?.062:.05)+'px';this.el.style.width='max-content';this.el.style.maxWidth=W*(n<=40?.44:.48)+'px';
    this.W=W;this.H=H;this.w=this.el.offsetWidth;this.h=this.el.offsetHeight+H*.035}
  at(x,y,r=0){this.x=x;this.y=y;this.el.style.transform=`translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) rotate(${r}deg)`}
  centre(){this.at((this.W-this.w)/2,(this.H-this.h)/2)}
  /* straight in: for the preview */
  start(){this.size();this.at(this.W*.12,this.H*.14);this.el.classList.add('on');this.go()}
  /* centre stage first, then off it goes */
  reveal(ms=3500){this.size();this.centre();const big=Math.min(1.9,this.W*.86/this.w,this.H*.7/this.h);
    this.inner.style.transition='none';this.inner.style.transform='scale(.3)';void this.el.offsetWidth;this.inner.style.transition='';
    this.dim.classList.add('on');this.el.classList.add('on');this.inner.style.transform=`scale(${big})`;
    this.t=setTimeout(()=>{if(!this.live)return;this.dim.classList.remove('on');this.inner.style.transform='';
      if(this.o.still)this.at((this.W-this.w)/2,this.H-this.h-this.H*.03);else this.go()},ms)}
  go(){if(this.o.still||this.vx)return;this.vx=this.W*.15*(Math.random()<.5&&this.x>this.W*.2?-1:1);this.vy=this.W*.098;let last=performance.now(),ease=0;
    const step=now=>{if(!this.live)return;const dt=Math.min(.05,(now-last)/1000);last=now;ease+=(this.speed-ease)*Math.min(1,dt*2);
      if(this.box.clientWidth!==this.W||this.box.clientHeight!==this.H)this.size();
      let x=this.x+this.vx*dt*ease,y=this.y+this.vy*dt*ease;const mx=Math.max(0,this.W-this.w),my=Math.max(0,this.H-this.h);let hx=0,hy=0;
      if(x<=0){x=0;hx=-1;this.vx=Math.abs(this.vx)}else if(x>=mx){x=mx;hx=1;this.vx=-Math.abs(this.vx)}
      if(y<=0){y=0;hy=-1;this.vy=Math.abs(this.vy)}else if(y>=my){y=my;hy=1;this.vy=-Math.abs(this.vy)}
      this.at(x,y,this.vx>0?1.2:-1.2);if(hx||hy)this.hit(hx,hy,mx,my);this.raf=requestAnimationFrame(step)};
    this.raf=requestAnimationFrame(step)}
  hit(hx,hy,mx,my){this.colour();this.el.classList.remove('hx','hy');void this.el.offsetWidth;this.el.classList.add(hx?'hx':'hy');
    const near=this.H*.03,corner=(this.x<near||this.x>mx-near)&&(this.y<near||this.y>my-near);if(corner&&this.o.corner)this.o.corner();
    const px=hx<0?0:hx>0?this.W:this.x+this.w/2,py=hy<0?0:hy>0?this.H:this.y+this.h/2;
    for(let i=0;i<8;i++){const d=document.createElement('div');d.className='bdot';const s=this.H*(.008+Math.random()*.012),k=this.H*(.06+Math.random()*.1);
      const a=hx?(hx<0?0:Math.PI)+(Math.random()-.5)*2.4:(hy<0?1:-1)*Math.PI/2+(Math.random()-.5)*2.4;
      d.style.cssText=`left:${px-s/2}px;top:${py-s/2}px;width:${s}px;height:${s}px;background:${COLOURS[(this.c+5)%6]};--x:${Math.cos(a)*k}px;--y:${Math.sin(a)*k}px`;
      this.box.appendChild(d);setTimeout(()=>d.remove(),620)}}
  stop(){this.live=false;clearTimeout(this.t);cancelAnimationFrame(this.raf);this.el.classList.remove('on');this.dim.classList.remove('on');const e=this.el,d=this.dim;setTimeout(()=>{e.remove();d.remove()},700)}
}
window.Bubble=Bubble;
})();
