"""下半身拆層（全身畫面用）：設定圖（平常 sheetW、冬黑冬白 sheetL）→ 兩條腿、裙子、側邊吊帶、裙子落在腿上的影子、帽T下襬落在裙子上的影子。
SUITN=plain python3 lowparts20.py（後面加檔名＝另存一張跟設定圖並排的檢查圖；low 照抄 plain 的衣服直接共用平常的圖，只算下襬影子，所以平常要先跑）→ work/lab/assets/suit_{legs,skirt,tail,legsh,skirtsh}_<衣服>.webp、assets.json 的 suit.<衣服>.low
.11 只負責把被擋住的地方畫完整（hole_s20_* 平常、hole_s26_* 冬裝）；看得到的地方對位、對色到設定圖"""
import json
from suit20_art import *
import low20,skin20
from kit import KITS
from low20 import LZ,LX,LY,CX
sm=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1));C=KIT['low'];OUT=W+'lab/assets'
row=lambda y:(np.asarray(y,float)-LY)*LZ;col=lambda x:(np.asarray(x,float)-LX)*LZ      # 畫布 → 視窗像素
def load(nm,D,vis,line=None):   # 去綠底，對位、對色到設定圖（只用設定圖看得到的地方量）
    q,a=key(nm,'g',150);n=cv2.connectedComponentsWithStats((a>.12).astype(np.uint8));a=a*cv2.dilate(np.isin(n[0+1],[i for i in range(1,n[0]) if n[2][i,4]>900]).astype(np.uint8),np.ones((3,3),np.uint8));g=np.float32([176,170,166]);m=(a>.98).astype(np.float32)*vis;v=flow(q*a[...,None]+g*(1-a[...,None]),D,cv2.dilate(m,np.ones((5,5),np.uint8)),24);q,a=warp(q,v),warp(a,v).clip(0,1);m=(a>.98).astype(np.float32)*vis;w=cv2.GaussianBlur(m,(0,0),40)+1e-3
    k=(np.abs(q-D).max(-1)<26)*m;d=np.median((D-q)[k>.5],0)
    if C.get('lum'):   # 深色、淺色分開對色（黑褲襪跟白毛差的不一樣）
        l=cv2.GaussianBlur(q,(0,0),1.5).mean(-1);e=[np.median((D-q)[(k>.5)&c],0) if ((k>.5)&c).sum()>400 else np.zeros(3) for c in(l<90,l>185)];t=np.clip((l-90)/95,0,1)[...,None];print('   深色差',e[0].round(1),'淺色差',e[1].round(1));d=(e[0]*(1-t)+e[1]*t).astype(np.float32)
    print(nm,'位移中位 %.2f 最大 %.2f 色差'%(np.median(np.hypot(*v[vis>.5].T)),np.hypot(*v[vis>.5].T).max()),(d if d.ndim==1 else '分深淺'),'對位後剩 %.2f'%np.abs(q+d-D)[m>.5].mean());q=(q+d).clip(0,255)
    if line is not None: q=(q+np.float32(line)*np.clip((140-cv2.GaussianBlur(q,(0,0),.6).mean(-1))/50,0,1)[...,None]).clip(0,255)      # 線條比設定圖深：提亮到設定圖的線色
    if 'rim' in C: i=cv2.erode((a>.99).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32);b=cv2.GaussianBlur(np.dstack([q*i[...,None],i]),(0,0),5);b=b[...,:3]/np.maximum(b[...,3:],1e-3);sk=np.clip((b[...,2]-b[...,0]-6)/10,0,1)[...,None];q=(rimtint(q,a,1.,C['rim'])*(1-sk)+q*sk).astype(np.float32)      # 白毛最外圈去綠之後偏藍灰：換回設定圖的淡紫灰
    return q,a
def hemshade(s,sa,C,cx,cy):   # 帽T下襬落在裙子上的影子：hemc＝下襬下緣的弧線（中間高度, 兩側高多少, 半寬）
    hx=np.abs(cx-CX);h0,h1,hw=C.get('hemc',(945,13.5,168));hs=(np.clip((h0+9+C['hemsh']-(hx/hw)**2*h1-cy)/5,0,1)*(hx<hw+4)).astype(np.float32);return np.dstack([s*np.float32(C.get('hem_c',(.76,.68,.70)))[None,None]*(hs*sa)[...,None],hs*sa*255])*np.clip((cy-915)/6,0,1)[...,None]
