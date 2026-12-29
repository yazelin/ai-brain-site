"""下半身（裙子、兩條腿、襪套、鞋）：站正的正面。[SUITN=plain] python3 low20.py ref → joint/refW_<衣服>.png 底稿
視窗：1024x1536，每個畫布點 LZ＝1.5 像素，左上角在畫布 (LX,LY)。底稿＝縮短後的帽T＋全身立繪的裙腿（兩條腿各自拉直、置中、對稱）"""
import os,sys
from suit20_art import *
LZ=1.5;CX=1026.;LX,LY=CX-1024/2/LZ,782.;S0=1.06      # CX：身體中心；S0：立繪放大幾倍（頭一樣大時身體的比例）
SPR=os.path.expanduser('~/glitch-vn/art/sprite-glitch.png');ysp=lambda y:VY+(y-424)*S0      # 立繪 y → 畫布 y（V 領尖對齊）
HIP,ANK=74.,86.                                        # 兩腿中心離身體中心多遠：大腿、腳踝
def win(im,M): return cv2.warpAffine(im,np.float32(M),(1024,1536),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
def pre(a): a=a.astype(np.float32).copy();a[...,:3]*=a[...,3:]/255;return a
over=lambda t,b:t+b*(1-t[...,3:]/255)
def legs():   # 立繪的兩條腿：每一列各自置中
    A=pre(cv2.imread(SPR,-1));a=A[...,3];H=a.shape[0];ys=np.arange(840,H);E=[]
    for y in ys:
        r=a[y]>128;d=np.diff(np.r_[0,r.astype(int),0]);st,en=np.nonzero(d==1)[0],np.nonzero(d==-1)[0];n=[(s,e) for s,e in zip(st,en) if e-s>60];n=sorted(n)[:2] if len(n)>=2 else None;E.append(n or E[-1])
    E=np.float32(E);k=np.hanning(61)/np.hanning(61).sum();c=np.stack([np.convolve(np.pad(E[:,i].mean(1),30,'edge'),k,'valid') for i in(0,1)],1)      # 中心線
    out=np.zeros((1536,1024,4),np.float32);gy,gx=np.mgrid[0:1536,0:1024].astype(np.float32);cy=LY+gy/LZ;cx=LX+gx/LZ;sy=(cy-VY)/S0+424;up=sy>800;sy=np.where(up,np.maximum(sy,846),sy)      # 裙子底下接著往上畫
    for i in(0,1):
        t=np.clip((cy-1040)/330,0,1);cen=CX+(-1 if i==0 else 1)*(HIP+(ANK-HIP)*t);sc=np.interp(sy,ys,c[:,i]);sx=(cx-cen)/S0+sc;m=((cx<CX) if i==0 else (cx>=CX))&up&(sy<H-1);hw=np.interp(sy,ys,(E[:,i,1]-E[:,i,0])/2)+14;m&=np.abs(sx-sc)<hw
        z=cv2.remap(A,sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT);out=over(np.where(m[...,None],z,0),out)
    return out.clip(0,255)
def skirt():   # 裙子：立繪左半邊的像素，右半邊被包包擋住的地方用左邊鏡射
    A=pre(cv2.imread(SPR,-1));xc=237.;M=[[S0*LZ,0,(CX-LX)*LZ-xc*S0*LZ],[0,S0*LZ,(ysp(0)-LY)*LZ]];z=win(A,M);zm=win(A[:,::-1].copy(),[[S0*LZ,0,(CX-LX)*LZ-(A.shape[1]-1-xc)*S0*LZ],M[1]]);gy,gx=np.mgrid[0:1536,0:1024].astype(np.float32);x=(LX+gx/LZ-CX)/S0;k=np.clip((x-128)/4,0,1)[...,None];q=z*(1-k)+zm*k
    y=(LY+gy/LZ-VY)/S0+424;top=720;bot=836-13*(np.abs(x)/160)**2;m=np.clip((bot-y)*1.2+.5,0,1)*np.clip((y-top)+.5,0,1)*np.clip((166-np.abs(x))*1.2,0,1);q=q*m[...,None];tag=(x<-141)&(x>-176)&(y>800)&(y<893);q=over(np.where(tag[...,None]&(z[...,3:]>40),z,0)*(y>bot-2)[...,None],q)
    dark=np.float32([86,62,74,255]);h=((y>top)&(y<770)&(np.abs(x)<150-0*(y-top)))[...,None]*(q[...,1:2]>150);return np.where(h>0,dark,q)
SHEETL={'black':'sheetL_black_c','fox':'sheetL_fox_b'}      # 冬裝的下半身（12-29 亞澤選定）：冬黑＝黑白反轉、冬白＝冰格紋
def sheet(o):   # 冬裝：選定的全身設定圖放大到視窗，當底稿也當對位的標準（joint/refL_<衣服>.png）
    k=1.063*LZ;n=R+f'joint/{SHEETL[o]}';im=cv2.imread(n+('.png' if os.path.exists(n+'.png') else '.webp'));return cv2.warpAffine(im,np.float32([[k,0,(1031-512*1.063-LX)*LZ],[0,k,(597-411*1.063-LY)*LZ]]),(1024,1536),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
def skirtdraft(o='black',top=212,wb=36):   # 冬黑的裙子請 .11 直接拆會畫大一號，先給底稿：設定圖上看得到的裙子留在原位，被帽T蓋住的上半截用最上面那幾列往上拉（只是粗稿）
    r=sheet(o).astype(np.float32);P=np.float32([(262,296),(300,291),(420,300),(512,303),(620,300),(735,291),(764,296),(782,340),(804,372),(812,396),(806,424),(770,440),(735,446),(690,456),(600,462),(512,466),(420,462),(330,452),(290,444),(245,436),(218,420),(216,386),(238,346)]);m=poly((1536,1024),P,.8)>.5
    gy,gx=np.mgrid[0:1536,0:1024].astype(np.float32);b=cv2.GaussianBlur(r,(0,0),1.1);u=np.abs(gx-512)/290;edge=(gy>424-30*u*u)|(np.abs(gx-512)>232+(gy-291)*.42)      # 下緣與兩側：只留白色絨毛，灰底和黑褲襪不要
    dark=(b.max(-1)<110)&(gy>336)&(gy<424-34*u*u);m&=~(edge&(b.min(-1)<196)&~dark);n=cv2.connectedComponentsWithStats(m.astype(np.uint8));m=n[1]==1+np.argmax(n[2][1:,4]);m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))>0
    y0=318.;k=1+np.clip(y0-gy,0,None)*.0021;sx,sy=512+(gx-512)*k,np.where(gy<y0,y0+(y0-gy)*.14,gy);q=cv2.remap(r,sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_CUBIC);a=cv2.remap(m.astype(np.float32),sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_LINEAR)*(gy>=top);band=(gy>=top)&(gy<top+wb);q=np.where(band[...,None],np.float32([246,238,242]),q)
    return (q*a[...,None]+np.float32([0,255,0])*(1-a[...,None])).clip(0,255).astype(np.uint8)
