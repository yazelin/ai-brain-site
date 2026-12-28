"""膚色：手、脖子、胸口都對到正式版的臉（12-28 亞澤：有些手的顏色和臉搭不起來）。
做法：臉的皮膚照亮度排成一條色階（亮部 → 粉紅陰影 → 酒紫輪廓線）；手也排成一條，同亮度換成臉的顏色。只動顏色，不動形狀。"""
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
T=np.arange(0,256)
def curve(b,lo,hi,sg=2):   # b：N×3（BGR）→ 每個亮度的顏色中位數，補滿、抹平
    l=b.mean(1);xs,ys=[],[]
    for t in range(lo,hi+1,4):
        m=abs(l-t)<3
        if m.sum()>25: xs.append(t);ys.append(np.median(b[m],0))
    ys=np.float32(ys);c=np.stack([np.interp(T,xs,ys[:,i]) for i in range(3)],1);k=np.arange(256)
    c[:xs[0]]=ys[0]*(k[:xs[0],None]/xs[0]);return gaussian_filter1d(c,sg,axis=0,mode='nearest').astype(np.float32),xs[0],xs[-1]
# 從正式版 12 張臉量出來的色階（亮度: R,G,B）：平塗、腮紅與瀏海影子、下巴線。212 以下混到頭髮的紫，收掉一點
FACE={236:(253,228,227),228:(253,217,219),220:(252,204,207),212:(249,193,198),196:(243,168,177),164:(206,138,149),100:(138,73,87),68:(108,38,57)}
FC=np.stack([np.interp(T,sorted(FACE),[FACE[k][2-i] for k in sorted(FACE)]) for i in range(3)],1).astype(np.float32);FLO,FHI=68,236
def skin(im,a,base=None,depth=1.,keep=.35,w=None):
    """im：BGR；a：0～1；depth：陰影深淺倍率（握拳那種陰影太重的收淺）；keep：原本的色彩起伏留多少；w：只動哪裡"""
    im=im.astype(np.float32);l=im.mean(2);m=(a>.98)&(l>150 if w is None else (w>.5));own,lo,hi=curve(im[(a>.98) if w is None else (w>.5)&(a>.98)],40,250)
    if base is None: base=float(np.median(l[m&(l>np.percentile(l[m],45))]))
    t=l-base+FHI;sh=np.clip((t-150)/40,0,1);t=np.where(t<FHI,FHI-(FHI-t)*(1+(depth-1)*sh),t);t=np.maximum(t,FLO+(t-FLO)*.35*(t<FLO))
    f=lambda c,v:np.stack([np.interp(v,T,c[:,i]) for i in range(3)],2).astype(np.float32)
    q=f(FC,np.clip(t,0,FHI))+(im-f(own,np.clip(l,lo,hi)))*keep+np.maximum(t-FHI,0)[...,None]*.6;q=q.clip(0,255)
    return q if w is None else im+(q-im)*np.clip(w,0,1)[...,None]
def chin(im,w,X,Y,edge=562.,choker=526.,up=34.,low=17.):
    """下巴落在脖子、鎖骨上的影子（12-29 照站正設定圖）：頸圈以上深、頸圈到鎖骨淺，鎖骨以下照亮。im：BGR；w：哪裡是皮膚；X、Y：每個點的畫布座標；edge：影子下緣在正中間的高度"""
    sm=lambda v:(lambda t:t*t*(3-2*t))(np.clip(v,0,1));im=im.astype(np.float32);l=im.mean(2);e=edge-6*(np.abs(X-1030)/43)**1.5;d=(up-(up-low)*sm((Y-choker+4)/8)-low*sm((Y-e+6)/12))*np.clip((l-140)/40,0,1);t=np.clip(l,FLO,FHI)
    f=lambda v:np.stack([np.interp(v,T,FC[:,i]) for i in range(3)],2).astype(np.float32);return im+(f(np.maximum(t-d,FLO))-f(t))*np.clip(w,0,1)[...,None]
def shade(im,a): p=im[(a>.98)&(im.mean(2)>175)];l=p.mean(1);return float(np.percentile(l,70)-np.percentile(l,15))   # 陰影比亮部暗多少
def stat(im,a): p=im[(a>.98)&(im.mean(2)>170)];l=p.mean(1);return [np.median(p[abs(l-np.percentile(l,v))<4],0)[::-1].astype(int).tolist() for v in(70,15)]
if __name__=='__main__':
    from suit20_art import key,R
    print('臉：亮',FC[236][::-1].round(),'影',FC[220][::-1].round(),'深',FC[196][::-1].round(),'線',FC[70][::-1].round())
    q,a=key('hole_s20h_wave_e','b');print('揮手原圖',stat(q,a));z=skin(q,a);print('對色後',stat(z,a))
    bg=np.float32([255,0,0]);o=z*a[...,None]+bg*(1-a[...,None]);cv2.imwrite(R+'joint/ref20m_hand.webp',o.clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,101])
