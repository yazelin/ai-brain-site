"""手臂往外打開的底圖（../hole_s25_open_*，.11 照設定圖 sheetE 重畫）→ 對位到舉手底圖的座標框，存成 ../hole_s25_openfit_<衣服>.webp。
產圖時整件衣服會偏幾點、大小差一點，用袖子那一塊跟設定圖對齊（位移、大小、角度一起算）。SUITN=plain python3 open25.py [底圖代號]。python3 open25.py ref＝先做給 .11 的底稿"""
import sys,os;HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE)
import cv2,numpy as np
from paths import *
from kit import KIT,SUITN
SHEET={'plain':'sheetE_plain_a','black':'sheetE_black_b','fox':'sheetE_fox_a'}
C=1.063;Z=4/3;OU=KIT['OU'];W_,H_=1024,1536;DX=round((OU-KIT.get('OE',OU))*Z)      # OE：打開那張的左邊界；整隻袖子連袖口都要用的衣服，往左多留
def frame():   # 舉手底圖的像素 → 設定圖 sheetE 的像素
    k=.905/Z/C;ax=(1031+(OU-1132)*.905-1031)/C+512;ay=(597+(-85/Z-316)*.905-597)/C+411;return np.float32([[k,0,ax],[0,k,ay]])
def rd2(n):
    for e in('.png','.webp'):
        if os.path.exists(R+n+e): return cv2.imread(R+n+e)
    raise SystemExit('沒有 '+n)
def fit(v,show=False):
    s=cv2.warpAffine(rd2('joint/'+SHEET[SUITN]),frame(),(W_,H_),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP);h=rd2(f'hole_s25_open_{SUITN}_{v}')
    g=lambda q:cv2.GaussianBlur(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(0,0),2.).astype(np.float32);gr=(h[...,1].astype(int)-h[...,[0,2]].max(-1))>95;h2=h.copy();h2[gr]=np.median(s[:60,:60].reshape(-1,3),0)
    # 底稿跟底圖同一個比例（1.356）：先照這個換算，再細修
    M=np.float32([[.92039,0,82.04],[0,.92039,31.6]]);m=np.zeros((H_,W_),np.uint8);P=lambda q:((np.float32(q)-[OU,0])*Z+[0,85]).round().astype(np.int32);cv2.fillPoly(m,[P(KIT['openbox'])],255)
    best=None
    for dx in(-14,0,14):
        for dy in(-14,0,14):
            M0=M+np.float32([[0,0,dx],[0,0,dy]])
            try: cc,M1=cv2.findTransformECC(g(s),g(h2),M0.copy(),cv2.MOTION_AFFINE,(3,200,1e-6),m,5)
            except cv2.error: continue
            if best is None or cc>best[0]: best=(cc,M1)
    cc,M1=best;M2=M1.copy();M2[:,2]-=M1[:,0]*DX;o=cv2.warpAffine(h,M2,(W_+DX,H_),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(0,255,0));A=M1[:,:2]/.92039;print(SUITN,v,'相似度 %.4f 位移 %.1f %.1f 大小 %.3f %.3f 角度 %.2f'%(cc,M1[0,2]-82.04,M1[1,2]-31.6,np.hypot(*A[:,0]),np.hypot(*A[:,1]),np.degrees(np.arctan2(A[1,0],A[0,0]))));return o,s,cc
def ref():   # 給 .11 的底稿：設定圖 sheetE 放大到底圖的大小（畫布 (623,230) 起，1.356 倍），gen_joint.py 的 OPENW 照這張重畫
    k=1.356*C;M=np.float32([[k,0,(1031-512*C-623)*1.356],[0,k,(597-411*C-230)*1.356]]);return cv2.warpAffine(rd2('joint/'+SHEET[SUITN]),M,(W_,H_),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
if __name__=='__main__':
    if sys.argv[1:]==['ref']: cv2.imwrite(R+f'joint/ref25_open_{SUITN}.png',ref());sys.exit()
    v=sys.argv[1] if len(sys.argv)>1 else KIT['open'][-1:];o,s,_=fit(v);cv2.imwrite(W+f'look/open_{SUITN}_{v}.png',np.hstack([s,o[:,DX:],cv2.addWeighted(s,.5,o[:,DX:],.5,0)])[240:800])
    cv2.imwrite(R+f'hole_s25_openfit_{SUITN}.webp',o,[cv2.IMWRITE_WEBP_QUALITY,101])
