import json, os, pathlib, re, shutil, subprocess, sys, time
root = pathlib.Path(sys.argv[1]).resolve(); leg = sys.argv[2]
work = pathlib.Path(os.environ["RUNNER_TEMP"])/"speed"; work.mkdir(exist_ok=True)
b = root/".hermes/bin"; exe = next(b/n for n in ("hermes.exe","hermes.cmd","hermes") if (b/n).exists())
def run(tag, *args):
    log = work/f"{tag}.log"; t = time.time()
    with open(log,"wb") as f:
        rc = subprocess.run([str(exe), *args], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, timeout=900, cwd=str(work)).returncode
    d = time.time()-t; text = log.read_text(encoding="utf-8", errors="replace")
    st = {}
    for n, v in re.findall(r"STAGE (\S+) ([\d.]+)", text): st[n] = round(st.get(n,0)+float(v),2)
    print("RESULT", json.dumps({"leg":leg,"os":sys.platform,"cpus":os.cpu_count(),"case":tag,"rc":rc,"s":round(d,1),"stages":st}), flush=True)
    if rc: print(text[-1500:], flush=True)
def fixture(name, dep):
    p = work/"fix"/name; p.mkdir(parents=True)
    (p/"plugin.yaml").write_text(f'name: {name}\nversion: "1.0.0"\ndescription: fixture\n' + (f"python_dependencies:\n  - {dep}\n" if dep else ""))
    (p/"__init__.py").write_text("def register(ctx):\n    pass\n")
    for a in (["init","-q"],["add","."],["-c","user.name=f","-c","user.email=f@f","commit","-qm","x"]): subprocess.run(["git",*a],cwd=p,check=True)
    return p.as_uri()
nodep = fixture("nodep", ""); deps = {d: fixture("depfix-"+d, d) for d in ("cowsay","pyfiglet","art")}
run("warmup","plugins","list")
run("settle","plugins","install",nodep,"--enable","--yes-deps")
time.sleep(90)
for i in (1,2,3):
    run(f"rm{i}","plugins","remove","nodep"); run(f"nodep{i}","plugins","install",nodep,"--enable","--yes-deps")
run("catalog-meshy","plugins","install","meshy","--enable","--yes-deps")
run("catalog-spotify","plugins","install","spotify","--enable","--yes-deps")
run("catalog-tldr","plugins","install","tldr","--enable","--yes-deps")
for d,u in deps.items(): run("dep-"+d,"plugins","install",u,"--enable","--yes-deps")
