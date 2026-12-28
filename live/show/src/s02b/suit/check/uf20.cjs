// 完全靜止、指定手臂角度：node uf20.cjs 輸出前綴 "名稱:u,f,len,slide,on,k;…"
const fs=require('fs');
require('./page20.cjs')(async p=>{const [,,O,L]=process.argv;for(const e of L.split(';')){const [n,v]=e.split(':');const u=await p.evaluate(v=>{SUT.still=1;SUT.uf=v;for(let i=0;i<3;i++)LAB.step(1/30);const c=document.querySelector('#pet'),t=Object.assign(document.createElement('canvas'),{width:c.width,height:c.height});LAB.step(1/30);t.getContext('2d').drawImage(c,0,0);return t.toDataURL('image/png')},v.split(',').map(Number));fs.writeFileSync(`${O}_${n}.png`,Buffer.from(u.split(',')[1],'base64'))}});
