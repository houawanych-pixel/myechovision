"""My Echo Vision face-swap engine (owner's PC).

Runs FaceFusion (houawanych-pixel/hov-facefusion) headless behind two endpoints the app calls:
  GET  /health          -> {"ok": true}
  POST /swap            -> form fields: source (face image), target (video, <= 15 s), model
                           returns the swapped MP4
Only the My Echo Vision site may call it (CORS). Faces: your own, your own characters, or people who said yes.
"""
import os
import shutil
import subprocess
import tempfile
import threading
import time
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


@app.post("/swap")
async def swap(source: UploadFile = File(...), target: UploadFile = File(...), model: str = Form("ghost_2_256"),
               source2: UploadFile | None = File(None), x_swap_key: str = Header("")):
    global _last
    _last = time.time()
    if SWAP_KEY and x_swap_key != SWAP_KEY:
        raise HTTPException(403, "Wrong engine key.")
    if model not in MODELS:
        raise HTTPException(400, "Unknown model.")
    work = Path(tempfile.mkdtemp(prefix="ev-swap-"))
    tgt = work / ("clip" + Path(target.filename or "clip.mp4").suffix.lower())
    faces = []
    for n, up in enumerate([source, source2]):
        if up is None:
            continue
        dst = work / (f"face{n}" + Path(up.filename or "face.png").suffix.lower())
        data = await up.read()
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "File too big (100 MB max).")
        dst.write_bytes(data)
        faces.append(dst)
    data = await target.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File too big (100 MB max).")
    tgt.write_bytes(data)
    # Phones often record HEVC/H.265 or odd formats: turn any clip into a plain H.264 MP4, first 15 seconds,
    # at most 1080 px tall, so FaceFusion (and the phone that plays the result) can read it.
    norm = work / "clip_h264.mp4"
    conv = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tgt), "-t", "15",
                           "-vf", "scale=-2:'min(1080,ih)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(norm)],
                          capture_output=True, text=True, timeout=300)
    if conv.returncode != 0 or not norm.exists():
        shutil.rmtree(work, ignore_errors=True)
        raise HTTPException(400, "That video could not be read: " + conv.stderr[-300:])
    tgt = norm
    # One face: swap it. Two faces (two people in the clip): the first photo goes on the person on the left,
    # the second on the person on the right, one pass each.
    cur = tgt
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
        if run.returncode != 0 or not out.exists():
            shutil.rmtree(work, ignore_errors=True)
            raise HTTPException(500, "FaceFusion failed: " + (run.stderr or run.stdout)[-400:])
        cur = out
    _last = time.time()
    # Nothing is kept on the engine: the photos, the clip and the result are deleted as soon as it's sent back.
    return FileResponse(cur, media_type="video/mp4", filename="faceswap.mp4",
                        background=BackgroundTask(shutil.rmtree, work, ignore_errors=True))
