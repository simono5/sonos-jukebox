// The guide: a few pictures that show guests what they can do. It opens by itself the first time, then from the ? button.
const SEEN='jukebox-guide';
function guideSteps(){return [
  ['add','Add a song',`Search for a song or artist${OPT.claude?', or describe a mood,':''} and tap <b>Add</b>. It joins the queue and plays on the speakers.`],
  OPT.comments&&['comment','Leave a comment','After you add a song, tap <b>💬 Leave a comment</b>. It bounces around the TV when your song plays.'],
  ['bump','Vote for songs','In <b>Up next</b>, tap <b>👍 Bump</b> on the songs you want to hear. The most votes plays first.'],
  ['react','Send some emojis',`Love what’s playing? Tap an emoji and it floats up the TV. Tap as often as you like.${OPT.skip?' Not keen? Tap <b>Vote to skip</b>.':''}`],
  ['recap','See the favourites','<b>Recap</b> shows the songs that got the most emojis and votes. Tap <b>Again</b> to hear one once more.']].filter(Boolean)}
let gAt=0,gN=0;
function openGuide(){const S=guideSteps(),box=$('#gsteps');gN=S.length;
  box.innerHTML=S.map(([k,h,p],i)=>`<section aria-label="${i+1} of ${gN}"><img src="${esc(GUIDE_PICS[k])}" width=780 height=600 alt=""><h4>${h}</h4><p>${p}</p></section>`).join('');
  $('#gdots').innerHTML='<i></i>'.repeat(gN);
  openSheet('#gsheet',()=>{try{localStorage.setItem(SEEN,'1')}catch(e){}});
  box.scrollLeft=0;gMark(0);setTimeout(()=>$('#gtitle').focus({preventScroll:true}),60)}
function gMark(i){gAt=i;[...$('#gdots').children].forEach((d,k)=>d.classList.toggle('on',k===i));
  $('#gback').style.visibility=i?'':'hidden';$('#gnext').textContent=i===gN-1?'Let’s go!':'Next';
  [...$('#gsteps').children].forEach((s,k)=>s.setAttribute('aria-hidden',k!==i))}
function gGo(i){const b=$('#gsteps');b.scrollTo({left:i*b.clientWidth,behavior:CALM.matches?'auto':'smooth'})}
$('#gsteps').addEventListener('scroll',()=>{const b=$('#gsteps'),i=Math.max(0,Math.min(gN-1,Math.round(b.scrollLeft/b.clientWidth)));if(i!==gAt)gMark(i)},{passive:true});
$('#gnext').onclick=()=>gAt>=gN-1?closeSheet():gGo(gAt+1);
$('#gback').onclick=()=>gGo(Math.max(0,gAt-1));
$('#gsheet').addEventListener('keydown',e=>{if(e.key==='ArrowRight'){e.preventDefault();gGo(Math.min(gN-1,gAt+1))}if(e.key==='ArrowLeft'){e.preventDefault();gGo(Math.max(0,gAt-1))}});
{let seen=false;try{seen=!!localStorage.getItem(SEEN)}catch(e){}
  if(!seen)setTimeout(()=>{if(!sheetOpen&&!document.body.classList.contains('searching'))openGuide()},500)}
