"""手臂網格的對應線：每一列（從肩膀到袖口）在垂手圖、舉手圖上各是哪條弧線。座標是設定圖座標。
t＝-1 是外緣（垂手時畫面左邊；舉手後小手臂的右邊），t＝+1 是靠身體那緣（舉手後變成手肘外側、小手臂左邊）"""
import cv2,numpy as np
from paths import *
from kit import KIT,SUITN
TA,TB=KIT['down'][0],KIT['up'][0];OA,OB=25,KIT.get('OU',750)
def load(f,col='b'):
    im=rd(R+f+'.png').astype(np.float32);b,g,r=im[...,0],im[...,1],im[...,2];key=np.clip(((b-np.maximum(r,g) if col=='b' else g-np.maximum(r,b))-24)/120,0,1);return im,1-key
def px(p,ox): p=np.asarray(p,float);return np.stack([(p[...,0]-ox)*4/3,p[...,1]*4/3+85],-1)
def lum(im,al):   # 黑布配白毛看亮度；白毛配淡紫看紫不紫（淡紫＝暗），毛尖參差所以多抹平一點
    if KIT['dark']: return cv2.GaussianBlur(np.where(al>.5,im.min(2),0).astype(np.float32),(0,0),1.2)
    if KIT.get('stripe'): return cv2.GaussianBlur(np.where(al>.5,np.clip((im[...,1]-112)/50,0,1)*235,235).astype(np.float32),(0,0),1.2)      # 淺色布配深色條紋
    v=235-np.clip((im[...,0]-im[...,1]-14)/46,0,1)*235;return cv2.GaussianBlur(np.where(al>.5,v,235).astype(np.float32),(0,0),3.2)
def curve(P,n):   # 照弧長取 n 點，平滑
    P=np.asarray(P,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];u=np.linspace(0,d[-1],max(60,n*8));x,y=np.interp(u,d,P[:,0]),np.interp(u,d,P[:,1])
    def sm(v):
        w=9;q=np.pad(v,w,'reflect',reflect_type='odd');k=np.hanning(2*w+1);k/=k.sum();return np.convolve(q,k,'valid')
    x,y=sm(x),sm(y);d=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))];u=np.linspace(0,d[-1],n);return np.stack([np.interp(u,d,x),np.interp(u,d,y)],1)
def snap(P,L,ox,sgn,rad=7):   # 白毛邊：沿法線找亮暗交界；sgn=+1 表示往法線正向是白的
    P=np.asarray(P,float);T=np.gradient(P,axis=0);N=np.stack([-T[:,1],T[:,0]],1);N/=np.hypot(*N.T)[:,None]+1e-6;o=[];s=np.arange(-rad,rad+.01,.25)
    for p,n in zip(P,N):
        q=px(p+s[:,None]*n*sgn,ox).astype(np.float32);v=cv2.remap(L,q[None,:,0],q[None,:,1],cv2.INTER_LINEAR)[0];best=0.;bs=-1
        for i in range(len(s)):
            sc=v[i:].clip(0,235)[:16].mean()-v[:i+1][-16:].clip(0,235).mean()-abs(s[i])*6
            if sc>bs: bs,best=sc,s[i]
        o.append(best if bs>60 else np.nan)
    o=np.array(o);i=np.arange(len(o));k=~np.isnan(o)
    if k.sum()>=3: o=np.interp(i,i[k],o[k])
    else: o[:]=0
    o=np.convolve(np.pad(o,2,'edge'),[.1,.2,.4,.2,.1],'valid');return P+N*o[:,None]*sgn
N=9
# ---- 垂手（sheet_black_a 左件座標，V 尖端 409,316）
A_={ 'cap0':[(243,281.5),(247,281),(250.5,282)],'cap1':[(224,295),(238,291),(252,312)],'sh':[(206.5,322),(232,325),(255.5,348)],'sh2':[(196.5,346),(228,352),(260.5,378)],
 'b1p':[(185,380),(200,379),(215,383),(230,389),(245,397),(255,403),(262.5,410)],'b1d':[(174,413),(190,412),(205,415),(220,421),(235,428),(250,436),(262,443)],
 'b2p':[(146,495),(160,494),(180,500),(200,507),(220,514),(235,522),(251,533)],'b2d':[(133,530),(150,531),(170,535),(190,541),(210,549),(230,558),(246,567)],
 'b3p':[(104,611),(120,611),(140,614),(160,618),(180,624),(200,631),(215,639),(231,650)],'b3d':[(91,649),(105,646),(120,647),(140,650),(160,655),(180,662),(200,670),(215,678),(223,685)],
 'w1':[(76.5,686),(110,680),(150,687),(190,700),(215,719)],'w2':[(74,716),(105,707),(145,712),(180,725),(207.5,748)],
 'cp':[(83,739),(92,735),(105,732),(120,731.5),(140,734),(160,740),(175,748),(184,756),(188,763)] }
