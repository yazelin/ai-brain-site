// 換手形時方向、長度有沒有接上：SUITN=black node wrist20.cjs clap。每 1/100 秒量一次：抬手進度 k、手形、手的方向（度，0＝朝右、90＝朝上，畫面左邊那隻）、手腕位置、指尖位置
const fs=require('fs');
require('./page20.cjs')(async p=>{const r=await p.evaluate(async ps=>{const S=LAB.S,o=[];S.pose=null;LAB.step(2);const A=await (await fetch('/live/show/lab/assets/assets.json')).json(),H=A.suit[Object.keys(A.suit).find(k=>BT.TEX['suit_body_'+k])].hand,TB=BT.TB;
const a=A.at.suit_h_rest,rw=TB.restW,tip=[555,1420];
const go=(n,tag)=>{for(let i=0;i<n;i++){BT.frame(1/100);const s=LAB.suit.state().arm[0],m=LAB.suit.hand(s),R=s.hand==='rest';const P=R?[rw,tip]:[H.W,[197,137]];const q=P.map(v=>m(...v));
o.push([tag,i,s.k.toFixed(3),s.hand,Math.round(Math.atan2(-(q[1][1]-q[0][1]),q[1][0]-q[0][0])*180/Math.PI),q[0].map(Math.round).join(','),q[1].map(Math.round).join(','),s.h.toFixed(1),Math.round(s.fr[TB.row.cp][2]*180/Math.PI)])}};
S.pose=ps;go(70,'up');S.pose=null;go(80,'down');return o},process.argv[2]||'clap');
for(const x of r)if(x[2]>.12&&x[2]<.97)console.log(x.join(' ｜ '))});