def parts():
    D=(low20.sheet(SUITN) if SUITN in low20.SHEETL else rd(R+f"joint/{C['sheet']}.png")).astype(np.float32);gy,gx=np.mgrid[0:1536,0:1024].astype(np.float32);cy=LY+gy/LZ;cx=LX+gx/LZ
    hem=C['skirt_y'];vis=(cy>hem+14).astype(np.float32)
    for x0,y0,x1,y1 in C.get('nomatch',[]): vis*=1-((cx>x0)&(cx<x1)&(cy>y0)&(cy<y1)).astype(np.float32)      # 設定圖上由程式畫的像素塊、愛心：對位時不看
    q,a=load(C['legs'],D,vis)
    # 膚色對到臉
    if 'skin_y' in C:
        npt=poly((1536,1024),C['nopatch'],3) if 'nopatch' in C else np.zeros((1536,1024),np.float32);npt5=poly((1536,1024),C['nopatch'],5) if 'nopatch' in C else npt
        b,g,r=[cv2.GaussianBlur(q[...,i],(0,0),1.) for i in range(3)];w=np.clip((r-b-14)/14,0,1)*np.clip((r-g-8)/12,0,1)*np.clip((r-150)/50,0,1)*np.clip((g-b+26)/14,0,1)*((cy<C['skin_y'])&~(npt>.02));w=w.astype(np.float32);ink=(cv2.dilate((w>.5).astype(np.uint8),np.ones((9,9),np.uint8))>0)&(r-g>9)&(r-b>3)&(r<170)&(npt5<.02)&(cy<C['skin_y']-4);w=np.maximum(cv2.GaussianBlur(w,(0,0),1.),cv2.GaussianBlur(ink.astype(np.float32),(0,0),.8));q=skin20.skin(q,a,w=w)      # ink：腿的輪廓線也換成跟手一樣的酒紫色
    # 側邊吊帶單獨一層（會晃）；腿那層把它拿掉
    tail,keep=None,1.
    if 'tail' in C: T=poly((1536,1024),C['tail'],1.5,.6);tail=np.dstack([q*(a*T)[...,None],a*T*255]);keep=1-poly((1536,1024),C['tail'],3,.6)*(cy>C['short_y'])
    # 安全褲只留裙子裡面那一塊，兩側不會從裙邊露出來
    top=np.clip((cy-C['top'])/3+.5,0,1)*np.where(cy<C['short_y']+4,np.clip((140-np.abs(cx-CX))*1.2+.5,0,1),1);la=a*keep*top;legs=np.dstack([q*la[...,None],la*255])
    y0,y1=C.get('skirt_vis',(950,hem-3));s,sa=load(C['skirt'],D,((cy>y0)&(cy<y1)).astype(np.float32),C.get('skirt_line'));skirt=np.dstack([s*sa[...,None],sa*255])
    O=dict(legs=legs,tail=tail,skirt=skirt)
    if 'shift' in C:   # 冬裝：設定圖就是站正的同一個身體，只要整體挪到身體中線、同一個地面
        mv=lambda z,d:cv2.warpAffine(z.astype(np.float32),np.float32([[1,0,d[0]*LZ],[0,1,d[1]*LZ]]),(1024,1536),flags=cv2.INTER_CUBIC).clip(0,255);O={k:mv(z,C['shift']['skirt' if k=='skirt' else 'legs']) for k,z in O.items() if z is not None};d=C['shift']['legs'];C['mv']=lambda x,y:(round(x+d[0],1),round(y+d[1],1))
        un=lambda z:z[...,:3]/np.maximum(z[...,3:]/255,.02);legs,skirt=O['legs'],O['skirt'];q,la,s,sa=un(legs).clip(0,255),legs[...,3]/255,un(skirt).clip(0,255),skirt[...,3]/255
    if 'fit' in C:
        O,C['mv']=fit(O,C);un=lambda z:z[...,:3]/np.maximum(z[...,3:]/255,.02);legs,tail,skirt=O['legs'],O['tail'],O['skirt'];q,la,s,sa=un(legs).clip(0,255),legs[...,3]/255,un(skirt).clip(0,255),skirt[...,3]/255
    # 影子：設定圖暗了幾成 → 套在自己的顏色上。形狀用裙子的下緣往下錯開
    def cast(src,over_a,dst,da,dy,dx,ratio,up,lo,soft):   # src：遮住的那層 alpha；dst/da：被影子蓋到的顏色與 alpha
        sh=cv2.GaussianBlur(cv2.warpAffine(src,np.float32([[1,0,dx*LZ],[0,1,dy*LZ]]),(1024,1536)),(0,0),soft);m=sh*da*np.clip((cy-up)/6,0,1)*np.clip((lo-cy)/3,0,1);ratio=np.float32(ratio);return np.dstack([(dst*(ratio if ratio.ndim==3 else ratio[None,None]))*m[...,None],m*255])
    cc=C['cast_c']
    if 'cast_skin' in C: t=cv2.GaussianBlur(q,(0,0),1.5);t=np.clip((t[...,2]-t[...,0]-10)/12,0,1)[...,None];cc=np.float32(cc)*(1-t)+np.float32(C['cast_skin'])*t      # 皮膚上的影子偏粉，褲襪上的偏淡紫
    legsh=cast(sa,None,q,cv2.erode(la.astype(np.float32),np.ones((3,3),np.uint8)),C['cast'],-2.,cc,hem-46,hem+60,1.1)
    skirtsh=hemshade(s,sa,C,cx,cy)
    return D,{k:z for k,z in dict(legs=legs,legsh=legsh,tail=tail,skirt=skirt,skirtsh=skirtsh).items() if z is not None}
