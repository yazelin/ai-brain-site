"""拍手、拜託的格點（第三組，PC）：在 .11 生的拍手設定圖上量（12-28 亞澤：先生成拍手的圖，再照那張圖對手臂）。
座標是設定圖座標（左件，V 尖端 409,316）；t＝-1 外緣（手肘外側、小手臂下緣），t＝+1 靠身體那緣（手肘內側、小手臂上緣）。
量的是冬黑；其他衣服條紋間距不同，照布的長度換算，手肘、手腕的位置不變。
單獨執行：python3 clap20.py → 把三套的 PC 寫進 work/lab/assets/assets.json（只改這一欄，不必重匯出素材）"""
import json,sys,numpy as np
K=.905;VX,VY,VD=1031.,597.,409.
KEYS=['cap0','cap1','sh','sh2','b1p','b1d','e1','e2','e3','b2p','b2d','b2m','b3p','b3d','w1','w2','cp','rim','lin']
# sheetP_black_f 左件，畫面左邊那隻手臂。手肘的折縫線（小手臂上緣）從 (233,426) 往左下到 (160,480)
C_={ 'cap0':[(243,281.5),(247,281),(250.5,282)],'cap1':[(223,295),(238,291),(252,312)],'sh':[(206,321),(232,325),(255,346)],'sh2':[(191,346),(225,351),(257,375)],
 'b1p':[(172,376),(187,374),(203,377),(218,384),(232,393),(243,403),(248,409)],'b1d':[(147,414),(160,406),(175,404),(190,405),(205,410),(220,418),(233,426)],
 'e1':[(104,484),(126,465),(156,452),(188,444),(216,437)],'e2':[(99,560),(103,528),(117,499),(140,476),(168,459),(198,449)],'e3':[(168,616),(140,590),(128,556),(129,522),(141,494),(158,475),(178,463)],
 'b2p':[(231,586),(209,576),(188,561),(171,542),(160,520),(156,497),(160,480)],'b2d':[(258,556),(237,549),(217,537),(200,519),(189,498),(184,474),(187,456)],
 'b3p':[(297,508),(280,503),(265,494),(250,480),(239,462),(233,440),(234,425)],'b3d':[(318,483),(305,480),(290,470),(275,455),(263,435),(257,418),(257,405)],
 'w1':[(333,458),(318,456),(303,446),(289,433),(277,415),(270,394)],'w2':[(344,440),(330,438),(315,429),(301,416),(290,402),(284,384)],
 'cp':[(350,428),(338,424),(324,414),(312,402),(303,389),(298,376)] }
CUFFW=.86      # 袖口在這個角度看起來比垂手窄（照圖量）
def curve(P,n=9):   # 照弧長取 n 點，平滑
    P=np.asarray(P,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];u=np.linspace(0,d[-1],max(60,n*8));x,y=np.interp(u,d,P[:,0]),np.interp(u,d,P[:,1])
    def sm(v): w=9;q=np.pad(v,w,'reflect',reflect_type='odd');k=np.hanning(2*w+1);k/=k.sum();return np.convolve(q,k,'valid')
    x,y=sm(x),sm(y);d=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))];u=np.linspace(0,d[-1],n);return np.stack([np.interp(u,d,x),np.interp(u,d,y)],1)
to=lambda p:np.stack([VX+(np.asarray(p,float)[...,0]-VD)*K,VY+(np.asarray(p,float)[...,1]-316)*K],-1)
back=lambda p:np.stack([(np.asarray(p,float)[...,0]-VX)/K+VD,(np.asarray(p,float)[...,1]-VY)/K+316],-1)
def margin(P,MG=14.):
    a,b=P[:,0]-P[:,1],P[:,-1]-P[:,-2];a/=np.hypot(*a.T)[:,None]+1e-6;b/=np.hypot(*b.T)[:,None]+1e-6;return np.concatenate([(P[:,0]+a*MG)[:,None],P,(P[:,-1]+b*MG)[:,None]],1)
def arc(P): m=(P[:,0]+P[:,-1])/2;return np.r_[0,np.cumsum(np.hypot(*np.diff(m,axis=0).T))]
def black(Ag):   # Ag：垂手目標格點（冬黑）。袖口開口的形狀照垂手那張，跟著袖口轉過去
    g={k:curve(v) for k,v in C_.items()};g['b2m']=(g['b2d']+g['b3p'])/2;I={k:i for i,k in enumerate(KEYS)}
    def fr(p): d=p[-1]-p[0];a=np.arctan2(d[1],d[0]);return (p[0]+p[-1])/2,a
    (ca,aa),(cc,ac)=fr(Ag[I['cp']]),fr(g['cp']);t=ac-aa;M=np.array([[np.cos(t),np.sin(t)],[-np.sin(t),np.cos(t)]])*CUFFW
    k=np.hypot(*(g['cp'][-1]-g['cp'][0]))/np.hypot(*(Ag[I['cp']][-1]-Ag[I['cp']][0]))
    g['cp']=cc+(g['cp']-cc)*CUFFW/k
    for n in('rim','lin'): g[n]=cc+(Ag[I[n]]-ca)@M
    return np.stack([g[n] for n in KEYS])
def rows(Ag,ref=None):   # 其他衣服：每條橫線在布上的長度位置，換到冬黑那組格點上的同一個位置
    if ref is None: return black(Ag)
    Cb=black(ref);la,lb=arc(Ag),arc(ref);la=la*lb[-1]/la[-1];wa,wb=[np.hypot(*(p[:,-1]-p[:,0]).T) for p in(Ag,ref)];o=[]
    for r in range(len(la)):
        q=np.clip(np.searchsorted(lb,la[r])-1,0,len(lb)-2);f=np.clip((la[r]-lb[q])/(lb[q+1]-lb[q]),0,1);p=Cb[q]*(1-f)+Cb[q+1]*f;c=(p[0]+p[-1])/2;w=wb[q]*(1-f)+wb[q+1]*f;o.append(c+(p-c)*np.clip(wa[r]/w,.85,1.08))
    return np.stack(o)
def put(S,ref=None):   # S：assets.json 裡一套衣服的設定；ref：冬黑的
    g=lambda q:back(np.array(q['PA']).reshape(q['R'],q['C'],2))[:,1:-1];P=rows(g(S),None if ref is None else g(ref));S['PC']=np.round(to(margin(P)).reshape(-1),3).tolist();return P
if __name__=='__main__':
    p=__file__.rsplit('/',1)[0]+'/work/lab/assets/assets.json' if '/' in __file__ else 'work/lab/assets/assets.json';A=json.load(open(p));B=A['suit']['black']
    for o in('black','fox','plain'): put(A['suit'][o],None if o=='black' else B)
    json.dump(A,open(p,'w'),ensure_ascii=False,separators=(',',':'));print('PC 寫好',[len(A['suit'][o]['PC']) for o in('black','fox','plain')])
