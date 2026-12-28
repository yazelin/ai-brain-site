# 袖子寬度、整體寬度跟設定圖比（設定圖縮放到帽子同寬）
import numpy as np,sys
from PIL import Image,ImageDraw
S='/tmp/claude-1000/s/719614835176/scratchpad/look/'
R='/home/ct/ai-brain-site-xmas/live/show/src/s02b/joint/'
d=Image.open(R+'sheet_black_a.png').convert('RGB').crop((60,120,745,940))
def dm(im): a=np.asarray(im).astype(int);return (a.max(2)-a.min(2)>14)|(a.max(2)<195)|(a.max(2)>236)
D=dm(d)
def f(k,i): return np.asarray(Image.open(S+f'b9{k}/new/{k*180+i:05d}.webp').convert('RGBA'))
c=f(5,5);M=c[...,3]>150
def ext(m,y): x=np.nonzero(m[y])[0];return x.min(),x.max()
k_=367/414
o=[]
for y in range(600,820,20):
    e=ext(M,y);yy=int(160+(y-565)/k_);g=ext(D,yy);o.append(f'{y}: {e[1]-e[0]} / 設定圖 {(g[1]-g[0])*k_:.0f}')
print(' | '.join(o))
def bg(a):
    im=Image.fromarray(a);b=Image.new('RGBA',im.size,(214,214,214,255));b.alpha_composite(im);return b.convert('RGB')
W=Image.new('RGB',(2400,1900),(214,214,214))
q=d.resize((int(d.width*k_),int(d.height*k_)),Image.LANCZOS);y0=565-int(160*k_);W.paste(q.crop((0,0,q.width,820-y0)).resize((int(q.width*1.75),int((820-y0)*1.75)),Image.LANCZOS),(100,0))
W.paste(bg(c).crop((724,y0,1344,820)).resize((int(620*1.75),int((820-y0)*1.75)),Image.LANCZOS),(1250,0))
h=int((820-y0)*1.75)+10
for j,(k,i) in enumerate(((0,13),(0,17),(0,60),(5,45))): W.paste(bg(f(k,i)).crop((620,240,1450,820)).resize((598,418),Image.LANCZOS),(j*600,h))
u=Image.open(R+'sheetR_black_c.png').convert('RGB').crop((740,100,1500,850));W.paste(u.resize((1000,int(1000*750/760)),Image.LANCZOS).crop((0,0,1000,770)),(100,1130));q=bg(f(3,60)).crop((640,330,1428,820));W.paste(q.resize((1100,684),Image.LANCZOS),(1250,1150))
W.save(S+'x.png')
