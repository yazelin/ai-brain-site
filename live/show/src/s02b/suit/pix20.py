"""像素塊：每一格的四個角（左上、右上、右下、左下）量自設定圖 sheet_black_a 左件，貼圖取設定圖自己的像素。
每格仍然是獨立一小塊，程式可以讓它閃、跳、消失"""
import cv2,numpy as np
from suit20_art import R,rd
z=14.
def q(x0,y0,*p): return [(x0+a/z,y0+b/z) for a,b in p]
A=(596,412);B=(626,526);E=(502,330);L=(110,660);T=(636,660)
UP=[('c',q(*A,(222,150),(358,120),(422,298),(290,322))),('p',q(*A,(168,352),(302,322),(364,478),(232,512))),('p',q(*A,(236,520),(482,458),(520,604),(274,660))),('p',q(*A,(438,630),(574,602),(642,785),(500,812))),
    ('c',q(*A,(38,520),(205,475),(266,662),(100,710))),('c',q(*A,(200,685),(345,655),(402,825),(244,862))),('c',q(*A,(388,848),(524,812),(584,995),(446,1028))),('c',q(*A,(554,1010),(690,970),(752,1148),(612,1200)))]
LOW=[('c',q(*B,(192,112),(342,68),(388,208),(240,245))),('c',q(*B,(78,298),(290,248),(348,412),(136,485))),('c',q(*B,(262,448),(434,410),(486,580),(312,620))),('c',q(*B,(350,622),(508,588),(562,768),(406,804)))]
CH=[('p',q(*E,(86,52),(276,52),(278,252),(88,254))),('p',q(*E,(246,224),(412,222),(420,428),(246,430))),('c',q(*E,(74,420),(258,422),(262,636),(72,636)))]
TL=[('p',q(*L,(350,48),(564,92),(515,322),(300,282))),('p',q(*L,(103,252),(316,292),(270,518),(52,475))),('p',q(*L,(492,332),(712,375),(655,598),(436,548)))]
TR=[('p',q(*T,(319,85),(541,42),(588,275),(371,318))),('p',q(*T,(572,285),(778,250),(828,470),(611,510))),('p',q(*T,(171,368),(394,325),(444,545),(218,592)))]
CELL,IN=32,28                    # 每格 32 像素，方塊佔中間 28，外圈透明讓邊緣平滑
def atlas(cells):
    im=rd(R+'joint/sheet_black_a.png');o=np.zeros((CELL,CELL*len(cells),4),np.float32);g=(CELL-IN)/2
    for i,(_,p) in enumerate(cells):
        p=np.float32(p);c=p.mean(0);p=c+(p-c)*.9                                              # 往內縮一點，不取到邊緣那圈光暈
        M=cv2.getPerspectiveTransform(np.float32([[0,0],[IN,0],[IN,IN],[0,IN]])-.5,(p-.5).astype(np.float32));t=cv2.warpPerspective(im,M,(IN,IN),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
        x=int(i*CELL+g);o[int(g):int(g)+IN,x:x+IN,:3]=t;o[int(g):int(g)+IN,x:x+IN,3]=255
    return o
def fine(P):   # 跟網頁同一套細分：列四倍、欄兩倍（Catmull-Rom）
    cr=lambda t:np.array([(-t+2*t*t-t**3)/2,(2-5*t*t+3*t**3)/2,(t+4*t*t-3*t**3)/2,(-t*t+t**3)/2])
    def sub(Q,s):
        n=len(Q);o=[]
        for i in range((n-1)*s+1):
            k=min(n-2,i//s);w=cr(i/s-k);p1,p2=Q[k],Q[k+1];p0=Q[k-1] if k>0 else 2*p1-p2;p3=Q[k+2] if k<n-2 else 2*p2-p1;o.append(w[0]*p0+w[1]*p1+w[2]*p2+w[3]*p3)
        return np.array(o)
    return sub(sub(np.asarray(P,float),4).transpose(1,0,2),2).transpose(1,0,2)
def locate(F,pt):   # 點 → （第幾列、第幾欄），用細分後的格子反解
    pt=np.asarray(pt,float);c=(F[:-1,:-1]+F[1:,1:]+F[:-1,1:]+F[1:,:-1])/4;best=None
    for j,i in np.dstack(np.unravel_index(np.argsort(np.hypot(*(c-pt).transpose(2,0,1)).ravel())[:12],c.shape[:2]))[0]:
        a=b=.5;p00,p01,p10,p11=F[j,i],F[j,i+1],F[j+1,i],F[j+1,i+1]
        for _ in range(12):
            f=(1-a)*((1-b)*p00+b*p01)+a*((1-b)*p10+b*p11)-pt;J=np.stack([(1-b)*(p10-p00)+b*(p11-p01),(1-a)*(p01-p00)+a*(p11-p10)],1);d=np.linalg.lstsq(J,-f,rcond=None)[0];a+=d[0];b+=d[1]
        e=max(0,-a,a-1,-b,b-1)
        if best is None or e<best[0]: best=(e,j+a,i+b)
        if e<1e-6: break
    return [round(best[1]/4,3),round(best[2]/2,3)]

def at(F,r,c):   # 細分格子上某個（列、欄）的位置
    y=min(max(r*4,0),len(F)-1.001);x=min(max(c*2,0),F.shape[1]-1.001);j,i=int(y),int(x);a,b=y-j,x-i;return (1-a)*((1-b)*F[j,i]+b*F[j,i+1])+a*((1-b)*F[j+1,i]+b*F[j+1,i+1])
def rigid(F,p,K,mir=False,ax=806):   # 中心貼在布的哪裡、垂手時橫線的角度、四個角離中心多遠（畫布像素）：動的時候整格轉，不變形
    p=np.asarray(p,float);m=p.mean(0);g=lambda v:np.array([ax-v[0],v[1]]) if mir else np.asarray(v);r,c=locate(F,g(m));u,w=g(at(F,r,c-.6)),g(at(F,r,c+.6))
    return {'r':r,'k':c,'a':round(float(np.arctan2(w[1]-u[1],w[0]-u[0])),4),'q':[[round(float(v),2) for v in (x-m)*K] for x in p]}
