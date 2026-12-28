"""第五版：手臂＝原圖整片（小手臂＋袖口＋手腕＋手掌），繞手肘轉；身體＝原圖，手臂那塊換成補畫的上臂。先做冬黑揮手。"""
import re,json,sys,os
HERE=os.path.dirname(os.path.abspath(__file__))
src=open('body_rig.py').read();cut=re.search(r"\n(if __name__|with .*Pool|jobs? *=|TODO *=)",src).start();sys.argv=['x','black'];exec(src[:cut])
R='/home/ct/ai-brain-site-xmas/live/show/src/s02b/'
A6=json.load(open(OUT+'/assets.json'))
pad=lambda im:cv2.copyMakeBorder(im,0,80,0,0,cv2.BORDER_REPLICATE)
raw=cv2.imread(R+'whole/wave_black.png');im=key(raw);bd=canvas('body_black');M,n=fit(im,bd);bk=key(cv2.imread(R+'joint/backL_black_d.png'));Mb,nb=fit(bk,im)
print('身體對位',n,M.round(3).tolist(),'底圖對原圖',nb,Mb.round(3).tolist())
RT=[(600,440),(575,600),(540,648),(520,680),(517.5,700),(518,718),(514,764),(520,776),(524,788),(525,801),(521,823),(517.5,838),(519,848),(520,858),(519,872),(518,888),(520.5,908),(527,922),(528,942),(519,966),(502.5,985),(481,997),(444,1010),(436,1024),(478,1110)]
m=np.zeros((1104,1536),np.uint8);cv2.fillPoly(m,[np.int32([(150,440)]+RT+[(150,1110)])*8],255,cv2.LINE_AA,3)
m=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),.5)
def tail(z,xr=430,n=80):   # 最底邊往下補：左邊輪廓照原本的斜度繼續往內收，右邊不動
    lx=lambda y:int(np.nonzero(z[y,:xr,3]>128)[0][0]);y1=1022;s=np.clip((lx(y1)-lx(y1-16))/16,.3,1.4);print('底邊斜度',round(float(s),2));o=np.zeros((1024+n,z.shape[1],4),np.uint8);o[:1024]=z;l=lx(y1);row=z[y1].astype(np.float32);xs=np.arange(z.shape[1],dtype=np.float32)
    for d in range(1,n+1):
        q=l+s*d;src=np.where(xs<q,xs-q+l,l+(xs-q)*(xr-l)/max(xr-q,20));src=np.where(xs<l+12+s*d,xs-s*d,src);src=np.where(xs>=xr,xs,src);o[y1+d]=cv2.remap(row[None],src[None].astype(np.float32),np.zeros((1,len(xs)),np.float32),cv2.INTER_LINEAR)[0]
    return o
def keyblue(im):   # 藍底轉透明：邊緣顏色取旁邊真正的線條，透明度照比例算
    im=im.astype(np.float32);s=im[...,0]-np.maximum(im[...,1],im[...,2]);bg=s>150;G_=np.median(im[bg],0);band=cv2.dilate(bg.astype(np.uint8),np.ones((13,13)))>0;near=cv2.dilate(bg.astype(np.uint8),np.ones((5,5)))>0;sure=(s<34)&~near
    _,lab=cv2.distanceTransformWithLabels(1-sure.astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);ys,xs=np.nonzero(sure);lut=np.zeros((lab.max()+1,3),np.float32);lut[lab[ys,xs]]=im[ys,xs];Fg=lut[lab]
    mixed=band&(s>=34);d=Fg-G_;a=np.clip(((im-G_)*d).sum(2)/np.maximum((d*d).sum(2),1),0,1);a=np.where(mixed|bg,np.clip((a-.05)/.9,0,1),1.);out=np.where((mixed|bg)[...,None],Fg,im);return np.dstack([out,a*255]).clip(0,255).astype(np.uint8)
