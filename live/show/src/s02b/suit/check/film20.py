"""試版 20 影片：開頭 左設定圖、右現在（同一組動作）；後面八段 左全身、右兩隻手放大"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import glob,json,os,subprocess,sys
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
P=os.path.expanduser('~/glitch-growth/studio/previews/');OUT=P+'格莉奇身體試版20-照設定圖-1228.mp4';BG=(0x6e,0x78,0x96)
ft=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',34)
LAN=Image.LANCZOS;C=1031;X0,X1=C-524,C+525          # 她在正中間
def full(im): return im.crop((X0,0,X1,1180)).resize((960,1080),LAN)
STD={}
def std(n):
    if n not in STD:
        a=Image.open(f'look/std_{n}.png').convert('RGBA');b=Image.new('RGBA',(1560,1180),BG+(255,));b.alpha_composite(a);STD[n]=full(b.convert('RGB'))
    return STD[n]
def text(W,x,y,t):
    d=ImageDraw.Draw(W);d.text((x,y),t,font=ft,fill='white',stroke_width=3,stroke_fill=(40,40,60))
def frame(j):
    k,i,t,st=j;im=Image.open(f'look/r20/{k}/{i:03d}.jpg').convert('RGB');W=Image.new('RGB',(1920,1080),BG)
    if k==8: W.paste(std(st),(0,0));W.paste(full(im),(960,0));text(W,28,20,'設定圖');text(W,988,20,'現在')
    else:
        W.paste(full(im),(0,0))
        d=ImageDraw.Draw(W);d.rectangle((960,0,1920,1080),fill=(52,56,74));text(W,28,20,t)
        for n,(x,m) in enumerate(((626,'放大：左邊這隻手'),(2*C-626-312,'放大：右邊這隻手'))):      # 兩塊各自加框、中間留空，不會看成一件衣服
            a=976+476*n;W.paste(im.crop((x,415,x+312,1127)).resize((448,1022),LAN),(a,42));d.rectangle((a-2,40,a+449,1065),outline=(190,198,220),width=2);d.text((a+4,4),m,font=ImageFont.truetype(ft.path,24),fill='white')
    return W.tobytes()
if __name__=='__main__':
    L=json.load(open('look/r20/8.json'));pick=lambda l:'upB' if min(l[0]['w'],l[1]['w'])>.5 else 'upL' if l[0]['w']>.5 else 'upR' if l[1]['w']>.5 else 'down'
    J=[(8,i,'',pick(L[i])) for i in range(330)]
    for k,t,n in ((0,'揮手',178),(3,'歡呼',178),(2,'加油 → 比耶',178),(4,'手足無措 → 比讚',178),(1,'說話',128),(6,'靈機一動 → OK',178),(5,'左右張望',150),(7,'開心搖擺',150)): J+=[(k,i,t,'') for i in range(n)]
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-pix_fmt','yuv420p','-crf','15','-preset','fast','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
    with Pool(8) as q:
        for b in q.imap(frame,J,8): p.stdin.write(b)
    p.stdin.close();p.wait();print(OUT,len(J)/30,'秒',os.path.getsize(OUT)//1048576,'MB')