def figure(F):   # 灰底設定圖 → 人物遮罩（兩腿中間、手臂旁邊的灰底也去掉）
    bg=np.median(F[5:60,5:60].reshape(-1,3),0);m=(np.abs(cv2.GaussianBlur(F,(0,0),.8).astype(np.float32)-bg).max(-1)>13).astype(np.uint8);n=cv2.connectedComponentsWithStats(m);m=(n[1]==1+np.argmax(n[2][1:,4])).astype(np.uint8);inv=cv2.connectedComponentsWithStats(1-m);b=np.zeros_like(m)
    for i in range(1,inv[0]):
        if inv[2][i,4]>400 and np.abs(F[inv[1]==i].astype(np.float32)-bg).max(-1).mean()<9: b|=(inv[1]==i).astype(np.uint8)
    return 1-b
def edges(a,rows,least):   # 每一列兩條腿的左右緣（寬度不到 least 的吊帶、手不算）
    E=[]
    for y in rows:
        d=np.diff(np.r_[0,(a[int(np.clip(round(y),0,a.shape[0]-1))]>.5).astype(int),0]);n=sorted([v for v in zip(np.nonzero(d==1)[0],np.nonzero(d==-1)[0]) if v[1]-v[0]>least],key=lambda v:v[0]-v[1])[:2];E.append(sorted(n) if len(n)==2 else [(np.nan,)*2]*2)
    return np.array(E,float).reshape(len(rows),4)
def fit(O,C):
    """照站正設定圖對位（12-29）：兩條腿、襪套、鞋的左右緣與高低，裙子下緣、側邊吊帶。只挪動、收窄，不重畫"""
    import stand20 as sd
    F=rd(R+f"joint/{sd.SHEETS[SUITN][0]}.png");T=C['fit'];ys=np.arange(1046,1786.);fw=lambda v:np.interp(v,*zip(*T['y']));bk=lambda v:np.interp(v,*list(zip(*T['y']))[::-1])      # y：（現在, 設定圖）的高度對照
    et=edges(figure(F).astype(float),sd.FY+(ys-597)/sd.SF,56);et=sd.C0+(et-sd.FX)*sd.SF;es=edges(O['legs'][...,3]/255,row(bk(ys)),90);es=LX+es/LZ
    def clean(e,w):   # 沒量到的列用旁邊的補，再抹平；襪套的皺摺只跟大輪廓
        i=np.arange(len(ys));o=[]
        for k in range(4):
            v=e[:,k];g=~np.isnan(v);v=np.interp(i,i[g],v[g]);a=[np.convolve(np.pad(v,n,'edge'),np.hanning(2*n+1)/np.hanning(2*n+1).sum(),'valid') for n in w];t=np.clip((ys-1396)/40,0,1);o.append(a[0]*(1-t)+a[1]*t)
        return np.stack(o,1)
    a,b=clean(et,(18,34)),clean(es,(18,34));
    if 'axis' in T: a=a+(T['axis']-(a[:,0]+a[:,3])/2)[:,None]      # 兩條腿的中間對到身體中線
    gy,gx=np.mgrid[0:1536,0:1024].astype(np.float32);cy=LY+gy/LZ;cx=LX+gx/LZ;at=lambda e,k:np.interp(cy,ys,e[:,k]);sy=bk(cy);mid=(at(a,1)+at(a,2))/2;sx=np.zeros_like(cx)
    for i in(0,1): l,r,p,q=at(a,2*i),at(a,2*i+1),at(b,2*i),at(b,2*i+1);v=p+(cx-l)*(q-p)/(r-l);sx=np.where((cx<mid) if i==0 else (cx>=mid),v,sx)
    rm=lambda z,x,y:cv2.remap(z.astype(np.float32),((x-LX)*LZ).astype(np.float32),((y-LY)*LZ).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255)
    u=(cx-CX)/166;dy=(T['skirt'][0]+T['skirt'][1]*u*u)*np.clip((cy-925)/100,0,1);dx=T['skirt'][2];o=dict(O);o['skirt']=rm(O['skirt'],cx-dx,cy-dy)
    o['legs']=rm(O['legs'],sx,sy);ph,(tx,ty),(px,py)=np.radians(T['tail'][2]),T['tail'][:2],C['pin'];x_,y_=cx-tx-px,cy-ty-py;o['tail']=rm(O['tail'],px+x_*np.cos(ph)+y_*np.sin(ph),py-x_*np.sin(ph)+y_*np.cos(ph))
    def mv(x,y):   # 舊位置 → 新位置（襪子愛心、大腿像素）
        Y=float(fw(y));i=0 if x<CX else 1;l,r,p,q=[float(np.interp(Y,ys,e[:,2*i+k])) for e,k in((a,0),(a,1),(b,0),(b,1))];return round(l+(x-p)*(r-l)/(q-p),1),round(Y,1)
    print('腿的左右緣差（設定圖、對位前）：最大 %.1f 平均 %.1f'%(np.abs(a-b).max(),np.abs(a-b).mean()));return o,mv
