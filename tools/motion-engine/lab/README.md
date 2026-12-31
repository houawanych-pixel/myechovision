# Test bench for the motion engine
Scripts used to measure and film every change. Paths point at a scratch folder (`/home/claude/mocap/fight` next to a copy of the engine in `webpy`); change them when that folder is somewhere else. No films and no captured data are stored here.

Judges (known answer or marked by eye): `ktruth` kicks, `cuttest` cameras after cuts, `btest` + `boxaudit` + `hook` arms of real captured boxers on unseen takes, `downtest` lying legs, `ref` hits against a list made by eye.
Rulers (no known answer): `framing` 3D against the film in pixels, `kicks` which side of the leg a kick lands, `flick` jumps and shake, `crook` impossible joints, `plant` standing feet, `elbow`, `stand`, `lock`.
Films: `top2.js`, `cam3.js` (the film's camera, the room with cameras), `swap.js` (other characters, clean stage), `samefilm.py`, `kickfilm.py`.
Whole page, phone size: `real6.js` one camera, `real7.js` cuts and close-ups, `grab.js` keeps the raw sightings. `pack.py` puts the engine into `app/motion/engine.zip`.
The real boxers come from the CMU motion capture database (`cmu.py` reads it, `teach.py` builds `fighters.npz`): free to use, the data itself may not be sold.
