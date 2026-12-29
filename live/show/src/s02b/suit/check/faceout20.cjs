// 整張臉的輪廓（連頭髮蓋住的部分一起量）：LABD=… node check/faceout20.cjs 輸出.jpg
// 上兩排拿掉頭髮、下兩排有頭髮；印出每種表情、每個頭部動作裡，臉緣最深凹進去幾點，嘴巴高度的臉寬是眼睛高度的幾成。凹超過 2 點就是上下兩張臉接在一起
const fs=require('fs');require('./page20.cjs')(async p=>{const r=await p.evaluate(async()=>{const S=LAB.S,{A,IMG,GEST,GESTURES,FACE,FACE_TILT}=BT,out={},c=document.querySelector('#pet');LAB.live.talk(false);S.noHands=true;S.pose=null;
const edge={};function outline(n){if(edge[n])return edge[n];const im=IMG[n],[X,Y]=A.at[n],w=im.width,h=im.height,q=Object.assign(document.createElement('canvas'),{width:w,height:h}),g=q.getContext('2d',{willReadFrequently:true});g.drawImage(im,0,0);const d=g.getImageData(0,0,w,h).data,L=[],R=[];
for(let y=2;y<h-2;y+=3){let a=-1,b=-1;for(let x=0;x<w;x++)if(d[(y*w+x)*4+3]>128){if(a<0)a=x;b=x}if(a>=0&&b-a>12){L.push([X+a,Y+y]);R.push([X+b,Y+y])}}return edge[n]=[...L,...R.reverse()]}   // 臉那張圖的左右邊緣，頭到下巴一圈
const cross=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);
function dent(P){const q=[...P].sort((a,b)=>a[0]-b[0]||a[1]-b[1]),lo=[],up=[];for(const t of q){while(lo.length>1&&cross(lo.at(-2),lo.at(-1),t)<=0)lo.pop();lo.push(t)}for(const t of q.reverse()){while(up.length>1&&cross(up.at(-2),up.at(-1),t)<=0)up.pop();up.push(t)}const H=[...lo.slice(0,-1),...up.slice(0,-1)];let m=0;
for(const t of P){let k=1e9;for(let i=0;i<H.length;i++){const a=H[i],b=H[(i+1)%H.length],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(l>1e-6)k=Math.min(k,Math.abs(cross(a,b,t))/l)}m=Math.max(m,k)}return m}
const wide=(P,v)=>{const ys=P.map(t=>t[1]),y=Math.min(...ys)+(Math.max(...ys)-Math.min(...ys))*v,x=[];for(let i=0;i<P.length;i++){const a=P[i],b=P[(i+1)%P.length];if((a[1]-y)*(b[1]-y)<=0&&a[1]!==b[1])x.push(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))}return Math.max(...x)-Math.min(...x)};
const names=Object.keys(A.at).filter(n=>/^face_/.test(n)&&!/_nm$/.test(n)),still={},ges={};GEST.name=null;LAB.step(2);
const run=n=>{const st=n.slice(5);FACE.on=true;FACE.e=FACE_TILT[st]||0;BT.headTable();const P=outline(n).map(t=>BT.faceMove(...t));return [dent(P),wide(P,.8)/wide(P,.5)]};
for(const n of names)still[n.slice(5)]=run(n);
for(const g in GESTURES){let m=0,k=[9,0];BT.gesture(g);for(let t=0;t<GESTURES[g].dur;t+=1/15){LAB.step(1/15);const [d,w]=run('face_open');m=Math.max(m,d);k=[Math.min(k[0],w),Math.max(k[1],w)]}ges[GESTURES[g].name]=[m,...k];LAB.step(.6)}
// 看圖：有頭髮、沒頭髮
const E=[null,'happy','laugh','surprise','angry','cry','smug','flat','rage','shy','sleepy','star'],G=[['no',.2],['no',.52],['lookaround',.7],['lookaround',2.1],['tilt',1.1],['tiltL',1.1],['nod',.3],['sigh',1.4],['peer',1.2],['back',.9],['fume',1],['giggle',1]],B=[860,200,340,350],z=.62,t=Object.assign(document.createElement('canvas'),{width:Math.round(B[2]*z)*12,height:Math.round(B[3]*z)*4}),g=t.getContext('2d'),gl=c.getContext('webgl');g.fillStyle='#3a4c9a';g.fillRect(0,0,t.width,t.height);g.imageSmoothingQuality='high';
const row=(j,f)=>{for(let i=0;i<12;i++){f(i);S.blink=S.t-1;LAB.step(1/30);g.drawImage(c,...B,i*Math.round(B[2]*z),j*Math.round(B[3]*z),Math.round(B[2]*z),Math.round(B[3]*z))}},ex=i=>{GEST.name=null;S.expr=E[i];LAB.step(1)},ge=i=>{S.expr=null;GEST.name=null;LAB.step(.8);BT.gesture(G[i][0]);LAB.step(G[i][1])};
row(2,ex);row(3,ge);const no=Object.assign(document.createElement('canvas'),{width:2,height:2});for(const k in BT.TEX)if(/^hair_|^head_(ant|ahoge|top)/.test(k)){gl.bindTexture(gl.TEXTURE_2D,BT.TEX[k].tex||BT.TEX[k]);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,no)}row(0,ex);row(1,ge);
return {still,ges,u:t.toDataURL('image/jpeg',.93)}});
fs.writeFileSync(process.argv[2],Buffer.from(r.u.split(',')[1],'base64'));const f=v=>v.toFixed(1),S=Object.entries(r.still),G=Object.entries(r.ges),pc=v=>(v*100).toFixed(0)+'%';
console.log('表情',S.length,'種，臉緣最深凹',f(Math.max(...S.map(v=>v[1][0]))),'點；嘴寬／眼寬',pc(Math.min(...S.map(v=>v[1][1])))+'～'+pc(Math.max(...S.map(v=>v[1][1]))));
console.log('動作',G.map(([n,v])=>`${n} ${f(v[0])}（${pc(v[1])}～${pc(v[2])}）`).join('、'));const bad=[...S,...G].filter(v=>v[1][0]>2).map(v=>v[0]);console.log(bad.length?'不合格：'+bad.join('、'):'合格：每一條臉緣都是順的')});
