"""第五版：手臂＝原圖整片（小手臂＋袖口＋手腕＋手掌），繞手肘轉；身體＝原圖，手臂那塊換成補畫的上臂。先做冬黑揮手。"""
import re,json,sys,os
HERE=os.path.dirname(os.path.abspath(__file__))
src=open('body_rig.py').read();cut=re.search(r"\n(if __name__|with .*Pool|jobs? *=|TODO *=)",src).start();sys.argv=['x','black'];exec(src[:cut])
R='/home/ct/ai-brain-site-xmas/live/show/src/s02b/'
A6=json.load(open(OUT+'/assets.json'))
pad=lambda im:cv2.copyMakeBorder(im,0,80,0,0,cv2.BORDER_REPLICATE)
raw=cv2.imread(R+'whole/wave_black.png');im=key(raw);bd=canvas('body_black');M,n=fit(im,bd);bk=key(cv2.imread(R+'joint/backL_black_b.png'));Mb,nb=fit(bk,im)
print('身體對位',n,M.round(3).tolist(),'底圖對原圖',nb,Mb.round(3).tolist())
RT=[(600,440),(575,600),(540,648),(520,680),(517.5,700),(518,718),(514,764),(520,776),(524,788),(525,801),(521,823),(517.5,838),(519,848),(520,858),(519,872),(518,888),(520.5,908),(527,922),(528,942),(519,966),(502.5,985),(481,997),(444,1010),(430,1024),(430,1110)]
m=np.zeros((1104,1536),np.uint8);cv2.fillPoly(m,[np.int32([(150,440)]+RT+[(150,1110)])*8],255,cv2.LINE_AA,3)
m=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),.5)
P0=pad(im);armim=P0.copy();armim[...,3]=(armim[...,3]*m).astype(np.uint8)
p_=cv2.GaussianBlur(np.dstack([armim[...,:3]*(armim[...,3:]/255.),armim[...,3]]).astype(np.float32),(0,0),.5);w_=cv2.warpAffine(p_,M.astype(np.float32),(1440,770),flags=cv2.INTER_AREA);l_=np.clip(w_[...,3:],0,255);arm=np.dstack([np.clip(w_[...,:3]*255/np.maximum(l_,1),0,255),l_]).astype(np.uint8);wh=canvas('wh_wave_black')
back=warpk(pad(cv2.warpAffine(bk,Mb.astype(np.float32),(1536,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)) if abs(Mb[0,0]-1)>.002 or np.abs(Mb[:,2]).max()>.6 else pad(bk),M)
full=warpk(P0,M);print('帶手臂那塊跟現用圖的色差',np.median((full[600:700,820:860,:3].astype(int)-wh[600:700,820:860,:3]).reshape(-1,3),0))
h=cv2.dilate((warpk(np.dstack([P0[...,:3],(m*255).astype(np.uint8)]),M)[...,3]>6).astype(np.uint8),np.ones((3,3))).astype(np.float32);g=np.zeros_like(h);g[:,26:]=h[:,:-26];k=cv2.dilate(h,np.ones((1,53)));k[:,:]=np.where(np.arange(1440)[None]>820,k,h);h=np.maximum(h,k);h=cv2.GaussianBlur(h,(0,0),2.2)[...,None]*1.0;h=np.clip(h*1.25,0,1)
pm=lambda z:np.dstack([z[...,:3]*(z[...,3:]/255.),z[...,3]]).astype(np.float32);c=pm(wh)*(1-h)+pm(back)*h;al=c[...,3:]
wh2=np.dstack([np.clip(c[...,:3]*255/np.maximum(al,1),0,255),al]).astype(np.uint8)
def save(nm,z):
    ys,xs=np.nonzero(z[...,3]>4);x0,y0=max(0,xs.min()-2),max(0,ys.min()-2);q=bleed(z[y0:ys.max()+3,x0:xs.max()+3]);cv2.imwrite(f'{OUT}/{nm}.webp',q,[cv2.IMWRITE_WEBP_QUALITY,101]);A6['img'][nm]=nm+'.webp';A6['at'][nm]=[int(x0),int(y0),q.shape[1],q.shape[0]]
save('wh_wave_black',wh2);save('ahL_wave_black',arm)
t=np.zeros((720,1440,4),np.uint8);t[500:504,900:904,3]=5;save('afL_wave_black',t)
E_=(M@[474,1026,1]).round(1).tolist();W_2=(M@[457,722,1]).round(1).tolist();T_2=(M@[440,560,1]).round(1).tolist();print('手肘',E_,'手腕',W_2)
json.dump(A6,open(OUT+'/assets.json','w'),ensure_ascii=False)
L=open(HERE+'/lab.js').read();a="function handMove(q) {\n";assert L.count(a)==1
L=L.replace(a,a+f"  if (q.w === 'wave' && (S.outfit || '') === 'black') return elbowMove(q, {json.dumps(E_)}, {json.dumps(W_2)}, {json.dumps(T_2)});\n")
L=L.replace("function handMove(q) {","""// 第五版：小手臂、袖口、手腕、手掌是同一片，繞手肘轉；手掌再慢半拍跟上
function elbowMove(q, E, W, T) {
  const t = Math.max(0, S.t - q.m.t0), on = S.handOff ? 0 : smooth(t / 0.35), th = (S.armDeg ?? on * (-2 + 9 * Math.sin(t * 7.2))) * Math.PI / 180, hr = (S.armDeg != null ? 0 : on * 6 * Math.sin(t * 7.2 - 0.9)) * Math.PI / 180;
  const ax = W[0] - E[0], ay = W[1] - E[1], L = Math.hypot(ax, ay), bx = T[0] - W[0], by = T[1] - W[1], B = Math.hypot(bx, by), rot = (x, y, c, a) => { const s = Math.sin(a), k = Math.cos(a), dx = x - c[0], dy = y - c[1]; return [c[0] + dx * k - dy * s, c[1] + dx * s + dy * k]; };
  return (x, y) => { const w = smooth((((x - W[0]) * bx + (y - W[1]) * by) / B + 2) / 26), p = rot(x, y, W, hr * w), r = rot(p[0], p[1], E, th); const e = bodyMove(E[0], 690), o = [e[0] - E[0], e[1] - 690]; return [r[0] + o[0], r[1] + o[1]]; };
}
function handMove(q) {""",1);a="sl = smooth((out - 125) / 70) * smooth((y - 575) / 130)";assert L.count(a)==1
L=L.replace(a,"sl = (!i && S.outfit === 'black' && RB.arm[0]?.T?.use === 'wave' && raised(0) ? 0 : 1) * smooth((out - 125) / 70) * smooth((y - 575) / 130)")
a="window.LAB = { live: liveApi,";assert L.count(a)==1;L=L.replace(a,"window.LAB = { bm: (x, y) => bodyMove(x, y), am: (x, y) => { const q = armsUp()[0]; return q ? handMove(q)(x, y) : [0, 0]; }, live: liveApi,")
open(HERE+'/lab.js','w').write(L)
