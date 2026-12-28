// 身體部件：node b1.cjs 衣服 → look/b/<衣服>.png（每個手勢一格）
const fs=require('fs');const src=fs.readFileSync(__dirname+'/d7.cjs','utf8').replace("'/r4/lab/'","'/r5/lab/'").replace("S.outfit","S.outfit");
const i=src.indexOf('const H=+process.argv[3]'),j=src.indexOf('}finally{await br.close()}');
const body=`const o=process.argv[3]==='plain'?'':process.argv[3],off=process.argv[4];const D=__dirname+'/look/m/'+process.argv[3]+'_'+off+'/';fs.mkdirSync(D,{recursive:true});
const names=['wave','peace','idea','present','thumb','ok','ganba','cheer','fluster','wipe','point','think','whisper','wait','pray','clap','talk'];
await p.evaluate(([o,off])=>{let q=7;Math.random=()=>((q=Math.imul(q,1664525)+1013904223>>>0)/4294967296);LAB.outfit(o);LAB.S.handOff=off==='off';LAB.S.bodyWarp=off==='bad'},[o,off]);
for(const n of names){const im=await p.evaluate(n=>{const src=document.querySelector('#pet'),c=document.createElement('canvas');c.width=src.width;c.height=720*3;const g=c.getContext('2d');LAB.S.expr=null;LAB.S.pose=null;LAB.S.talk=null;LAB.step(1.2);if(n==='talk'){LAB.S.talk={until:LAB.S.t+9,next:0};LAB.step(.55)}else LAB.pose(n);[4,8,24].forEach((k,i)=>{for(let j=0;j<k;j++)LAB.step(1/30);g.drawImage(src,0,720*i)});return c.toDataURL('image/png').split(',')[1]},n);fs.writeFileSync(D+n+'.png',Buffer.from(im,'base64'))}`;
module.paths.push(process.env.HOME+'/glitch-live/node_modules');eval(src.slice(0,i)+body+src.slice(j));
