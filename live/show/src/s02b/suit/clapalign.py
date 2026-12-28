"""拍手設定圖對齊到舉手設定圖（同一件衣服）：回傳 2x3 矩陣，拍手圖座標 → 設定圖座標（V 尖端 409,316 那件）"""
import cv2,numpy as np
from paths import *
def align(n,base='sheetR_black_c',side=0,verbose=False):   # side：0 左件、1 右件
    B=cv2.cvtColor(rd(R+f'joint/{base}.png'),6);I=cv2.cvtColor(rd(R+f'joint/{n}.png'),6);f=cv2.SIFT_create(6000,contrastThreshold=.02);cl=cv2.createCLAHE(3.,(8,8));bx=((150,700),(690,1536))[side]
    mk=lambda q,a,b:(lambda m:(m.__setitem__((slice(None),slice(a,b)),255),m)[1])(np.zeros(q.shape,np.uint8))
    k1,d1=f.detectAndCompute(cl.apply(I),mk(I,*((0,768),(768,1536))[side]));k2,d2=f.detectAndCompute(cl.apply(B),mk(B,*((0,768),(768,1536))[side]));m=[a for a,b in cv2.BFMatcher().knnMatch(d1,d2,k=2) if a.distance<.75*b.distance]
    p=np.float32([k1[a.queryIdx].pt for a in m]);q=np.float32([k2[a.trainIdx].pt for a in m]);M,inl=cv2.estimateAffinePartial2D(p,q,method=cv2.RANSAC,ransacReprojThreshold=2.5,maxIters=8000);inl=inl.ravel()>0;e=np.hypot(*((p@M[:,:2].T+M[:,2])-q)[inl].T)
    if verbose: print(n,'對上',int(inl.sum()),'/',len(m),'誤差中位 %.2f'%np.median(e),'比例 %.4f 轉 %.2f度 移 %.1f,%.1f'%(np.hypot(M[0,0],M[1,0]),np.degrees(np.arctan2(M[1,0],M[0,0])),M[0,2],M[1,2]))
    return M
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]: align(n,verbose=True)
