// 上臂在動作裡穩不穩：SUITN=black LABD=… node check/steady20.cjs [手勢,…] [存檔.json]
// 上臂單獨畫、照網格攤平，小手臂和手擋住的不算。每格量兩件事：
//   畫：同一塊布跟上一格差多少（0～255）。只用一張畫的時候約 1～3，換圖會跳高
//   走：毛圈（條紋）四個點每格移動幾點、比前後兩格突然多多少。滑過去是慢→快→慢，突然多 2 點以上看起來就是抖
const fs=require('fs');const LIST=(process.argv[2]||'').split(',').filter(Boolean);
require('./page20.cjs')(async p=>{const r=await p.evaluate(LIST=>{
const S=LAB.S,c=document.querySelector('#pet'),B=BT.TB,T=B.row,g=Object.assign(document.createElement('canvas'),{width:c.width,height:c.height}).getContext('2d',{willReadFrequently:true}),out=[];
const NR=[],step=(a,b,n)=>{for(let i=0;i<n;i++)NR.push([a+(b-a)*(i+.5)/n,a<T.b1d?0:1])};step(T.sh,T.b1d,34);step(T.b1d,T.e3,22);const NC=[...Array(24)].map((_,i)=>.7+8.6*(i+.5)/24),PT=[['b1p',9],['b1d',9],['b1p',6],['b1d',6]];
const shot=(only,x0)=>{window.ONLY=only;window.NODRAW=true;BT.frame(0);window.ONLY='';window.NODRAW=false;g.clearRect(x0,540,300,320);g.drawImage(c,x0,540,300,320,x0,540,300,320);return g.getImageData(x0,540,300,320).data};
const px=(D,x0,x,y)=>{const X=x-x0-.5,Y=y-540.5,i=Math.floor(X),j=Math.floor(Y);if(i<0||j<0||i>298||j>318)return null;const a=X-i,b=Y-j,o=(j*300+i)*4,v=[];let A=0;for(const [k,w] of [[o,(1-a)*(1-b)],[o+4,a*(1-b)],[o+1200,(1-a)*b],[o+1204,a*b]]){const al=D[k+3]/255;A+=al*w;for(let q=0;q<3;q++)v[q]=(v[q]||0)+w*(D[k+q]*al+128*(1-al))}return [...v,A]};
const ALL=['wave','idea','thumb','ok','cheer','fluster','present','wait','point','think','whisper','wipe','pray','clap','peace','ganba'].filter(n=>LAB.arms.includes(n)&&(!LIST.length||LIST.includes(n)));
for(const P of ALL){S.pose=null;S.expr='smile';S.talk=null;for(let i=0;i<30;i++){S.blink=S.t-1;LAB.step(1/15)}const L=[[],[]];S.pose=P;
for(let k=0;k<74;k++){if(k===44)S.pose=null;S.blink=S.t-1;window.NODRAW=true;const V={};window.REC=null;LAB.step(1/30);window.NODRAW=false;for(const I of [0,1]){const s=LAB.suit.state().arm[I];if(s.w<.004&&s.k<.004){L[I].push(null);continue}
const x0=I?1010:750;let last=null;window.REC=(nm,q,uv,r0,r1,al)=>{if(q.i===I&&al>.5&&r0<=T.b1p&&r1>=T.b1d)last=q.V.slice()};const U=shot('U'+I,x0);window.REC=null;const F=shot('F'+I,x0),V0=s.V,at=(r,c)=>LAB.suit.at({V:last||V0},r,c),a=[],vis=[];
for(const [r] of NR)for(const q of NC){const m=at(r,q),u=px(U,x0,m[0],m[1]),f=px(F,x0,m[0],m[1]);a.push(u||[128,128,128,0]);vis.push(u&&f&&f[3]<.04?1:0)}
L[I].push({u:+s.u.toFixed(1),f:+s.f.toFixed(0),k:+s.k.toFixed(2),a,vis,p:PT.map(([r,q])=>at(T[r],q))})}}
for(const I of [0,1]){const q=L[I],row=[];for(let k=1;k<q.length;k++){const A=q[k-1],D=q[k];if(!A||!D){row.push(null);continue}const e=[[0,0],[0,0]];NR.forEach(([r,z],j)=>NC.forEach((_,i)=>{const n=j*NC.length+i;if(A.vis[n]&&D.vis[n]){e[z][0]+=Math.max(...[0,1,2].map(v=>Math.abs(A.a[n][v]-D.a[n][v])));e[z][1]++}}));
const mv=D.p.map((v,i)=>[v[0]-A.p[i][0],v[1]-A.p[i][1]]);row.push({k,u:D.u,f:D.f,kk:D.k,up:e[0][1]>60?+(e[0][0]/e[0][1]).toFixed(1):0,el:e[1][1]>60?+(e[1][0]/e[1][1]).toFixed(1):0,m:mv.map(v=>+Math.hypot(...v).toFixed(2)),mv})}
if(row.filter(Boolean).length<20)continue;const g2=[];for(let i=1;i<row.length-1;i++){const a=row[i-1],b=row[i],c=row[i+1];if(a&&b&&c)g2.push([Math.max(...b.m.map((v,j)=>v-Math.max(a.m[j],c.m[j]))),b.k,Math.max(...b.mv.map((v,j)=>Math.hypot(v[0]-a.mv[j][0],v[1]-a.mv[j][1])))])}
const R=row.filter(Boolean),mx=(f)=>R.reduce((a,b)=>(f(b)>f(a)?b:a)),hold=R.filter(v=>v.k>30&&v.k<44),h=(f)=>hold.length?hold.reduce((a,b)=>a+f(b),0)/hold.length:0;
out.push({P,I,up:mx(v=>v.up),el:mx(v=>v.el),sp:mx(v=>Math.max(...v.m)),ac:g2.reduce((a,b)=>(b[2]>a[2]?b:a)),pop:g2.reduce((a,b)=>(b[0]>a[0]?b:a)),hup:h(v=>v.up),hel:h(v=>v.el),hmv:h(v=>Math.max(...v.m)),R:R.map(({mv,...v})=>v)})}}
return out},LIST);
console.log('手勢 手   上臂換畫最多(第幾格 角度)  手肘換畫最多      毛圈最快(點/格)   速度突變最多     停住時每格 畫/肘/移');
for(const o of r)console.log(o.P.padEnd(8),o.I?'右':'左',' ',String(o.up.up).padStart(5),`(${o.up.k} f${o.up.f})`.padEnd(12),String(o.el.el).padStart(5),`(${o.el.k} f${o.el.f})`.padEnd(12),Math.max(...o.sp.m).toFixed(1).padStart(5),`(${o.sp.k} f${o.sp.f})`.padEnd(12),o.ac[2].toFixed(1).padStart(5),`(${o.ac[1]})`.padEnd(7),[o.hup,o.hel,o.hmv].map(v=>v.toFixed(1)).join(' / '));
const W=(f)=>Math.max(...r.map(f)).toFixed(1);console.log(process.env.SUITN||'black','最差：上臂換畫',W(o=>o.up.up),'｜手肘換畫',W(o=>o.el.el),'｜毛圈最快',W(o=>Math.max(...o.sp.m)),'｜速度突變',W(o=>o.ac[2]));
if(process.argv[3])fs.writeFileSync(process.argv[3],JSON.stringify(r))}).catch(e=>{console.log(e.message);process.exit(1)});