gen=keyblue(cv2.imread(R+'hole_arm_wave_black_f.png'));ref=cv2.imread(R+'joint/ref_arm_wave_black.png')
q_=gen[...,:3].astype(np.float32);op=(gen[...,3]>20).astype(np.uint8);dp=cv2.distanceTransform(op,cv2.DIST_L2,5);fur=(q_.min(2)>205)&(q_[...,0]>=q_[...,2]-4)&(dp>5);fur=cv2.morphologyEx(fur.astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9)))   # 白毛外緣的褐色細線換成旁邊的白毛色，跟另一邊袖子一致
_,lb=cv2.distanceTransformWithLabels(1-fur,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);d_=cv2.distanceTransform(1-fur,cv2.DIST_L2,5);ys,xs=np.nonzero(fur);lt=np.zeros((lb.max()+1,3),np.float32);lt[lb[ys,xs]]=q_[ys,xs]*.965;rim=(op>0)&(dp<10)&(d_<11)&(q_.max(2)<np.float32(225))&(np.arange(q_.shape[0])[:,None]>520);w=cv2.GaussianBlur(rim.astype(np.float32),(0,0),.8)[...,None];gen=np.dstack([(q_*(1-w)+lt[lb]*w).clip(0,255),gen[...,3]]).astype(np.uint8)
f=gen[...,:3].astype(np.float32);on=gen[...,3]>250;l=f.max(2);dk=np.clip((95-l)/35,0,1)[...,None];p=f[on&(l<75)];rr=ref[700:1300].reshape(-1,3).astype(np.float32);rr=rr[rr.max(1)<75];sft=np.median(rr,0)-np.median(p,0);print('黑布對齊原圖，調',sft.round(1));f=f+sft*dk*np.clip(l/50,0,1)[...,None];md=np.median(f[on&(l<75)],0);ins=cv2.erode((gen[...,3]>250).astype(np.uint8),np.ones((15,15)))[...,None];f=np.where(ins>0,f+(md-f)*.35*dk,f)
pk=((f[...,2]>200)&(f[...,0]>170)&(f[...,1]<150)).astype(np.float32);gl=(cv2.GaussianBlur(pk,(0,0),14)*1.1+cv2.GaussianBlur(pk,(0,0),5)*.6).clip(0,1)[...,None]*(1-pk[...,None]);f=255-(255-f)*(1-gl*np.float32([235,40,255])/255*.75)   # 像素方塊的光暈，跟另一邊袖子一致
gen=np.dstack([f.clip(0,255),gen[...,3]]).astype(np.uint8)
Mg=np.float64([[383/1024,0,275],[0,574/1536,500],[0,0,1]]);Mt=full3(M)@Mg;Z=1.25;sc=np.hypot(Mt[0,0],Mt[1,0])*Z;print('放大手臂縮到',round(float(sc),3))
p_=np.dstack([gen[...,:3]*(gen[...,3:]/255.),gen[...,3]]).astype(np.float32);p_=cv2.GaussianBlur(p_,(0,0),.42/sc*.9);hh,ww=gen.shape[:2];A0=gen[...,3].astype(np.float32)/255;sx=np.zeros_like(A0);sx[:,16:]=A0[:,:-16];sd=cv2.GaussianBlur(sx,(0,0),11)*.0*np.clip((np.arange(hh)[:,None]-1010)/120.,0,1)*np.clip((np.arange(ww)[None]-420)/60.,0,1);p_[...,3]=p_[...,3]+sd*255*(1-p_[...,3]/255);S_=np.diag([Z,Z,1.]);w_=cv2.warpAffine(p_,(S_@Mt)[:2].astype(np.float32),(int(1440*Z),int(800*Z)),flags=cv2.INTER_CUBIC);l_=np.clip(w_[...,3:],0,255);arm=np.dstack([np.clip(w_[...,:3]*255/np.maximum(l_,1),0,255),l_]).astype(np.uint8);P0=pad(im);wh=canvas('wh_wave_black')
back=warpk(pad(cv2.warpAffine(bk,Mb.astype(np.float32),(1536,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)) if abs(Mb[0,0]-1)>.002 or np.abs(Mb[:,2]).max()>.6 else pad(bk),M)
full=warpk(P0,M);print('帶手臂那塊跟現用圖的色差',np.median((full[600:700,820:860,:3].astype(int)-wh[600:700,820:860,:3]).reshape(-1,3),0))
h=cv2.dilate((warpk(np.dstack([P0[...,:3],(m*255).astype(np.uint8)]),M)[...,3]>6).astype(np.uint8),np.ones((3,3))).astype(np.float32);g=np.zeros_like(h);g[:,26:]=h[:,:-26];k=cv2.dilate(h,np.ones((1,53)));k[:,:]=np.where(np.arange(1440)[None]>820,k,h);h=np.maximum(h,k);h=cv2.GaussianBlur(h,(0,0),2.2)[...,None]*1.0;h=np.clip(h*1.25,0,1)
pm=lambda z:np.dstack([z[...,:3]*(z[...,3:]/255.),z[...,3]]).astype(np.float32);X_=np.arange(1440)[None,:,None];cl=1.;c=pm(wh)*(1-h)+pm(back)*h*cl;al=c[...,3:]
wh2=np.dstack([np.clip(c[...,:3]*255/np.maximum(al,1),0,255),al]).astype(np.uint8)
def save(nm,z,Z=1):
    ys,xs=np.nonzero(z[...,3]>4);x0,y0=max(0,xs.min()-2),max(0,ys.min()-2);q=bleed(z[y0:ys.max()+3,x0:xs.max()+3]);cv2.imwrite(f'{OUT}/{nm}.webp',q,[cv2.IMWRITE_WEBP_QUALITY,101]);A6['img'][nm]=nm+'.webp';A6['at'][nm]=[round(v/Z,3) for v in (int(x0),int(y0),q.shape[1],q.shape[0])]
save('wh_wave_black',canvas('body_black'));save('ahL_wave_black',arm,Z)
t=np.zeros((720,1440,4),np.uint8);t[500:504,900:904,3]=5;save('afL_wave_black',t)
E_=[803,688];J_=[815,760];W_2=(M@[457,722,1]).round(1).tolist();T_2=(M@[440,560,1]).round(1).tolist();print('手肘',E_,'手腕',W_2)
json.dump(A6,open(OUT+'/assets.json','w'),ensure_ascii=False)
L=open(HERE+'/lab.js').read();a="function handMove(q) {\n";assert L.count(a)==1
L=L.replace(a,a+f"  if (q.w === 'wave' && (S.outfit || '') === 'black') return elbowMove(q, {json.dumps(E_)}, {json.dumps(J_)}, {json.dumps(W_2)}, {json.dumps(T_2)});\n")
L=L.replace("function handMove(q) {","""// 第五版：小手臂、袖口、手腕、手掌是同一片，繞手肘轉；手掌再慢半拍跟上
function elbowMove(q, E, J, W, T) {   // E＝小手臂圖上的手肘圓心，J＝上臂中線末端（畫面底邊外）；兩點疊在一起當軸心
  // 抬手、放下（亞澤 12-28：不准整隻平移，也不要像指針硬轉）：繞手肘轉，小手臂朝鏡頭收短再伸直，手腕放鬆慢半拍，到頂多一點點再回來
  const m = q.m, t = Math.max(0, S.t - m.t0), dn = m.want ? -1 : S.t - m.d0;
  const lowAt = (a, d) => Math.max(1 - Math.pow(smooth(a / 0.62), 0.8), d < 0 ? 0 : Math.pow(smooth(d / 0.6), 1.15)), low = lowAt(t, dn), lag = lowAt(Math.max(0, t - 0.085), dn < 0 ? -1 : Math.max(0, dn - 0.085));
  const A_ = 74, on = S.handOff ? 0 : smooth((t - 0.42) / 0.35) * (dn < 0 ? 1 : 1 - smooth(dn / 0.3)), over = 5 * Math.sin(Math.PI * clamp((t - 0.4) / 0.34));
  const th = (S.armDeg ?? -A_ * low + over + on * (-2 + 9 * Math.sin((t - 0.42) * 7.2))) * Math.PI / 180, hr = (S.armDeg != null ? 0 : on * 6 * Math.sin((t - 0.42) * 7.2 - 0.9) + clamp((low - lag) * 95, -34, 26) - 14 * low) * Math.PI / 180, dy_ = 34 * low * low, sh = 1 - 0.62 * Math.pow(low, 0.9), bend = S.armDeg != null ? 0 : (low - lag) * A_ * 0.55 * Math.PI / 180;   // sh＝朝鏡頭收短；bend＝布袖的彎度，越靠手腕越慢跟上
  const ax = W[0] - E[0], ay = W[1] - E[1], L = Math.hypot(ax, ay), bx = T[0] - W[0], by = T[1] - W[1], B = Math.hypot(bx, by), rot = (x, y, c, a) => { const s = Math.sin(a), k = Math.cos(a), dx = x - c[0], dy = y - c[1]; return [c[0] + dx * k - dy * s, c[1] + dx * s + dy * k]; };
  const ux = ax / L, uy = ay / L; return (x, y) => { const s = (x - E[0]) * ux + (y - E[1]) * uy, d = (y - E[1]) * ux - (x - E[0]) * uy, q1 = clamp(s / L), f = (1 - sh) * smooth(s / 30 + 1) * (1 - smooth((s - L * 0.95) / 40)), s0 = q1 * L * (1 - sh) + f * 30 * (1 - Math.min(1, (d * d) / 3800)), d0 = f * d * 0.2, w = smooth((((x - W[0]) * bx + (y - W[1]) * by) / B + 2) / 26), p = rot(x, y, W, hr * w), r = rot(p[0] - ux * s0 - uy * d0, p[1] - uy * s0 + ux * d0, E, th + bend * smooth(q1)); const e = bodyMove(J[0], 700), o = [e[0] - E[0], e[1] - 700 + J[1] - E[1]]; return [r[0] + o[0], r[1] + o[1] + dy_]; };
}
function handMove(q) {""",1);a="sl = smooth((out - 125) / 70) * smooth((y - 575) / 130)";assert L.count(a)==1
L=L.replace(a,"sl = (!i && S.outfit === 'black' && RB.arm[0]?.T?.use === 'wave' && raised(0) ? 0 : 1) * smooth((out - 125) / 70) * smooth((y - 575) / 130)")
a="window.LAB = { live: liveApi,";assert L.count(a)==1;L=L.replace(a,"window.LAB = { bm: (x, y) => bodyMove(x, y), am: (x, y) => { const q = armsUp()[0]; return q ? handMove(q)(x, y) : [0, 0]; }, live: liveApi,")
a="m.up > (m.want ? 0.28 : 0.62) ? 1 : 0";assert L.count(a)==1
L=L.replace(a,"m.up > (m.want ? (m.T.use === 'wave' && S.outfit === 'black' ? 0 : 0.28) : m.T.use === 'wave' && S.outfit === 'black' ? 0 : 0.62) ? 1 : 0")
a="const up = Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6";assert L.count(a)==1
L=L.replace(a,"const up = (1 - clamp(Math.max(RB.arm[0]?.up || 0, RB.arm[1]?.up || 0))) * Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6")   # 舉手時毛球不自己飄起來搶戲
open(HERE+'/lab.js','w').write(L)
