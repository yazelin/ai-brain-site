"""跟設定圖並排、疊圖、量寬度（給作者看的那張）：先拍三張，再組圖
  SUITN=fox CH=1900 HEAD=1 node check/still20.cjs 夾/fox "rest,up"；SUITN=fox CH=1900 HEAD=1 node check/uf20.cjs 夾/fox "clap:0,-167,0,0,0,1"
  python3 check/sheet20.py fox 夾/fox 輸出.png  → 上排：站正設定圖、現在、疊在一起；下排：舉手、拍手。同時印出每個高度的寬度差"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..')
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from paths import R,rd
O,PRE,OUT=sys.argv[1:4];os.environ['SUITN']=O;from stand20 import SHEETS;SF,SU=SHEETS[O];SC={'plain':'sheetC_plain_a','black':'sheetC_black_c','fox':'sheetC_fox_a'}[O];SE={'plain':'sheetE_plain_a','black':'sheetE_black_b','fox':'sheetE_fox_a'}[O];SL={'black':'sheetL_black_c','fox':'sheetL_fox_b'}.get(O);BG=np.float32([226,221,218])
def figure(F):   # 灰底設定圖 → 人物遮罩（兩腿之間、手臂圈住的灰底也算背景）
    bg=np.median(F[5:60,5:60].reshape(-1,3),0);d=np.abs(cv2.GaussianBlur(F,(0,0),.8).astype(np.float32)-bg).max(-1);m=(d>13).astype(np.uint8);n=cv2.connectedComponentsWithStats(m);m=(n[1]==1+np.argmax(n[2][1:,4])).astype(np.uint8);inv=cv2.connectedComponentsWithStats(1-m);b=np.zeros_like(m)
    for i in range(1,inv[0]):
        s=inv[1]==i
        if inv[2][i][4]>400 and np.abs(F[s].astype(np.float32)-bg).max(-1).mean()<9: b|=s.astype(np.uint8)
    return 1-b
def sheet(n,s,ox,oy,box,z):
    F=rd(R+'joint/'+n+'.png');m=figure(F);q=np.dstack([F.astype(np.float32)*m[...,None],m*255.]).astype(np.float32);x0,y0,x1,y1=box;return cv2.warpAffine(q,np.float32([[s*z,0,(ox-x0)*z],[0,s*z,(oy-y0)*z]]),(int((x1-x0)*z),int((y1-y0)*z)),flags=cv2.INTER_AREA if s*z<1 else cv2.INTER_CUBIC)
def now(n,box,z):
    q=cv2.imread(f'{PRE}_{n}.png',-1).astype(np.float32);q[...,:3]*=q[...,3:]/255;x0,y0,x1,y1=box;return cv2.warpAffine(q,np.float32([[z,0,-x0*z],[0,z,-y0*z]]),(int((x1-x0)*z),int((y1-y0)*z)),flags=cv2.INTER_AREA)
sh=lambda q,b=BG:(q[...,:3]+b*(1-q[...,3:]/255)).clip(0,255).astype(np.uint8)
def lines(f,n,y0):   # 紅＝設定圖、藍＝現在；頭不比（髮型與天線照立繪）
    o=(sh(f)*.28+sh(n)*.28+255*.44).clip(0,255).astype(np.uint8)
    for q,c in((f,(40,40,225)),(n,(215,90,20))):
        m=(q[...,3]>128).astype(np.uint8);m[:y0]=0;g=np.zeros(m.shape,np.uint8);cv2.drawContours(g,cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)[0],-1,255,2,cv2.LINE_AA);g[:y0+4]=0;o=(o*(1-g[...,None]/255.)+np.float32(c)*(g[...,None]/255.)).astype(np.uint8)
    return o
A=(1.063,1031-512*1.063,597-411*1.063);C=(1/1.4733,1031-512/1.4733,597-506.33/1.4733);b1=(640,70,1424,1810)
f,n=sheet(SF,*A,b1,1),now('rest',b1,1);f[960-b1[1]:]=sheet(SL,*A,b1,1)[960-b1[1]:] if SL else f[960-b1[1]:];W_=lambda q,y:[(b1[0]+s,b1[0]+e) for d in[np.diff(np.r_[0,(q[y-b1[1],:,3]>128).astype(int),0])] for s,e in zip(np.nonzero(d==1)[0],np.nonzero(d==-1)[0]) if e-s>5]
for y in(560,650,750,850,940,1000,1060,1150,1250,1350,1450,1550,1650,1750): print(y,'設定圖',' '.join('%d-%d(%d)'%(a,b,b-a) for a,b in W_(f,y)),'｜現在',' '.join('%d-%d(%d)'%(a,b,b-a) for a,b in W_(n,y)))
z=.86;f,n=sheet(SL or SF,*A,b1,z),now('rest',b1,z);      # 冬裝的下半身是後來另外設計的（sheetL），整身對那張
top=[sh(f),sh(n),lines(f,n,int((566-70)*z))]
b2=(560,250,1424,966 if SL else 1180);W=sum(v.shape[1] for v in top)+16;z2=(W-40)/6/(b2[2]-b2[0]);low=[sh(sheet(SU,*A,b2,z2)),sh(now('up',b2,z2)),sh(sheet(SC,*C,(560,max(250,int(C[2])+1),1424,b2[3]),z2)),sh(now('clap',b2,z2)),sh(sheet(SE,*A,b2,z2)),sh(now('present',b2,z2))]
h=max(v.shape[0] for v in low);low=[cv2.copyMakeBorder(v,h-v.shape[0],0,0,0,cv2.BORDER_CONSTANT,value=BG.tolist()) for v in low]
bar=56;I=np.full((top[0].shape[0]+h+bar*2,W,3),(48,38,40),np.uint8);x=0;P=[]
for v,t in zip(top,['站正設定圖','現在的格莉奇','疊在一起（紅＝設定圖、藍＝現在）']): I[bar:bar+v.shape[0],x:x+v.shape[1]]=v;P.append((x+14,8,t));x+=v.shape[1]+8
x=0;y=bar+top[0].shape[0]
for v,t in zip(low,['舉手設定圖','現在','拍手設定圖','現在','介紹設定圖','現在']): I[y+bar:y+bar+v.shape[0],x:x+v.shape[1]]=v;P.append((x+14,y+8,t));x+=v.shape[1]+8
im=Image.fromarray(I[...,::-1]);d=ImageDraw.Draw(im);F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc',30,index=3)
for x,y,t in P: d.text((x,y),t,font=F,fill=(255,255,255))
im.save(OUT);print(im.size)
