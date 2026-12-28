from PIL import Image,ImageDraw
import sys
S='/tmp/claude-1000/s/719614835176/scratchpad/look/'
k=int(sys.argv[1]);I=[int(x) for x in sys.argv[2].split(',')];R=len(sys.argv)>3
W=Image.new('RGB',(2400,1500));D=ImageDraw.Draw(W)
for j,i in enumerate(I):
    im=Image.open(S+f'b9{k}/new/{k*180+i:05d}.webp').convert('RGBA');b=Image.new('RGBA',im.size,(150,148,170,255));b.alpha_composite(im)
    W.paste(b.convert('RGB').point(lambda v:int((v/255)**.55*255)).crop((1085,500,1445,800) if R else (620,500,980,800)).resize((595,496),Image.LANCZOS),(j%4*600,j//4*500));D.text((j%4*600+5,j//4*500+5),str(i),fill='red')
W.save(S+'x.png')
