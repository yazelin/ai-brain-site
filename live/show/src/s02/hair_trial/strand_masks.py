"""一張圖上有好幾束，挑出其中一束：用髮尾找最近的那塊；兩束碰在一起時用一條線分開。"""
import numpy as np
SPLIT = {'BL': lambda x, y: y > 455, 'L2': lambda x, y: y < 515, 'BR': lambda x, y: (y > 455) & (x < 890 + (y - 455) * .45) & ~((y < 575) & (x > 800 + (y - 455) * 1.0)), 'R2': lambda x, y: (y < 580) & (x > 800 + (y - 480) * 1.0),
         'L3': lambda x, y: x < 385, 'B2': lambda x, y: x > 0}
def pick(n, lab, tip):
    y, x = np.mgrid[0:1024, 0:1024]; ok = lab > 0
    if n in SPLIT: ok &= SPLIT[n](x, y)
    d = np.where(ok, (x - tip[0]) ** 2 + (y - tip[1]) ** 2, 1e12); i = np.unravel_index(d.argmin(), d.shape); return ok & (lab == lab[i])
