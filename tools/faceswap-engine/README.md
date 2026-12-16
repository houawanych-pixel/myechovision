# My Echo Vision · face-swap engine

The face swap in My Echo Vision (Cast → 🎭 Video character · face swap, owner device only) sends a face
picture and a short clip here, to the owner's own PC, which runs FaceFusion and sends the swapped video back.
Nothing is swapped on the website itself.

Needs: a PC with an NVIDIA graphics card (8 GB+), Python 3.10+, ffmpeg, the hov-facefusion fork installed
(see docs.facefusion.io/installation), and a Cloudflare tunnel so the phone can reach it.

    pip install fastapi uvicorn python-multipart
    set FACEFUSION_DIR=D:\hov-facefusion
    uvicorn server:app --host 127.0.0.1 --port 7870
    cloudflared tunnel --url http://localhost:7870

Paste the tunnel address into the app's "Swap engine address" box.

Models: GHOST (ghost_1/2/3_256) are Apache-2.0, OK for things you sell. HyperSwap and inswapper are for testing only
(non-commercial licences). Only swap faces you have the right to use: your own, your own characters, or people who said yes.

## Rented GPU instead (RunPod, pay by the second)

1. Sign up at runpod.io and add a little credit ($10 lasts a long time).
2. Pods → Deploy → Community Cloud → RTX 3090 or 4090 → template "Runpod PyTorch".
   Edit template: Expose HTTP Ports = 7870. Add environment variable SWAP_KEY = a pass phrase you make up.
3. When it's running: Connect → Web Terminal, paste setup.sh (in this folder) and wait.
4. Connect → HTTP Service 7870 gives the address (https://<pod-id>-7870.proxy.runpod.net).
   Put it and your SWAP_KEY in the app's face swap page.
5. STOP the pod when you're done: tap "Stop the GPU" on the face swap page (or Stop in RunPod).
   It also stops itself after 20 minutes unused (IDLE_MIN). A stopped pod only costs a little for its disk;
   press Start in RunPod and paste setup.sh again to use it next time.

## Full character (Wan2.2-Animate-14B)

Replaces the whole person in a clip (body, outfit, face) with one full-body picture, keeping the motion.
One person per clip; the first 10 seconds are used. Code: houawanych-pixel/hov-Wan2.2 (Apache-2.0).

- Pod: an 80 GB GPU (A100 or H100), **Volume Disk 150 GB** (the model is about 72 GB).
- Setup: `curl -fsSL <setup.sh link> | FULL=1 bash`. It adds a separate Python env (`/workspace/wanenv`) so Wan's
  package versions don't break FaceFusion, downloads the model once, and skips everything already done.
- If no flash-attn wheel fits the pod, `wan_noflash.py` lets Wan use plain PyTorch attention (slower, same result).
- 48 GB cards: the engine switches to 480p and puts the text model on the CPU (untested).
- The pod doesn't auto-stop while a job is running.
