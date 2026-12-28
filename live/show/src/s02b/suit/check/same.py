"""改共用程式以後，確認某套衣服的素材跟之前存的一模一樣（基準在 check/ref/，進版控）：python3 check/same.py black [save]"""
import os,sys,json,hashlib;os.chdir(os.path.dirname(os.path.abspath(__file__))+'/../work')
import cv2
o=sys.argv[1];A=json.load(open('lab/assets/assets.json'));f=f'../check/ref/{o}.json'
now={n:[hashlib.md5(cv2.imread('lab/assets/'+A['img'][n],-1).tobytes()).hexdigest(),A['at'][n]] for n in A['img'] if n.startswith('suit_') and (n.endswith('_'+o) or o=='black' and n.startswith('suit_h_'))}
if len(sys.argv)>2: json.dump({'img':now,'suit':A['suit'][o]},open(f,'w'));print('存好',o,len(now));sys.exit()
R=json.load(open(f));ref={(n[:-6] if n.startswith('suit_h_') and n.endswith('_black') else n):v for n,v in R['img'].items()}
bad=[n for n in ref if now.get(n)!=ref[n]]+[n for n in now if n not in ref];S=json.loads(json.dumps(A['suit'][o]));ks=[k for k in set(S)|set(R['suit']) if S.get(k)!=R['suit'].get(k)]
print(o,'張數',len(now),'不同的圖',bad or '沒有','不同的設定',ks or '沒有')
