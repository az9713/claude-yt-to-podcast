"""Resumable render: one WAV per paragraph in episodes/ID/parts/, then raw.mp3 and check.log. Stops by itself when memory is short; run it again.
Usage (podcast venv): python -X utf8 render_low.py ID      (ponytail: fixed limits: 2500 MB free to start, 700 MB to go on, 9.3 minutes)"""
import ctypes, os, subprocess, sys, time
from pathlib import Path
T0 = time.time()
E = Path(__file__).parent / "episodes" / sys.argv[1]
S = Path(__file__).parent / "scripts"
WIN = os.name == "nt"
if WIN:  # WinGet does not put ffmpeg on PATH; on a Mac, Homebrew does
    FF = next(Path(os.environ["LOCALAPPDATA"]).glob("Microsoft/WinGet/Packages/Gyan.FFmpeg*/*/bin"))
    os.environ["PATH"] += os.pathsep + str(FF)
os.environ.setdefault("OMP_NUM_THREADS", "4")
class M(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("tp", "ap", "tc", "ac", "tv", "av", "ae")]
def free_mb():
    if WIN:
        m = M(); m.l = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return min(m.ap, m.ac) // 2**20
    try:  # macOS: percent of memory that is available, and total bytes
        level, size = subprocess.run(["sysctl", "-n", "kern.memorystatus_level", "hw.memsize"], capture_output=True, text=True).stdout.split()
        return int(size) * int(level) // 100 // 2**20
    except (OSError, ValueError):
        return 10**6  # not known: do not block the render
def need(mb):
    if free_mb() < mb: sys.exit(f"{E.name}: memory low, stopped, run again later")
    if time.time() - T0 > 560: sys.exit(f"{E.name}: time limit, run again")
need(2500)
sys.path.insert(0, str(S))
import numpy as np, soundfile as sf
from make_audio import SR, apply_pronounce, join, load_pronounce
paras = [x.strip() for x in (E / "script.txt").read_text(encoding="utf-8").split("\n\n") if x.strip()]
pairs = load_pronounce(E / "pronounce.txt")
D = E / "parts"; D.mkdir(exist_ok=True)
files = [D / f"{i:02d}.wav" for i in range(len(paras))]
pipe = None
for f, para in zip(files, paras):
    if f.exists(): continue
    need(700)
    if pipe is None:
        from kokoro import KPipeline
        pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    t = time.time()
    audio = np.concatenate([np.asarray(a, dtype=np.float32) for _, _, a in pipe(apply_pronounce(para, pairs), voice="af_heart", speed=1.0)])
    sf.write(f.with_suffix(".tmp"), audio, SR, format="WAV"); f.with_suffix(".tmp").replace(f)
    print(f"{E.name} {f.stem}/{len(paras)-1} {time.time()-t:.0f} s", flush=True)
pipe = None
audio = join([sf.read(f, dtype="float32")[0] for f in files], 0.4)
sf.write(E / "raw.wav", audio, SR)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", E / "raw.wav", "-ac", "1", "-b:a", "128k", E / "raw.mp3"], check=True)
print(f"{E.name} raw.mp3 {len(audio)/SR:.0f} s of audio", flush=True)
need(700)
with open(E / "check.log", "w", encoding="utf-8") as log:
    subprocess.run([sys.executable, "-X", "utf8", S / "check_audio.py", E / "script.txt", E / "raw.mp3"], stdout=log, stderr=subprocess.DEVNULL, check=True)
print((E / "check.log").read_text(encoding="utf-8").splitlines()[0])
