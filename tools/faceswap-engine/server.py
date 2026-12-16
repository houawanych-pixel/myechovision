"""My Echo Vision face-swap engine (owner's PC).

Runs FaceFusion (houawanych-pixel/hov-facefusion) headless behind two endpoints the app calls:
  GET  /health          -> {"ok": true}
  POST /swap            -> form fields: source (face image), target (video), model; returns the swapped MP4
                           (waits for the result: fine on a home PC, but RunPod's link cuts requests after ~100 s)
  POST /jobs            -> same fields; returns {"id"} at once and swaps in the background
  GET  /jobs/{id}       -> {"status": queued|converting|swapping|done|error, "error", "seconds"}
  GET  /jobs/{id}/video -> the swapped MP4 (then everything for that job is deleted)
POST /jobs with mode=full: "Full character" swap. One full-body picture of the character replaces the person in the
video (body, outfit and face), keeping the motion. Uses Wan2.2-Animate-14B (houawanych-pixel/hov-Wan2.2,
Apache-2.0) in replacement mode. One person per video. Needs the Wan files on the pod (setup.sh with FULL=1).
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

WAN_DIR = Path(os.environ.get("WAN_DIR", "/workspace/hov-Wan2.2"))
WAN_CKPT = Path(os.environ.get("WAN_CKPT", "/workspace/Wan2.2-Animate-14B"))
WAN_PY = os.environ.get("WAN_PY", "python")          # the Wan venv's python (its own package versions)
FULL_MAX_S = float(os.environ.get("FULL_MAX_S", "10"))  # full character: longest clip, in seconds (it's slow)
GPU = threading.Lock()                               # one GPU job at a time; the others wait in the queue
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
        busy = any(j["status"] not in ("done", "error") for j in list(JOBS.values()))
        if os.environ.get("RUNPOD_POD_ID") and not busy and time.time() - _last > IDLE_MIN * 60:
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
    return {"ok": (FACEFUSION_DIR / "facefusion.py").exists(), "full": _full_ready()}


def _full_ready():
    return (WAN_DIR / "generate.py").exists() and (WAN_CKPT / "process_checkpoint").is_dir()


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


async def _save_inputs(source, source2, target, model, mode="face"):
    if mode == "full":
        if not _full_ready():
            raise HTTPException(409, "Full character isn't installed on this engine. Run the setup command with FULL=1.")
        source2 = None
    elif model not in MODELS:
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


def _gpu_mem_gb():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout.split()
        return int(out[0]) / 1024
    except Exception:  # noqa: BLE001
        return 0


def _full(work, norm, char, job=None):
    """Full character: Wan2.2-Animate replacement. Returns the result path or raises RuntimeError."""
    global _last
    big = _gpu_mem_gb() >= 70           # 80 GB cards: 720p. Smaller (48 GB): 480p and the text model on the CPU.
    area = ["1280", "720"] if big else ["832", "480"]
    proc = work / "process"
    if job is not None:
        job["status"] = "preparing"
    pre = subprocess.run([WAN_PY, "wan/modules/animate/preprocess/preprocess_data.py",
                          "--ckpt_path", str(WAN_CKPT / "process_checkpoint"), "--video_path", str(norm),
                          "--refer_path", str(char), "--save_path", str(proc), "--resolution_area", *area,
                          "--iterations", "3", "--k", "7", "--w_len", "1", "--h_len", "1", "--replace_flag"],
                         cwd=WAN_DIR, capture_output=True, text=True, timeout=3600)
    _last = time.time()
    if pre.returncode != 0 or not (proc / "src_ref.png").exists():
        raise RuntimeError("Reading the body failed (one person, whole body in view?): " + (pre.stderr or pre.stdout)[-400:])
    if job is not None:
        job["status"] = "generating"
    raw = work / "full_raw.mp4"
    cmd = [WAN_PY, "generate.py", "--task", "animate-14B", "--ckpt_dir", str(WAN_CKPT), "--src_root_path", str(proc),
           "--refert_num", "1", "--replace_flag", "--use_relighting_lora", "--offload_model", "True",
           "--convert_model_dtype", "--save_file", str(raw)]
    if not big:
        cmd.append("--t5_cpu")
    gen = subprocess.run(cmd, cwd=WAN_DIR, capture_output=True, text=True, timeout=3 * 3600)
    _last = time.time()
    if gen.returncode != 0 or not raw.exists():
        raise RuntimeError("Drawing the character failed: " + (gen.stderr or gen.stdout)[-400:])
    # Wan's video has no sound: put the clip's own sound back on (if it had any).
    out = work / "full.mp4"
    mux = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-i", str(norm), "-map", "0:v",
                          "-map", "1:a?", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart",
                          str(out)], capture_output=True, text=True, timeout=300)
    return out if mux.returncode == 0 and out.exists() else raw


def _process(work, tgt, faces, model, job=None, mode="face"):
    """Convert the clip, then swap. Returns the result path or raises RuntimeError."""
    global _last
    if job is not None:
        job["status"] = "queued"
    with GPU:
        return _process_now(work, tgt, faces, model, job, mode)


def _process_now(work, tgt, faces, model, job, mode):
    global _last
    if job is not None:
        job["status"] = "converting"
    # Phones often record HEVC/H.265 or odd formats: turn any clip into a plain H.264 MP4, first 15 seconds,
    # at most 1080 px tall, so FaceFusion (and the phone that plays the result) can read it.
    norm = work / "clip_h264.mp4"
    conv = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tgt),
                           "-t", str(FULL_MAX_S if mode == "full" else 15),
                           "-vf", "scale=-2:'min(1080,ih)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(norm)],
                          capture_output=True, text=True, timeout=300)
    if conv.returncode != 0 or not norm.exists():
        raise RuntimeError("That video could not be read: " + conv.stderr[-300:])
    if mode == "full":
        return _full(work, norm, faces[0], job)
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
        job["out"] = _process(job["work"], job["tgt"], job["faces"], job["model"], job, job.get("mode", "face"))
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
                  source2: UploadFile | None = File(None), mode: str = Form("face"), x_swap_key: str = Header("")):
    global _last
    _check_key(x_swap_key)
    if mode not in ("face", "full"):
        raise HTTPException(400, "Unknown mode.")
    _last = time.time()
    _sweep()
    work, tgt, faces = await _save_inputs(source, source2, target, model, mode)
    jid = uuid.uuid4().hex[:12]
    JOBS[jid] = {"status": "queued", "work": work, "tgt": tgt, "faces": faces, "model": model, "mode": mode,
                 "start": time.time()}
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
