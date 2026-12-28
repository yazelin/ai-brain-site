"""衣服上的影子與折痕層：直接取設定圖上看得到的黑布，跟著身體網格走。
sdL/sdR＝手垂著時袖子壓在身體旁的影子；suL/suR＝手舉起來時腋下旁邊的斜折痕與影子。被手臂蓋住的地方往裡延伸，手晃動時不會露出缺口"""
from suit20_art import *
def outline(name,ox,dx=0.):   # 設定圖自己的外緣（去灰底）
    import stdmap;q,_=stdmap.cut(name);return cv2.warpAffine(q[...,3],np.float64([[Z,0,-(ox+dx)*Z],[0,Z,85.]]),(SH[1],SH[0]),flags=cv2.INTER_LINEAR).astype(np.float32)/255
SH=(1536,1024)
sm=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
def fill(c,m):   # 沒有資料的地方，用旁邊的顏色一圈一圈往外補
    o=c*m[...,None];w=m.copy();r=o.copy();h=np.clip(m,0,1)
    for s in(2.,4.,8.,16.,32.)+(()if KIT['dark'] else(64.,128.)):      # 白毛要一路補滿，留空會變成黑點
        n=cv2.GaussianBlur(w,(0,0),s);v=cv2.GaussianBlur(o,(0,0),s)/np.maximum(n,1e-5)[...,None];k=np.clip(n/.25,0,1)*(1-h);r=r+v*k[...,None];h=h+k
    return r/np.maximum(h,1e-4)[...,None]
def dist(m): return cv2.distanceTransform((m<.5).astype(np.uint8),cv2.DIST_L2,5)/Z-cv2.distanceTransform((m>=.5).astype(np.uint8),cv2.DIST_L2,5)/Z     # 離遮罩多遠（設定圖像素），裡面是負的
def layer(fig,ox,arm,bad,zone,body,own,side=None,inn=(14,30),out=None,line=None):
    """arm：手臂遮罩；bad：背帶、像素塊等不能取色的地方；zone：要蓋的範圍；body：身體 alpha；line：布上的折痕線比這個亮就照抄，貼著袖子的那一小圈不抄，免得留下斷掉的線頭（不給：深色線都當成口袋線，留給身體那層）"""
    da=dist(arm);cloth=(fig.max(-1)<92).astype(np.float32) if KIT['dark'] else np.ones(fig.shape[:2],np.float32)
    if KIT.get('stripe'): cl_=KIT.get('cloth',150);cl_=cl_ if line is None else np.where(da>18,line,cl_+KIT.get('near',30));cloth=(fig[...,:2].min(-1)>cl_).astype(np.float32);cloth=cv2.erode(cloth,np.ones((3,3),np.uint8));bad=bad if line is not None else np.maximum(bad,cv2.dilate(((fig[...,1]<min(140,cl_))&(da>7)).astype(np.float32),np.ones((5,5),np.uint8)))      # 淺色布：縫線的深色不能混進影子；口袋線留給身體那層
    cloth=cv2.erode(cloth,np.ones((3,3),np.uint8));edge=-dist(body)      # edge：離身體外緣多遠
    ok=cloth*(da>2.6)*(np.minimum(edge,-dist(own))>7.5)*(bad<.05);ok=ok*(cv2.GaussianBlur(zone,(0,0),6)>.01);col=fill(fig,ok.astype(np.float32))
    w=cv2.GaussianBlur(zone,(0,0),7)*sm((da+inn[1])/(inn[1]-inn[0]))*sm((edge-3.)/5.)*(1-cv2.GaussianBlur(np.clip(cv2.dilate(bad,np.ones((5,5),np.uint8)),0,1),(0,0),3))
    if out: w=w*(1-sm((da-out[0])/(out[1]-out[0])))
    pre=np.dstack([col*w[...,None],w*255]).astype(np.float32)
    if side: # 舉手那側的腰身會再外開：先反推回沒舉手的位置
        sg,cx=side;y,x=np.mgrid[0:SH[0],0:SH[1]].astype(np.float32);d=np.interp((y[:,0]-85)/Z,YU,XU,left=0,right=0)*Z;x2=x+sg*(d[:,None]*sm((np.abs(x-cx)/Z*K-136)/40)).astype(np.float32);pre=cv2.remap(pre,x2,y,cv2.INTER_LINEAR)
    return pre
