import sys,json,math,random,subprocess,os,urllib.request
import numpy as np,cv2,cairocffi as cairo
from PIL import Image,ImageDraw,ImageFont
FD="/root/fonts/Amiri-1.000/"
F=lambda n,s:ImageFont.truetype(FD+{"q":"AmiriQuran.ttf","b":"Amiri-Bold.ttf"}[n],s,layout_engine=ImageFont.Layout.RAQM)
hx=lambda h:tuple(int(h[i:i+2],16)/255 for i in(0,2,4))
# scene: list of palettes (top, bottom, shape, accent, text)
S={"masjid":["0b1f3f 2f6f86 061226 f2cf7a ffffff","2a1140 b8506a 14081f ffd08a fff7ee","062a2a 2f8f7a 021616 f5dc96 ffffff"],
"zellige":["0b4a3c 06291f 1c7560 e0b95a fffaf0","12306b 081a3f 2a58a8 e8c66b ffffff","6a1a26 360a12 98323f efc877 fff6ea"],
"dunes":["f7d9a8 ec9a63 7a3b2a 8a3518 3d1a10","2b2a5c f08a5a 2a1330 ffd9a0 ffffff","bfe0e6 f3dcb4 94643c 1f5a66 1d3338"],
"paper":["fbf4e2 efe0bf 1f4e79 a8791f 2a2118","fdf6ec f0dccb 8c2238 a8791f 2e1a18","f4f5ea dde3c8 24604a 9a7620 1c2a22"],
"sea":["071a38 1f5b86 04101f dfe9f5 ffffff","3a1e4a f0956a 1c1030 ffe0b0 ffffff","063542 3fa39a 031c24 ffe9b5 ffffff"],
"lanterns":["2a0f3a 571c4e 14061f ffc65c fff8ea","0a2233 1a4a5a 04111a ffcf70 ffffff","3a1408 7a3216 1c0803 ffc766 fff4e4"],
"window":["3b2416 1c0f08 f4b469 e9bd74 fff5e3","10303a 071a20 8fd0d8 e6cf93 ffffff","2d1b3d 150b20 f09a8a f0cf95 fff6ef"],
"mountains":["cfe6e4 7fb3b0 12484c 0f5a5c 0c3236","1a2a4f 7a8fc0 0a1228 ffe2a6 ffffff","f6dccf d99a94 5a2740 8a2c4c 431b30"]}
NAMES=list(S)
def pick(i): return NAMES[i%8],S[NAMES[i%8]][(i//8+i)%3]
def mix(a,b,t): return tuple(a[k]*(1-t)+b[k]*t for k in range(3))
def glow(c,x,y,r,col,a):
    g=cairo.RadialGradient(x,y,0,x,y,r)
    for s,k in((0,1),(.25,.55),(.6,.14),(1,0)): g.add_color_stop_rgba(s,*col,a*k)
    c.set_source(g);c.arc(x,y,r,0,7);c.fill()
def star8(c,x,y,r,k=.765,rot=0):
    for j in range(16):
        a=rot+math.pi/8*j;q=r if j%2==0 else r*k
        c.line_to(x+q*math.cos(a),y+q*math.sin(a))
    c.close_path()
def arch(c,x0,x1,y0,y1):  # pointed arch, apex y0
    m=(x0+x1)/2;w=x1-x0;s=y0+w*.62
    c.move_to(x0,y1);c.line_to(x0,s);c.curve_to(x0,s-w*.34,m-w*.16,y0+w*.1,m,y0)
    c.curve_to(m+w*.16,y0+w*.1,x1,s-w*.34,x1,s);c.line_to(x1,y1);c.close_path()
def dome(c,x,y,r):
    c.move_to(x-r*.92,y);c.curve_to(x-r*1.25,y-r*.75,x-r*.5,y-r*1.15,x,y-r*1.6)
    c.curve_to(x+r*.5,y-r*1.15,x+r*1.25,y-r*.75,x+r*.92,y);c.close_path();c.fill()
    c.rectangle(x-r*.02,y-r*1.95,r*.04,r*.4);c.fill()
    c.arc(x,y-r*2.02,r*.1,-.9,4.04);c.arc_negative(x,y-r*2.07,r*.08,3.7,-.56);c.fill()
def minaret(c,x,b,h,w):
    c.rectangle(x-w/2,b-h,w,h);c.fill()
    for f in(.62,.86): c.rectangle(x-w*.85,b-h*f,w*1.7,w*.32);c.fill()
    c.rectangle(x-w*.33,b-h*1.1,w*.66,h*.12);c.fill();dome(c,x,b-h*1.1,w*.42)
def ridge(c,W,H,y,amp,rnd,n=3):
    ph=[(rnd.uniform(.5,1.2)*(k+1),rnd.uniform(0,7),amp/(k+1)**1.3) for k in range(n)]
    c.move_to(0,H)
    for x in range(0,W+9,8): c.line_to(x,y+sum(a*math.sin(x/W*6.28*f+p) for f,p,a in ph))
    c.line_to(W,H);c.close_path()
def scene(i,W,H):
    name,p=pick(i);top,bot,sh,ac,tx=map(hx,p.split());rnd=random.Random(i)
    sf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H);c=cairo.Context(sf)
    g=cairo.LinearGradient(0,0,0,H);g.add_color_stop_rgb(0,*top);g.add_color_stop_rgb(1 if name in("zellige","paper","window","lanterns") else .8,*bot)
    c.set_source(g);c.paint();dark=sum(tx)>1.5
    def stars(n,ym):
        for _ in range(n):
            c.set_source_rgba(1,1,1,rnd.uniform(.15,.8));c.arc(rnd.uniform(0,W),rnd.uniform(0,H*ym),rnd.choice([1,1.3,1.8,2.6]),0,7);c.fill()
    if name=="masjid":
        stars(170,.6);glow(c,W*.5,H*.82,W*.75,ac,.4)
        c.set_source_rgb(*mix(ac,(1,1,1),.4));x,y,r=W*.83,H*.11,W*.055
        c.save();c.rectangle(0,0,W,H);c.new_sub_path();c.arc(x+r*.42,y-r*.12,r*.8,0,7);c.close_path();c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD);c.clip();c.set_fill_rule(cairo.FILL_RULE_WINDING);c.arc(x,y,r,0,7);c.fill();c.restore()
        for t,b,k in((.45,.86,.62),(0,.93,1)):
            c.set_source_rgb(*mix(sh,bot,t));B=H*b
            xs=[.12,.34,.63,.9] if t else [.27,.5,.73]
            for j,f in enumerate(xs):
                r=W*(.07 if t else (.15 if j==1 else .085))
                dome(c,W*f,B-(W*.1 if not t and j==1 else W*.03)*1,r)
                c.rectangle(W*f-r*1.15,B-(W*.1 if not t and j==1 else W*.03)-1,r*2.3,H);c.fill()
            for f in((.22,.78) if t else (.07,.93)): minaret(c,W*f,H,H-B+W*(.34 if t else .5),W*(.026 if t else .04))
            c.rectangle(0,B,W,H);c.fill()
        for f in np.linspace(.17,.83,9): arch(c,W*f-W*.016,W*f+W*.016,H*.948,H*.985);c.set_source_rgba(*ac,.75);c.fill()
    elif name=="zellige":
        s=W/5
        for a in range(-1,7):
            for b in range(-1,int(H/s)+2):
                x,y=a*s,b*s
                c.new_path();star8(c,x,y,s*.5);c.set_source_rgba(*sh,.75);c.fill_preserve();c.set_source_rgba(*ac,.8);c.set_line_width(2.6);c.stroke()
                star8(c,x,y,s*.27,.765,math.pi/8);c.set_source_rgba(*bot,.9);c.fill_preserve();c.set_source_rgba(*ac,.65);c.set_line_width(1.8);c.stroke()
                star8(c,x,y,s*.1,.5);c.set_source_rgba(*ac,.9);c.fill()
                c.rectangle(x+s*.5-s*.09,y+s*.5-s*.09,s*.18,s*.18);c.set_source_rgba(*ac,.5);c.fill()
        m=W*.085;c.new_path();arch(c,m,W-m,H*.055,H*.945);c.set_source_rgba(*mix(bot,(0,0,0),.12),.97);c.fill_preserve();c.set_source_rgb(*ac);c.set_line_width(6);c.stroke()
        m+=20;arch(c,m,W-m,H*.055+30,H*.945-20);c.set_source_rgba(*ac,.6);c.set_line_width(2);c.stroke()
    elif name in("dunes","mountains"):
        if dark: stars(120,.5)
        x,y=W*rnd.uniform(.3,.7),H*.715;glow(c,x,y,W*.6,mix(ac,(1,1,1),.5) if dark else (1,.97,.85),.75)
        c.set_source_rgba(*(mix(ac,(1,1,1),.4) if dark else (1,.98,.9)),1);c.arc(x,y,W*.075,0,7);c.fill()
        n=5
        for k in range(n):
            t=k/(n-1);yy=H*(.74+.052*k);c.new_path()
            if name=="dunes": ridge(c,W,H,yy,H*.026,rnd,2)
            else:
                c.move_to(0,H);v=0;r2=[rnd.uniform(-1,1) for _ in range(40)];
                for q in range(0,W+7,6):
                    z=sum(abs(((q/W*f*(1+k*.1)+r2[f])%1)*2-1)/f for f in(2,5,11,23));c.line_to(q,yy+H*.05-z*H*.075)
                c.line_to(W,H);c.close_path()
            g=cairo.LinearGradient(0,yy-H*.04,0,yy+H*.12);cc=mix(bot,sh,.22+.78*t);g.add_color_stop_rgb(0,*cc);g.add_color_stop_rgb(1,*mix(cc,bot if name=="mountains" else sh,.3));c.set_source(g);c.fill()
    elif name=="paper":
        m=W*.045
        for d,w,col in((0,10,sh),(18,2.5,ac),(74,2.5,ac),(86,5,sh)): c.rectangle(m+d,m+d,W-2*m-2*d,H-2*m-2*d);c.set_source_rgb(*col);c.set_line_width(w);c.stroke()
        a=m+46
        def edge(x0,y0,x1,y1):
            L=math.hypot(x1-x0,y1-y0);n=round(L/54)
            for j in range(n+1):
                x,y=x0+(x1-x0)*j/n,y0+(y1-y0)*j/n;c.new_path();star8(c,x,y,21,.6);c.set_source_rgb(*(sh if j%2 else ac));c.fill();c.arc(x,y,5,0,7);c.set_source_rgb(*top);c.fill()
        edge(a,a,W-a,a);edge(a,H-a,W-a,H-a);edge(a,a,a,H-a);edge(W-a,a,W-a,H-a)
        for x,y,q in((m+86,m+86,0),(W-m-86,m+86,1),(W-m-86,H-m-86,2),(m+86,H-m-86,3)):
            c.save();c.translate(x,y);c.rotate(q*math.pi/2)
            for r,col,al in((190,sh,.95),(150,ac,.9),(112,sh,.95),(70,ac,1),(34,top,1)):
                c.new_path();c.move_to(0,0)
                for j in range(91):
                    an=math.pi/2*j/90;rr=r*(1+.09*abs(math.sin(an*6)));c.line_to(rr*math.cos(an),rr*math.sin(an))
                c.close_path();c.set_source_rgba(*col,al);c.fill()
            c.restore()
    elif name=="sea":
        stars(130,.5);x,y,h=W*.5,H*.69,H*.74;glow(c,x,y,W*.7,ac,.55);c.set_source_rgb(*mix(ac,(1,1,1),.5));c.arc(x,y,W*.085,0,7);c.fill()
        g=cairo.LinearGradient(0,h,0,H);g.add_color_stop_rgb(0,*mix(bot,sh,.35));g.add_color_stop_rgb(1,*sh);c.set_source(g);c.rectangle(0,h,W,H);c.fill()
        for _ in range(420):
            t=rnd.random()**1.4;yy=h+4+(H-h)*t;sp=W*(.06+.2*t);xx=x+rnd.gauss(0,sp);w=rnd.uniform(14,70)*(.5+t*1.6)
            c.save();c.translate(xx,yy);c.scale(w,1.2+3.2*t);c.arc(0,0,1,0,7);c.restore();c.set_source_rgba(*ac,rnd.uniform(.12,.6)*math.exp(-((xx-x)/(sp*1.4))**2));c.fill()
    elif name=="lanterns":
        for _ in range(38): glow(c,rnd.uniform(0,W),rnd.uniform(H*.55,H),rnd.uniform(20,90),ac,rnd.uniform(.08,.35))
        c.set_source_rgb(*sh);ridge(c,W,H,H*.95,H*.008,rnd);c.fill()
        for fx,fy,k in((.1,.15,1.0),(.9,.2,1.15),(.24,.065,.62),(.77,.07,.66)):
            x,y,u=W*fx,H*fy,W*.052*k;c.set_source_rgba(*ac,.7);c.set_line_width(2.5);c.move_to(x,0);c.line_to(x,y-u*1.8);c.stroke()
            glow(c,x,y+u*.6,u*5,ac,.6);c.set_source_rgb(*mix(sh,ac,.45));dome(c,x,y-u*.2,u*.8)
            c.new_path()
            for a,b in((-.95,-.2),(.95,-.2),(1.2,.7),(.8,1.9),(-.8,1.9),(-1.2,.7)): c.line_to(x+a*u,y+b*u)
            c.close_path();c.fill()
            for q in(-.62,0,.62): arch(c,x+q*u-u*.24,x+q*u+u*.24,y,y+u*1.65);c.set_source_rgb(*mix(ac,(1,1,.9),.55));c.fill()
            c.set_source_rgb(*mix(sh,ac,.45));c.rectangle(x-u*.95,y+u*1.85,u*1.9,u*.25);c.fill()
    elif name=="window":
        s=W/9
        for a in range(10):
            for b in range(int(H/s)+2):
                c.new_path();star8(c,a*s,b*s,s*.48,.6);c.set_source_rgba(*ac,.13);c.set_line_width(2);c.stroke()
        m=W*.07;y0,y1=H*.05,H*.95;c.new_path();arch(c,m,W-m,y0,y1);c.save();c.clip()
        g=cairo.LinearGradient(0,y0,0,y1);g.add_color_stop_rgb(0,*mix(top,(0,0,0),.25));g.add_color_stop_rgb(.55,*mix(top,sh,.28));g.add_color_stop_rgb(1,*sh);c.set_source(g);c.paint()
        glow(c,W/2,H*.86,W*.6,(1,.95,.8),.6);c.set_source_rgb(*mix(bot,top,.3))
        for f,r in((.3,.06),(.5,.1),(.7,.06)): dome(c,W*f,H*.885,W*r);c.rectangle(W*f-W*r*1.1,H*.884,W*r*2.2,H);c.fill()
        for f in(.17,.83): minaret(c,W*f,H,H*.2,W*.028)
        c.rectangle(0,H*.91,W,H);c.fill();c.restore()
        for d,w,al in((0,12,1),(-22,3,.7)): c.new_path();arch(c,m+d,W-m-d,y0+d*1.3,y1);c.set_source_rgba(*ac,al);c.set_line_width(w);c.stroke()
    a=np.frombuffer(sf.get_data(),np.uint8).reshape(H,sf.get_stride()//4,4)[:,:W,:3].copy()
    n=np.random.default_rng(i).integers(0,7,(H,W,1),np.uint8);a=cv2.subtract(cv2.add(a,np.repeat(n,3,2)),np.full_like(a,3))
    return a,name,tuple(int(v*255) for v in tx),tuple(int(v*255) for v in ac),dark
def wrap(t,f,mw):
    L=[];cur=""
    for w in t.split():
        z=(cur+" "+w).strip()
        if f.getlength(z,direction="rtl")<=mw or not cur: cur=z
        else: L.append(cur);cur=w
    L.append(cur);return L
def bal(t,f,mw):  # balanced lines, no orphan word
    L=wrap(t,f,mw);n=len(L)
    while mw>200:
        mw-=12;M=wrap(t,f,mw)
        if len(M)>n or max(f.getlength(l,direction="rtl") for l in M)>mw: break
        L=M
    return L
def lay(n): return (.5,.34,.745) if n in("zellige","paper","lanterns") else (.405,.25,.575) if n=="window" else (.375,.28,.565)
AR=str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩")
def layer(W,H): im=Image.new("RGBA",(W,H),(0,0,0,0));return im,ImageDraw.Draw(im)
def verse(W,H,text,col,cy,mh,big,mw):
    s=big
    while 1:
        f=F("q",s);L=wrap(text,f,mw);lh=int(s*1.95)
        if lh*len(L)<=mh or s<40: break
        s-=3
    L=bal(text,f,mw);im,d=layer(W,H);y=cy-lh*(len(L)-1)/2
    for l in L: d.text((W/2,y),l,font=f,fill=col+(255,),anchor="mm",direction="rtl");y+=lh
    return im
def head(W,H,name,title,foot,ac,tx):
    im,d=layer(W,H);k=H/1920;y=int(H*(.215 if name in("zellige","window") else .15 if name!="lanterns" else .2))
    d.text((W/2,y),title,font=F("b",58),fill=ac+(255,),anchor="mm",direction="rtl")
    y+=62
    for s in(-1,1): d.line([(W/2+s*24,y),(W/2+s*150,y)],fill=ac+(220,),width=3)
    d.regular_polygon((W/2,y,12),4,rotation=0,fill=ac+(255,))
    if foot: d.text((W/2,int(H*lay(name)[2])),foot,font=F("b",44),fill=ac+(255,),anchor="mm",direction="rtl")
    return im
def soft(im,dark):  # halo behind text for contrast
    a=np.array(im);h=cv2.GaussianBlur(cv2.resize(a[...,3],None,fx=.25,fy=.25),(0,0),7);h=cv2.resize(h,(a.shape[1],a.shape[0]))
    A=a[...,3:].astype(np.float32)/255;B=np.clip(h[...,None].astype(np.float32)/255*(.75 if dark else .5),0,1)*(1-A)
    al=A+B;rgb=(a[...,2::-1]*A+(0 if dark else 255)*B)/np.maximum(al,1e-4)
    return rgb,al
def comp(bg,l,o=1.):
    rgb,al,(y0,y1)=l;al=al*o;r=bg[y0:y1];bg[y0:y1]=(r*(1-al)+rgb*al).astype(np.uint8)
def prep(im,dark):
    rgb,al=soft(im,dark);ys=np.where(al.max((1,2))>.004)[0];y0,y1=ys[0],ys[-1]+1
    return rgb[y0:y1],al[y0:y1],(y0,y1)
def mw_of(n,W): return W*(.7 if n in("zellige","window","paper") else .82)
def image(spec,out):
    W,H=1080,1350;bg,n,tx,ac,dk=scene(spec["style"],W,H)
    comp(bg,prep(head(W,H,n,spec["title"],spec.get("source"),ac,tx),dk))
    comp(bg,prep(verse(W,H,spec["body"],tx,H*lay(n)[0],H*lay(n)[1],spec.get("size",118),mw_of(n,W)),dk))
    cv2.imwrite(out,bg,[1,93]);print(n)
def get(u,p):
    if not os.path.exists(p):
        subprocess.run(["curl","-sSfL","--retry","3","-o",p,u],check=True)
    return p
def reel(spec,out):
    W,H,fps=1080,1920,30;s=spec["surah"];vs=list(range(spec["from"],spec["to"]+1));T="/tmp/rq_%s_%d"%(spec["reciter"],s);os.makedirs(T,exist_ok=True)
    J=json.load(open(get("https://raw.githubusercontent.com/semarketir/quranjson/master/source/surah/surah_%d.json"%s,T+"/s.json"),encoding="utf-8-sig"))["verse"]
    items=[("بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ",1,1)] if spec["from"]==1 and s not in(1,9) else []
    items+=[(J["verse_%d"%v]+" \u06dd"+str(v).translate(AR),s,v) for v in vs]
    segs=[];t=.7;parts=[np.zeros(int(44100*.7),np.int16)]
    for tx_,a,v in items:
        p=get("https://everyayah.com/data/%s/%03d%03d.mp3"%(spec["reciter"],a,v),"%s/%d_%d.mp3"%(T,a,v))
        x=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar","44100","-f","s16le","-"],capture_output=True,check=True).stdout,np.int16)
        parts.append(x);segs.append((t,t+len(x)/44100,tx_));t+=len(x)/44100
    parts.append(np.zeros(int(44100*1.5),np.int16));D=t+1.5
    if D>89: sys.exit("TOO LONG %.0fs: choose fewer verses"%D)
    np.concatenate(parts).tofile(T+"/a.raw")
    bg,n,tx,ac,dk=scene(spec["style"],W,H);hd=prep(head(W,H,n,spec["title"],spec["reciter_ar"],ac,tx),dk)
    V=[prep(verse(W,H,q[2],tx,H*lay(n)[0],H*lay(n)[1],124,mw_of(n,W)),dk) for q in segs]
    R=random.Random(spec["style"]);P=[(R.uniform(0,W),R.uniform(0,H),R.uniform(12,42),R.uniform(0,7),R.choice([2,3,4])) for _ in range(46)]
    pc=ac[::-1] if dk else (255,255,255)
    ff=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","bgr24","-s","%dx%d"%(W,H),"-r",str(fps),"-i","-","-f","s16le","-ar","44100","-ac","1","-i",T+"/a.raw","-af","loudnorm=I=-15:TP=-1.5","-ar","44100","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart","-shortest",out],stdin=subprocess.PIPE)
    N=int(D*fps);fr=n in("paper","zellige","window")
    for i in range(N):
        t=i/fps;z=1+(.025 if fr else .09)*(.5-.5*math.cos(math.pi*t/D))
        f=cv2.warpAffine(bg,np.float32([[z,0,W/2*(1-z)],[0,z,H*.6*(1-z)]]),(W,H),borderMode=cv2.BORDER_REPLICATE)
        o=f.copy()
        for x,y,sp,ph,r in P: cv2.circle(o,(int((x+30*math.sin(t*.5+ph))%W),int((y-sp*t)%H)),r if math.sin(t*1.6+ph)>-.4 else 1,pc,-1,cv2.LINE_AA)
        f=cv2.addWeighted(o,.5,f,.5,0)
        comp(f,hd,min(1,t/.8))
        for (a,b,_),l in zip(segs,V):
            if a-.1<=t<b+.0 or (l is V[-1] and t>=a):
                k=min(1,(t-a+.1)/.4) if l is V[-1] and t>b else min(1,(t-a+.1)/.4,max(0,(b-t)/.25) if l is not V[-1] else 1)
                comp(f,l,max(0,k))
        e=min(1,(D-t)/.6)
        if e<1: f=cv2.convertScaleAbs(f,alpha=max(0,e))
        ff.stdin.write(f.tobytes())
    ff.stdin.close();ff.wait();print(n,"%.1fs"%D)
if __name__=="__main__":
    sp=json.load(open(sys.argv[1],encoding="utf-8"));(reel if "reciter" in sp else image)(sp,sys.argv[2])
