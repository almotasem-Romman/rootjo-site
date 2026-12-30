"""Soft floor shadow from the bottom contour only (monitors, bundles): no pale box between neck, legs or devices. usage: floorshadow.py <build dir>..."""
import sys,numpy as np
from PIL import Image,ImageFilter
def fix(bd,band=.15):
    a=np.asarray(Image.open(bd+'/laptop_lit.png').getchannel('A'))>128;h,w=a.shape;P=220
    H,W=Image.open(bd+'/shadow.png').size[::-1];assert (H,W)==(h+2*P,w+2*P),(H,W,h,w)
    bot=np.where(a.any(0),h-1-a[::-1].argmax(0),-1);out=np.zeros((H,W),np.float32);k=h/1200
    for depth,blur,op in((10,5,.34),(26,16,.26),(60,38,.22)):
        m=np.zeros((H,W),np.float32)
        for x in np.where(bot>h*(1-band))[0]:
            y=bot[x]+P;m[int(y-6*k):int(y+depth*k),x+P+int(depth*k*.35)]=255
        g=Image.fromarray(m.astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur*k));out=1-(1-out)*(1-np.asarray(g,np.float32)/255*op)
    # nothing far above the contact line
    top=bot[bot>h*(1-band)].min()+P;f=np.clip((np.arange(H)-(top-70*k))/(50*k),0,1);out*=f[:,None]
    im=np.zeros((H,W,4),np.uint8);im[...,:3]=(22,36,66);im[...,3]=(out.clip(0,.55)*255).astype(np.uint8);Image.fromarray(im).save(bd+'/shadow.png');print(bd,out.max())
for b in sys.argv[1:]:fix(b)