Acuf_t={'rim':[(79,772),(94,785),(108,780),(122,778),(140,779.5),(155,784),(169,791),(187,782)],'lin':[(81,783),(92,794),(110,799.5),(130,803),(150,804),(168,801.5),(180,794),(187,783)]}   # 在產出圖上的位置
Acuf_g={'rim':[(80,770),(94,786),(105,782),(118,780),(130,782),(145,787),(162,799),(187,778)],'lin':[(81,784),(90,793),(105,799.5),(125,804),(145,808),(160,808),(174,801),(185,781)]}   # 在設定圖上的位置
# ---- 舉手（sheetR_black_c 右件座標，V 尖端 1132,316）
B_={ 'cap0':[(965,281),(969.5,280.5),(973.5,281)],'cap1':[(947.5,297),(961,291),(975,312)],'sh':[(931,318),(955,323),(979,348)],'sh2':[(916,340),(944,345),(982.5,379)],
 'b1p':[(903,353.6),(908,354),(915,355),(925,359),(940,367),(955,381),(968,399),(976,416),(978,430)],'b1d':[(893,384.6),(903,385),(915,388),(930,397),(945,412),(955,427),(963,445),(971.5,465)],
 'e1':[(898.5,404),(925,416),(941,445),(946,482),(938.5,515)],'e2':[(904,425),(925,446),(929,480),(913,513),(886,540)],'e3':[(909.5,446),(914,478),(900,503),(868,527),(827,537)],
 'b2p':[(908,466),(900,478),(885,490),(865,498),(840,503),(820,502),(800,498),(783,494)],'b2d':[(907.5,432),(903,440),(890,451),(870,463),(850,469),(825,472),(800,469),(785,463),(770.5,457)],
 'b3p':[(902.5,391),(890,396),(870,404),(850,409),(830,409),(810,407),(790,401),(771.5,392)],'b3d':[(901,361),(885,369),(870,373),(850,378),(830,378),(810,375),(795,370),(778.5,360)],
 'w1':[(906.5,344),(880,354),(845,361),(810,357),(780.5,344)],'w2':[(904,326),(880,341),(845,347),(810,340),(787,324)],
 'cp':[(898,314),(888,324),(870,331),(850,334.5),(830,333),(812,327),(798,315),(794,311)] }
Bcuf_t={'rim':[(903,300),(894,287),(880,294),(862,297.5),(845,298),(825,295),(804,286),(790,300)],'lin':[(903,290),(893,274),(875,266),(850,262.5),(825,265),(805,273),(792,290)]}
Bcuf_g={'rim':[(901.5,292),(891,274),(880,283),(862,287.5),(845,286),(830,282),(820,274),(797,290)],'lin':[(900.5,284),(893,268),(875,260.5),(850,257),(826,259),(808,268),(798,284)]}
STAND=KIT.get('stand');G2=STAND and KIT.get('stripe')      # STAND：照站正設定圖的尺寸；G2：有兩道平行條紋的衣服，多三列
KEYS=['cap0','cap1','sh','sh2','b1p']+(['g1','g2'] if G2 else [])+['b1d','e1','e2','e3','b2p','b2d','b2m','b3p','b3d','w1','w2']+(['w3'] if G2 else [])+['cp','rim','lin']      # g1、g2：兩道平行條紋中間空隙的上緣、下緣；w3：袖口上方布鼓起來再收進去的地方
FUR={'sh':-1,'sh2':1,'b1p':-1,'g1':1,'g2':-1,'b1d':1} if G2 else {'b1p':1,'b1d':-1,'b2p':1,'b2d':-1,'b3p':1,'b3d':-1,'cp':1} if KIT['dark'] else {'b1p':-1,'b1d':1,'b2p':-1,'b2d':1,'b3p':-1,'b3d':1,**({'cp':-1} if KIT.get('stripe') else {})}
UP=('sh','sh2','b1p','g1','g2','b1d')      # 上臂：小手臂後面那一段沒有畫，不對毛圈邊
def out_(rim,lin,px=4.): d=lin-rim;m=d.mean(0);return lin+m/np.hypot(*m)*px      # 往手的方向多留幾點
def build():
    ia,aa=load(TA,KIT['down'][1]);ib,ab=load(TB,KIT['up'][1]);la,lb=lum(ia,aa),lum(ib,ab);o={}
    KA,KB=KIT.get('rowsA',{}),KIT.get('rowsB',{});ra={k:curve(v,N) for k,v in {**A_,**KA}.items() if k!='b2m'};rb={k:curve(v,N) for k,v in {**B_,**KB}.items() if k!='b2m'}
    for k,s in FUR.items():
        ra[k][1:-1]=snap(ra[k],la,OA,s)[1:-1]           # 垂手：由上往下，法線（-dy,dx）往下
        n=rb[k];hid=(n[:,0]<KIT.get('hidx',908))&(k in UP);q=snap(n,lb,OB,s);n[1:-1]=np.where(hid[1:-1,None],n[1:-1],q[1:-1]);rb[k]=n
    f=np.linspace(0,1,5)[1:-1]
    for i,k in enumerate(('e1','e2','e3')): ra[k]=ra['b1d']*(1-f[i])+ra['b2p']*f[i]
    ra['b2m']=(ra['b2d']+ra['b3p'])/2;ra['b2m'][0],ra['b2m'][-1]=KA.get('b2m',((119,569),(239.5,608)))
    rb['b2m']=(rb['b2d']+rb['b3p'])/2;rb['b2m'][0],rb['b2m'][-1]=KB.get('b2m',((905.5,411),(763.5,427)))
    st=lambda d:np.stack([d[k] for k in KEYS])
    if STAND:
        ga,gb=[{k:v.copy() for k,v in d.items()} for d in(ra,rb)]
        for g,n in((ga,'goalA'),(gb,'goalB')): g.update({k:curve(v,N) for k,v in KIT.get(n,{}).items()})      # goalA、goalB：底圖跟設定圖差幾點的橫線，另外寫目標位置
        for d in(ra,ga,rb,gb): d['lin']=out_(d['rim'],d['lin'])
        return st(ra),st(ga),st(rb),st(gb)      # 底圖就是照設定圖原位重畫的，貼圖位置＝目標位置
    ga={k:v.copy() for k,v in ra.items()};gb={k:v.copy() for k,v in rb.items()}
    (ca,cg),(da,dg)=KIT.get('cuffA',(Acuf_t,Acuf_g)),KIT.get('cuffB',(Bcuf_t,Bcuf_g))
    for k in('rim','lin'): ra[k]=curve(ca[k],N);ga[k]=curve(cg[k],N);rb[k]=curve(da[k],N);gb[k]=curve(dg[k],N)
    from suit20_art import sheet      # 目標位置：在設定圖上量，不是在重畫的圖上量
    sa,sb=[lum(sheet(f,ox,ia.shape),np.ones(ia.shape[:2])) for f,ox in((KIT['sd'],OA),(KIT['su'],OB))]
    for k,s in FUR.items():
        ga[k][1:-1]=snap(ra[k],sa,OA,s)[1:-1];n=rb[k].copy();hid=(n[:,0]<908)&(k in('b1p','b1d'));q=snap(n,sb,OB,s);gb[k][1:-1]=np.where(hid[1:-1,None],n[1:-1],q[1:-1])
        for g,r in((ga,ra),(gb,rb)): g[k][0]=r[k][0]+(g[k][1]-r[k][1]);g[k][-1]=r[k][-1]+(g[k][-2]-r[k][-2])
    print('設定圖與重畫圖的毛圈差',{k:(round(float((ga[k]-ra[k])[1:-1,1].mean()),1),round(float((gb[k]-rb[k])[1:-1,1].mean()),1)) for k in FUR})
    return st(ra),st(ga),st(rb),st(gb)      # 垂手貼圖、垂手目標、舉手貼圖、舉手目標
