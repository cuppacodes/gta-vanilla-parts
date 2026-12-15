"""Build every car's parts .blend + catalog json from <lib>/raw, several Blender processes at once.

    python build_all.py <library dir> [workers] [car ...]

Skips cars that already have a catalog json (delete it to rebuild). Failures go to <lib>/build_failures.txt.
Set the BLENDER env var to blender.exe if it is not in the default install folder.
"""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

lib = sys.argv[1]
workers = int(sys.argv[2]) if len(sys.argv) > 2 else 8
only = sys.argv[3:]
blender = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
here = os.path.dirname(os.path.abspath(__file__))
raw = os.path.join(lib, "raw")
os.makedirs(os.path.join(lib, "catalog"), exist_ok=True)
cars = sorted(d for d in os.listdir(raw) if not d.startswith("_") and os.path.exists(os.path.join(raw, d, d + ".yft.xml")))
if only:
    cars = [c for c in cars if c in only]
todo = [c for c in cars if not os.path.exists(os.path.join(lib, "catalog", c + ".json"))]
print(f"{len(cars)} cars, {len(todo)} to build, {workers} workers", flush=True)
env = dict(os.environ); env.pop("PYTHONPATH", None)
fails = []
t0 = time.time()

def run(car):
    p = subprocess.run([blender, "--background", "--python-exit-code", "1", "--python", os.path.join(here, "build_car.py"),
                        "--", lib, car], capture_output=True, text=True, env=env, timeout=900)
    ok = os.path.exists(os.path.join(lib, "catalog", car + ".json")) and p.returncode == 0
    if not ok:
        tail = (p.stdout + p.stderr).strip().splitlines()[-6:]
        fails.append(car + ": " + " | ".join(tail))
    return car, ok

done = 0
with ThreadPoolExecutor(workers) as ex:
    for car, ok in ex.map(run, todo):
        done += 1
        if done % 25 == 0 or not ok:
            print(f"[{done}/{len(todo)}] {car} {'ok' if ok else 'FAIL'}  {int(time.time() - t0)}s", flush=True)
with open(os.path.join(lib, "build_failures.txt"), "w") as f:
    f.write("\n".join(fails))
print(f"done: {len(todo) - len(fails)} built, {len(fails)} failed in {int(time.time() - t0)}s")
