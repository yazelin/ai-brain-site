"""給亞澤看的對照圖：三個姿勢，左設定圖、右現在（先跑 s20.cjs s20h）"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
from PIL import Image,ImageDraw,ImageFont
P=os.path.expanduser('~/glitch-growth/studio/previews/格莉奇冬黑試版20-左設定圖右現在-1228.png');BG=(0x6e,0x78,0x96);C=1031
ft=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',30);w,o=900,[]
for n,t,y0,y1 in(('down','垂手',130,1180),('upL','舉左手',130,1180),('upB','舉兩手',130,1180)):
    W=Image.new('RGB',(w*2+20,y1-y0),(52,56,74))
    for i,(f,m) in enumerate(((f'look/std_{n}.png','設定圖'),(f'look/s20h/{n}.png','現在'))):
        b=Image.new('RGBA',(1560,1180),BG+(255,));b.alpha_composite(Image.open(f).convert('RGBA'));W.paste(b.crop((C-w//2,y0,C+w//2,y1)).convert('RGB'),(i*(w+20),0));ImageDraw.Draw(W).text((i*(w+20)+20,16),f'{t}・{m}',font=ft,fill='white')
    o.append(W)
H=Image.new('RGB',(o[0].width,sum(q.height+20 for q in o)-20),(52,56,74));y=0
for q in o: H.paste(q,(0,y));y+=q.height+20
H.save(P);print(P,H.size)
