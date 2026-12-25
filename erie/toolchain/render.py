"""Erie short: usage  render.py still t1,t2,.. | part START END OUT | audio OUT"""
import sys,os,math,subprocess,numpy as np,cv2,soundfile as sf
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__)); W_,H_=1080,1920; FPS=30
V,SR=sf.read(H+"/voice.wav"); TAIL=1.4; DUR=len(V)/SR+TAIL; N=int(DUR*FPS)
S=[0,6.0,11.6,17.4,23.7,29.3,38.5,45.1,53.6]; E=[5.7,11.3,17.1,23.4,29.0,38.3,44.9,53.4,56.5]
CAP=[["Shhh… come closer.","Want to hear how to","catch a missile…","in space?"],
["I'm Erie,","your cruiser girl.","Tonight's bedtime story","is missile defense."],
["In 1944,","Project Nike began,","to stop fast new jets."],
["By the seventies,","the Spartan interceptor","carried a five megaton","nuclear warhead."],
["Then came a quieter idea.","No explosion needed.","Just… bump."],
["My radar finds the target.","My SM-3 climbs to space,","and a little kill vehicle","steers right into it."],
["In January 2002,","a cruiser did it","from the sea,","for the very first time."],
["By April 2007:","eight hits in ten tries.","Not perfect,","but pretty good, hm?"],
["Sleep tight, Captain.","I'll keep watch."]]
SPOKEN={"In 1944,":26,"In January 2002,":27,"By April 2007:":28,"My SM-3 climbs to space,":28}
# ---- audio envelope, mouth, captions
hop=SR/FPS
env=np.array([np.sqrt(np.mean(V[int(i*hop):int((i+1)*hop)]**2)+1e-12) if (i+1)*hop<len(V) else 0 for i in range(N)])
ref=np.percentile(env[env>.004],80); lev=np.convolve(env/ref,[.25,.5,.25],'same')
def mouth(i):
    i=(i//2)*2  # hold two frames, like hand-drawn animation
    x=lev[min(i,N-1)]; return 0 if x<.22 else 1 if x<.75 else 2
CUES=[]
for s,e,c in zip(S,E,CAP):
    a,b=int(s*FPS),int(e*FPS); v=np.cumsum((lev[a:b]>.15).astype(float)+1e-3); v/=v[-1]
    n=np.cumsum([0]+[SPOKEN.get(x,len(x)) for x in c]); n=n/n[-1]
    t=[a+int(np.searchsorted(v,q)) for q in n]; t[0]=a; t[-1]=b+6
    CUES+=[(t[k]/FPS,t[k+1]/FPS,x) for k,x in enumerate(c)]
def cue(word): return next(a for a,b,x in CUES if word in x)
# ---- face sprites
IMG=[cv2.imread(f"{H}/art/{n}.png")[:,:,:3] for n in("base","half","open")]
FX,FY=480,1100
def eyewarp(im,x0,x1,xc,lash_c,lash_l,lash_r,c):
    """slide upper lash toward the lower lid; c=1 closed, negative = wide"""
    out=im.copy(); top,bot=88,196
    xs=np.arange(x0-14,x1+14)
    for x in xs:
        u=(x-xc)/((xc-x0) if x<xc else (x1-xc)); u_=min(abs(u),1.0)
        side=lash_l if x<xc else lash_r
        lc=lash_c+(side-lash_c)*u_**2
        tgt=176-9*u_**2
        fall=1.0 if x0<=x<=x1 else max(0,1-(x0-x if x<x0 else x-x1)/14)
        sh=c*(tgt-lc)*fall
        th=11
        dy=np.arange(top,bot,dtype=np.float32)
        lo=lc+th; 
        src=np.interp(dy,[top,lc-th+sh,lo+sh,bot],[top,lc-th,lo,bot])
        if c>.95 and fall>.6 and u_<.97: src=np.where(dy>lo+sh,np.maximum(src,bot+1),src)
        mx=np.full((len(dy),1),x+FX,np.float32); my=(src+FY).astype(np.float32).reshape(-1,1)
        out[FY+top:FY+bot,x+FX]=cv2.remap(im,mx,my,cv2.INTER_LINEAR)[:,0]
    return out
def closed(im,x0,x1,xc,lash_c,lash_l,lash_r,flip):
    out=im.copy(); ss=4; X0,X1,Y0,Y1=x0-16,x1+16,84,206
    reg=im[FY+Y0:FY+Y1,FX+X0:FX+X1].astype(np.float32); h,w=reg.shape[:2]
    m=np.zeros((h,w),np.float32); pts=[]
    for x in range(x0-6,x1+7):
        u=(x-xc)/((xc-x0) if x<xc else (x1-xc)); u_=min(abs(u),1.05); pts.append((x-X0,int(lash_c+((lash_l if x<xc else lash_r)-lash_c)*u_**2-15)-Y0))
    low=[(x-X0,int(196-34*min(1.05,abs((x-xc)/((xc-x0) if x<xc else (x1-xc))))**4)-Y0) for x in range(x0-6,x1+7)]
    cv2.fillPoly(m,[np.array(pts+low[::-1],np.int32)],1.0); m=cv2.GaussianBlur(m,(0,0),1.5)[...,None]
    sk=np.median(IMG[0][FY+196:FY+214,FX+226:FX+262].reshape(-1,3),0).astype(np.float32).reshape(1,1,3)
    reg=reg*(1-m)+sk*m
    line=np.zeros((h*ss,w*ss),np.uint8); cv_=lambda q,off:[int((q-X0)*ss),int(off*ss)]
    up=[];dn=[]
    for x in range(x0+4,x1-3):
        u=(x-xc)/((xc-x0) if x<xc else (x1-xc)); yy=172-12*u*u-Y0+6; th=6.5*(1-abs(u)**3)+1.6
        up.append(cv_(x,yy-th*.5)); dn.append(cv_(x,yy+th*.5))
    cv2.fillPoly(line,[np.array(up+dn[::-1],np.int32)],255)
    o=-1 if flip else 1; ex=(x1-6) if o>0 else (x0+6)
    for a,b,c_ in((0,12,-7),(-9,6,-10),(-20,1,-10)):
        bx=ex+o*a; u=(bx-xc)/((xc-x0) if bx<xc else (x1-xc)); by=172-12*u*u-Y0+6
        cv2.fillPoly(line,[np.array([cv_(bx-3,by),cv_(bx+3,by),cv_(bx+o*b,by+c_)],np.int32)],255)
    a=(cv2.resize(line,(w,h),interpolation=cv2.INTER_AREA)/255.)[...,None]
    reg=reg*(1-a)+np.array([42,30,28],np.float32)*a
    out[FY+Y0:FY+Y1,FX+X0:FX+X1]=np.clip(reg,0,255).astype(np.uint8); return out
@lru_cache(None)
def face(m,cl,cr):
    im=IMG[0].copy()
    if m:
        a=np.zeros(im.shape[:2],np.float32); cv2.rectangle(a,(FX+222,FY+296),(FX+346,FY+372),1,-1)
        a=cv2.GaussianBlur(a,(0,0),4)[FY+270:FY+400,FX+190:FX+356,None]
        r=np.s_[FY+270:FY+400,FX+190:FX+356]
        im[r]=(im[r]*(1-a)+IMG[m][r]*a).astype(np.uint8)
    if cl: im=closed(im,76,212,148,124,148,142,True) if cl==1 else eyewarp(im,76,212,148,124,148,142,cl)
    if cr: im=closed(im,344,484,408,118,140,142,False) if cr==1 else eyewarp(im,344,484,408,118,140,142,cr)
    return im
BL=[2.6,7.9,11.45,15.6,22.2,26.4,31.8,36.0,42.0,47.6,51.2]
def eyes(t):
    if t>56.55: return (0,0)
    if t>54.9: k=min(1,(t-54.9)/.12); return ((1 if k>=1 else .5),0)  # wink
    for b in BL:
        d=t-b
        if 0<=d<.24: c=[.4,1,1,1,.4,.15,.15,.15][int(d*FPS)]; return (c,c)
    if 19.9<t<21.9: return (-.14,-.14)   # wide eyes at the warhead line
    return (0,0)
# ---- camera + soft-body warp
gx,gy=np.meshgrid((np.arange(270)+.5)*4-.5,(np.arange(480)+.5)*4-.5)
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def camera(t):
    z,cy=1.0,0
    if t<6: z=1.42-.05*sm(np.float64((t)/6)); f=1
    elif t<6.5: z=1.37-.37*sm(np.float64((t-6)/.5))
    if t>53.4: z=1+.25*sm(np.float64((t-53.4)/2.2))
    return z
def warp(t):
    z=camera(t); s=1536/1080/z
    ax,ay=768,1330; oy=960-20*(z-1)           # face anchor in source
    # at z=1 the full source maps to the frame; when zooming keep the face near the middle
    k=(z-1)/.4; cx=768; cy=1360*(1-min(k,1))+1270*min(k,1)
    px=(gx-540)*s+cx; py=(gy-960)*s+cy
    sw=math.sin
    ang=math.radians(1.25*sw(t*.9)+.6*sw(t*2.1+1)); tx=7*sw(t*.9+.3); ty=2.5*sw(t*1.8)
    i=min(int(t*FPS),N-1); ty+=2.2*min(1.2,np.mean(lev[max(0,i-4):i+1]))
    r=np.sqrt(((px-765)/360)**2+((py-1130)/440)**2); wh=(1-sm((r-.95)/.75))*(1-sm((py-1480)/260))
    dx=tx-ang*(py-1620); dy=ty+ang*(px-770)
    wf=np.exp(-(((px-762)/150)**2+((py-1330)/150)**2)); 
    X=px-wh*dx-wf*5*sw(t*.9+.5); Y=py-wh*dy-wf*3.5*sw(t*.63+1)
    wb=sm((py-1450)/350)*(1-sm((py-2350)/300))*np.exp(-((px-740)/520)**2); Y=Y+wb*4.5*sw(t*1.6)
    br=sm((py-1500)/650)*np.exp(-((px-1030)/95)**2)*(1-sm((py-2220)/120)); X=X-br*9*sw(t*1.8-.8)
    f=lambda a:cv2.resize(a.astype(np.float32),(W_,H_),interpolation=cv2.INTER_LINEAR)
    return f(X),f(Y)
# ---- drawing
@lru_cache(None)
def font(sz,w=600):
    f=ImageFont.truetype(H+"/art/Fredoka.ttf",sz); f.set_variation_by_axes([w,100]) if [a['name'] for a in f.get_variation_axes()][0] in(b'Weight','Weight') else f.set_variation_by_axes([100,w]); return f
WHT=(255,255,255,255); TEAL=(120,232,226,255); PINK=(255,170,196,255); GOLD=(255,222,140,255); NAVY=(12,26,58,255); DIM=(170,190,220,255)
Q=2; CW,CH=920,400; CX0,CY0=80,130
def ease(t,a,d): return float(sm(np.float64((t-a)/d)))
def T(d,x,y,s,sz,c=WHT,w=600,an="mm"): d.text((x*Q,y*Q),s,font=font(int(sz*Q),w),fill=c,anchor=an)
def L(d,p,c,w): d.line([(x*Q,y*Q) for x,y in p],fill=c,width=int(w*Q),joint="curve")
def dot(d,x,y,r,c): d.ellipse([(x-r)*Q,(y-r)*Q,(x+r)*Q,(y+r)*Q],fill=c)
def ring(d,x,y,r,c,w=3): d.ellipse([(x-r)*Q,(y-r)*Q,(x+r)*Q,(y+r)*Q],outline=c,width=int(w*Q))
def poly(d,p,c): d.polygon([(x*Q,y*Q) for x,y in p],fill=c)
def al(c,a): return c[:3]+(int(255*max(0,min(1,a))),)
def rocket(d,x,y,h,ang=0,c=WHT,flame=0):
    ca,sa=math.cos(ang),math.sin(ang); R=lambda P:[(x+a*ca-b*sa,y+a*sa+b*ca) for a,b in P]; w=h*.1
    if flame: poly(d,R([(-w*.7,h/2),(w*.7,h/2),(0,h/2+flame)]),GOLD)
    poly(d,R([(-w,h/2),(-w,-h*.3),(0,-h/2),(w,-h*.3),(w,h/2)]),c)
    poly(d,R([(-w,h*.25),(-w*2.4,h/2),(w*2.4,h/2),(w,h*.25)]),TEAL)
def star(d,x,y,r,c,n=8): poly(d,[(x+(r if k%2==0 else r*.45)*math.cos(k*math.pi/n),y+(r if k%2==0 else r*.45)*math.sin(k*math.pi/n)) for k in range(2*n)],c)
def ship(d,x,y,s,c=WHT):
    g=lambda P:[(x+a*s,y+b*s) for a,b in P]
    poly(d,g([(-60,0),(66,0),(54,18),(-54,18)]),c); poly(d,g([(-28,0),(-24,-18),(20,-18),(26,0)]),c)
    poly(d,g([(-14,-18),(-10,-32),(8,-32),(12,-18)]),c); L(d,g([(0,-32),(0,-50)]),c,3*s); poly(d,g([(-5,-29),(2,-29),(4,-22),(-7,-22)]),TEAL)
def bez(p0,p1,p2,u): return tuple((1-u)**2*a+2*u*(1-u)*b+u*u*c for a,b,c in zip(p0,p1,p2))
def arc(d,p0,p1,p2,u,c,w):
    n=max(2,int(40*u)); L(d,[bez(p0,p1,p2,u*k/n) for k in range(n+1)],c,w)
def card(k,t):
    a,b=S[k],(S[k+1] if k<8 else DUR)
    im=Image.new("RGBA",(CW*Q,CH*Q),(0,0,0,0)); d=ImageDraw.Draw(im); u=t-a
    bg=im.copy()
    if k in(2,3,4,5,6,7): ImageDraw.Draw(bg).rounded_rectangle([2,2,CW*Q-3,CH*Q-3],radius=36*Q,fill=(12,26,58,205),outline=(120,232,226,150),width=3*Q)
    if k==0:
        T(d,460,50,"How do you catch",74); T(d,460,134,"a missile… in space?",74,TEAL)
    elif k==1:
        T(d,460,95,"Erie's bedtime story",44,PINK,500); T(d,460,185,"Missile defense,",82); T(d,460,275,"softly",82,TEAL)
    elif k==2:
        T(d,48,56,"1944",58,GOLD,an="lm"); T(d,204,58,"Project Nike",44,an="lm")
        L(d,[(50,345),(870,345)],DIM,3); poly(d,[(120,345),(140,310),(160,345)],WHT)
        for q in range(3):
            r=(u*70+q*70)%210; d.arc([(140-r)*Q,(308-r)*Q,(140+r)*Q,(308+r)*Q],285,350,fill=al(TEAL,1-r/210),width=4*Q)
        jx=930-ease(u,1.2,3.6)*330; jy=150
        poly(d,[(jx-55,jy),(jx+30,jy-11),(jx+52,jy-30),(jx+58,jy-28),(jx+50,jy+8),(jx+22,jy+10),(jx+46,jy+34),(jx+30,jy+34),(jx-8,jy+10)],PINK)
        v=ease(u,2.6,2.4)*.9; P0,P1,P2=(300,345),(330,180),(560,155)
        if v>0:
            arc(d,P0,P1,P2,v,al(WHT,.6),4); x,y=bez(P0,P1,P2,v); x2,y2=bez(P0,P1,P2,v+.02); rocket(d,x,y,58,math.atan2(y2-y,x2-x)+math.pi/2,flame=16+6*math.sin(t*40))
    elif k==3:
        T(d,48,56,"Spartan",58,GOLD,an="lm"); T(d,292,58,"in service 1975–76",38,DIM,500,an="lm")
        g=cue("five megaton"); r=ease(t,g,1.1)
        for q,(rr,aa) in enumerate(((120,.18),(88,.28),(56,.45))): dot(d,235,235,rr*r*(1+.03*math.sin(t*5+q)),al(PINK,aa))
        rocket(d,235,232+4*math.sin(t*3),190)
        if r>0: T(d,630,200,"5 megaton",78,al(PINK,r)); T(d,630,275,"nuclear warhead",46,al(WHT,r))
    elif k==4:
        g=cue("bump")+.75; v=ease(t,S[4]+.6,g-S[4]-.6)**1.5; hit=t>g
        T(d,460,60,"A quieter idea",50,GOLD)
        xl,xr=130+v*305,790-v*305
        if not hit:
            L(d,[(130,215),(xl,215)],al(TEAL,.35),6); L(d,[(xr,215),(790,215)],al(PINK,.35),6); dot(d,xl,215,24,TEAL); dot(d,xr,215,24,PINK)
        else:
            q=t-g; o=1+2**(-9*q)*math.sin(q*18)
            star(d,460,205,100*min(1,q/.12)*o,GOLD); T(d,460,203,"bump",30,NAVY,700)
            ring(d,460,205,60+min(q,1)*40,al(GOLD,1-q/1.0),4)
        T(d,460,335,"hit-to-kill: no explosive warhead",40,al(WHT,ease(t,cue("No explosion"),.5)),500)
    elif k==5:
        for q in range(14): dot(d,(q*173+40)%900+10,(q*71)%150+18,1.6,al(WHT,.5+.4*math.sin(t*2+q)))
        d.chord([(-500)*Q,320*Q,(1420)*Q,1400*Q],180,360,fill=(40,98,150,255))
        for q in range(0,30): L(d,[(30+q*30,188),(44+q*30,188)],al(DIM,.55),2)
        T(d,890,206,"edge of space",25,DIM,500,"rm")
        ship(d,170,340,.95); t1,t2,t3=cue("My SM-3"),cue("and a little"),cue("steers"); end=E[5]-.35
        for q in range(3):
            r=((t*90+q*80)%240); d.arc([(170-r)*Q,(300-r)*Q,(170+r)*Q,(300+r)*Q],290,345,fill=al(TEAL,(1-r/240)*.9),width=4*Q)
        A0,A1,A2=(930,190),(760,40),(570,96); B0,B1,B2=(170,300),(230,110),(570,96)
        va=min(1,.15+.85*(t-S[5])/(end-S[5])); vb=max(0,min(1,(t-t1)/(end-t1)))
        hit=t>=end
        arc(d,A0,A1,A2,va,al(PINK,.5),4)
        if vb>0: arc(d,B0,B1,B2,vb,al(WHT,.55),4)
        if not hit:
            dot(d,*bez(A0,A1,A2,va),14,PINK); x,y=bez(B0,B1,B2,vb); x2,y2=bez(B0,B1,B2,vb+.01); an=math.atan2(y2-y,x2-x)+math.pi/2
            if t<t2: 
                if vb>0: rocket(d,x,y,56,an,flame=16+6*math.sin(t*40))
            else: poly(d,[(x+14*math.cos(an+q*math.pi/2),y+14*math.sin(an+q*math.pi/2)) for q in range(4)],TEAL); ring(d,x,y,20,al(TEAL,.5),2)
        else: star(d,570,96,46*min(1,(t-end)/.1),GOLD)
        s=("1  Radar tracks the target" if t<t1 else "2  SM-3 climbs" if t<t2 else "3  Kill vehicle steers in")
        T(d,890,372,s,32,NAVY if False else WHT,600,"rm")
    elif k==6:
        T(d,460,62,"January 25, 2002",54,GOLD)
        for q in range(4):
            y=292+q*28; L(d,[(20+x*22,y+7*math.sin(x*.55+t*(1.4+.2*q)+q)) for x in range(41)],al(TEAL,.75-.15*q),4)
        ship(d,460,266+4*math.sin(t*1.5),1.5)
        r=ease(t,cue("from the sea"),.5); T(d,460,140,"first sea-based intercept",42,al(WHT,r)); 
    elif k==7:
        g=cue("eight"); n=sum(t>g+.17*q for q in range(8))
        T(d,460,95,f"{n} / 10",96,GOLD,700)
        for q in range(10):
            x=100+q*80
            ring(d,x,215,27,al(TEAL,.9),4)
            if q<n: dot(d,x,215,23*min(1,(t-g-.17*q)/.12),TEAL)
        T(d,460,300,"Aegis targets hit, as of April 2007",38,WHT,500); T(d,460,350,"these were planned tests",30,DIM,500)
    elif k==8:
        T(d,460,60,"Good night, Captain",70); T(d,460,140,"Source: S. Hermelin, Anti-Ballistic Missiles I",30,DIM,500)
    if k==5:
        m=Image.new("L",im.size,0); ImageDraw.Draw(m).rounded_rectangle([2,2,CW*Q-3,CH*Q-3],radius=36*Q,fill=255)
        im.putalpha(Image.fromarray(np.minimum(np.asarray(m),np.asarray(im)[:,:,3])))
    im=Image.alpha_composite(bg,im).resize((CW,CH),Image.BOX); a_=ease(t,a,.35)*(1-ease(t,b-.25,.25) if k<8 else 1)
    return np.asarray(im).astype(np.float32),a_,int((1-ease(t,a,.45))*26)
def blend(f,im,a,x,y):
    h,w=im.shape[:2]; r=f[y:y+h,x:x+w]; al_=im[:,:,3:]/255*a; r[:]=(r*(1-al_)+im[:,:,2::-1]*al_).astype(np.uint8)
@lru_cache(None)
def capimg(s):
    f=font(66,600); w=int(f.getlength(s))+90; im=Image.new("RGBA",(w,120),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w-1,119],radius=60,fill=(12,26,58,225)); d.text((w/2,58),s,font=f,fill=WHT,anchor="mm"); return np.asarray(im).astype(np.float32)
