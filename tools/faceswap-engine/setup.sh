#!/bin/bash
# My Echo Vision face-swap engine on a rented GPU pod (RunPod "Runpod PyTorch" template). Paste in the pod's Web Terminal.
set -e
cd /workspace
# Jupyter terminals don't always get the pod's own settings (SWAP_KEY, RUNPOD_POD_ID, RUNPOD_API_KEY):
# read them from the pod's first process so the engine has its key and can stop the pod when idle.
for v in SWAP_KEY RUNPOD_POD_ID RUNPOD_API_KEY; do
  if [ -z "${!v}" ] && [ -r /proc/1/environ ]; then
    val=$(tr '\0' '\n' < /proc/1/environ | sed -n "s/^$v=//p" | head -1)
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
curl -sL -o /workspace/server.py https://raw.githubusercontent.com/houawanych-pixel/myechovision/main/tools/faceswap-engine/server.py
cd /workspace
# Stop an engine that is already running (an older version would keep port 7870), then start the new one.
pkill -f "uvicorn server:app" || true
sleep 2
FACEFUSION_DIR=/workspace/hov-facefusion nohup uvicorn server:app --host 0.0.0.0 --port 7870 > engine.log 2>&1 &
echo "Engine starting on port 7870. Log: /workspace/engine.log"
