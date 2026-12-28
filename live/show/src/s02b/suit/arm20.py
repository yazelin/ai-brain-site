from suit20_art import *
SH=(1536,1024)
A_IN=[(250.8,281),(249,300),(248.3,322),(253,340),(258,360),(261,380),(262.3,400),(263,420),(262,440),(260,460),(258,480),(255,505),(251,535),(249,550),(246,570),(241,600),(236,628),(231,650),(224,683),(220,700),(213.5,730),(208.5,748)]
A_OUT=[(250.8,281),(240,281.5),(232,286),(225,294),(218,303),(212,313),(207,322),(202,333)]
B_OUT=[(973.5,281),(965,281.3),(956,288),(947.5,297),(940,306.5),(931,318),(928,322)]
B_IN=[(973.5,281),(972,300),(971.5,320),(976.5,343),(981,366),(982.6,386),(981.8,400),(980.8,412),(978.3,433),(975.3,453),(971.7,465),(967.5,478),(961.7,490),(955,500),(946.7,508.3),(938.3,515.8),(928.3,520.8),(921.7,523.7)]
F_R=[(905.5,353),(903.5,358),(901.5,363),(903.5,370),(904.8,377),(904.3,383),(902,390),(902.3,400),(905,411),(907.3,422),(907.8,432),(909.5,440),(911.3,446),(910.8,455),(909.3,466),(905.5,474)]   # 小手臂右緣（擋在上臂前面）
F_T=[(905.5,353),(903.5,358),(901.5,363),(903.5,370),(904.8,377),(904.3,383),(902,390),(901.2,400),(902.5,411),(904.5,422),(905.8,430),(907.6,436),(909.3,446),(909,455),(907,465),(902,476)]   # 還沒折好時用：只到白毛為止，不帶旁邊那條暗線
F_TOP=[(909,347),(911.5,338),(911.5,322),(910,308),(912,240)]      # 小手臂右上角：走在它跟上臂中間的空隙
A_END=[(195.5,830),(196.5,766),(200,757.5),(206.8,750.2)]      # 垂手袖口下角：走在袖子跟身體中間的空隙
F_E=(11,[(903,440),(890,451)])      # 上臂那張沿著小手臂右緣切到第幾點、再從哪裡轉進去
for k_ in('A_IN','B_IN','F_R','F_T','F_TOP','A_END'):
    if k_ in KIT: globals()[k_]=list(KIT[k_])      # 這套衣服自己的切線（縫線位置跟冬黑差幾個像素）
F_E=KIT.get('F_E',F_E)
if KIT.get('trim'):   # 白毛：背帶的深色邊線不能帶到袖子上
    tr_=KIT['trim'];tr_=tr_ if isinstance(tr_,tuple) else ((tr_,tr_),(tr_,tr_))      # 垂手、舉手最上面兩個點各收多少
    for t_,L,M_ in zip(tr_,(A_IN,B_IN),(A_OUT,B_OUT)):
        for i in(0,1): L[i]=(L[i][0]-t_[i],L[i][1])
        M_[0]=(M_[0][0]-t_[0],M_[0][1])
def tufts(line,grow=1.3):   # 切邊往袖子裡面咬出一根一根的毛尖；line 從肩膀往袖口走，袖子在畫面左邊
    d,w=KIT['tuft'];p=np.asarray(line,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];u=np.arange(0,s[-1],.5);q=np.stack([np.interp(u,s,p[:,i]) for i in(0,1)],1);t=np.gradient(q,axis=0);t/=np.hypot(*t.T)[:,None]+1e-6;n=np.stack([-t[:,1],t[:,0]],1)
    r=np.random.RandomState(7);x=0.;k=np.zeros(len(u))
    while x<u[-1]:                                                     # 每根毛：先貼著邊走，再一口氣收進去（往袖口方向倒）
        a=w*(.6+.9*r.rand());h=d*(.55+.6*r.rand());i=(u>=x)&(u<x+a);z=(u[i]-x)/a;k[i]=h*np.where(z<.72,(1-z/.72)**1.5,(z-.72)/.28*.25);x+=a
    fade=np.clip(u/18,0,1)*np.clip((u[-1]-u)/18,0,1);return q+n*(k*fade)[:,None]-n*grow
