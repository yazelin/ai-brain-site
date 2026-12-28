"""冬黑、冬白的站正全身：做給 .11 看的參考圖。
python3 winter20.py ref 截圖夾 → joint/refF_{black,fox}.png（現在的冬裝，縮到跟站正設定圖 sheetF_plain_c 同一個比例與位置，灰底）
截圖先用 SUITN=black CH=1900 HEAD=1 node check/still20.cjs 截圖夾/stblack "rest" 拍"""
import sys,cv2,numpy as np
R=__file__.rsplit('/',2)[0]+'/';S=1.063      # 站正設定圖 → 畫布：X=1031+(x-512)*S、Y=597+(y-411)*S
def sheetpos(im,flags=cv2.INTER_AREA):       # 畫布圖 → 站正設定圖的座標
    return cv2.warpAffine(im,np.float32([[1/S,0,512-1031/S],[0,1/S,411-597/S]]),(1024,1536),flags=flags,borderMode=cv2.BORDER_CONSTANT)
def on(im,bg=(175,170,166)): a=im[...,3:].astype(np.float32)/255;return (im[...,:3]*a+np.float32(bg)*(1-a)).clip(0,255).astype(np.uint8)
if __name__=='__main__' and sys.argv[1]=='ref':
    for o in('black','fox'):
        im=cv2.imread(f'{sys.argv[2]}/st{o}_rest.png',-1);cv2.imwrite(R+f'joint/refF_{o}.png',cv2.warpAffine(on(im),np.float32([[1/S,0,512-1031/S],[0,1/S,411-597/S]]),(1024,1536),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=(175,170,166)))
