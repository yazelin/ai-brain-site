// 每個手勢停住時兩隻手的袖口近拍：SUITN=plain node cuff20.cjs 輸出.jpg "手勢,…" 半徑 放大 每列幾個
const fs=require('fs');
require('./page20.cjs')(async p=>{const [,,O,L,R,K,C]=process.argv;const u=await p.evaluate(([L,r,k,C])=>{const S=LAB.S,c=document.querySelector('#pet'),n=[];for(const a of L){for(const t of [0.35,1.5,2.4])n.push([a,t])}
const w=r*2*k,t=Object.assign(document.createElement('canvas'),{width:w*C,height:w*Math.ceil(n.length*2/C)}),g=t.getContext('2d');g.imageSmoothingQuality='high';g.fillStyle='#a6a9b0';g.fillRect(0,0,t.width,t.height);let j=0;
for(const [a,s] of n){S.pose=null;S.expr=null;LAB.step(2.2);S.pose=a;for(let q=0;q<s;q+=1/30)LAB.step(1/30);for(const m of SU.arm){const on=m.w>.05||m.k>.05;if(!on&&s!==1.5)continue;const [x,y]=tubeAt(m,TB.row.rim,5),X=(j%C)*w,Y=Math.floor(j/C)*w;j++;g.drawImage(c,x-r,y-r,2*r,2*r,X,Y,w-3,w-3);g.fillStyle='#c00';g.font='bold 14px sans-serif';g.fillText(a+' '+s+(m.i?' 右':' 左'),X+5,Y+16)}}
return t.toDataURL('image/jpeg',.93)},[L.split(','),+R,+K,+C]);fs.writeFileSync(O,Buffer.from(u.split(',')[1],'base64'))}).catch(e=>{console.log(e.message);process.exit(1)});
