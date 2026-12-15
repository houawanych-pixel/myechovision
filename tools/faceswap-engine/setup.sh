#!/bin/bash
# My Echo Vision face-swap engine on a rented GPU pod (RunPod "Runpod PyTorch" template). Paste in the pod's Web Terminal.
set -e
cd /workspace
apt-get update -qq && apt-get install -y -qq ffmpeg > /dev/null
[ -d hov-facefusion ] || git clone --depth 1 https://github.com/houawanych-pixel/hov-facefusion.git
cd hov-facefusion
python install.py cuda@12 --skip-conda
pip install -q fastapi uvicorn python-multipart
curl -sL -o /workspace/server.py https://raw.githubusercontent.com/houawanych-pixel/myechovision/main/tools/faceswap-engine/server.py
cd /workspace
# Stop an engine that is already running (an older version would keep port 7870), then start the new one.
pkill -f "uvicorn server:app" || true
sleep 2
FACEFUSION_DIR=/workspace/hov-facefusion nohup uvicorn server:app --host 0.0.0.0 --port 7870 > engine.log 2>&1 &
echo "Engine starting on port 7870. Log: /workspace/engine.log"
