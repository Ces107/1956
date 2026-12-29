"""The film of cesio.es/etapas: the days go down and the place where one starts slides along the Camino.
   python film.py shot           the page as a phone shows it -> work/page.png (from ../etapas/site)
   python film.py voice [hear]   the sentences of words.json (Kokoro em_alex) and a soft tick for each day -> work/sound.wav, work/times.json
   python film.py still [t..]    -> frames.jpg and cover.jpg
   python film.py film           -> camino.mp4"""
import sys,os,json,math,subprocess,base64,io; from pathlib import Path
H=Path(__file__).resolve().parent; os.chdir(H); os.makedirs("work",exist_ok=True); SAY=[b["say"] for b in json.load(open("words.json",encoding="utf-8"))["beats"]]; GAP=[.15,.45,.75,1.0]; TAIL=2.9   # the address stands still for the last 3.2 s
FPS=30
E=H.parent/"etapas"
def times():
    if os.path.exists("work/times.json"): return json.load(open("work/times.json"))
    t=0; T=[]   # before the voice exists: 2.6 words a second
    for s,g in zip(SAY,GAP): t+=g; T.append([t,t+len(s.split())/2.6]); t=T[-1][1]
    return T
def end(T): return round(T[-1][1]+TAIL,3)
def soft(x): x=min(1,max(0,x)); return 2*x*x if x<.5 else 1-2*(1-x)**2
def days(t,T): return 33-24*soft((t-.35)/(T[1][0]-.65))-3*soft((t-T[2][0]-.1)/1.5)
def voice():
    import numpy as np,soundfile as sf,scipy.signal as sg,pyloudnorm; from kokoro_onnx import Kokoro; from scipy.ndimage import maximum_filter1d,gaussian_filter1d
    M=os.environ["MODELS"]   # github.sh has asked for the editor's PASS before
    R=48000; K=Kokoro(M+"/kokoro-v1.0.onnx",M+"/voices-v1.0.bin"); X=[]
    for n,s in enumerate(SAY):
        p=K.tokenizer.phonemize(s,"es"); x,sr=K.create(p,voice="em_alex",speed=.98,lang="es",is_phonemes=True); x=sg.resample_poly(np.asarray(x,np.float32),R//sr,1); e=np.convolve(np.abs(x),np.ones(480)/480,"same"); i=np.where(e>.006)[0]; x=x[max(0,i[0]-900):i[-1]+2400]; k=480; x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); X.append((x,p))
    del K
    if "hear" in sys.argv:
        from faster_whisper import WhisperModel; m=WhisperModel("small",device="cpu",compute_type="int8")
        for s,(x,p) in zip(SAY,X): print(s,"|",p,"| heard:"," ".join(q.text.strip() for q in m.transcribe(sg.resample_poly(x,1,3).astype(np.float32),language="es",beam_size=5)[0]),flush=True)
    t=0; T=[]
    for (x,p),g in zip(X,GAP): t+=g; T.append([round(t,3),round(t+len(x)/R,3)]); t=T[-1][1]
    json.dump(T,open("work/times.json","w")); n=int(end(T)*R); v=np.zeros(n); y=np.zeros(n)
    for (x,_),(a,b) in zip(X,T): i=int(a*R); v[i:i+len(x)]+=x
    u=np.arange(int(.05*R))/R; k=np.sin(2*np.pi*820*u)*np.exp(-u*110)+.5*np.sin(2*np.pi*1640*u)*np.exp(-u*170); old=33   # a wooden tick for each day less
    for i in range(int(T[2][1]*200)):
        d=round(days(i/200,T))
        if d!=old: j=int(i/200*R); y[j:j+len(k)]+=k; old=d
    L=lambda a:pyloudnorm.Meter(R).integrated_loudness(a); w=np.stack([v,v],1); w*=10**((-15-L(w))/20); w=w+np.stack([y,y],1)*.05
    for _ in range(4): w*=10**((-15-L(w))/20); g=np.minimum(1,10**(-2.2/20)/np.maximum(maximum_filter1d(np.abs(w).max(1),481),1e-9)); g=-maximum_filter1d(-g,481); w=w*gaussian_filter1d(g,120)[:,None]
    w[-int(.4*R):]*=np.linspace(1,0,int(.4*R))[:,None]; sf.write("work/sound.wav",w,R,subtype="PCM_24"); print("times",T,"end",end(T),"LUFS",round(L(w),1))
def shot():
    from playwright.sync_api import sync_playwright; import http.server,threading,functools
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(s,*a): pass
    s=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Q,directory=str(E/"site"))); threading.Thread(target=s.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport=dict(width=390,height=694),device_scale_factor=1080/390); g.goto(f"http://127.0.0.1:{s.server_port}/etapas-camino-frances/"); g.wait_for_selector("html.on"); [g.click('[data-step="n"][data-by="-1"]') for _ in range(3)]; g.evaluate("document.activeElement.blur()"); g.wait_for_timeout(500)
        y=g.evaluate("document.querySelector('#days li:nth-child(4)').getBoundingClientRect().bottom+scrollY"); g.screenshot(path="work/page.png",full_page=True,clip=dict(x=0,y=0,width=390,height=y)); b.close()
def frames(ts):
    from playwright.sync_api import sync_playwright; T=times(); r=json.load(open(E/"route/frances.json",encoding="utf8")); L=json.load(open(E/"raw/frances.json"))[::6]; L.append(json.load(open(E/"raw/frances.json"))[-1]); o=dict(times=T,end=end(T),route=r,line=L,outline=json.load(open("src/outline.json")),shot="data:image/png;base64,"+base64.b64encode(open("work/page.png","rb").read()).decode())
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport=dict(width=1080,height=1920)); g.on("pageerror",lambda e:print("ERROR",e)); g.goto((H/"film.html").as_uri()); g.evaluate("o=>setup(o)",o)
        for t in ts: yield base64.b64decode(g.evaluate("t=>{draw(t);return c.toDataURL('image/jpeg',.96).split(',')[1]}",t))
        b.close()
if __name__=="__main__":
    m=sys.argv[1]; T=times(); Z=end(T)
    if m=="voice": voice()
    elif m=="shot": shot()
    elif m=="still":
        from PIL import Image; ts=[float(a) for a in sys.argv[2:]] or [0,1.2,T[1][0]-.3,T[1][0]+.6,T[1][1],T[2][0]+.9,T[2][1]+.2,T[3][0]-.2,T[3][0]+.8,T[3][1]-.2,Z-2.35,Z-.5]; S=Image.new("RGB",(6*330,2*582),"white")
        for i,f in enumerate(frames(ts)): S.paste(Image.open(io.BytesIO(f)).resize((324,576),Image.LANCZOS),(i%6*330,i//6*582))
        S.save("frames.jpg",quality=88); open("cover.jpg","wb").write(next(frames([T[1][1]]))); print([round(t,2) for t in ts],Z)
    else:
        n=round(Z*FPS); p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-c:v","mjpeg","-r",str(FPS),"-i","-","-i","work/sound.wav","-c:v","libx264","-preset","slow","-threads","2","-b:v","2800k","-maxrate","5500k","-bufsize","8000k","-pix_fmt","yuv420p","-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","aac","-b:a","192k","-t",str(Z),"-movflags","+faststart","camino.mp4"],stdin=subprocess.PIPE)
        for f in frames([i/FPS for i in range(n)]): p.stdin.write(f)
        p.stdin.close(); assert p.wait()==0; print(n,"frames",os.path.getsize("camino.mp4"))
