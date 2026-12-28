"""路徑：圖源在上一層 s02b，產物都在 work/（不進版控）"""
import os,cv2
HERE=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(HERE)+'/';W=HERE+'/work/'
def has(p): return os.path.exists(p) or os.path.exists(p[:-4]+'.webp')
def rd(p): return cv2.imread(p if os.path.exists(p) else p[:-4]+'.webp')      # 本機有 PNG 原圖就用原圖，沒有就用版控裡的 WebP
