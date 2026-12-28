"""衣長對齊全身立繪（12-28）：設定圖的帽T比全身立繪 sprite-glitch.png 長四成，接上裙子時裙子整件被蓋住。
領口到胸口貓圖一個像素都不動，貓圖以下（肚子、口袋、下襬）往上收到立繪的長度；下半截由 .11 照底稿重畫。
[SUITN=fox] python3 short20.py → joint/refS_<衣服>.png（底稿）；body20.body_layer() 最後呼叫 put() 換上重畫的下半截"""
from suit20_art import *
OLD=[0,754,883,1031,1062,1115,1351]      # 設定圖的位置（畫布 y）：貓圖下緣、口袋上緣、口袋下緣、下襬上緣、下襬下緣
NEW=[0,754,795,890,903,945,1181]         # 立繪的長度：頭一樣大、身體放大 1.06 倍、V 領尖對齊以後量的（跟下半身 low20.py 同一個比例）
CUT=(760,788)                            # 肚子的素布在這一段裁接（畫布 y）
row=lambda y:((np.asarray(y,float)-VY)/K+316)*Z+85      # 畫布 y → 貼圖列
cvy=lambda r:((np.asarray(r,float)-85)/Z-316)*K+VY
sm=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
def design(y): return (np.interp((np.asarray(y,float)-316)*K+VY,OLD,NEW)-VY)/K+316      # 設定圖 y（長版）→ 設定圖 y（立繪長度）
def edges(a,cx):   # 每一列左右外緣離中心多遠
    e=np.zeros((2,a.shape[0]),np.float32)
    for y in range(a.shape[0]):
        for s in(0,1):
            r=a[y,cx:] if s else a[y,cx::-1];n=np.nonzero(r<.5)[0];e[s,y]=n[0] if len(n) else 0
    k=np.hanning(23)/np.hanning(23).sum();return np.stack([np.convolve(np.pad(v,11,'edge'),k,'valid') for v in e])
# 側邊離中心多遠（畫布點）：直接壓縮會在腰上擠出一個凹折，改成一條順的弧線：腋下 → 腰 → 下襬上方鼓起來 → 下襬束口
SIDE=([740,760,780,800,820,840,858,872,884,893,900,906,914,920,926,932],[174,172.3,172.2,173.6,176.2,179.2,181.3,181.8,180.6,177,172.5,169.8,169.2,169.5,170.3,171.3]);HEMW={'plain':0.,'black':3.2,'fox':3.2}[SUITN]      # HEMW：毛邊下襬比羅紋寬一點
UP=([740,765,795,825,850,870,886,897,906,920,935,945],[0,2.5,6.5,10.5,13,13.5,12,9,6,5,4,3])                # 舉手那一側的腰身再出去多少（畫布點）
def side(): return [round((y-VY)/K+316,2) for y in UP[0]],[round(v/K,3) for v in UP[1]]
def target(z,cx):   # 每一列的外緣要在哪裡（貼圖像素）
    h=z.shape[0];r=np.arange(h);c=cvy(r);e0=edges(z[...,3]/255,cx);ld=row(np.interp(c,NEW,OLD));want=np.stack([np.interp(ld,r,v) for v in e0]);k=sm((c-722)/26)*(1-sm((c-926)/8));t=(np.interp(c,*SIDE)+HEMW*sm((c-893)/12))*Z/K;return e0,want*(1-k)+t*k
def squeeze(z,cx,im=None):
    """z：身體那層（預乘 BGRA，貼圖座標）；cx：身體中心在哪一欄；im：跟著一起搬的圖（影子層）"""
    im=z if im is None else im;h,w=z.shape[:2];r=np.arange(h,dtype=np.float32);c=cvy(r);X=np.arange(w,dtype=np.float32)[None].repeat(h,0);ld=row(np.interp(c,NEW,OLD));e0,want=target(z,cx)
    def take(src):   # 從 src 列取樣，外緣推到 want
        o=X.copy()
        for s in(0,1):
            st=1 if s else -1;d=np.interp(src,r,e0[s])-want[s];q=(X-cx)*st;k=sm(1-(want[s][:,None]-q)/90);o=np.where(q>0,o+st*d[:,None]*k,o)
        return cv2.remap(im,o.astype(np.float32),np.repeat(src.astype(np.float32)[:,None],w,1),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255)
    up=take(r);lo=take(np.where(c<NEW[2],r+row(OLD[2])-row(NEW[2]),ld));k=sm((c-CUT[0])/(CUT[1]-CUT[0]))[:,None,None].astype(np.float32);return up*(1-k)+lo*k
