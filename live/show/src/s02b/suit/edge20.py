"""袖子邊緣的位置：垂手（at）、打開（be）、舉起（bs）三張畫的肩膀外緣到最下面那圈毛的外端（L）、身體側一路到手肘外緣（H）各落在網格的第幾欄 → assets.json 的 suit.<衣服>.eg
畫交替的時候（suit20.js 的 edgeFit）照這個把兩張的邊對到同一條線上，不然會看到兩條輪廓線。python3 edge20.py black fox plain（素材做完最後跑，build20.sh 會自動跑）"""
import cv2,json,os,sys,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)));AS='work/lab/assets/';J=json.load(open(AS+'assets.json'))
def sub(P):   # 跟 suit20.js 的 tubeSub 一樣：每列之間 4 段、每欄之間 2 段
    cr=lambda t:[(-t+2*t*t-t**3)/2,(2-5*t*t+3*t**3)/2,(t+4*t*t-3*t**3)/2,(-t*t+t**3)/2]
    def go(A,n):
        o=[]
        for i in range((len(A)-1)*n+1):
            q=min(len(A)-2,i//n);w=cr(i/n-q);p1,p2=A[q],A[q+1];p0=A[q-1] if q>0 else 2*p1-p2;p3=A[q+2] if q<len(A)-2 else 2*p2-p1;o.append(w[0]*p0+w[1]*p1+w[2]*p2+w[3]*p3)
        return np.array(o)
    return go(go(P,4).transpose(1,0,2),2).transpose(1,0,2)
def flat(e,n): w=np.hanning(n)[1:-1];return np.convolve(np.pad(e,n//2-1,'edge'),w/w.sum(),'valid')
def edge(i,P,rows,side,C,cut=False,n=9):   # 每一細列上，袖子的邊落在第幾欄（從裡面往外找透明度掉到一半的地方）
    e=[]
    for j in rows:
        c=np.linspace(4,0,321) if side=='L' else np.linspace(C-4,C-1,241);f=c*2;q=np.clip(f.astype(int),0,P.shape[1]-2);t=(f-q)[:,None];p=P[j][q]*(1-t)+P[j][q+1]*t;v=cv2.remap(i,p[None,:,0].astype(np.float32),p[None,:,1].astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)[0];k=np.nonzero((v[:-1]>=.5)&(v[1:]<.5))[0];e.append(c[k[-1]] if len(k) and v[:40].mean()>.7 else np.nan)
    e=np.array(e);x=np.arange(len(e));ok=~np.isnan(e)
    if ok.sum()<4: return None,0
    if cut: e=np.interp(x,x[ok],e[ok]);k=np.nonzero(e<=e[:6].min()+.3)[0][-1];e[k+1:]=e[k];ok=np.ones(len(e),bool)      # 從這裡到最後一路往裡縮＝被小手臂（或手肘的折痕）蓋掉，不是衣服自己的邊
    med=np.median(e[ok]);near=np.abs(np.where(ok,e,med)-med)<1.2;ok=near&ok if (near&ok).sum()>3 else ok;return flat(np.interp(x,x[ok],e[ok]),n),int(ok.sum())
for o in sys.argv[1:] or ('plain','black','fox'):
    Q=J['suit'][o];R,C,K=Q['R'],Q['C'],Q['keys'];ix=lambda k:K.index(k)*4;tf=Q.get('tuft');SIDE={'L':range(ix('cap1'),ix('b1d')+1),'H':range(ix('sh'),ix('b2p')+1)};eg={k:{'j':v[0]} for k,v in SIDE.items()};bad=[]
    for X,n,uv in(('A','suit_at_'+o if 'suit_at_'+o in J['img'] else 'suit_a_'+o,'uvA'),('E','suit_be_'+o,'uvE'),('U','suit_bs_'+o,'uvU')):
        if n not in J['img'] or uv not in Q: bad.append(X);break
        i=cv2.imread(AS+n+'.webp',-1)[...,3].astype(np.float32)/255;i=cv2.GaussianBlur(i,(0,0),2.2 if Q.get('tuft') else .8);h,w=i.shape;P=sub(np.array(Q[uv]).reshape(R,C,2)*[w,h])
        for k,v in SIDE.items():
            e,m=edge(i,P,v,k,C,k=='L' and not (tf and X=='A'),7 if k=='L' and not tf else 9)
            if e is None: bad.append(X+k)
            else: eg[k][X]=np.round(e,3).tolist();print(o,X,{'L':'外側','H':'身體側到手肘'}[k],'量到',m,'/',len(e),np.round(e[::3],2))
    Q.pop('eg',None)
    if not bad:
        L=eg['L'];a=np.array(L['A'])
        if tf: L['U']=L['A'];L['E']=(a+flat(np.clip(np.array(L['E'])-a,0,.8),17)).tolist()      # 長毛的邊本來就參差：只把整體胖瘦對上，毛尖留著；舉手那張外側被小手臂切掉，量不到
        for X in 'AEU': d=np.array(L[X])-a;L[X]=np.round(np.concatenate([a+d,a[-1]+d[-1]*np.array([.75,.5,.25])]),3).tolist()      # 毛圈下緣再往下三小格慢慢收掉，不留缺角
    if not bad: Q['eg']=eg
    else: print(o,'量不到',bad,'不對邊')
json.dump(J,open(AS+'assets.json','w'),ensure_ascii=False)