if __name__=='__main__':
    if os.sys.argv[1:]==['skirt']: cv2.imwrite(R+f'joint/refL_skirt_{SUITN}.png',skirtdraft(SUITN));raise SystemExit
    if SUITN in SHEETL: cv2.imwrite(R+f'joint/refL_{SUITN}.png',sheet(SUITN));raise SystemExit
    import short20
    A=pre(cv2.imread(SPR,-1));c=win(A,[[1.55*1.06,0,512-237*1.55*1.06],[0,1.55*1.06,-672*1.55*1.06]]);cv2.imwrite(R+'joint/refW0.png',(c[...,:3]+np.float32([176,170,166])*(1-c[...,3:]/255)).clip(0,255).astype(np.uint8))      # 立繪下半身放大，給 .11 看細節
    s=short20.squeeze(np.load(W+f'look/long_{SUITN}.npy'),int(round((VD-OD-5.5)*Z)));k=LZ/(Z/K);M=[[k,0,(VX+(OD-VD)*K-LX)*LZ],[0,k,(VY+(-85/Z-316)*K-LY)*LZ]];top=win(s,M).clip(0,255)
    o=over(top,over(skirt(),legs()));bg=np.float32([176,170,166]);im=(o[...,:3]+bg*(1-o[...,3:]/255)).clip(0,255).astype(np.uint8);cv2.imwrite(R+f'joint/refW_{SUITN}.png',im);print('底稿',im.shape,'下襬列',round((945-LY)*LZ),'地面列',round((ysp(1535)-LY)*LZ))