PICK={'plain':'b','black':'a','fox':'a'}
def put(z):
    """長版身體 → 立繪長度：貓圖以上原像素不動，下面換成 .11 重畫的那張（對位、對色、側邊推到同一條弧線）"""
    cx=int(round((VD-OD-5.5)*Z));s=squeeze(z,cx);q,a=key(f'hole_s20_short_{SUITN}_{PICK[SUITN]}','g');h,w=a.shape;c=cvy(np.arange(h));_,want=target(z,cx);D=s[...,:3]/np.maximum(s[...,3:]/255,.02);r=np.abs(np.arange(w)-cx)
    if KIT['dark']: q=rimtint(q,a,1.,.28)
    elif KIT.get('tuft'): q=rimfluff(f'hole_s20_short_{SUITN}_{PICK[SUITN]}',q,a)
    old=rd(R+f'joint/refS_{SUITN}.png').astype(np.float32);vis=((a>.98)&(c[:,None]>700)&(c[:,None]<942)&(r[None]<150*Z/K)).astype(np.float32);v=flow(q,old,vis,30);q=warp(q,v);a=warp(a,v).clip(0,1)      # 產圖跟底稿差一兩個像素
    e=edges(a,cx);X=np.arange(w,dtype=np.float32)[None].repeat(h,0);o=X.copy()
    j=int(np.searchsorted(c,931))
    for i in(0,1): st=1 if i else -1;d=(X-cx)*st;df=e[i]-want[i];df[j:]=df[j];ed=want[i].copy();ed[j:]=ed[j];k=sm(1-(ed[:,None]-d)/90);o=np.where(d>0,o+st*df[:,None]*k*((c>722)&(c<975))[:,None],o)      # 下襬最底那個圓角整塊一起搬，不會翹出一個尖角
    Y=np.arange(h,dtype=np.float32)[:,None].repeat(w,1);n=cv2.remap(np.dstack([q*a[...,None],a*255]).astype(np.float32),o.astype(np.float32),Y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255);n[c>960]=0
    m=((s[...,3]>250)&(n[...,3]>250)&(c[:,None]>700)&(c[:,None]<775)&(r[None]<140*Z/K)).astype(np.float32);nq=n[...,:3]/np.maximum(n[...,3:]/255,.02)
    d=np.median((D-nq)[m>0],0)[None,None];n[...,:3]=np.clip(n[...,:3]+d*n[...,3:]/255,0,n[...,3:]);print(SUITN,'短版色差',d.ravel().round(1),'位移中位',np.median(np.hypot(v[...,0],v[...,1])[vis>0]).round(2))
    k=sm((c-758)/22)[:,None,None].astype(np.float32);return s*(1-k)+n*k
def shade(pre,ox,long,new):
    """影子與折痕層（長版座標、預乘）→ 立繪長度。貓圖以上不動；下面只取「比布暗多少」，套在新的下半截上，口袋線、羅紋才不會被素布蓋掉"""
    v=VD if ox==OD else VU;T=np.float32([[1,0,((v-ox)-(VD-OD))*Z],[0,1,0]]);sh=lambda q:cv2.warpAffine(q,T,(q.shape[1],q.shape[0]));L,N=sh(long),sh(new);cx=int(round((v-ox-5.5)*Z));f=lambda q:q[...,:3]/np.maximum(q[...,3:]/255,.02);w=pre[...,3]/255;C,B=f(pre),f(L)
    g=B.mean(-1);flat=(np.abs(g-cv2.medianBlur(g.clip(0,255).astype(np.uint8),21))<(9 if KIT['dark'] else 16))&(L[...,3]>250)&(w>.02);d=(C-B) if KIT['dark'] else C/np.maximum(B,40);m=(flat*w).astype(np.float32);num,den=np.zeros_like(d),np.full(m.shape,1e-4,np.float32)      # 線條、羅紋的地方不能拿來比，用旁邊的補
    for s_ in(2.5,6.,14.): b=cv2.GaussianBlur(m,(0,0),s_);k=np.clip(1-den/.3,0,1);num+=cv2.GaussianBlur(d*m[...,None],(0,0),s_)*k[...,None];den+=b*k
    d=num/den[...,None];off=200. if KIT['dark'] else 0.;gain=1. if KIT['dark'] else 150.
    q=squeeze(L,cx,np.dstack([(d*gain+off)*w[...,None],w*255]).astype(np.float32));w2=q[...,3]/255;e=(q[...,:3]/np.maximum(w2,.02)[...,None]-off)/gain;col=(f(N)+e if KIT['dark'] else f(N)*np.clip(e,.35,1.12)).clip(0,255);n=np.dstack([col*w2[...,None],w2*255])
    k=sm((cvy(np.arange(pre.shape[0]))-706)/24)[:,None,None];return (pre*(1-k)+n*k).astype(np.float32)
if __name__=='__main__':
    import body20
    D,z,_=body20.body_layer(long=True);s=squeeze(z,int(round((VD-OD+body20.CXR)*Z)));np.save(W+f'look/long_{SUITN}.npy',z);bg=np.float32([0,255,0]);out=lambda q:(q[...,:3]+bg*(1-q[...,3:]/255)).clip(0,255).astype(np.uint8);cv2.imwrite(R+f'joint/refS_{SUITN}.png',out(s));cv2.imwrite(R+f'joint/refL_{SUITN}.png',out(z));print(SUITN,'下襬底列',np.nonzero(z[:,512,3]>128)[0].max(),'→',np.nonzero(s[:,512,3]>128)[0].max())