def sleeves():
    D=sheet(KIT['sd'],OD,SH);U=sheet(KIT['su'],OU,SH);q,a=key(*KIT['down']);u,b=key(*KIT['up']);q,u=(rimtint(q,a),rimtint(u,b)) if KIT['dark'] else (rimfluff(KIT['down'][0],q,a),rimfluff(KIT['up'][0],u,b)) if KIT.get('tuft') else (q,u);p=lambda v:P(v,OD);r=lambda v:P(v,OU);out={}
    # 色差：各自調回設定圖的黑布、白毛
    clo=lambda z,m:np.median(z[(m>.9)&(z.max(-1)<80)],0);ma=poly(SH,p(A_OUT+[(150,420),(90,600),(80,700),(190,750)]+A_IN[::-1]),-4);mb=poly(SH,r([(972,290),(930,322),(910,350),(900,320),(800,320),(775,430),(800,520),(860,545),(935,515),(978,420)]),-4)
    if KIT['dark']: da,db=clo(D,ma)-clo(q,ma),clo(U,mb)-clo(u,mb);print('袖子布調 垂手',da.round(1),'舉手',db.round(1));lum=lambda z:np.clip((110-z.max(-1))/40,0,1)[...,None];q=q+da*lum(q);u=u+db*lum(u)
    else:   # 整隻都是毛：低頻色差照設定圖
        mz=lambda z,m:np.median(z[m>.9],0).round(1);print('袖子毛色差 垂手',mz(D-q,ma),'舉手',mz(U-u,mb));tn=even if KIT.get('stripe') else lambda s,d,m:tone(s,d,m,24);q=(q+tn(q,D,ma*(a>.98))).clip(0,255);u=(u+tn(u,U,mb*(b>.98))).clip(0,255)
    A=poly(SH,p(A_OUT+[(150,333),(40,420),(40,830)]+A_END+A_IN[::-1]),1.3,.45)*a
    up=poly(SH,r(B_OUT+[(916,336),(906.5,352.5)]+F_R[:F_E[0]]+F_E[1]+[(870,463),(850,469),(825,472),(800,469),(785,463),(770,457),(745,452),(745,600),(905,560),(915,527)]+B_IN[::-1]),.9,.45)*b
    fo=poly(SH,r([(745,240),(745,505),(783,499),(800,503),(820,507),(840,508),(865,503),(885,495),(900,483),(908,470)]+F_R[::-1]+F_TOP),.2,.45)*b
    # 柔邊版：上臂貼著小手臂那條切邊往裡面漸淡，跟底下那層接起來；折好（舉到定位）才換成硬邊
    ed=cv2.distanceTransform((poly(SH,r([(x-60,y) for x,y in F_R[::-1]]+[(x-.6,y) for x,y in F_R]),0,0)<.5).astype(np.uint8),cv2.DIST_L2,5);us=up*np.clip((ed-2.5)/9.5,0,1)
    ft=poly(SH,r([(745,240),(745,505),(783,499),(800,503),(820,507),(840,508),(865,503),(885,494),(897,483)]+F_T[::-1]+F_TOP),.2,.45)*b
    e2=cv2.distanceTransform((poly(SH,r(F_T+[(x+60,y) for x,y in F_T[::-1]]),0,0)<.5).astype(np.uint8),cv2.DIST_L2,5);fq=ft*np.clip((e2-1.5)/10,0,1)      # 漸入時用：靠手肘那條切邊漸淡，不會在垂手圖的白毛上壓出一條線
    # 底層：垂手圖的上臂只留外側那一條（舉手圖裡被小手臂遮住的地方）
    import rows20;At=rows20.build()[0];C=At.shape[1];e0=At[:,0]+(At[:,0]-At[:,1])/np.maximum(np.hypot(*(At[:,0]-At[:,1]).T)[:,None],1e-3)*16;e1=At[:,0]+(At[:,4]-At[:,0])*.8;AU=A*cv2.GaussianBlur(poly(SH,p(np.concatenate([e0[:12],e1[:12][::-1]])),0,0),(0,0),7)
    AT=A;BX=KIT.get('bx',755)      # 舉手素材的左邊界：毛尖伸得比較外面的衣服要往左放
    if KIT.get('tuft'): tl=tufts(p(A_IN),-3.2);AT=A*(1-poly(SH,np.concatenate([tl,[tl[-1]+[90,0],tl[0]+[90,0]]]),0,.45))      # 手離開身體以後用的：避開貼著身體那條深色縫，邊緣是毛尖
    for n,z,m,ox,box in((('at',q,AT,OD,(60,268,272,815)),) if KIT.get('tuft') else ())+(('a',q,A,OD,(60,268,272,815)),('au',q,AU,OD,(60,268,272,815)),('bu',u,up,OU,(BX,268,992,560)),('bs',u,us,OU,(BX,268,992,560)),('bf',u,fo,OU,(BX,250,925,515)),('bt',u,ft,OU,(BX,250,925,515)),('bq',u,fq,OU,(BX,250,925,515))):
        c=P([(box[0],box[1]),(box[2],box[3])],ox).round().astype(int);w=np.dstack([z*m[...,None],m*255])[c[0,1]:c[1,1],c[0,0]:c[1,0]].clip(0,255);out[n]=(w,c[0],ox)
    return out
if __name__=='__main__':
    o=sleeves();bg=np.float32([120,190,120]);f=lambda v:(np.clip(v/255.,0,1)**.6*255).astype(np.uint8);H=max(v[0].shape[0] for v in o.values());t=[]
    for n,(w,c,ox) in o.items(): k=f(w[...,:3]+bg*(1-w[...,3:]/255));k=cv2.resize(k,None,fx=1.6,fy=1.6,interpolation=cv2.INTER_CUBIC);t.append(np.vstack([k,np.zeros((int(H*1.6)+2-k.shape[0],k.shape[1],3),np.uint8)]))
    cv2.imwrite(W+'look/x.png',np.hstack(t));print([v[0].shape for v in o.values()])
