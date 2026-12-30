"""Builds the demo video from recorded simulator moments. Real-time playback except two scenes that wait for the voice, as they say on screen, no faces, no names. Device lines come from the recording itself.
python3 video.py REC.pkl[,REC2.pkl] OUT.mp4 [--still SECONDS OUT.png] [--list]"""
import re,sys,pickle,wave,os,subprocess,hashlib
from shot import *
import json
W,H,FPS,SR=1920,1080,25,24000; HERE=os.path.dirname(os.path.abspath(__file__)); VO=HERE+'/../demo/voice/'; RES=json.load(open(HERE+'/../proposal/results.json')); SMALL='연습용 키오스크를 쓴 컴퓨터 시뮬레이션입니다. 실제 기기 시험은 다음 단계입니다.  |  Simulation on a practice kiosk. Real tests come next.'
def wav(p): w=wave.open(p); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)
def dev_file(t): return VO+'D_'+hashlib.md5(t.encode()).hexdigest()[:8]+'.wav'
class Film:
    def __init__(s): s.sc=[]; s.au=[]; s.t=0.
    def add(s,dur,draw,audio=()):
        """draw(u) -> PIL picture for the time u seconds into the scene; audio: (start, file)."""
        s.sc.append((s.t,dur,draw)); s.au+=[(s.t+a,f) for a,f in audio]; s.t+=dur
    def at(s,t):
        for a,d,f in s.sc:
            if a<=t<a+d: return f(t-a)
        return Image.new('RGB',(W,H),PAPER)
    def sound(s):
        x=np.zeros(int((s.t+.5)*SR),np.float32)
        D=sorted(a for a,f in s.au if '/D_' in f)                                    # the device stops its old line when it starts a new one
        for a,f in s.au:
            q=wav(f); i=int(a*SR); nx=next((b for b in D if b>a+.01),1e9) if '/D_' in f else 1e9; k=min(len(q),len(x)-i,int((nx-a)*SR)); q=q[:k].copy(); m=min(600,k)
            if k<len(wav(f)): q[-m:]*=np.linspace(1,0,m)
            x[i:i+k]+=q
        return np.clip(x,-32000,32000).astype(np.int16)
def base():
    im=Image.new('RGB',(W,H),PAPER); d=ImageDraw.Draw(im); text(d,(60,H-54),SMALL,28,GREY); return im,d
class Clip:
    quiet=False
    def __init__(s,c,V): s.c=c; s.r=c['rec']; s.V=V; s.t0=s.r[0][0]; s.memo=(None,None)
    def pic(s,t):
        i=int(np.clip(round((t-s.t0)/.04),0,len(s.r)-1))
        if s.memo[0]!=i: q=s.r[i]; s.memo=(i,s.V.frame(q[1],q[2],q[3],q[4],q[5]))
        return s.memo[1]
    def said(s,t,hold=2.6):
        q=[o for o in s.c['out'] if o['text'] and o['t']<=t<=o['t']+hold and o['kind'] in SAY and not(s.quiet and o['kind']=='target')]; return q[-1]['text'] if q else None
    def lines(s,a,b): return [(o['t']-a,dev_file(o['text'])) for o in s.c['out'] if o['text'] and a<=o['t']<b and o['kind'] in SAY]
SAY=('target','move','arm','stop','ask','rest','touch','info')
EN={'화면이 바뀌어서 안 눌렀어요':'The screen changed. I did not press.','화면이 바뀌었어요':'The screen changed.','여기예요. 꾹 쥐어 주세요':'Here. Squeeze.','화면을 터치해 주세요':'Button: Touch the screen','아이스 아메리카노':'Iced Americano','아이스 디카페인 아메리카노':'Iced decaf Americano','거절':'Decline','라지':'Large','펜을 화면 밖으로 빼 주세요':'Please lift the pen off the screen.'}
def en(t):
    if t in EN: return EN[t]
    if t.startswith(('위','아래','왼쪽','오른쪽')):
        o=[]
        for q in t.split(', '): w,n=q.split(' ',1); v=float((re.search(r'\d+',n) or [0])[0])+(.5 if '반' in n else 0); o.append({'위':'up','아래':'down','왼쪽':'left','오른쪽':'right'}[w]+f' {v:g} cm')
        return ', '.join(o)
    return ''
