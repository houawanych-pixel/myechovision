# Multi-person 3D reconstruction: what was looked at (28 Dec 2026)

**Audit.** Until this version every person was tracked and solved alone, then placed with one left-right number for the whole clip. Depth between people was never computed.

| Project | What it adds | Licence found | Can it run in this app? |
|---|---|---|---|
| MultiPhys | People simulated together in MuJoCo so bodies cannot pass through each other; starts from SLAHMR's result | No licence file found in the repo, so not cleared for reuse | No. Needs an NVIDIA (CUDA) GPU and Linux |
| SLAHMR | Shared world and camera for several people | Code MIT; needs the SMPL body | No. GPU, heavy per-clip optimisation |
| WHAM | World-space path from video, uses SLAM for the camera | Code MIT; needs SMPL and SMPLify sign-up | No. GPU stack |
| GVHMR | Gravity-aligned world motion | Its own registration licence | No |
| HumanInteraction (close interaction) | Close contact between two people | Code MIT; built on SMPL | No. GPU |
| Multi-HMR | Several people in one pass, with depth | NAVER's own restrictive licence | No |
| Scene-Aware 3D Multi-Human (MPI) | Solves every person's position, scale and the floor together | Not checked in detail | Method studied, code not used |
| SAM 3D Body (Meta) | Strong single-picture 3D body on the MHR body instead of SMPL | SAM License: commercial use allowed with conditions | Not in a browser (several seconds a picture on a graphics card; the 2026 "Fast SAM 3D Body" paper reports about 65 ms). Best candidate for a paid GPU server |
| "Kinesia" | | No matching project found | |

SMPL's own page prohibits commercial use without a separate licence. That rules out shipping anything that needs it.

**Not benchmarked here.** There is no GPU in the build workspace and the model hosts are not reachable from it. The numbers in README are our own before and after, not a race against these projects.

**What we took from the ideas (own code, `space.py`, `rigid.py`).** One camera and one floor for everybody, positions fitted to the picture, planted feet used to read distance, contact found from the picture and then respected in 3D, solid bodies pushed apart, one connected rig with fixed bone lengths.
