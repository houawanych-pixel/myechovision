# Motion studio: what it is built on
- Hova clip2motion engine (`engine.zip`): Copyright (c) 2026 Hova, all rights reserved. Source: github.com/houawanych-pixel/hova-clip2motion
- Mocapy solver, inside `engine.zip`: MIT, Copyright (c) 2026 Justin John (licence in `mocapy/LICENSE`)
- MediaPipe Holistic (`../vendor/holistic`): Apache 2.0, Google. npm `@mediapipe/holistic` 0.5.1675471629
- BlazePose GHUM heavy landmark model (`../vendor/pose/pose_heavy.onnx`): Apache 2.0, Google. Converted from `pose_landmark_heavy.tflite` in npm `@mediapipe/pose` 0.5.1675469404; same weights, checked to give the same answers
- ONNX Runtime Web (`../vendor/ort2`, npm `onnxruntime-web` 1.31.1): MIT, Microsoft
- High accuracy tracking (`pose.mjs`, `people.mjs`): own code
- Pyodide (`../vendor/pyodide`): MPL 2.0, npm `pyodide` 314.0.8. NumPy 2.6.0rc1: BSD-3-Clause
- three.js r160 (with its GLTF, FBX and Draco loaders, and fflate): MIT; Draco decoder: Apache 2.0, Google
- Mannequins (`../assets/rigs/mannequin-*.glb`): made from the MakeHuman base body, CC0 (public domain), reshaped and re-rigged by Hova clip2motion
- Fight mode (`fight.mjs`): own code. The idea of matching people by look, place and pose comes from PHALP (Rajasegaran, Pavlakos, Kanazawa, Malik, CVPR 2022); none of its code or models is used
Everything runs in the visitor's browser. Clips are not uploaded.