def save(A,nm,z,pad=3):
    ys,xs=np.nonzero(z[...,3]>2);x0,y0,x1,y1=max(0,xs.min()-pad),max(0,ys.min()-pad),min(1024,xs.max()+pad+1),min(1536,ys.max()+pad+1);z=z[y0:y1,x0:x1];a=z[...,3:];n=f'suit_{nm}_{SUITN}';cv2.imwrite(f'{OUT}/{n}.webp',bleed(np.dstack([np.clip(z[...,:3]*255/np.maximum(a,1),0,255),a.clip(0,255)])),[cv2.IMWRITE_WEBP_QUALITY,101])
    A['img'][n]=n+'.webp';A['at'][n]=[round(float(v),3) for v in(LX+x0/LZ,LY+y0/LZ,(x1-x0)/LZ,(y1-y0)/LZ)];print(nm.ljust(8),x1-x0,y1-y0,'%d KB'%(os.path.getsize(f'{OUT}/{n}.webp')//1024))
def share(A):   # 沿用平常下半身的衣服：裙子、腿、鞋、吊帶同一份圖檔，只算下襬的影子
    for k in('legs','legsh','tail','skirt'): A['img'][f'suit_{k}_{SUITN}']=f'suit_{k}_plain.webp';A['at'][f'suit_{k}_{SUITN}']=A['at'][f'suit_{k}_plain']
    x,y,w,h=A['at']['suit_skirt_plain'];q=cv2.imread(OUT+'/suit_skirt_plain.webp',-1).astype(np.float32);z=np.zeros((1536,1024,4),np.float32);i,j=round((x-LX)*LZ),round((y-LY)*LZ);z[j:j+q.shape[0],i:i+q.shape[1]]=q;gy,gx=np.mgrid[0:1536,0:1024].astype(np.float32)
    save(A,'skirtsh',hemshade(z[...,:3],z[...,3]/255,C,LX+gx/LZ,LY+gy/LZ));A['suit'][SUITN]['low']=A['suit']['plain']['low'];json.dump(A,open(OUT+'/assets.json','w'),ensure_ascii=False,separators=(',',':'))
if __name__=='__main__':
    if SUITN!='plain' and C['legs']==KITS['plain']['low']['legs']: share(json.load(open(OUT+'/assets.json')));raise SystemExit
    D,O=parts();A=json.load(open(OUT+'/assets.json'))
    for k in('legs','legsh','tail','skirt','skirtsh'): A['img'].pop(f'suit_{k}_{SUITN}',None);A['at'].pop(f'suit_{k}_{SUITN}',None)      # 沒有的部件（冬裝沒有側邊吊帶）不能留著舊的
    for k,z in O.items(): save(A,k,z)
    if 'mv' in C:   # 程式畫的像素、襪子愛心、吊帶的軸心跟著挪
        mv=C['mv'];h=C.get('heart')
        if 'pix' in C: C['pix']=[[*mv(x,y),z,c] for x,y,z,c in C['pix']]
        if h: x0,y0=mv(h['x'],h['y']);C['heart']={**h,'x':x0,'y':y0,'dots':[[*mv(x,y),z] for x,y,z in h['dots']]}
        if 'tail' in C: C['pin']=[C['pin'][0]+C['fit']['tail'][0],C['pin'][1]+C['fit']['tail'][1]]
    A['suit'][SUITN]['low']={k:C[k] for k in('skirt_y','ankle','floor','pin','pix','heart','pal') if k in C};json.dump(A,open(OUT+'/assets.json','w'),ensure_ascii=False,separators=(',',':'))
    if len(os.sys.argv)>1:
        bg=np.float32([176,170,166]);o=np.zeros((1536,1024,4),np.float32)
        for k in('legs','legsh','tail','skirt','skirtsh'): o=O[k]+o*(1-O[k][...,3:]/255) if k in O else o
        cv2.imwrite(os.sys.argv[1],np.hstack([D,o[...,:3]+bg*(1-o[...,3:]/255)]).clip(0,255).astype(np.uint8))
