// ←→ / スペース / クリックでめくる。F キーで全画面。URL の #3 で3枚目へ。
(function(){
  const s=[...document.querySelectorAll('.slide')];let i=0;
  const title=document.title;
  s.forEach((el,n)=>{const f=document.createElement('div');f.className='footer';
    f.innerHTML=`<span>${title}</span><span>${n+1} / ${s.length}</span>`;el.appendChild(f);});
  const hud=document.createElement('div');hud.className='hud';hud.textContent='← → でめくる / F で全画面 / Ctrl+P でPDF保存';document.body.appendChild(hud);setTimeout(()=>hud.style.display='none',5000);
  function fit(){const k=Math.min(innerWidth/1280,innerHeight/720)*0.98;
    s.forEach(el=>el.style.transform=`translate(-50%,-50%) scale(${k})`);}
  function go(n){i=Math.max(0,Math.min(s.length-1,n));s.forEach((el,j)=>el.classList.toggle('active',j===i));history.replaceState(null,'','#'+(i+1));}
  addEventListener('keydown',e=>{
    if(['ArrowRight','PageDown',' ','Enter'].includes(e.key)){go(i+1);e.preventDefault();}
    if(['ArrowLeft','PageUp','Backspace'].includes(e.key)){go(i-1);e.preventDefault();}
    if(e.key==='Home')go(0); if(e.key==='End')go(s.length-1);
    if(e.key==='f'||e.key==='F'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();}
  });
  addEventListener('click',e=>{if(e.target.closest('a,pre,code'))return;go(e.clientX>innerWidth/3?i+1:i-1);});
  addEventListener('resize',fit);fit();go((parseInt(location.hash.slice(1))||1)-1);
})();
