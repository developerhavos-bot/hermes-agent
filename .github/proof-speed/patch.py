"""Throwaway: print stage timings (same patch on every leg)."""
import pathlib, sys
root = pathlib.Path(sys.argv[1])
p = root/"pm/environment.py"; s = p.read_text(encoding="utf-8")
a = "    def _run(self, args: list[str], *, cwd: Path, timeout: int) -> subprocess.CompletedProcess:\n"
assert a in s
s = s.replace(a, a.replace("def _run(", "def _run(") + '        t0 = time.time()\n        try:\n            return self._run_timed(args, cwd=cwd, timeout=timeout)\n        finally:\n            print(f"STAGE uv-{args[0]} {time.time()-t0:.2f}", file=sys.stderr, flush=True)\n\n' + a.replace("_run(", "_run_timed("), 1)
p.write_text(s, encoding="utf-8")
p = root/"pm/workspace.py"; s = p.read_text(encoding="utf-8")
s += '''

def _timed(name):
    import functools, sys, time
    fn = globals().get(name)
    if fn is None:
        return
    @functools.wraps(fn)
    def run(*a, **k):
        t0 = time.time()
        try:
            return fn(*a, **k)
        finally:
            print(f"STAGE {name} {time.time()-t0:.2f}", file=sys.stderr, flush=True)
    globals()[name] = run
for _n in ("_copy_core_inputs", "lock_and_sync"):
    _timed(_n)
'''
p.write_text(s, encoding="utf-8")