def build(body,bagU,Ag,Bg):
    """body：身體層（垂手座標框）；bagU：背帶層 alpha（舉手座標框）；Ag/Bg：手臂在設定圖上的格點"""
    global YU,XU;import body20,short20;YU,XU=KIT['YU'],KIT['XU']      # 影子在設定圖原本的長度上算，算完再收成立繪長度
    new=body;body=body20.LONG[SUITN];o={};pg=lambda G,ox,mx=None:poly(SH,P([(q[0] if mx is None else 2*mx-q[0],q[1]) for q in np.concatenate([G[:,0],G[-1],G[::-1,-1]])],ox))
    D=sheet(KIT['sd'],OD,SH);ba=body[...,3]/255;pd=lambda p:P(p,OD)
    strap=poly(SH,pd([(250,280),(305,282),(330,380),(380,480),(410,515),(520,498),(545,505),(562,585),(550,610),(430,646),(396,620),(385,580),(350,540),(310,480),(270,400)]),14)
    AL,AR=pg(Ag,OD),pg(Ag,OD,403.);wD,wU=outline('down',OD),outline('upB',OU)
    AR=np.maximum(AR,poly(SH,pd([(q[0]-3,q[1]) for q in [(806-a,b) for a,b in Ag[:,-1]]]+[(700,800),(700,300)])))      # 右袖畫得比鏡射再靠裡面兩三個像素
    zl=poly(SH,pd([(240,318),(300,318),(310,480),(330,560),(300,740),(170,790),(150,700),(200,500)]));zr=poly(SH,pd([(566,318),(506,318),(505,480),(480,660),(500,740),(630,790),(650,700),(606,500)]))
    chest=poly(SH,pd([(500,325),(538,325),(538,383),(500,383)]),6)*body20.BLK
    o['sdL']=layer(D,OD,AL,strap,zl,ba,wD,out=(16,50));o['sdR']=layer(D,OD,AR,np.maximum(strap,chest),zr,ba,wD,out=(16,50))
    U=sheet(KIT['su'],OU,SH);T=np.float32([[1,0,(VU-OU)*Z-(VD-OD)*Z],[0,1,0]]);bu=cv2.warpAffine(ba,T,(SH[1],SH[0]));pu=lambda p:P(p,OU);cv=lambda p:P([((x-VX)/K+VU,(y-VY)/K+316) for x,y in p],OU)
    y,x=np.mgrid[0:SH[0],0:SH[1]].astype(np.float32);cx=(VU-OU+body20.CXR)*Z;d=np.interp((y[:,0]-85)/Z,YU,XU,left=0,right=0)*Z;s=np.sign(x-cx);bu2=cv2.remap(bu.astype(np.float32),(x-s*d[:,None]*sm((np.abs(x-cx)/Z*K-136)/40)).astype(np.float32),y,cv2.INTER_LINEAR)   # 兩手都舉起來時的身體外緣
    BL=pg(Bg,OU);BR=poly(SH,cv([(1143,560),(1146.5,640),(1148,674),(1150.9,706.5),(1155.3,730),(1162.6,747.6),(1175.9,768.2),(1189,781.5),(1215,792),(1420,792),(1420,560)]),3)
    bag=cv2.dilate(bagU.astype(np.float32),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(23,23)));ch=poly(SH,cv([(1106,596),(1137,596),(1137,662),(1106,662)]),8)*body20.BLK
    zl=poly(SH,cv([(880,640),(904,640),(918,690),(936,735),(955,790),(950,850),(926,900),(906,960),(880,985),(830,985),(820,780),(870,760)]));zr=poly(SH,cv([(1152,640),(1143,680),(1128,720),(1120,760),(1140,860),(1130,900),(1150,960),(1170,985),(1230,985),(1240,780)]))
    o['suL']=layer(U,OU,BL,bag,zl,bu2,wU,side=(-1,cx),inn=(16,34));o['suR']=layer(U,OU,BR,np.maximum(bag,ch),zr,bu2,wU,side=(1,cx),inn=(22,44))
    for k in o: o[k]=short20.shade(o[k],OD if k[1]=='d' else OU,body,new)
    if KIT.get('mirror'):   # 右手是左手鏡射出來的，腋下的影子也用左邊鏡射，毛流才接得起來
        for k,ox,v in(('sd',OD,VD),('su',OU,VU)): m=2*(v+(body20.CXR if k=='su' else -6.)-ox)*Z;o[k+'R']=cv2.warpAffine(o[k+'L'],np.float32([[-1,0,m],[0,1,0]]),(SH[1],SH[0]))
    return o
