"""Turns recorded simulator moments into clean viewer-side pictures for the demo video. Same hand, pen and kiosk picture as in the run; only the viewpoint differs from the device camera."""
import numpy as np,cv2; from PIL import Image,ImageDraw,ImageFont; from camsim import *; from pen import draw_hand_pen
F='/usr/share/fonts/opentype/noto/'; INK=(24,28,34); PAPER=(247,246,242); WARM=(214,84,34); OKC=(20,120,96); GREY=(112,116,122)
def font(sz,b=False,_c={}):
    k=(sz,b)
    if k not in _c: _c[k]=ImageFont.truetype(F+('NotoSansCJK-Bold.ttc' if b else 'NotoSansCJK-Regular.ttc'),sz,index=1)
    return _c[k]
class Viewer:
    def __init__(s,size=(620,860),pos=(-70,-30,-640),look=(4,6,0),fov=50,skin=1):
        s.sc=Scene(Camera(pos,look,fov=fov,size=size),1,ambient=.75,glare=0,noise=0,blur=0,skin=skin,wall=214); s.sc.bg[:]=np.uint8(PAPER[::-1]); s.sc.bg=np.clip(s.sc.bg/.85,0,255).astype(np.uint8); s.c={}
    def bg(s,im,key):
        if key not in s.c:
            if len(s.c)>6: s.c.clear()
            s.c[key]=s.sc.bg_frame(im)
        return s.c[key]
    def frame(s,view,away,tip,pitch,yaw):
        im,key,mix=view; b=s.bg(im,key)
        if mix is not None: b=cv2.addWeighted(s.bg(mix[0],mix[1]),1-mix[2],b,mix[2],0)
        o=b.copy() if away else draw_hand_pen(s.sc,b,scr2mm(tip),pitch=pitch,yaw=yaw); w=b[4,4].astype(int); o[(np.abs(o.astype(np.int16)-w)<=2).all(2)]=PAPER[::-1]; return o      # plain wall becomes the page colour
def pil(bgr): return Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
def text(d,xy,t,sz,col=INK,b=False,anchor='la',maxw=None):
    f=font(sz,b); L=[t]
    if maxw:
        L=[]; cur=''
        for w in t.split(' '):
            if d.textlength((cur+' '+w).strip(),font=f)>maxw and cur: L.append(cur); cur=w
            else: cur=(cur+' '+w).strip()
        L.append(cur)
    x,y=xy
    for l in L: d.text((x,y),l,font=f,fill=col,anchor=anchor); y+=int(sz*1.4)
    return y
