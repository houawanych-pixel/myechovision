"""My Echo Vision face-swap engine (owner's PC).

Runs FaceFusion (houawanych-pixel/hov-facefusion) headless behind two endpoints the app calls:
  GET  /health          -> {"ok": true}
  POST /swap            -> form fields: source (face image), target (video), model; returns the swapped MP4
                           (waits for the result: fine on a home PC, but RunPod's link cuts requests after ~100 s)
  POST /jobs            -> same fields; returns {"id"} at once and swaps in the background
  GET  /jobs/{id}       -> {"status": queued|converting|swapping|done|error, "error", "seconds"}
  GET  /jobs/{id}/video -> the swapped MP4 (then everything for that job is deleted)
Only the My Echo Vision site may call it (CORS). Faces: your own, your own characters, or people who said yes.
"""
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

FACEFUSION_DIR = Path(os.environ.get("FACEFUSION_DIR", r"D:\hov-facefusion"))
MODELS = {"ghost_1_256", "ghost_2_256", "ghost_3_256", "hyperswap_1b_256", "inswapper_128"}
MAX_BYTES = 100_000_000
SWAP_KEY = os.environ.get("SWAP_KEY", "")          # a pass phrase only the owner's app knows (rented GPUs are public)
PROVIDERS = os.environ.get("FF_PROVIDERS", "cuda")  # cuda on an NVIDIA card

IDLE_MIN = float(os.environ.get("IDLE_MIN", "20"))  # on a rented RunPod GPU: stop the pod after this long unused
_last = time.time()


def _stop_pod():
    """Stop this RunPod pod (it stops charging for the GPU). Only on RunPod; does nothing on a home PC."""
    pod = os.environ.get("RUNPOD_POD_ID")
    if pod:
        subprocess.run(["runpodctl", "stop", "pod", pod], capture_output=True, timeout=60)
    return bool(pod)


def _watchdog():
    while True:
        time.sleep(60)
        if os.environ.get("RUNPOD_POD_ID") and time.time() - _last > IDLE_MIN * 60:
            _stop_pod()


threading.Thread(target=_watchdog, daemon=True).start()

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://myechovision.com", "https://www.myechovision.com", "https://houawanych-pixel.github.io"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    allow_credentials=False,
)


@app.get("/health")
def health():
    return {"ok": (FACEFUSION_DIR / "facefusion.py").exists()}


@app.post("/stop")
def stop(x_swap_key: str = Header("")):
    """The app's Stop button: shuts off the rented GPU so it stops charging."""
    if SWAP_KEY and x_swap_key != SWAP_KEY:
        raise HTTPException(403, "Wrong engine key.")
    threading.Timer(2.0, _stop_pod).start()
    return {"stopping": bool(os.environ.get("RUNPOD_POD_ID"))}


JOBS = {}


def _check_key(k):
    if not SWAP_KEY and os.environ.get("RUNPOD_POD_ID"):
        raise HTTPException(403, "The engine has no SWAP_KEY. Run the setup command again on the pod.")
    if SWAP_KEY and k != SWAP_KEY:
        raise HTTPException(403, "Wrong engine key.")


async def _save_inputs(source, source2, target, model):
    if model not in MODELS:
        raise HTTPException(400, "Unknown model.")
    work = Path(tempfile.mkdtemp(prefix="ev-swap-"))
    faces = []
    for n, up in enumerate([source, source2]):
        if up is None:
            continue
        data = await up.read()
        if len(data) > MAX_BYTES:
            shutil.rmtree(work, ignore_errors=True)
            raise HTTPException(413, "File too big (100 MB max).")
        dst = work / (f"face{n}" + (Path(up.filename or "face.png").suffix.lower() or ".png"))
        dst.write_bytes(data)
        faces.append(dst)
    data = await target.read()
    if len(data) > MAX_BYTES:
        shutil.rmtree(work, ignore_errors=True)
        raise HTTPException(413, "File too big (100 MB max).")
    tgt = work / ("clip" + (Path(target.filename or "clip.mp4").suffix.lower() or ".mp4"))
    tgt.write_bytes(data)
    return work, tgt, faces


