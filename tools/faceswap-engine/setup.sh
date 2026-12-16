#!/bin/bash
# My Echo Vision face-swap engine on a rented GPU pod (RunPod "Runpod PyTorch" template). Paste in the pod's Web Terminal.
# Face swap only:   curl -fsSL <this file> | bash
# + Full character: curl -fsSL <this file> | FULL=1 bash   (80 GB GPU, 150 GB volume disk)
set -e
cd /workspace
# Jupyter terminals don't always get the pod's own settings (SWAP_KEY, RUNPOD_POD_ID, RUNPOD_API_KEY):
# read them from the pod's first process so the engine has its key and can stop the pod when idle.
for v in SWAP_KEY RUNPOD_POD_ID RUNPOD_API_KEY; do
  if [ -z "${!v}" ] && [ -r /proc/1/environ ]; then
    val=$(tr '\0' '\n' 2>/dev/null < /proc/1/environ | sed -n "s/^$v=//p" | head -1)
    [ -n "$val" ] && export "$v=$val"
  fi
done
if [ -z "$SWAP_KEY" ]; then
  # No key on the pod: ask for it (typing is hidden). Without a key anyone with the link could use your GPU.
  read -r -s -p "Type your SWAP_KEY pass phrase, then press Enter: " SWAP_KEY < /dev/tty; echo
  export SWAP_KEY
fi
[ -z "$SWAP_KEY" ] && { echo "No SWAP_KEY, so the engine was not started."; exit 1; }
echo "Engine key loaded (${#SWAP_KEY} characters)."
command -v ffmpeg > /dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg > /dev/null)
[ -d hov-facefusion ] || git clone --depth 1 https://github.com/houawanych-pixel/hov-facefusion.git
cd hov-facefusion
# The install takes minutes: do it once per pod, then skip it on every later run.
if [ ! -f /workspace/.ff_installed ] && ! python -c "import onnxruntime, fastapi, uvicorn, multipart" 2>/dev/null; then
  python install.py cuda@12 --skip-conda
  pip install -q fastapi uvicorn python-multipart
  touch /workspace/.ff_installed
else
  echo "Already installed, skipping the install."
fi
RAW=https://raw.githubusercontent.com/houawanych-pixel/myechovision/main/tools/faceswap-engine
curl -fsSL -o /workspace/server.py $RAW/server.py
cd /workspace
WAN_PY=python
if [ "$FULL" = "1" ]; then
  # Full character swap (Wan2.2-Animate-14B, about 72 GB). Its own Python env, so its package versions
  # don't break FaceFusion. Every step is skipped when it's already done on this pod.
  echo "Full character: setting up Wan2.2-Animate (first time takes a while)."
  if [ ! -d Wan2.2-Animate-14B/process_checkpoint ]; then
    free=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9)
    if [ "${free:-0}" -lt 85 ]; then
      echo "Only ${free} GB free on /workspace. Full character needs about 85 GB: make the pod's Volume Disk 150 GB."; exit 1
    fi
  fi
  [ -d hov-Wan2.2 ] || git clone --depth 1 https://github.com/houawanych-pixel/hov-Wan2.2.git
  if [ ! -f /workspace/.wan_installed ]; then
    python -m venv --system-site-packages /workspace/wanenv
    W=/workspace/wanenv/bin/python
    $W -m pip install -q setuptools wheel
    grep -v -e '^flash_attn' -e '^torch' hov-Wan2.2/requirements.txt > /tmp/wan_req.txt
    grep -v -e '^onnxruntime' -e 'sam2' -e '^decord' hov-Wan2.2/requirements_animate.txt >> /tmp/wan_req.txt
    # moviepy, einops, librosa: Wan imports them but doesn't list them.
    $W -m pip install -q -r /tmp/wan_req.txt onnxruntime-gpu moviepy einops librosa
    # decord has no wheel for newer Pythons; eva-decord is the same library, packaged for them.
    $W -m pip install -q decord 2>/dev/null || $W -m pip install -q eva-decord
    # SAM-2 at the version Wan pins. If its small CUDA add-on can't compile here, install the same code without it
    # (the add-on is optional: SAM-2 skips it with a warning).
    if ! $W -m pip install -q --no-build-isolation \
        "git+https://github.com/facebookresearch/sam2.git@0e78a118995e66bb27d78518c4bd9a3e95b4e266" 2>/tmp/sam2.err; then
      rm -rf /tmp/sam2src && git clone -q https://github.com/facebookresearch/sam2.git /tmp/sam2src
      git -C /tmp/sam2src checkout -q 0e78a118995e66bb27d78518c4bd9a3e95b4e266
      sed -i 's/^    ext_modules = \[CUDAExtension(.*/    ext_modules = []/' /tmp/sam2src/setup.py
      $W -m pip install -q --no-build-isolation /tmp/sam2src
    fi
    # flash-attn makes it faster; if no ready-made wheel fits this pod, Wan uses plain PyTorch attention instead.
    timeout 600 $W -m pip install -q --no-build-isolation --only-binary=:all: flash-attn 2>/dev/null \
      || timeout 600 $W -m pip install -q --no-build-isolation flash-attn 2>/dev/null || true
    touch /workspace/.wan_installed
  else
    echo "Wan already installed, skipping the install."
  fi
  if ! /workspace/wanenv/bin/python -c "import flash_attn" 2>/dev/null; then
    curl -fsSL -o /workspace/wan_noflash.py $RAW/wan_noflash.py
    /workspace/wanenv/bin/python /workspace/wan_noflash.py /workspace/hov-Wan2.2
  fi
  if [ ! -d Wan2.2-Animate-14B/process_checkpoint ]; then
    echo "Downloading Wan2.2-Animate-14B (about 72 GB)..."
    /workspace/wanenv/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('Wan-AI/Wan2.2-Animate-14B', local_dir='/workspace/Wan2.2-Animate-14B')"
  fi
  WAN_PY=/workspace/wanenv/bin/python
  echo "Full character ready."
fi
# Stop an engine that is already running (an older version would keep port 7870), then start the new one.
pkill -f "uvicorn server:app" || true
sleep 2
FACEFUSION_DIR=/workspace/hov-facefusion WAN_DIR=/workspace/hov-Wan2.2 WAN_CKPT=/workspace/Wan2.2-Animate-14B WAN_PY=$WAN_PY nohup uvicorn server:app --host 0.0.0.0 --port 7870 > engine.log 2>&1 &
echo "Engine starting on port 7870. Log: /workspace/engine.log"
