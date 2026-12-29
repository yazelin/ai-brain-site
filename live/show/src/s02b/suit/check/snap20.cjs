// 手舉著直接換另一個手勢，頭和手有沒有「只有那一格」突然跳過去：SUITN=fox LABD=… node check/snap20.cjs。16 個手勢兩兩互換（240 種）都走一遍，不畫圖只算位置
// 看的是這一格移動多少、比前後兩格都多多少（平順的加速、拍手的來回不算）：頭多 5 點、手腕多 14 點就列出來
require('./page20.cjs')(async p=>{const r=await p.evaluate(()=>{window.NODRAW=true;const S=LAB.S,P=['wave','idea','thumb','ok','cheer','fluster','present','wait','point','think','whisper','wipe','pray','clap','peace','ganba'].filter(n=>LAB.arms.includes(n));
// 每一種「甲換乙」剛好走一次的順序
const left=P.map((_,i)=>P.map((_,j)=>j).filter(j=>j!==i)),st=[0],seq=[];while(st.length){const v=st[st.length-1];if(left[v].length)st.push(left[v].pop());else seq.push(st.pop())}seq.reverse();
const T=TB.row,H=[[1030,230],[900,420],[1160,420],[1030,560]],at=()=>{const a=LAB.suit.state().arm;return {h:H.map(q=>BT.headMove(...q)),w:a.map(s=>s.out(...s.fr[T.rim]))}},d=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
S.expr='smile';S.pose=P[seq[0]];LAB.step(1.4);const tr=[];let b=at();const step=()=>{S.blink=S.t-1;LAB.step(1/30);const c=at();tr.push([Math.max(...H.map((_,i)=>d(c.h[i],b.h[i]))),d(c.w[0],b.w[0]),d(c.w[1],b.w[1])]);b=c};step();step();
for(let q=1;q<seq.length;q++){S.pose=P[seq[q]];for(let k=0;k<34;k++)step()}step();
const top=[[0,''],[0,'']],bad={};for(let i=1;i<tr.length-1;i++){const q=Math.floor((i-2)/34)+1,nm=q<1?'開頭':P[seq[q-1]]+'→'+P[seq[q]],k=(i-2)%34;for(const c of [0,1,2]){const v=tr[i][c]-Math.max(tr[i-1][c],tr[i+1][c]),g=c?1:0;if(v>top[g][0])top[g]=[v,nm+' 第 '+k+' 格'];if(v>(g?14:5))(bad[nm]=bad[nm]||[]).push((g?'手':'頭')+' '+v.toFixed(0)+'（第 '+k+' 格）')}}
const b_=Object.entries(bad);return ['換了 '+(seq.length-1)+' 次；單獨一格最多多動：頭 '+top[0][0].toFixed(1)+'（'+top[0][1]+'）、手 '+top[1][0].toFixed(1)+'（'+top[1][1]+'）',b_.length?'會跳的 '+b_.length+' 種：'+b_.slice(0,60).map(([n,v])=>n+' '+v.join(' ')).join('、'):'合格：沒有一格突然跳過去的']});console.log(r.join('\n'))}).catch(e=>{console.log(e.message);process.exit(1)});
