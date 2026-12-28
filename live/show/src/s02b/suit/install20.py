"""把做好的衣服裝進正式版試玩台：python3 install20.py [目的資料夾]
沒給資料夾就先裝到 work/rel（正式版的副本，拿來實測）；給 live/show/lab 的路徑才會動到正式版。
只帶 suit_* 素材。舊手臂的 wh_*、af*、ah* 都不帶；沒有做新身體的衣服照舊用整張姿勢圖。"""
import json,os,re,shutil,sys
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);LAB=os.path.abspath('../../../lab');SRC='work/lab'
OUT=os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else HERE+'/work/rel'
if OUT!=LAB: shutil.rmtree(OUT,ignore_errors=True);shutil.copytree(LAB,OUT,ignore=shutil.ignore_patterns('__pycache__'))
s=open(SRC+'/lab.js').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]);s=s.replace(a,b)
s,n=re.subn(r"const suitRig = \(\) => \{.*?\n","const suitRig = () => (SUIT() ? { s: S.outfit ? '_' + S.outfit : '' } : null);   // 有做新身體的衣服才會動手；其他衣服照舊用整張姿勢圖\n",s);assert n==1
s,n=re.subn(r"const wholeOf = \(k, use\) => .*?\n","const wholeOf = (k, use) => (k === 'R' && A.arm?.[use + 'R'] ? use + 'R' : A.arm?.[use]?.[k] ? use : null);   // 舊姿勢圖的手肘、手腕位置\n",s);assert n==1
s,n=re.subn(r"const armTex = \(k, use\) => .*?\n","const armTex = (k, use) => SUIT() && JOINT[k === 'R' ? 1 : 0].has(use);\n",s);assert n==1
rep("  if (!A.rig?.[S.outfit || 'plain'] && /^(wh_|a[fh][LR]_)/.test(n)) return false;   // 這套衣服還沒拆部件\n","")
rep("  if (A.rig?.[S.outfit || 'plain'] && ARMS[","  if (A.suit?.[S.outfit || 'plain'] && ARMS[")
rep("|wh_|a[fh][LR]_|pose_|mouth_)/.test(n) && A.img[worn]","|pose_|mouth_)/.test(n) && A.img[worn]");rep("/^(suit_|wh_|a[fh][LR]_|body|","/^(suit_|body|")
A=json.load(open(SRC+'/assets/assets.json'));O=json.load(open(LAB+'/assets/assets.json'))
for k in('img','at'): O[k]={n:v for n,v in O[k].items() if not n.startswith('suit_')}
new=[n for n in A['img'] if n.startswith('suit_')]
for n in new: O['img'][n]=A['img'][n];O['at'][n]=A['at'][n];shutil.copy2(f"{SRC}/assets/{A['img'][n]}",f"{OUT}/assets/{A['img'][n]}")
for f in os.listdir(OUT+'/assets'):
    if f.startswith('suit_') and f[:-5] not in A['img']: os.remove(f'{OUT}/assets/{f}')
O['suit']=A['suit'];O['arm']=A['arm'];O.pop('rig',None)
json.dump(O,open(OUT+'/assets/assets.json','w'),ensure_ascii=False,**({'indent':1} if open(LAB+'/assets/assets.json').read(3)[1:2]=='\n' else {}))
open(OUT+'/lab.js','w').write(s);print('裝到',OUT,'衣服',list(O['suit']),'素材',len(new),'張',sum(os.path.getsize(f"{OUT}/assets/{O['img'][n]}") for n in new)//1024,'KB','lab.js',len(s))
