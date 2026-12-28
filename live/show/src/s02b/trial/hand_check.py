import sys,cv2,numpy as np
S='/tmp/claude-1000/s/719614835176/scratchpad/look/m/';A=__import__('json').load(open('/tmp/claude-1000/s/719614835176/scratchpad/r5/lab/assets/assets.json'))['arm'];U=dict(idea='one',ok='okside',fluster='palms')
Y,X=np.mgrid[0:720,0:1450]
for o in sys.argv[2:]:
    r=[];worst=0
    for n in ['wave','peace','idea','present','thumb','ok','ganba','cheer','fluster','wipe','point','think','whisper','wait','pray','clap','talk']:
        a,b=(cv2.imread(f'{S}{o}_{v}/{n}.png',-1).astype(int) for v in (sys.argv[1],'off'));mv=bd=0;js=A[U.get(n,n)]
        near=np.zeros((720,1450),bool)
        for q in list(js.values()):
            W,T=np.float32(q['W']),np.float32(q['T']);near|=(np.hypot(X-W[0],Y-W[1])<215)&(((X-W[0])*(T-W)[0]+(Y-W[1])*(T-W)[1])/np.hypot(*(T-W))>-24)
        if n=='talk': near|=(Y<560)&(abs(X-1025)>95)
        for i in range(3):
            d=np.abs(a[720*i:720*i+720]-b[720*i:720*i+720]).max(2)>8;mv=max(mv,int(d.sum()));bd=max(bd,int((d&~near).sum()))
        r.append(f'{n} 手{mv}/身體{bd}');worst=max(worst,bd)
    print(o,sys.argv[1],'身體最多差',worst,'點｜','；'.join(r))
