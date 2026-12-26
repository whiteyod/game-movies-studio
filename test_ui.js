const fs=require("fs"),vm=require("vm"),assert=require("assert");
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.width=640;this.height=tag==="#elevation"?300:520;this.validity={valid:true};this.attrs={};this.value="";this.listeners={};this.capture=null;}
 append(...children){this.children.push(...children)}
 replaceChildren(...v){this.children=v}
 setAttribute(k,v){this.attrs[k]=v}
 getContext(){return new Proxy({}, {get(t,k){return t[k]||(()=>{})}})}
 querySelector(){return new Element("small")}
 addEventListener(name,fn){this.listeners[name]=fn}
 getBoundingClientRect(){return {left:0,top:0,width:this.width,height:this.height}}
 setPointerCapture(id){this.capture=id}
 hasPointerCapture(id){return this.capture===id}
 releasePointerCapture(){this.capture=null}
}
const ids=new Map,el=s=>ids.get(s)||((ids.set(s,new Element(s))),ids.get(s));
const tabs=["actors","camera","timeline","shoot"].map(x=>{const y=new Element("button");y.dataset.tab=x;return y});
const doc={querySelector:el,querySelectorAll:s=>s===".tab"?tabs:[],createElement:t=>new Element(t),createTextNode:t=>t};
const src=fs.readFileSync("example.txt","utf8");
const env={document:doc,console,fetch:()=>Promise.resolve({json:()=>Promise.resolve({scene:src,example:src,token:"test"})}),window:{confirm:()=>true},confirm:()=>true};
vm.createContext(env);vm.runInContext(fs.readFileSync("app.js","utf8"),env);
const get=code=>vm.runInContext(code,env);
setImmediate(()=>{
 assert.equal(el("#log").textContent,"Редактор готов. GTA не изменена.");
 assert(el("#setup").children.length>=2);
 const map=el("#map"),scale=get("state.map.scale"),x=get("state.scene[2][2]"),y=get("state.scene[2][3]");
 const ev=(a,b)=>({clientX:320+a*scale,clientY:260-b*scale,pointerId:1,preventDefault(){}});
 map.listeners.pointerdown(ev(x,y)); map.listeners.pointermove(ev(x+2,y+1));map.listeners.pointerup(ev(x+2,y+1));
 assert.equal(get("state.scene[2][2]"),-3.15);assert.equal(get("state.scene[2][3]"),1);
 el("#undo").onclick();assert.equal(get("state.scene[2][2]"),x);
 const cx0=get("state.scene[4][1]"),cy0=get("state.scene[4][2]");
 const v0=(a,b)=>({clientX:320+a*get("state.map.scale"),clientY:260-b*get("state.map.scale"),pointerId:1,preventDefault(){}});
 map.listeners.pointerdown(v0(cx0,cy0));map.listeners.pointermove(v0(cx0+1,cy0));map.listeners.pointerup(v0(cx0+1,cy0));
 assert.equal(get("state.scene[4][1]"),-.84);el("#undo").onclick();assert.equal(get("state.scene[4][1]"),cx0);

 tabs[1].onclick();assert(!el("#pane-camera").hidden&&el("#pane-actors").hidden);
 let cs=get("state.map.scale"),cx=get("state.scene[4][1]"),cy=get("state.scene[4][2]");
 const cev=(a,b)=>({clientX:320+a*cs,clientY:260-b*cs,pointerId:1,preventDefault(){}});
 map.listeners.pointerdown(cev(cx,cy));map.listeners.pointermove(cev(cx+1,cy+1));map.listeners.pointerup(cev(cx+1,cy+1));
 assert.equal(get("state.scene[4][1]"),-.84);assert.equal(get("state.scene[4][2]"),-4.42);
 const side=el("#elevation");const base=get("state.elevation.camera[3]"),m=get("state.elevation.markers[0]"),scaleZ=get("state.elevation.scale");
 const zev=(x,y)=>({clientX:x,clientY:y,pointerId:3,preventDefault(){}});
 side.listeners.pointerdown(zev(m.x,m.y));side.listeners.pointermove(zev(m.x,m.y-scaleZ));side.listeners.pointerup(zev(m.x,m.y-scaleZ));assert.equal(get("state.scene[4][3]"),Math.round((base+1)*100)/100);el("#undo").onclick();assert.equal(get("state.scene[4][3]"),base);
 tabs[2].onclick();let n=el("#steps").children.length;el("#add-type").value="wait";el("#add-action").onclick();assert.equal(el("#steps").children.length,n+1);el("#undo").onclick();assert.equal(el("#steps").children.length,n);
 console.log("UI: tabs, actor drag, camera drag, undo and add action passed.");
});