def _process(work, tgt, faces, model, job=None):
    """Convert the clip, then swap. Returns the result path or raises RuntimeError."""
    global _last
    if job is not None:
        job["status"] = "converting"
    # Phones often record HEVC/H.265 or odd formats: turn any clip into a plain H.264 MP4, first 15 seconds,
    # at most 1080 px tall, so FaceFusion (and the phone that plays the result) can read it.
    norm = work / "clip_h264.mp4"
    conv = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tgt), "-t", "15",
                           "-vf", "scale=-2:'min(1080,ih)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(norm)],
                          capture_output=True, text=True, timeout=300)
    if conv.returncode != 0 or not norm.exists():
        raise RuntimeError("That video could not be read: " + conv.stderr[-300:])
    if job is not None:
        job["status"] = "swapping"
    # One face: swap it. Two faces (two people in the clip): the first photo goes on the person on the left,
    # the second on the person on the right, one pass each.
    cur = norm
    for n, face in enumerate(faces):
        out = work / f"out{n}.mp4"
        cmd = [
            "python", "facefusion.py", "headless-run",
            "--processors", "face_swapper", *(["face_enhancer"] if n == len(faces) - 1 else []),
            "--face-swapper-model", model,
            "--execution-providers", PROVIDERS,
            "-s", str(face), "-t", str(cur), "-o", str(out),
        ]
        if len(faces) > 1:
            cmd += ["--face-selector-mode", "reference", "--face-selector-order", "left-right",
                    "--reference-face-position", str(n)]
        run = subprocess.run(cmd, cwd=FACEFUSION_DIR, capture_output=True, text=True, timeout=1800)
        _last = time.time()
        if run.returncode != 0 or not out.exists():
            raise RuntimeError("FaceFusion failed: " + (run.stderr or run.stdout)[-400:])
        cur = out
    return cur


def _run_job(jid):
    job = JOBS[jid]
    try:
        job["out"] = _process(job["work"], job["tgt"], job["faces"], job["model"], job)
        job["status"] = "done"
    except Exception as e:  # noqa: BLE001
        job["status"], job["error"] = "error", str(e)[-500:]
        shutil.rmtree(job["work"], ignore_errors=True)
    job["ended"] = time.time()


def _sweep():
    """Jobs nobody collected are deleted after an hour."""
    for jid, j in list(JOBS.items()):
        if j.get("ended") and time.time() - j["ended"] > 3600:
            shutil.rmtree(j["work"], ignore_errors=True)
            JOBS.pop(jid, None)


@app.post("/jobs")
async def new_job(source: UploadFile = File(...), target: UploadFile = File(...), model: str = Form("ghost_2_256"),
                  source2: UploadFile | None = File(None), x_swap_key: str = Header("")):
    global _last
    _check_key(x_swap_key)
    _last = time.time()
    _sweep()
    work, tgt, faces = await _save_inputs(source, source2, target, model)
    jid = uuid.uuid4().hex[:12]
    JOBS[jid] = {"status": "queued", "work": work, "tgt": tgt, "faces": faces, "model": model, "start": time.time()}
    threading.Thread(target=_run_job, args=(jid,), daemon=True).start()
    return {"id": jid}


@app.get("/jobs/{jid}")
def job_status(jid: str, x_swap_key: str = Header("")):
    global _last
    _check_key(x_swap_key)
    j = JOBS.get(jid)
    if not j:
        raise HTTPException(404, "That swap is gone (the engine restarted, or it was already collected).")
    _last = time.time()
    return {"status": j["status"], "error": j.get("error", ""), "seconds": round(time.time() - j["start"])}


@app.get("/jobs/{jid}/video")
def job_video(jid: str, x_swap_key: str = Header("")):
    _check_key(x_swap_key)
    j = JOBS.get(jid)
    if not j or j["status"] != "done":
        raise HTTPException(404, "Not ready.")
    JOBS.pop(jid, None)
    # Nothing is kept on the engine: the photos, the clip and the result are deleted as soon as it's sent back.
    return FileResponse(j["out"], media_type="video/mp4", filename="faceswap.mp4",
                        background=BackgroundTask(shutil.rmtree, j["work"], ignore_errors=True))


@app.post("/swap")
async def swap(source: UploadFile = File(...), target: UploadFile = File(...), model: str = Form("ghost_2_256"),
               source2: UploadFile | None = File(None), x_swap_key: str = Header("")):
    global _last
    _check_key(x_swap_key)
    _last = time.time()
    work, tgt, faces = await _save_inputs(source, source2, target, model)
    try:
        out = _process(work, tgt, faces, model)
    except RuntimeError as e:
        shutil.rmtree(work, ignore_errors=True)
        raise HTTPException(500, str(e))
    return FileResponse(out, media_type="video/mp4", filename="faceswap.mp4",
                        background=BackgroundTask(shutil.rmtree, work, ignore_errors=True))
