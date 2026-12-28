// 開一個只有角色的頁面（1500×1180，暫存版 lab）：require('./page20.cjs')(async p=>{...})
const fs=require('fs'),path=require('path'),home=process.env.HOME,{chromium}=require(home+'/glitch-live/node_modules/playwright');const SITE=path.resolve(__dirname,'../../../../../..'),LABD=path.resolve(process.env.LABD||__dirname+'/../work/lab')+'/';
const type={'.js':'text/javascript','.json':'application/json','.webp':'image/webp','.png':'image/png'};
module.exports=async(work)=>{const t0=Date.now(),br=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--ignore-gpu-blocklist','--enable-gpu','--use-angle=vulkan','--enable-features=Vulkan,VulkanFromANGLE,DefaultANGLEVulkan','--disable-vulkan-surface']});try{
const p=await br.newPage();p.setDefaultTimeout(30000);p.on('pageerror',e=>console.log('頁面錯誤',e.message));p.on('console',m=>{if(m.type()==='error'&&!/404/.test(m.text()))console.log('主控台',m.text().slice(0,300))});
await p.route('**/*',r=>{const q=new URL(r.request().url()),u=decodeURIComponent(q.pathname);if(q.hostname!=='stage.local')return r.abort();if(u==='/')return r.fulfill({contentType:'text/html',body:'<meta charset=utf-8><canvas id=pet></canvas>'});
if(u==='/live/lab-pet.js')return r.fulfill({contentType:'text/javascript',body:fs.readFileSync(SITE+u,'utf8')});let f=SITE+u;if(u.includes('/lab/'))f=LABD+u.split('/lab/')[1];
if(u==='/live/show/lab/lab.js'){let s=fs.readFileSync(f,'utf8').replace('&& !/_xmas$|^head_(?!bare|ant$|ahoge)/.test(n)','');return r.fulfill({contentType:type['.js'],body:s+'\nwindow.BT={TEX,gesture};'})}
return fs.existsSync(f)?r.fulfill({path:f,contentType:type[path.extname(f)]}):r.fulfill({status:404})});
for(let i=0;i<8;i++){await p.goto('http://stage.local/');if(await p.evaluate(async()=>{const x=document.createElement('canvas').getContext('webgl');if(!x)return false;await new Promise(r=>setTimeout(r,1500));return !x.isContextLost()}))break}
await p.goto('http://stage.local/');
console.log(JSON.stringify(await p.evaluate(async([O,W,H])=>{window.LAB_TEST={};let seed=1;Math.random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);const {mountLabPet}=await import('/live/lab-pet.js');await mountLabPet(document.querySelector('#pet'),{pet:true,width:W,height:H});LAB.freeze=true;LAB.outfit(O==='plain'?'':O);LAB.step(1.2);const c=document.querySelector('#pet');return [c.width,c.height,!!BT.TEX['suit_body_'+O],!!LAB.suit?.on()]},[process.env.SUITN||'black',+(process.env.CW||1500),+(process.env.CH||1180)])));
await work(p);console.log('用時',((Date.now()-t0)/1000).toFixed(1),'秒')}finally{await br.close()}};
