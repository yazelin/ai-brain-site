from suit20_art import *
import skin20
SH=(1536,1024);BLK=KIT.get('blk',KIT['pix']);CXR=-5.5          # 身體中心在 V 左邊 5.5（設定圖像素）
YC,XC=KIT['YC'],KIT['XC'];import short20;YU,XU=short20.side()     # 側邊離中心多遠：在 kit.py；舉手那側的腰身（短版）：在 short20.py
LONG={}      # 長版的身體：影子層算「暗了幾成」要用
def body_layer(long=False):   # long：設定圖原本的長度（只給 short20.py 做底稿）
    D=sheet(KIT['sd'],OD,SH);q,a=key(*KIT['body']);q=rimtint(q,a,1.,.28) if KIT['dark'] else rimfluff(KIT['body'][0],q,a) if KIT.get('tuft') else q;T=np.float32([[1,0,(VD-OD)*Z-(VU-OU)*Z],[0,1,0]]);q=cv2.warpAffine(q,T,(SH[1],SH[0]),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,255);a=cv2.warpAffine(a,T,(SH[1],SH[0])).clip(0,1)
    p=lambda pts:P(pts,OD)
    hood=poly(SH,p([(199,300),(203,260),(222,240),(216,200),(240,165),(330,148),(410,146),(500,150),(575,172),(592,200),(584,240),(606,262),(611,300),(604,322),(566,284),(480,296),(409,318),(330,297),(250,283),(212,322)]),-3)
    inner=poly(SH,p([(262,205),(300,180),(410,172),(520,180),(556,205),(409,312)]),6)
    front=poly(SH,p([(272,300),(409,322),(532,300),(534,420),(538,500),(560,628),(586,740),(590,790),(586,826),(586,884),(409,893),(224,884),(222,826),(216,790),(220,740),(246,628),(268,500),(272,420)]),-3)
    strap=poly(SH,p([(250,280),(305,282),(330,380),(380,480),(410,515),(520,498),(545,505),(562,585),(550,610),(430,646),(396,620),(385,580),(350,540),(310,480),(270,400)]),10)
    trio=poly(SH,p([(498,325),(540,325),(540,385),(498,385)]),4)*BLK;led=poly(SH,p([(351,336),(471,336),(471,376),(351,376)]),0)
    vis=np.clip(hood+front,0,1)*(1-inner)*(1-strap)*(1-trio)*(1-led)*(a>.98)
    v=flow(q,D,vis,40) if KIT.get('tuft') else flow(q,D,vis);q1=warp(q,v);a1=warp(a,v).clip(0,1);d=even(q1,D,vis) if KIT.get('stripe') else tone(q1,D,vis);q2=(q1+d).clip(0,255)
    cat=poly(SH,p([(355,392),(377,392),(392,404),(430,404),(446,392),(470,392),(470,470),(456,492),(368,492),(355,474)]),2)*(1-poly(SH,p([(250,280),(305,282),(330,380),(372,448),(378,500),(350,540),(310,480),(270,400)]),4));cat=cv2.GaussianBlur(cat,(0,0),1.)[...,None]
    q2=q2*(1-cat)+D*cat                                              # 胸口貓圖用設定圖原像素
    ledm=poly(SH,p([(352.5,337.5),(469.5,337.5),(469.5,374.5),(352.5,374.5)]),0,1.2)[...,None];q2=q2*(1-ledm)+np.float32([26,20,30])*ledm    # 螢幕底：設定圖的暗紫黑
    # 胸口、口袋、下襬：設定圖看得到的地方直接用設定圖像素；靠近袖子、背帶包包的地方有影子，留給重畫的底圖
    near=poly(SH,p([(150,300),(262,318),(262,410),(256,470),(246,560),(232,650),(216,730),(200,800),(120,800)]),0)+poly(SH,p([(656,300),(544,318),(544,410),(550,470),(560,560),(574,650),(590,730),(606,800),(686,800)]),0);d=lambda m:cv2.distanceTransform((m<.5).astype(np.uint8),cv2.DIST_L2,5)/Z
    own=np.clip((d(near)-30)/26,0,1)*np.clip((d(np.maximum(strap,poly(SH,p([(390,560),(560,480),(585,600),(560,640),(425,668)]),4)))-8)/14,0,1)*np.clip((d(1-np.clip(front,0,1))-6)/10,0,1)*np.clip((d(1-(a1>.99).astype(np.float32))-9)/8,0,1);own=cv2.GaussianBlur(own,(0,0),3)[...,None]*(1-BLK*poly(SH,p([(490,320),(545,320),(545,392),(490,392)]),4)[...,None]);q2=q2*(1-own)+D*own
    if KIT.get('stripe'):   # 帽角：身體補圖自己畫的肩線跟袖子的線不重合，淺色布上會疊成兩三條。外側用設定圖，袖子底下補成帽子的影子色
        import arm20,shade20
        for s in(0,1):
            cv_=np.array(arm20.A_OUT[2:]+[(196,346)],float);n=np.gradient(cv_,axis=0);n=np.stack([-n[:,1],n[:,0]],1);n/=np.hypot(*n.T)[:,None];f=lambda v:p([(x if s==0 else 806-x,y) for x,y in v]);lo=[(262,282.3),(246,280),(240,279.7)] if s==0 else [(262,285.4),(246,281.7),(240,280.6)]
            out=poly(SH,f([(262,262)]+lo+[tuple(v) for v in cv_+n*(1.6 if s==0 else .4)]+[(186,346),(186,262)]),0,.5);zone=poly(SH,f([(262,262)]+lo[:2]+[tuple(v) for v in cv_-n*7]+[(192,352),(192,262)]),0,1.4)*np.clip((d(1-(a1>.99).astype(np.float32))-1.8)/1.6,0,1)
            ok=(out>.98)&(cv2.dilate((D[...,1]<130).astype(np.uint8),np.ones((3,3),np.uint8))==0)&(zone>.02);fl=shade20.fill(D,ok.astype(np.float32));q2=q2*(1-zone[...,None])+(D*out[...,None]+fl*(1-out[...,None]))*zone[...,None]
    # 脖子、胸口：膚色對到臉（12-28）。領口範圍裡偏紅的才是皮膚，白毛和布不動
    nk=poly(SH,p([(330,196),(490,196),(512,262),(409,328),(306,262)]),0,3);b_,g_,r_=[cv2.GaussianBlur(q2[...,i].astype(np.float32),(0,0),1.2) for i in range(3)];w_=nk*np.clip((r_-b_-3)/9,0,1)*np.clip((r_-g_-5)/8,0,1)*np.clip((r_-120)/50,0,1);w_=cv2.GaussianBlur(w_,(0,0),1.)
    q2=skin20.skin(q2,a1,w=w_).astype(np.float32);yy,xx=np.mgrid[0:SH[0],0:SH[1]].astype(np.float32)
    q2=skin20.chin(q2,w_,1031+(xx/Z+OD-VD)*K,VY+((yy-85)/Z-316)*K,**KIT.get('chin',dict(edge=560.,choker=519.))).astype(np.float32)      # 下巴落在脖子上的影子（12-29，跟平常這套同一個做法）
    # 側邊輪廓
    h,w=SH;ys=(np.arange(h)-85)/Z;c=(VD-OD+CXR)*Z;X=np.arange(w,dtype=np.float32)[None].repeat(h,0);out=[]
    e=np.zeros((2,h))
    for y in range(h):
        r=a1[y]
        for s in(0,1):
            x=int(c);st=1 if s else -1
            while 0<x<w-1 and r[x]>=.5: x+=st
            e[s,y]=(x-c)*st
    smo=lambda z,n=9:np.convolve(np.pad(z,n,'edge'),np.hanning(2*n+1)/np.hanning(2*n+1).sum(),'valid')
    want=smo(np.interp(ys,YC,XC),5)*Z;din=np.interp(ys,[560,650,800,826,870],[60,38,38,60,60])*Z;on=np.clip((ys-420)/60,0,1)*np.clip((876-ys)/14,0,1)
    for s in(0,1):
        E=smo(e[s]);st=1 if s else -1;r=(X-c)*st;k=np.clip(1-(want[:,None]-r)/din[:,None],0,1);k=k*k*(3-2*k);X=np.where((X-c)*st>0,X+st*((E-want)*on)[:,None]*k,X)
    m=np.arange(h,dtype=np.float32)[:,None].repeat(w,1);pre=np.dstack([q2*a1[...,None],a1*255]).astype(np.float32);z=cv2.remap(pre,X.astype(np.float32),m,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255)
    # 肩膀：袖子蓋住的地方往裡收，帽子以外的身體不會從袖子外面露出來
    L=[(VD+CXR-x,y) for x,y in zip(XC[:6],YC[:6])]+[(VD+CXR-187,425)];rr=[(VD+CXR+x,y) for x,y in zip(XC[:6],YC[:6])]+[(VD+CXR+187,425)]
    keep=np.clip(poly(SH,p(L+[(150,450),(150,960),(660,960),(660,450)]+rr[::-1]),0,.6)+poly(SH,p([(180,130),(180,330),(203,331),(212,322),(222,300),(232,287),(250.5,282.5),(330,297),(409,320),(480,296),(555.5,282.5),(574,287),(584,300),(594,322),(603,331),(640,330),(640,130)]),0,.6),0,1)
    if KIT.get('trim'): keep=np.maximum(keep,sum(poly(SH,p([(c0+k*(x-250),y) for x,y in((236,283),(246,280),(257,280),(257,300),(240,300))]),0,.6) for c0,k in((250,1),(2*(VD+CXR)-250,-1))))      # 袖子上端往外收了一點，這個角由身體補滿
    z*=keep[...,None]
    if not long: LONG[SUITN]=z;z=short20.put(z)      # 衣長對齊全身立繪：貓圖以下換成短版
    return D,z,vis
if __name__=='__main__':
    D,z,vis=body_layer();a=z[...,3:]/255.;q=z[...,:3]/np.maximum(a,.02);f=lambda v:(np.clip(v/255.,0,1)**.6*255).astype(np.uint8);bg=np.float32([200,170,120]);c=z[...,:3]+bg*(1-a);sl=(slice(270,1290),slice(210,830));e=np.abs(q-D).max(-1)*vis;print('剩餘差 平均 %.2f'%e[vis>.5].mean())
    cv2.imwrite(W+'look/q1.png',np.hstack([f(D)[sl],f(c)[sl]]));np.save(W+'look/body20.npy',z.astype(np.float32));k=3;w=lambda x0,y0,x1,y1:cv2.resize(f(np.hstack([D[y0:y1,x0:x1],c[y0:y1,x0:x1]])),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC);cv2.imwrite(W+'look/q2.png',np.vstack([w(230,1080,470,1290),w(600,1080,840,1290)]))
