"""The film of cesio.es/1956/: one bar between two photographs. It runs on a machine of GitHub: bash github.sh
   python film.py voice [hear]   the sentences of words.json (Kokoro em_alex) and the soft slide of the bar -> work/sound.wav, work/times.json
   python film.py still [t..]    -> frames.jpg
   python film.py film           -> 1956.mp4"""
import sys,os,json,math,subprocess
import numpy as np
W,H,FPS=1080,1920,30; SC=json.load(open("words.json",encoding="utf-8")); SAY=[b["say"] for b in SC["beats"]]; PL=["benidorm","benidorm","pilar","barajas","riano","end"]; NAME={"benidorm":"Benidorm","pilar":"Barrio del Pilar, Madrid","barajas":"Terminal 4 de Barajas","riano":"Riaño, León"}
s5=lambda x:(lambda t:t*t*t*(t*(6*t-15)+10))(min(max(x,0.),1.)); rp=lambda t,a,b:s5((t-a)/(b-a))
GAP=[.12,.35,1.0,1.0,1.0,1.05]   # silence before each sentence
def plan():
    T=json.load(open("work/times.json")); cut=[0.]+[T[i][0]-.55 for i in (2,3,4,5)]+[T[5][1]+2.3]   # the shots: a place enters half a second before its sentence
    return T,cut
FAR=.84
def bar(t,T,cut):
    """where the bar is: it slides to the right and uncovers the old photograph while the sentence is said, stays, and on its way back uncovers the next place, today"""
    k=max(i for i in range(5) if t>=cut[i]) if t<cut[5] else 4
    if k==0:
        a=T[1][0]; return .5-.10*math.sin(math.pi*rp(t,.5,a-.1))+(FAR-.5)*rp(t,a-.15,a+1.25)-(FAR+.08)*rp(t,cut[1]-1.05,cut[1])
    if k==4: return FAR
    a=cut[k]+.45; return -.08+(FAR+.08)*rp(t,a-.1,a+1.35)-(FAR+.08)*(rp(t,cut[k+1]-1.05,cut[k+1]) if k<3 else 0)
M=os.environ.get("MODELS",os.path.expanduser("~/.calma-video/models")); PH={}
def lufs(x): import pyloudnorm; return pyloudnorm.Meter(48000).integrated_loudness(x)
def limit(x,top):
    from scipy.ndimage import maximum_filter1d,gaussian_filter1d
    p=maximum_filter1d(np.abs(x).max(1),481); g=np.minimum(1,top/np.maximum(p,1e-9)); g=-maximum_filter1d(-g,481); return x*gaussian_filter1d(g,120)[:,None]