def opened(Bt,Bg):   # 手臂往外打開：貼圖格點（底圖上的位置）、目標格點。rowsE 寫到袖口（有 rim、lin）的衣服：整隻袖子都照這張；只寫到手肘的：上臂照這張，手肘以下同舉手那組
    f=f'hole_s25_openfit_{SUITN}';OE=KIT.get('OE',OB);full='rim' in KIT['rowsE'];ie,ae=load(f,'g');le=lum(ie,ae);E={k:curve(v,N) for k,v in KIT['rowsE'].items()};cr=np.array(KIT['E_CR'],float)
    for k,s in FUR.items():
        if k in E and(k in UP or full): n=E[k];q=snap(n,le,OE,s);hid=n[:,0]<np.interp(n[:,1],cr[:,1],cr[:,0],left=0)+3 if k in UP else np.zeros(len(n),bool);n[1:-1]=np.where(hid[1:-1,None],n[1:-1],q[1:-1])
    if full: E['b2m']=(E['b2d']+E['b3p'])/2;E['lin']=out_(E['rim'],E['lin'])
    Et,Eg=Bt.copy(),Bg.copy();I={k:i for i,k in enumerate(KEYS)}
    for k,v in E.items():
        Et[I[k]]=v
        if full or I[k]<=I['b1d']: Eg[I[k]]=v
    return Et,Eg
if __name__=='__main__':
    from zoom2 import z2
    from PIL import Image,ImageDraw
    At,Ag,Bt,Bg=build()
    def show(f,ox,box,k,P,out):
        im=z2(f,ox,*box,k,st=50,out=out);d=ImageDraw.Draw(im)
        for i,r in enumerate(P):
            q=[((x-box[0])*k,(y-box[1])*k) for x,y in r];d.line(q,fill=(0,255,120) if i%2 else (255,200,0),width=2)
            for a in q: d.ellipse([a[0]-2,a[1]-2,a[0]+2,a[1]+2],fill=(255,0,255))
        for j in range(P.shape[1]): d.line([((x-box[0])*k,(y-box[1])*k) for x,y in P[:,j]],fill=(0,200,255),width=1)
        im.save(out);return im
    a=show(TA,OA,(60,270,275,815),2.9,At,W+'look/q1.png');b=show(TB,OB,(755,250,995,555),4.2,Bt,W+'look/q2.png')
    W=Image.new('RGB',(a.width+b.width+10,max(a.height,b.height)));W.paste(a,(0,0));W.paste(b,(a.width+10,0));W.save(W+'look/x.png');print(W.size)
