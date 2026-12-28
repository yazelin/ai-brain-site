#!/bin/bash
# 16 個手勢停格，手和臉同框，看粗細、膚色、左右手：bash all16.sh <衣服> [只拍哪幾個,逗號] → work/look/all16_<衣服>.jpg；LABD 指定要拍哪一份
cd "$(dirname "$0")"; O=${1:-black}; L=${2:-wave,idea,thumb,ok,cheer,fluster,present,wait,point,think,whisper,wipe,pray,clap,peace,ganba}
node -e '
const B={wave:"L",idea:"L",thumb:"L",ok:"L",cheer:"L",fluster:"L",present:"P",wait:"L",point:"R",think:"R",whisper:"R",wipe:"R",pray:"M",clap:"M",peace:"R",ganba:"R"};
const A=process.argv[1].split(","),O=process.argv[2],run=(q,k)=>new Promise(r=>require("child_process").execFile("node",["sh20.cjs",JSON.stringify(q)],{env:{...process.env,SUITN:O}},e=>{if(e)console.log(k,e.message);r()}));
const J=A.map(p=>{const b={L:[640,330,1120,800],P:[560,330,1040,800],R:[950,330,1430,800],M:[790,330,1270,800]}[B[p]];return{o:"h_"+O+"_"+p,r:[46,47,1],b,z:1.25,c:1,js:`if(i===8)S.pose="${p}"`}});
const h=Math.ceil(J.length/2);Promise.all([run(J.slice(0,h),1),J.length>1&&run(J.slice(h),2)])' "$L" $O
python3 - "$L" $O <<'P'
import cv2,numpy as np,sys,os
F=['../work/look/h_%s_%s.png'%(sys.argv[2],n) for n in sys.argv[1].split(',')];I=[cv2.imread(f) for f in F if os.path.exists(f)]
while len(I)%4: I.append(np.zeros_like(I[0]))
o='../work/look/all16_%s.jpg'%sys.argv[2];cv2.imwrite(o,np.vstack([np.hstack(I[i:i+4]) for i in range(0,len(I),4)]),[1,92]);print(os.path.abspath(o))
P