def voice():
    import soundfile as sf,scipy.signal as sg; from kokoro_onnx import Kokoro; R=48000; K=Kokoro(M+"/kokoro-v1.0.onnx",M+"/voices-v1.0.bin"); X=[]
    for n,s in enumerate(SAY):
        p=K.tokenizer.phonemize(s,"es")
        for w,(a,b) in PH.items(): p=p.replace(a,b) if w in s else p
        x,sr=K.create(p,voice="em_alex",speed=.98,lang="es",is_phonemes=True); f=f"work/say{n}.wav"; sf.write(f,x,sr); x=sg.resample_poly(np.asarray(x,np.float32),R//sr,1); e=np.convolve(np.abs(x),np.ones(480)/480,"same"); i=np.where(e>.006)[0]; x=x[max(0,i[0]-960):i[-1]+2400].copy(); x[:240]*=np.linspace(0,1,240); x[-960:]*=np.linspace(1,0,960); X.append((x,p,f))
    del K
    if "hear" in sys.argv:
        from faster_whisper import WhisperModel; m=WhisperModel("small",device="cpu",compute_type="int8")
        for s,(x,sp,f) in zip(SAY,X): print(s,"|",sp,"| heard:"," ".join(q.text.strip() for q in m.transcribe(sg.resample_poly(x,1,3).astype(np.float32),language="es",beam_size=5)[0]),flush=True)
    t=0; T=[]
    for (x,sp,f),g in zip(X,GAP): t+=g; T.append([round(t,3),round(t+len(x)/R,3)]); t=T[-1][1]
    json.dump(T,open("work/times.json","w")); T,cut=plan(); n=int(cut[5]*R); v=np.zeros(n); y=np.zeros(n)
    for (x,_,_),(a,b) in zip(X,T): i=int(a*R); v[i:i+len(x)]+=x[:n-i]
    B=np.array([bar(i/200,T,cut) for i in range(int(cut[5]*200)+2)]); sp=np.abs(np.gradient(B))*200; sp=np.interp(np.arange(n)/R,np.arange(len(sp))/200,np.minimum(sp,1.6)); r=np.random.default_rng(3); z=sg.sosfilt(sg.butter(2,(350,1900),"band",fs=R,output="sos"),r.normal(size=n)); y=z*sp**1.2
    w=np.stack([v,v],1); w*=10**((-15-lufs(w))/20); y=np.stack([y,y],1); y*=10**(-31/20)/max(1e-9,np.sqrt((y**2).mean())); w=w+y
    for _ in range(4): w*=10**((-15-lufs(w))/20); w=limit(w,10**(-2.2/20))
    k=int(.4*R); w[-k:]*=np.linspace(1,0,k)[:,None]; sf.write("work/sound.wav",w,R,subtype="PCM_24"); print("times",T,"end",cut[5],"words",sum(len(s.split()) for s in SAY),"LUFS",round(lufs(w),1))
def scene():
    import cv2; from PIL import Image,ImageDraw,ImageFont; cv2.setNumThreads(2); T,cut=plan(); FILM,PAPER,PEN,SOFT=(18,17,15),(239,233,220),(255,90,60),(185,177,161)
    def font(z,w=800,d=74): f=ImageFont.truetype("src/archivo.ttf",z); f.set_variation_by_axes([w,d]); return f
    IM={}
    for k in PL[1:5]:
        for j in ("old","now"):
            a=cv2.cvtColor(cv2.imread(f"src/{k}-{j}.jpg"),cv2.COLOR_BGR2RGB)
            if k=="riano" and j=="old": lo,hi=np.percentile(a,(1,99.6)); a=np.clip((a.astype(np.float32)-lo)*235/(hi-lo)+8,0,255).astype(np.uint8)   # this sheet is very dark: only its light is stretched
            IM[k,j]=a
    def tag(s,z,fg=PAPER,bg=FILM,px=26,py=16,**f):
        F=font(z,**f); b=F.getbbox(s); im=Image.new("RGB",(int(F.getlength(s))+2*px,b[3]-b[1]+2*py),bg); ImageDraw.Draw(im).text((px,py-b[1]),s,font=F,fill=fg); return np.asarray(im).astype(np.float32)
    def put(fr,a,x,y,k=1.):
        x,y=round(x),round(y); h,w=a.shape[:2]; x0,y0,x1,y1=max(0,x),max(0,y),min(W,x+w),min(H,y+h)
        if k>0 and x1>x0 and y1>y0: c=a[y0-y:y1-y,x0-x:x1-x]; m=k*(c[...,3:4]/255 if c.shape[2]==4 else 1.); fr[y0:y1,x0:x1]=fr[y0:y1,x0:x1]*(1-m)+c[...,:3]*m
    THEN,NOW=tag("1956-57",62),tag("Hoy",62); NM={k:tag(v,66,PAPER,FILM,30,20) for k,v in NAME.items()}; CR=tag("Fotos: AMS 1956-1957 y PNOA, CC BY 4.0 scne.es",25,PAPER,FILM,12,8,w=450,d=88); Q1,Q2=tag("¿Qué había en tu calle",88,FILM,PAPER,30,20),tag("hace 70 años?",88,FILM,PAPER,30,20)
    q=4; h=Image.new("RGBA",(150*q,150*q)); d=ImageDraw.Draw(h); d.ellipse((8*q,8*q,142*q,142*q),fill=PAPER+(255,)); [d.line([(75*q+s*a*q,b*q) for a,b in((16,55),(36,75),(16,95))],fill=FILM+(255,),width=9*q,joint="curve") for s in(-1,1)]; KNOB=np.asarray(h.resize((150,150),Image.LANCZOS)).astype(np.float32)
    CAM={"benidorm":(1.0,1.07,.5,.62),"pilar":(1.0,1.06,.5,.5),"barajas":(1.0,1.08,.52,.55),"riano":(1.0,1.16,.5,.47)}
    def cam(k,t):   # comes nearer, slowly
        i=PL[1:5].index(k); a=cut[i]-1.1; b=cut[i+1]+.4; u=min(1,max(0,(t-a)/(b-a))); u=u*u*(3-2*u)*.5+u*.5; z0,z1,fx,fy=CAM[k]; z=z0*(z1/z0)**u; iw,ih=1188,2112; s=W/iw*z*1.02; cx=iw*(.5+(fx-.5)*(1-1/z)); cy=ih*(.5+(fy-.5)*(1-1/z)); return np.float32([[s,0,W/2-cx*s],[0,s,H/2-cy*s]])
    def shot(k,t):
        i=PL[1:5].index(k); M=cam(k,t); x=bar(t,T,cut)*W
        nx=i<3 and t>=cut[i+1]-1.05
        if nx: K2=PL[1:5][i+1]; M2=cam(K2,t)
        fr=cv2.warpAffine(IM[K2 if nx else k,"now"],M2 if nx else M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT).astype(np.float32); n=int(x)
        if n>0: o=cv2.warpAffine(IM[k,"old"],M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); fr[:,:n]=o[:,:n]
        line(fr,x); return fr
    def line(fr,x,y0=0,y1=H,ky=1230):
        a,b=max(0,round(x-5)),max(0,min(W,round(x+5))); fr[y0:y1,max(0,a-2):b+2]*=.55; fr[y0:y1,a:b]=PAPER; put(fr,THEN,x-5-THEN.shape[1],ky-230,min(1,max(0,(x-5-THEN.shape[1])/60))); put(fr,NOW,max(24,x+5),ky-230); put(fr,KNOB,x-75,ky-75)
    # ---- the end: the page itself, a village being written, and the address
    ASK=font(58,650,80); WR="Mi pueblo"; e0=font(84); e1=font(140)
    def end(t):
        u=t-cut[4]; im=Image.new("RGB",(W,H),FILM); d=ImageDraw.Draw(im); y=470; d.text((W/2,y),"¿Y en tu calle?",font=font(112),fill=PAPER,anchor="mm"); d.rectangle((90,600,990,740),fill=PAPER); d.rectangle((90,600,990,740),outline=PEN,width=7)
        on=int(t*1.9)%2==0; d.text((126,672),"Escribe tu pueblo",font=ASK,fill=(95,88,75),anchor="lm"); on and d.line((120,634,120,708),fill=FILM,width=5); d.text((W/2,860),"en",font=font(64,600),fill=SOFT,anchor="mm"); d.text((W/2,985),"cesio.es/1956",font=e1,fill=PEN,anchor="mm"); fr=np.asarray(im).astype(np.float32).copy()
        b=cv2.resize(IM["benidorm","now"],(W,1920),interpolation=cv2.INTER_AREA)[900:1330]; o=cv2.resize(IM["benidorm","old"],(W,1920),interpolation=cv2.INTER_AREA)[900:1330]; x=W*(.5+.16*math.sin(2*math.pi*u/4.6)); n=int(x); fr[1120:1550]=b; fr[1120:1550,:n]=o[:,:n]; a=round(x); fr[1120:1550,a-5:a+5]=PAPER; put(fr,KNOB,x-75,1260); put(fr,CR,W-CR.shape[1],1550-CR.shape[0]); return fr
    def frame(t):
        k=max(i for i in range(5) if t>=cut[i]); f=.4; fr=end(t) if k==4 else shot(PL[1:5][k],t)
        if k==4 and t<cut[k]+f: m=rp(t,cut[k],cut[k]+f); fr=shot(PL[1:5][k-1],t)*(1-m)+fr*m
        c=1-rp(t,cut[4],cut[4]+f); 
        for i in range(4):
            a=rp(t,cut[i]-(.45 if i else 1),cut[i]-(.05 if i else .5))*(1-(rp(t,cut[i+1]-1,cut[i+1]-.6) if i<3 else rp(t,cut[4]-.05,cut[4]+.25))); 
            if i==0: a*=rp(t,T[1][0]-.35,T[1][0]+.05)
            if a>0: s=NM[PL[1:5][i]]; put(fr,s,(W-s.shape[1])/2,330,a)
        a=1-rp(t,T[1][0]-.45,T[1][0]-.1)
        if a>0: put(fr,Q1,(W-Q1.shape[1])/2,300,a); put(fr,Q2,(W-Q2.shape[1])/2,300+Q1.shape[0],a)
        if c>0: put(fr,CR,(W-CR.shape[1])/2,1490,c)
        return np.clip(fr,0,255).astype(np.uint8)
    return frame,cut
if __name__=="__main__":
    if sys.argv[1]=="voice": voice()
    else:
        from PIL import Image; F,cut=scene()
        if sys.argv[1]=="still":
            ts=[float(a) for a in sys.argv[2:]] or [0,2.0,cut[1]-1.7,cut[1]-.6,cut[1]-.3,cut[1]+.2,cut[1]+1.1,cut[2]-.5,cut[3]-1.2,cut[3]+1.1,cut[4]-.3,cut[4]+1.5]; S=Image.new("RGB",(6*330,2*582),"white")
            for i,t in enumerate(ts[:12]): S.paste(Image.fromarray(F(t)).resize((324,576),Image.LANCZOS),(i%6*330,i//6*582))
            S.save("frames.jpg",quality=88); Image.fromarray(F(0)).save("cover.jpg",quality=90); print(ts,cut)
        else:
            n=round(cut[5]*FPS); p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","work/sound.wav","-c:v","libx264","-preset","slow","-threads","2","-b:v","3300k","-maxrate","6500k","-bufsize","9M","-pix_fmt","yuv420p","-vf","scale=out_color_matrix=bt709","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest","1956.mp4"],stdin=subprocess.PIPE)
            for i in range(n): p.stdin.write(F(i/FPS).tobytes())
            p.stdin.close(); assert p.wait()==0; print(n,"frames",os.path.getsize("1956.mp4"))
