// Reloads the page after an update, and sends errors that happen in the browser to the jukebox log. Kept until the server can be reached.
(function(){
  const q=[];let sent=0;
  function flush(){if(!q.length)return;const m=q[0];
    _fetch('/api/client-log',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(m)})
      .then(()=>{q.shift();if(q.length)flush()}).catch(()=>{})}
  function report(message){if(sent>=20)return;sent++;
    q.push({message:String(message).slice(0,300),page:location.pathname,at:new Date().toLocaleTimeString('en-GB')});flush()}
  const _fetch=window.fetch.bind(window);let lost=false;
  window.fetch=async function(u,o){try{const r=await _fetch(u,o);lost=false;version(r);return r}
    catch(e){if(!lost&&!(e&&e.name==='AbortError')){lost=true;report("Couldn't reach the jukebox: "+String(u).split('?')[0]+' ('+(e&&e.message||e)+')')}throw e}};
  // After an update the page that's already open is the old one: reload it, but never under someone's fingers
  let mine=null,stale=false,touched=false;
  addEventListener('change',e=>{if(e.target.form&&e.target.type!=='range')touched=true},true);
  function busy(){return touched||!!document.querySelector('.sheet.show')||
    [...document.querySelectorAll('textarea,input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range])')].some(i=>i.value!==i.defaultValue)}
  function refresh(){if(busy())setTimeout(refresh,3000);else location.reload()}
  function version(r){const v=r.headers.get('X-Jukebox');if(!v)return;if(mine===null)mine=v;else if(v!==mine&&!stale){stale=true;setTimeout(refresh,500)}}
  addEventListener('error',e=>{if(e.message)report(e.message+' at '+(e.filename||'').split('/').pop().split('?')[0]+':'+e.lineno)});
  addEventListener('unhandledrejection',e=>{const m=e.reason&&e.reason.message||String(e.reason);if(!/fetch|network|load failed/i.test(m))report('Unhandled: '+m)});
  setInterval(flush,15000);
})();
