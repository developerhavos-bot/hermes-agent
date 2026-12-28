import json, os, pathlib, re, subprocess, sys, time, statistics
T = pathlib.Path(os.environ["RUNNER_TEMP"]).resolve(); work = T/"speed"; work.mkdir(exist_ok=True)
WIN = os.name == "nt"
def env(leg):
    h = T/f"home-{leg}"; e = dict(os.environ)
    for k in ("HERMES_HOME","PYTHONPATH","VIRTUAL_ENV"): e.pop(k, None)
    if WIN: e.update(LOCALAPPDATA=str(h/"Local"), APPDATA=str(h/"Roaming"), USERPROFILE=str(h), HERMES_HOME=str(h/"Local"/"hermes"))
    else: e.update(HOME=str(h), HERMES_HOME=str(h/".hermes"), XDG_CONFIG_HOME=str(h/".config"))
    for k in ("LOCALAPPDATA","APPDATA","HERMES_HOME"):
        if k in e and str(T) in e[k]: pathlib.Path(e[k]).mkdir(parents=True, exist_ok=True)
    h.mkdir(exist_ok=True); return e
LEGS = ("base","head")
for leg in LEGS:
    root = T/f"tree-{leg}"
    cmd = ["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(root/"setup-hermes.ps1"),"-RuntimeOnly"] if WIN else ["./setup-hermes.sh","--runtime-only"]
    r = subprocess.run(cmd, cwd=root, env=env(leg), stdin=subprocess.DEVNULL, stdout=open(work/f"setup-{leg}.log","wb"), stderr=subprocess.STDOUT)
    print("SETUP", leg, r.returncode, flush=True)
    if r.returncode: print((work/f"setup-{leg}.log").read_text(errors="replace")[-2500:]); sys.exit(1)
def run(leg, tag, *args):
    b = T/f"tree-{leg}"/".hermes"/"bin"; exe = next(b/n for n in ("hermes.exe","hermes.cmd","hermes") if (b/n).exists())
    log = work/f"{leg}-{tag}.log"; t = time.time()
    rc = subprocess.run([str(exe),*args], stdin=subprocess.DEVNULL, stdout=open(log,"wb"), stderr=subprocess.STDOUT, env=env(leg), cwd=work, timeout=900).returncode
    d = time.time()-t; text = log.read_text(encoding="utf-8", errors="replace"); st = {}
    for n, v in re.findall(r"STAGE (\S+) ([\d.]+)", text): st[n] = round(st.get(n,0)+float(v),1)
    print("RESULT", json.dumps({"leg":leg,"case":tag,"rc":rc,"s":round(d,1),"stages":st}), flush=True)
    if rc: print(text[-1500:], flush=True)
    return d
def fixture(name, dep):
    p = work/"fix"/name; p.mkdir(parents=True)
    (p/"plugin.yaml").write_text(f'name: {name}\nversion: "1.0.0"\ndescription: fixture\n' + (f"python_dependencies:\n  - {dep}\n" if dep else ""))
    (p/"__init__.py").write_text("def register(ctx):\n    pass\n")
    for a in (["init","-q"],["add","."],["-c","user.name=f","-c","user.email=f@f","commit","-qm","x"]): subprocess.run(["git",*a],cwd=p,check=True)
    return p.as_uri()
Y = ("--enable","--yes-deps"); nodep = fixture("nodep","")
DEPS = ["cowsay","pyfiglet","art","inflect","num2words"]; uri = {d: fixture("depfix-"+d,d) for d in DEPS}
for leg in LEGS: run(leg,"settle","plugins","install",nodep,*Y)
time.sleep(100)
S = {}
def both(i, case, *args):
    for leg in (LEGS if i%2==0 else LEGS[::-1]): S.setdefault((case,leg),[]).append(run(leg,f"{case}-{i}",*args))
for i in range(4):
    both(i,"rm","plugins","remove","nodep"); both(i,"nodep","plugins","install",nodep,*Y)
for i in range(4):
    both(i,"meshy","plugins","install","meshy",*Y); both(i,"spotify","plugins","install","spotify",*Y)
    both(i,"rm-m","plugins","remove","meshy"); both(i,"rm-s","plugins","remove","spotify")
for i,d in enumerate(DEPS): both(i,"dep-first" if i==0 else "dep","plugins","install",uri[d],*Y)
for case in ("nodep","meshy","spotify","dep-first","dep"):
    a,b = (statistics.median(S[(case,l)]) for l in LEGS)
    print(f"MEDIAN {sys.platform} {case} base={a:.1f} head={b:.1f} ({(b-a)/a*100:+.0f}%) n={len(S[(case,'base')])}", flush=True)
