"use strict";
(()=>{
 const $=s=>document.querySelector(s),c=$("#world-map"),ctx=c.getContext("2d"),W=c.width,H=c.height,SPAN=6000,PIXELS=1536;
 const image=new Image(),ref={x:2495,y:-1681.5,z:13.5},m={x:ref.x,y:ref.y,zoom:1,cx:.5,cy:.5,drag:null,token:null,loaded:false,verified:true};
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 const toUV=(x,y)=>[(x+3000)/SPAN,(3000-y)/SPAN];
 const fromUV=(u,v)=>[u*SPAN-3000,3000-v*SPAN];
 const round=v=>Math.round(v*1000)/1000;
 function bound(){const h=.5/m.zoom;m.cx=clamp(m.cx,h,1-h);m.cy=clamp(m.cy,h,1-h)}
 function px(u,v){return [(u-m.cx)*W*m.zoom+W/2,(v-m.cy)*H*m.zoom+H/2]}
 function raw(ev){const r=c.getBoundingClientRect();return [(ev.clientX-r.left)*W/r.width,(ev.clientY-r.top)*H/r.height]}
 function update(){if(!m.loaded)return;bound();ctx.clearRect(0,0,W,H);ctx.drawImage(image,(m.cx-.5/m.zoom)*PIXELS,(m.cy-.5/m.zoom)*PIXELS,PIXELS/m.zoom,PIXELS/m.zoom,0,0,W,H);
 const [x,y]=px(...toUV(m.x,m.y)),[rx,ry]=px(...toUV(ref.x,ref.y));
 function marker(x,y,color,label){if(x<0||x>W||y<0||y>H)return;ctx.beginPath();ctx.arc(x,y,9,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();ctx.strokeStyle="#16201f";ctx.lineWidth=2;ctx.stroke();ctx.fillStyle="#10171a";ctx.font="bold 12px system-ui";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(label,x,y)}
 marker(rx,ry,"#8dcaff","R");marker(x,y,"#b9f08b","+");
 $("#world-x").value=m.x;$("#world-y").value=m.y;$("#world-zoom").textContent=m.zoom.toFixed(1)+"×";
 const col=clamp(Math.floor((m.x+3000)/500),0,11),row=clamp(Math.floor((3000-m.y)/500),0,11);$("#world-tile").textContent="Тайл radar"+String(row*12+col).padStart(2,"0")+" · ряд "+row+" · столбец "+col;
 $("#world-check").textContent=m.verified?"Текущая проверенная площадка · Z 13,5":"Новая точка · Z ещё не проверено в GTA.";
 }
 function select(x,y){m.x=round(clamp(x,-3000,3000));m.y=round(clamp(y,-3000,3000));m.verified=m.x===ref.x&&m.y===ref.y;update()}
 function recenter(){[m.cx,m.cy]=toUV(m.x,m.y);update()}
 function zoom(n){m.zoom=clamp(n,1,6);recenter()}
 image.onload=()=>{m.loaded=true;update();$("#world-log").textContent="Подложка готова. X/Y по сетке игры; высота требует проверки."};
 image.onerror=()=>$("#world-log").textContent="Не удалось загрузить локальную карту.";
 c.addEventListener("pointerdown",ev=>{if(!m.loaded)return;const [x,y]=raw(ev);m.drag={x,y,cx:m.cx,cy:m.cy,id:ev.pointerId,moved:false};c.setPointerCapture(ev.pointerId)});
 c.addEventListener("pointermove",ev=>{const d=m.drag;if(!d||d.id!==ev.pointerId)return;const [x,y]=raw(ev);if(Math.hypot(x-d.x,y-d.y)>4)d.moved=true;if(d.moved&&m.zoom>1){m.cx=d.cx-(x-d.x)/(W*m.zoom);m.cy=d.cy-(y-d.y)/(H*m.zoom);update()}});
 function end(ev){const d=m.drag;if(!d||d.id!==ev.pointerId)return;const [x,y]=raw(ev);if(!d.moved&&ev.type!=="pointercancel")select(...fromUV(m.cx+(x-W/2)/(W*m.zoom),m.cy+(y-H/2)/(H*m.zoom)));m.drag=null;if(c.hasPointerCapture(ev.pointerId))c.releasePointerCapture(ev.pointerId)}
 c.addEventListener("pointerup",end);c.addEventListener("pointercancel",end);
 $("#world-plus").onclick=()=>zoom(m.zoom+.5);$("#world-minus").onclick=()=>zoom(m.zoom-.5);$("#world-reset").onclick=()=>zoom(1);$("#world-recenter").onclick=recenter;
 $("#world-current").onclick=()=>{select(ref.x,ref.y);recenter()};
 for(const id of ["world-x","world-y"]){$(("#"+id)).onchange=()=>{const x=Number($("#world-x").value),y=Number($("#world-y").value);if(Number.isFinite(x)&&Number.isFinite(y))select(x,y);recenter()}}
 $("#world-save").onclick=async()=>{if(!m.token)return;$("#world-save").disabled=true;try{const r=await fetch("/api/location",{method:"POST",headers:{"Content-Type":"application/json","X-Scene-Token":m.token},body:JSON.stringify({x:m.x,y:m.y})});const j=await r.json();$("#world-log").textContent=r.ok?j.message:j.error;if(r.ok)window.dispatchEvent(new CustomEvent("gta-location-saved",{detail:{x:m.x,y:m.y}}))}catch(e){$("#world-log").textContent=e.message}finally{$("#world-save").disabled=false}};
 fetch("/api/scene").then(r=>r.json()).then(j=>{m.token=j.token;if(j.location){m.x=j.location.x;m.y=j.location.y;m.verified=j.location.verified}image.src="/world-map.png"}).catch(e=>$("#world-log").textContent=e.message);
})();
