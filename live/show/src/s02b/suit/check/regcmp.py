import json,cv2,sys,numpy as np
T=sys.argv[1]+'/'
for w in 'plain xmas snow cloud anchor reporter'.split():
    try:a=json.load(open(T+f'old/{w}.json'));b=json.load(open(T+f'new/{w}.json'))
    except Exception as e:print(w,'缺',e);continue
    df=[]
    for x,y in zip(a,b):
        if x[1]!=y[1]:
            p=cv2.imread(T+f'old/{w}-{x[0]}.png',-1).astype(int);q=cv2.imread(T+f'new/{w}-{x[0]}.png',-1).astype(int);d=np.abs(p-q).max(-1);yy,xx=np.where(d>8);df.append((x[0],int((d>8).sum()),int(d.max()),[int(xx.min())*4+560,int(yy.min())*4,int(xx.max())*4+560,int(yy.max())*4] if len(xx) else None))
    print(w.ljust(9),'一樣',sum(x[1]==y[1] for x,y in zip(a,b)),'/',len(a),'不同',df[:6],'新錯',[y[0] for y in b if y[3]],'舊錯',[y[0] for y in a if y[3]])
