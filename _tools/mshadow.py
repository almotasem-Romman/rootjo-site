"""Monitor shadow fix: keep only the stand-base part of shadow.png so no pale box shows between neck and base."""
import sys
import numpy as np
from PIL import Image

def fix(bd, fade=30):
    cut = np.array(Image.open(f'{bd}/laptop_lit.png').getchannel('A')) > 128
    s = Image.open(f'{bd}/shadow.png').convert('RGBA'); a = np.array(s.getchannel('A')).astype(np.float32)
    pad = (a.shape[1] - cut.shape[1]) // 2
    w = cut.sum(1); yb = np.where(w > 0)[0].max()
    bw = w[yb - 5:yb + 1].max()
    y = yb
    while y > 0 and w[y] >= 0.55 * bw: y -= 1
    base_top = y + 1 + pad
    f = np.ones(a.shape[0], np.float32)
    lo = max(0, base_top - fade)
    f[:lo] = 0; f[lo:base_top] = np.linspace(0, 1, base_top - lo)
    a *= f[:, None]
    s.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8))); s.save(f'{bd}/shadow.png')
    print(bd, 'base_top', base_top, 'pad', pad)

if __name__ == '__main__':
    for bd in sys.argv[1:]: fix(bd)
