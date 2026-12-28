import sys,os,time,shutil,tempfile,subprocess
from concurrent.futures import ThreadPoolExecutor
src=sys.argv[1]; DIRS=["plugin-catalog","hermes_cli","agent","optional-skills","gateway","plugins","tools","skills","persistence","tui_gateway","pm"]
def walk(dst):
    out=[]
    for d in DIRS:
        for r,n,f in os.walk(os.path.join(src,d)):
            n[:]=[x for x in n if x!="__pycache__"]
            t=os.path.join(dst,os.path.relpath(r,src)); os.makedirs(t,exist_ok=True)
            out+=[(os.path.join(r,x),os.path.join(t,x)) for x in f]
    return out
def plain(a): shutil.copyfile(*a); shutil.copystat(*a)
def c2(a): shutil.copy2(*a)
def rw(a):
    with open(a[0],"rb",buffering=0) as f: b=f.read()
    with open(a[1],"wb",buffering=0) as f: f.write(b)
def rwt(a):
    rw(a); s=os.stat(a[0]); os.utime(a[1],ns=(s.st_atime_ns,s.st_mtime_ns))
def link(a): os.link(*a)
def run(name,fn,w):
    d=tempfile.mkdtemp(dir=os.environ.get("RUNNER_TEMP")); t=time.time(); L=walk(d)
    if w==1:
        for a in L: fn(a)
    else:
        with ThreadPoolExecutor(w) as p: list(p.map(fn,L,chunksize=1))
    print(f"COPY {sys.platform} {name} w={w} n={len(L)} {time.time()-t:.2f}",flush=True); shutil.rmtree(d,ignore_errors=True)
run("warm",c2,1)
def trees(w):
    d=tempfile.mkdtemp(dir=os.environ.get("RUNNER_TEMP")); t=time.time()
    with ThreadPoolExecutor(w) as p: list(p.map(lambda x: shutil.copytree(os.path.join(src,x),os.path.join(d,x),ignore=shutil.ignore_patterns("__pycache__")),DIRS))
    print(f"COPY {sys.platform} trees w={w} {time.time()-t:.2f}",flush=True); shutil.rmtree(d,ignore_errors=True)
for r in range(2):
    for w in (1,4,8): trees(w)
for r in range(2):
    for name,fn in (("copy2",c2),("plain",plain),("rwt",rwt)):
        for w in (1,4,8,16): run(name,fn,w)
    run("link",link,1)
if sys.platform=="darwin":
    d=tempfile.mkdtemp(); t=time.time()
    for x in DIRS: subprocess.run(["cp","-cRp",os.path.join(src,x),d])
    print("COPY darwin cp-c",round(time.time()-t,2),flush=True)