def bubble(d,x,y,w,t,col=INK):
    e=en(t); f=font(38,True); n=1 if d.textlength(t,font=f)<w-70 else 2; h=54*n+(44 if e else 0)+44
    d.rounded_rectangle((x,y,x+w,y+h),22,fill=(255,255,255),outline=col,width=4); q=text(d,(x+34,y+20),t,38,col,True,maxw=w-68)
    if e: text(d,(x+34,q+2),e,27,GREY)
    return h
def head(d,ko,eng,x=80,y=110,w=880,sz=62): q=text(d,(x,y),ko,sz,INK,True,maxw=w); return text(d,(x,q+10),eng,32,GREY,maxw=w)
def load(p): return [c for q in p.split(',') for c in pickle.load(open(q,'rb'))]
def build(R):
    READ=pickle.load(open(HERE+'/../demo/rec_read.pkl','rb'))
    n=lambda k:VO+f'N{k}.wav'; L=lambda k:len(wav(n(k)))/SR; F=Film(); big=Viewer(size=(860,1010),pos=(-60,-10,-585),look=(2,8,0),fov=50); sm=Viewer(size=(720,850),pos=(-60,-10,-600),look=(2,6,0),fov=49)
    get=lambda kd,m,why=None:next(c for c in R if c['spec'].split(':')[0]==kd and c['mode']==m and (why is None or c['spec'].endswith(why)))
    off,on=get('promo','nolive'),get('promo','full'); fire=off['fire']; assert off['press'] and off['press'][0]['gt']=='other:promo' and not on['press'],'the captions would be false for this recording';
    stop=next(o for o in on['out'] if o['kind']=='stop'); A=Clip(off,big)
    def side(clip,t,ko,eng,say=True):
        im,d=base(); im.paste(pil(clip.pic(t)),(W-860-40,10)); y=head(d,ko,eng); q=clip.said(t) if say else None
        if q: stop='안 눌' in q; bubble(d,80,max(y+60,470),860,q,WARM if stop else OKC)
        return im,d
    # 1. the moment everybody knows, 2. what it means without sight
    a0=fire-2.0; F.add(4.6,lambda u:side(A,min(a0+u,fire+.02),'누르려는 순간, 화면이 바뀐 적 있으시죠?','Has the screen ever changed just as you pressed?',False)[0],[(.3,n(1))])
    def s2(u):
        im,d=side(A,fire+.02 if u<3.2 else fire+1.2,'보이는 사람은 짜증 한 번.','If you can see, it is one annoyed tap.',False)
        if u>3.2: head(d,'보이지 않는 손님은, 무엇이 눌렸는지 모릅니다.','If you cannot see, nothing tells you what you pressed.',y=430); d.rounded_rectangle((1168,888,1418,990),26,outline=WARM,width=9); q=text(d,(80,800),'장바구니에 쿠키가 담겼습니다.',42,WARM,True); text(d,(80,q+4),'A cookie went into the basket.',28,GREY)
        return im
    F.add(L(2)+.6,s2,[(.2,n(2))])
    # 3. what it reads (the real output of the text reader on this picture), then guided, sliding, nothing pressed
    Q0=READ; rows=sorted(Q0['lines'],key=lambda l:(round(l[2][1]/60),l[2][0])); n0=len(rows)
    def s3a(u):
        k=int(np.clip((u-.5)/(L(3)*.6)*n0,0,n0)); im=Q0['im'].copy()
        for _,_,b in rows[:k]: cv2.rectangle(im,(int(b[0])-9,int(b[1])-7),(int(b[2])+9,int(b[3])+7),OKC[::-1],5)
        o,d=base(); o.paste(pil(big.frame((im,('read',k),None),True,None,60,30)),(W-860-40,10)); y=head(d,'읽어 주고, 손을 안내합니다.','It reads the screen and guides the hand.')
        c=rows[max(0,k-9):k]
        for i,(t,_,_) in enumerate(c): text(d,(84,360+i*50),t,33,INK if i==len(c)-1 else GREY,i==len(c)-1)
        text(d,(84,860),f'가상 카메라 사진에서 읽은 글자 {k}줄  |  Lines read from the simulated camera: {k}',26,OKC,True); return o
    F.add(L(3)+.4,s3a,[(.2,n(3))])
    def waits(ln,a,end):
        """The picture waits while a line is still being spoken. Returns extra time, audio, and scene time -> recording time."""
        hold=[]; ex=0.; au=[]
        for i,(t,f) in enumerate(ln):
            nx=ln[i+1][0] if i+1<len(ln) else end; w=max(0.,(len(wav(f))/SR if os.path.exists(f) else 1.5)+.12-(nx-t)); au.append((t-a+ex,f)); hold.append((t+.3+ex-a,w)); ex+=w
        return ex,au,lambda u:a+u-sum(float(np.clip(u-h,0,w)) for h,w in hold)
    SLIDE='누르지 않도록 설계했습니다. 실제 유리 시험은 1주차 첫 일입니다.  |  Designed not to press. Real glass is the first test of week 1.'; WAIT='말하는 동안 화면을 잠깐 멈췄습니다.  |  The picture waits while the voice speaks.'
    C0=Clip(get('clean','full','#3'),big); g=C0.c; mv=g['out'][0]['t']; end=g['fire']-.02
    ex,au,warp=waits([(o['t'],dev_file(o['text'])) for o in g['out'] if o['text'] and mv<=o['t']<end and o['kind'] in SAY],mv-.05,end)
    def s3(u): im,d=side(C0,warp(u),'미끄러질 뿐, 아직 누르지 않습니다.','The tip slides. It has not pressed anything yet.'); text(d,(80,820),SLIDE.split('  |  ')[0],27,INK); text(d,(80,858),SLIDE.split('  |  ')[1],24,GREY); text(d,(80,930),WAIT.split('  |  ')[0],24,GREY); text(d,(80,962),WAIT.split('  |  ')[1],22,GREY); return im
    F.add(end-mv+.05+ex,s3,au)
    # 4. the same moment twice
    P,Q=Clip(off,sm),Clip(on,sm); t0=max(P.t0,fire-2.0)
    def s4(t,done=False):
        im,d=base(); xs=(170,1030)
        for x,c,ko,eng,col in ((xs[0],P,'확인 끔','Second look OFF',GREY),(xs[1],Q,'확인 켬','Second look ON',OKC)):
            im.paste(pil(c.pic(t)),(x,150)); text(d,(x+360,30),ko,46,col,True,'ma'); text(d,(x+360,94),eng,26,GREY,anchor='ma')
        if t>fire+.35:
            d.rounded_rectangle((xs[0]+40,770,xs[0]+680,900),20,fill=WARM); text(d,(xs[0]+360,786),'광고가 눌렸습니다',42,(255,255,255),True,'ma'); text(d,(xs[0]+360,846),'The advert was pressed',27,(255,255,255),anchor='ma')
            bubble(d,xs[1]+10,770,700,stop['text'],OKC)
        return im
    F.add(L(4)+.4,lambda u:s4(t0),[(.2,n(4))])
    e4=fire+1.4
    F.add(e4-t0,lambda u:s4(t0+u),[(o['t']-t0,dev_file(o['text'])) for o in on['out'] if t0<=o['t']<fire and o['kind'] in('arm',)]+[(stop['t']-t0,dev_file(stop['text']))]); F.add(1.0,lambda u:s4(e4))
    # the same moment again, slowly and close to the pen tips
    zv=Viewer(size=(840,640),pos=(10,28,-330),look=(33,8,0),fov=32); pt=off['press'][0]['t']; SL=.2; z0,z1=fire-.42,fire+.07; zm={}
    def near(c,t):
        q=c['rec'][int(np.clip(round((t-c['rec'][0][0])/.04),0,len(c['rec'])-1))]; k=(id(c),q[0])
        if k not in zm:
            im,key,mix=q[1]; b=zv.bg(im,key)
            if mix is not None: b=cv2.addWeighted(zv.bg(mix[0],mix[1]),1-mix[2],b,mix[2],0)
            zm.clear() if len(zm)>4 else None; zm[k]=(b if q[2] else draw_hand_pen(zv.sc,b,scr2mm(q[3]),pitch=q[4],yaw=q[5]),zv.sc.cam.project(scr2mm(q[3]))[0])
        return zm[k]
    def s4b(u):
        t=min(z0+u*SL,z1); im,d=base(); text(d,(W//2,36),'느리게 다시 보기',52,INK,True,'ma'); text(d,(W//2,108),'Slow replay, 5 times slower',28,GREY,anchor='ma')
        for x,c,ko,eng,col,on_ in ((80,off,'확인 끔','Second look OFF',GREY,t>=pt),(1000,on,'확인 켬','Second look ON',OKC,t>=stop['t']-.045)):
            f,tip=near(c,t); im.paste(pil(f),(x,240)); text(d,(x+420,164),f'{ko}  {eng}',32,col,True,'ma'); X,Y=x+tip[0],240+tip[1]
            if on_ and c is off: rr=26+min(60,(t-pt)*700); d.ellipse((X-rr,Y-rr,X+rr,Y+rr),outline=WARM,width=8); d.rounded_rectangle((x+120,900,x+720,990),18,fill=WARM); text(d,(x+420,918),'눌렀습니다.  It pressed.',36,(255,255,255),True,'ma')
            if on_ and c is on: d.rounded_rectangle((x+120,900,x+720,990),18,fill=OKC); text(d,(x+420,918),'안 눌렀습니다.  It did not press.',36,(255,255,255),True,'ma')
        return im
    F.add((z1-z0)/SL+1.6,s4b,[(.1,n(9))])
    # 5. three more tricks, then nothing changes
    T=dict(price=('가격이 바뀜','Trick 1: the price changes'),soldout=('품절로 바뀜','Trick 2: sold out'),swap=('자리가 바뀜','Trick 3: two drinks swap places')); K=[k for k in ('price','soldout','swap','notice','timeout') if any(c['spec'].startswith(k) for c in R)]; T.update(notice=('안내창이 뜸','A notice appears'),timeout=('시간 초과 창이 뜸','A time-out window appears')); f5=True
    for j,k in enumerate(K[:3]):
        c=get(k,'full',':11' if k=='swap' else None); st=next((o for o in c['out'] if o['kind']=='stop'),None); assert st and not [q for q in c['press'] if q['t']<c['fire']+3],('this trick was not stopped, choose another',k); Z=Clip(c,big); Z.quiet=True; a=c['fire']-(.68 if j else L(5)+.35); ko,eng=T[k]; eng=f'Trick {j+1}: '+eng.split(': ')[-1]
        F.add(st['t']-a+(1.5+L(6)+.3 if k=='swap' else 3.3),lambda u,Z=Z,a=a,ko=ko,eng=eng,j=j:side(Z,min(a+u,Z.c['fire']+1.3),f'{j+1}. {ko}',eng)[0],([(.1,n(5))] if j==0 else [])+[(st['t']-a,dev_file(st['text']))]+([(st['t']-a+1.6,n(6))] if k=='swap' else []))
    # 6. the last trick goes on: it looks for the drink again and presses the right one
    c=get('swap','full',':11'); Y=Clip(c,big); st=next(o for o in c['out'] if o['kind']=='stop'); pr=c['press'][0]; assert pr['gt']==pr['planned'] and pr['judge']=='ok'
    a=st['t']+1.4; end=pr['t']+.9; ex,au,warp2=waits([(o['t'],dev_file(o['text'])) for o in c['out'] if o['text'] and a<=o['t']<pr['t'] and o['kind'] in SAY],a,end)
    def s6(u):
        t=warp2(u); im,d=side(Y,t,'바뀐 자리를 다시 찾아서,','It looks for the drink again,',t<pr['t']+.1)
        if t>pr['t']+.1: head(d,'맞는 음료를 누릅니다.','and presses the right one.',y=330,sz=72)
        else: text(d,(80,930),WAIT.split('  |  ')[0],24,GREY); text(d,(80,962),WAIT.split('  |  ')[1],22,GREY)
        return im
    q=end-a+ex; F.add(q+1.6,s6,au)
    # 7. drawing: the cable comes out
    def s7(u):
        im,d=base(); head(d,'인터넷 없이, 그 자리에서 끝나야 합니다.','It must decide on the spot, without the internet.',x=W//2-560,w=1200,y=110); x,y=560,480; d.rounded_rectangle((x,y,x+520,y+260),26,fill=(255,255,255),outline=INK,width=6); text(d,(x+260,y+66),'짚어봄',58,INK,True,'ma'); text(d,(x+260,y+150),'Pi 5 + DX-M1M',34,GREY,anchor='ma'); d.ellipse((x+34,y+34,x+58,y+58),fill=OKC)
        p=float(np.clip((u-1.6)/.7,0,1)); p=p*p*(3-2*p); q=x+520+p*230; d.rectangle((x+514,y+104,x+530,y+156),fill=INK); d.rounded_rectangle((q+4,y+98,q+84,y+162),10,fill=WARM); d.line((q+84,y+130,W,y+130+int(p*60)),fill=WARM,width=12); text(d,(W//2,850),'설명 그림입니다. 아직 실제 보드에서 돌리지 않았습니다.  |  Illustration. It has not run on the real board yet.',26,GREY,anchor='ma'); return im
    F.add(L(7)+.8,s7,[(.3,n(7))])
    def s8(u): im,d=base(); text(d,(W//2,230),'짚어봄',150,INK,True,'ma'); text(d,(W//2,450),'두 번 보고, 한 번 누른다.',58,WARM,True,'ma'); text(d,(W//2,545),'LookTwice.  Look twice, press once.',38,GREY,anchor='ma'); text(d,(W//2,700),f'처음 보는 키오스크 12종에서는 주문 {RES["orders_n"]}건 중 {RES["orders_ok"]}건을 맞게 끝냈습니다. 목표는 82건이었습니다.',34,INK,True,'ma'); text(d,(W//2,752),f'On 12 kiosks it had never seen, it finished {RES["orders_ok"]} of {RES["orders_n"]} orders correctly. The target was 82.',26,GREY,anchor='ma'); text(d,(W//2,850),'누르는 바로 그 순간의 변화는 막지 못합니다. 그래서 마지막에 장바구니를 다시 확인합니다.',30,INK,anchor='ma'); text(d,(W//2,896),'A change at the very instant of the press gets through. So the device checks the basket again at the end.',25,GREY,anchor='ma'); return im
    F.add(L(8)+4.6,s8,[(.5,n(8))]); return F
if __name__=='__main__':
    R=load(sys.argv[1]); need=sorted({o['text'] for c in R for o in c['out'] if o['text'] and o['kind'] in SAY})
    if '--list' in sys.argv: print('\n'.join(('have ' if os.path.exists(dev_file(t)) else 'need ')+os.path.basename(dev_file(t))+' '+t for t in need)); sys.exit()
    F=build(R); print('length',round(F.t,1),'s; scenes',[round(a,1) for a,_,_ in F.sc])
    if '--still' in sys.argv:
        i=sys.argv.index('--still')
        for t in sys.argv[i+1].split(','): F.at(float(t)).save(f'{sys.argv[i+2]}_{t}.png')
        sys.exit()
    miss=[f for _,f in F.au if not os.path.exists(f)]; assert not miss,miss
    x=F.sound(); w=wave.open('/tmp/v.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes()); w.close()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','/tmp/v.wav','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',sys.argv[2]],stdin=subprocess.PIPE)
    for i in range(int(F.t*FPS)): p.stdin.write(np.asarray(F.at(i/FPS)).tobytes())
    p.stdin.close(); p.wait(); print('written',sys.argv[2])
