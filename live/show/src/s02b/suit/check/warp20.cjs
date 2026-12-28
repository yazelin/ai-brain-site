// 照手腕實際走的路，把時間重排成「慢→快→慢」：輸出 [秒, 影片格] 對照表
const fs=require('fs');const src=fs.readFileSync(__dirname+'/../work/lab/lab.js','utf8');const W=src.match(/const WAVE = \{[\s\S]*?\]\] \};/)[0],T=src.match(/const track = .*$/m)[0];
require('./page20.cjs')(async p=>{const d=await p.evaluate(async([W,T])=>{const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));const {WAVE,track}=new Function('clamp',W+T+';return {WAVE,track}')(clamp);
LAB_TEST.still=true;LAB.S.pose=null;LAB.step(2);const path=(ku,kf,x1,n)=>{const o=[];for(let i=0;i<=n;i++){const x=x1*i/n;LAB_TEST.uf=[track(ku,x),track(kf,x)];LAB.step(1/60);const s=LAB.suit.state().arm[0],q=LAB.suit.at(s,17,5);o.push([x,q[0],q[1],s.f,s.u])}return o};
return [path(WAVE.u,WAVE.f,15.84,160),path(WAVE.du,WAVE.df,18,160)]},[W,T]);
const warp=(P,T,a,b,n)=>{const L=[0];for(let i=1;i<P.length;i++)L.push(L[i-1]+Math.hypot(P[i][1]-P[i-1][1],P[i][2]-P[i-1][2]));const tot=L[L.length-1],N=4000,c=[0];for(let i=1;i<=N;i++){const u=(i-.5)/N;c.push(c[i-1]+u**a*(1-u)**b)}
const out=[];for(let i=0;i<=n;i++){const s=c[Math.round(N*i/n)]/c[N]*tot;let j=1;while(j<L.length-1&&L[j]<s)j++;const k=(s-L[j-1])/Math.max(1e-6,L[j]-L[j-1]);out.push([+(T*i/n).toFixed(3),+(P[j-1][0]+(P[j][0]-P[j-1][0])*Math.min(1,k)).toFixed(2)])}return [out,tot]};
const [u,lu]=warp(d[0],.7,1.35,2.1,14),[dn,ld]=warp(d[1],.74,1.25,1.45,14);console.log('路長',lu.toFixed(0),ld.toFixed(0));console.log('tu:',JSON.stringify(u));console.log('td:',JSON.stringify(dn))}).catch(e=>{console.log(e.message);process.exit(1)});
