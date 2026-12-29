"""身材曲線＋中線（給作者看，也當檢查用）：帽T、裙子、兩條腿的輪廓線（不含手臂），每個高度左右緣的中點離身體中線幾點。
  先拍全身：SUITN=plain CH=1900 HEAD=1 LABD=<lab> node check/still20.cjs 前綴 rest
  python3 check/curve20.py 輸出.png 標題:lab資料夾:衣服:前綴_rest.png [標題:…]    沒給輸出（-）就只印數字，超過 3 點印「偏」"""
import sys,os,json;import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
AX=1030.;FT=os.path.expanduser('~/.local/share/fonts/1NotoSansTC-Black.ttf');BOX=(700,60,1360,1812);Z=.62
PART=[('body','上衣',(196,92,28),(620,700,780,860,925)),('skirt','裙子',(20,96,235),(975,990,1003)),('legs','腿',(120,140,0),(1100,1200,1300,1400,1500,1600,1700,1760))]
def layer(L,A,n):
    f=A['img'].get(n);im=cv2.imread(L+'/assets/'+f,-1);x,y,w,h=A['at'][n][:4];return cv2.warpAffine(im[...,3].astype(np.float32),np.float32([[w/im.shape[1],0,x],[0,h/im.shape[0],y]]),(1760,1900))
def ends(a,y): x=np.nonzero(a[y]>128)[0];return (int(x[0]),int(x[-1])) if len(x)>3 else None
def measure(L,o):
    A=json.load(open(L+'/assets/assets.json'));R={};sb=int(np.nonzero(layer(L,A,f'suit_skirt_{o}')[:,1000:1060].max(1)>128)[0].max())      # sb：裙子正中央的下緣，每套長度不同
    for k,_,_,ys in PART:
        ys=np.linspace(976,sb-26,3).round().astype(int) if k=='skirt' else [y for y in ys if k!='legs' or y>sb+8];a=layer(L,A,f'suit_{k}_{o}');v=[(y,)+ends(a,y) for y in ys if ends(a,y)];R[k]=(a,v,float(np.mean([(l+r)/2-AX for _,l,r in v])))
    R['sb']=sb;return R
def panel(title,L,o,png):
    R=measure(L,o);x0,y0,x1,y1=BOX;q=cv2.imread(png,-1).astype(np.float32);al=q[...,3:]/255;bg=np.float32([238,234,232]);f=(q[...,:3]*al+bg*(1-al))*.42+bg*.58;f=f[y0:y1,x0:x1]
    f=cv2.resize(f,None,fx=Z,fy=Z,interpolation=cv2.INTER_AREA).clip(0,255).astype(np.uint8);H,W=f.shape[:2];P=lambda x,y:(int(round((x-x0)*Z)),int(round((y-y0)*Z)))
    for k,_,c,_ in PART:
        a=(R[k][0]>128).astype(np.uint8)
        if k=='legs': a[:R['sb']-2]=0
        if k=='skirt': a[:952]=0
        m=cv2.resize(a[y0:y1,x0:x1]*255,(W*4,H*4),interpolation=cv2.INTER_LINEAR);cs=[v for v in cv2.findContours((m>127).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0] if len(v)>400];g=np.zeros((H*4,W*4),np.uint8);cv2.drawContours(g,cs,-1,255,13);g=cv2.resize(g,(W,H),interpolation=cv2.INTER_AREA)[...,None]/255.;f=(f*(1-g)+np.float32(c)*g).astype(np.uint8)
    for y in range(0,H,18): cv2.line(f,(P(AX,0)[0],y),(P(AX,0)[0],y+10),(60,30,200),2,cv2.LINE_AA)
    for k,_,c,_ in PART:
        for y,l,r in R[k][1]: cv2.line(f,P(l,y),P(r,y),c,1,cv2.LINE_AA);cv2.circle(f,P((l+r)/2,y),5,c,-1,cv2.LINE_AA);cv2.circle(f,P((l+r)/2,y),5,(255,255,255),1,cv2.LINE_AA)
    im=Image.fromarray(np.vstack([np.full((64,W,3),238,np.uint8),f])[...,::-1]);d=ImageDraw.Draw(im);d.text((W/2,32),title,font=ImageFont.truetype(FT,30),fill=(36,24,60),anchor='mm')
    for (k,nm,c,_),y in zip(PART,(700,R['sb']+6,1290)):
        v=R[k][2];t=f'{nm}　'+('對齊' if abs(v)<.5 else f'對齊（差 {abs(v):.0f} 點）' if abs(v)<1.45 else f'對齊（差 {abs(v):.1f} 點）' if abs(v)<3 else ('偏左 ' if v<0 else '偏右 ')+f'{abs(v):.0f} 點');X,Y=P(1356,y);d.text((X,Y+64),t,font=ImageFont.truetype(FT,23),fill=c[::-1],anchor='rm',stroke_width=5,stroke_fill=(255,255,255))
    return np.array(im)[...,::-1],R
if __name__=='__main__':
    OUT=sys.argv[1];V=[]
    for q in sys.argv[2:]:
        t,L,o,png=q.split(':');R=measure(L,o);print(t,o,'  '.join(f'{nm} {R[k][2]:+.1f}'+('（偏）' if abs(R[k][2])>3 else '')+' ['+' '.join(f'{(l+r)/2-AX:+.0f}' for _,l,r in R[k][1])+']' for k,nm,_,_ in PART))
        if OUT!='-': V.append(panel(t,L,o,png)[0])
    if V: n=len(V);cv2.imwrite(OUT,np.hstack(sum([[v,np.full((v.shape[0],10,3),255,np.uint8)] for v in V],[])[:-1]))
