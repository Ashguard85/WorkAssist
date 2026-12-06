// Unit tests of the actual player script, using DOM/fetch stubs (not a browser test).
const {test}=require('node:test');const assert=require('node:assert/strict');const vm=require('node:vm');const fs=require('node:fs');const path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../app/static/app.js'),'utf8');
function player(){
 const nodes=new Map(),events={};const node=()=>({innerHTML:'',textContent:'',className:'',focus(){}});
 const context=vm.createContext({document:{querySelector(s){if(!nodes.has(s))nodes.set(s,node());return nodes.get(s);},addEventListener(n,f){events[n]=f;},documentElement:{classList:{toggle(){}}},hidden:false},window:{addEventListener(n,f){events[n]=f;}},setInterval(){},setTimeout,clearTimeout,AbortController,encodeURIComponent,confirm:()=>true,console,fetch:async()=>{throw Error('no connection');},fontSize:'large'});
 // Omit only the startup IIFE, keep production functions intact.
 vm.runInContext(src.slice(0,src.lastIndexOf('(async()=>{try{user=await api')),context);
 const run=expr=>vm.runInContext(expr,context);
 run(`user={role:'player',device:false};run={id:'v1',instruction_id:'i1',content:{steps:[{kind:'instruction'}]}};page='work';render=()=>{globalThis.renders=(globalThis.renders||0)+1};`);
 return {context,run,events};
}
const response=(status,body)=>({ok:status===200,status,json:async()=>body});
test('withdrawal prevents advancing and replaces active content',async()=>{const p=player();p.context.fetch=async()=>response(200,{status:'withdrawn'});assert.equal(await p.run('checkCurrent()'),false);assert.match(p.run('interruption'),/zurückgezogen/);assert.equal(p.run('page'),'blocked');assert.equal(p.run('activeRun()'),false);assert.equal(await p.run('checkCurrent()'),false);});
test('ordinary version update is distinct from withdrawal',async()=>{const p=player();p.context.fetch=async()=>response(200,{status:'updated'});assert.equal(await p.run('checkCurrent()'),false);assert.match(p.run('interruption'),/neue Version/);});
test('network, revoked permission and expired session fail closed',async()=>{for(const status of [0,401,404,503]){const p=player();p.context.fetch=async()=>{if(!status)throw Error('offline');return response(status,{})};assert.equal(await p.run('checkCurrent()'),false);assert.equal(p.run('page'),'blocked');}});
test('current revision stays active, background polling detects withdrawal even during pause',async()=>{const p=player();p.context.fetch=async()=>response(200,{status:'current'});assert.equal(await p.run('checkCurrent()'),true);p.run('paused=true');p.context.fetch=async()=>response(200,{status:'withdrawn'});await p.run('pollRun()');assert.equal(p.run('page'),'blocked');assert.equal(p.run('paused'),false);});
test('late response cannot interrupt a new task',async()=>{const p=player();let release;p.context.fetch=()=>new Promise(r=>release=r);const pending=p.run('checkCurrent()');p.run(`run={id:'v2',instruction_id:'i2'}`);release(response(200,{status:'withdrawn'}));assert.equal(await pending,false);assert.equal(p.run('interruption'),null);});
test('offline event stops current work immediately',()=>{const p=player();p.events.offline();assert.equal(p.run('page'),'blocked');assert.match(p.run('interruption'),/unterbrochen/);});

test('invalid instruction (including missing media) stops work and prevents advancing',async()=>{const p=player();p.context.fetch=async()=>response(200,{status:'invalid'});assert.equal(await p.run('checkCurrent()'),false);assert.equal(p.run('page'),'blocked');assert.match(p.run('interruption'),/unvollständig oder ungültig/);assert.equal(await p.run('checkCurrent()'),false);});