def frame(i):
    t=i/FPS; mx,my=warp(t); cl,cr=eyes(t)
    f=cv2.remap(face(mouth(i),cl,cr),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    if camera(t)>1: pass
    for q in range(16):  # drifting lights
        x=int((q*197+30*math.sin(t*.4+q))%W_); y=int((q*331-t*(14+q))%H_); r=3+q%4; ov=f[max(0,y-20):y+20,max(0,x-20):x+20]
        if ov.size: 
            g=np.zeros(ov.shape[:2],np.float32); cv2.circle(g,(min(x,20),min(y,20)),r,1,-1); g=cv2.GaussianBlur(g,(0,0),3)[...,None]*(.35+.25*math.sin(t*1.3+q)); ov[:]=np.clip(ov+g*np.array([235,240,190]),0,255).astype(np.uint8)
    k=max(j for j in range(9) if t>=S[j]-1e-6); c,a,dy=card(k,t); blend(f,c,a,CX0,CY0-(0 if k else 10)+dy)
    for a,b,s in CUES:
        if a<=t<b: c=capimg(s); blend(f,c,min(1,(t-a)/.1+.3),(W_-c.shape[1])//2,1330)
    fo=ease(t,DUR-.7,.65); fi=ease(t,-.15,.4)
    if fo or fi<1: f=(f*(1-fo)*fi).astype(np.uint8)
    return f
def ff():
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
if __name__=="__main__":
    m=sys.argv[1]; cv2.setNumThreads(2)
    if m=="still":
        fs=[cv2.resize(frame(int(float(x)*FPS)),(405,720),interpolation=cv2.INTER_AREA) for x in sys.argv[2].split(",")]
        cv2.imwrite(sys.argv[3],np.hstack(fs))
    elif m=="n": print(N)
    elif m=="eyes": cv2.imwrite(sys.argv[2],np.vstack([np.hstack([face(0,*c)[1160:1420,500:1000] for c in r_]) for r_ in(((0,0),(.15,.15),(.4,.4)),((1,1),(1,0),(-.14,-.14)))]))
    elif m=="part":
        a,b,o=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        p=subprocess.Popen([ff(),"-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920","-r",str(FPS),"-i","-","-threads","3","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",o],stdin=subprocess.PIPE)
        for i in range(a,min(b,N)): p.stdin.write(frame(i).tobytes())
        p.stdin.close(); sys.exit(p.wait())
    elif m=="audio":
        n=int(N/FPS*48000); tt=np.arange(n)/48000; v=np.interp(tt,np.arange(len(V))/SR,V,right=0)
        out=np.zeros((n,2)); pan=.12*np.sin(tt*.5); out[:,0]=v*(1-pan); out[:,1]=v*(1+pan)
        rng=np.random.default_rng(1)
        for c in(0,1):   # quiet sea swell
            F=np.fft.rfft(rng.standard_normal(n)); fr=np.fft.rfftfreq(n,1/48000); F*=1/np.maximum(fr,60)**.9*(fr<2500)
            s=np.fft.irfft(F,n); s/=s.std(); out[:,c]+=.0065*s*(.55+.45*np.sin(2*np.pi*tt/8.5+c*.5))
        ch=[(220,277.18,329.63),(184.997,220,277.18),(146.83,220,293.66),(164.81,246.94,329.63)]
        pad=np.zeros(n)
        for j in range(int(DUR/7)+1):
            w=np.clip(1-np.abs(tt-(j*7+3.5))/5,0,1); w=w*w*(3-2*w)
            for h in ch[j%4]: pad+=w*np.sin(2*np.pi*h*tt+j)/3
        out+=.011*pad[:,None]
        def ping(at,f0,g,d=6):
            q=tt-at; k=q>=0; out[k]+=(g*np.sin(2*np.pi*f0*q[k])*np.exp(-d*q[k])*np.minimum(1,q[k]/.004))[:,None]
        ping(cue("bump")+.75,150,.16,14); ping(cue("bump")+.75,880,.035,5); ping(E[5]-.35,150,.12,14); ping(E[5]-.35,1046,.03,5)
        for j in range(8): ping(cue("eight")+.17*j,660*2**(j/12),.02,9)
        fo=np.clip((DUR-tt)/1.0,0,1); out*=fo[:,None]; sf.write(sys.argv[2],np.clip(out,-1,1),48000)
