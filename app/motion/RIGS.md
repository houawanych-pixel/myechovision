# Rigs and bone maps

The Motion studio reads a character's skeleton with `rig.mjs`. It never adds bones or changes the mesh.

- **basic**: body bones only. **advanced**: fingers, or at least two of: three or more spine bones, twist bones, fingers. **custom**: read by shape, or something is missing.
- Names are tried first (Tripo, Mixamo, Blender Rigify deform, Unreal, VRM), then the shape of the skeleton.

## Bone map file (`.rig.json`)

`format: "hova-rig-profile"`, `version: 1`, `name`, `family`, `kind`, then:

- `map`: part to bone name. Needed: hips, and left/right UpperArm, LowerArm, UpperLeg, LowerLeg, Foot. Optional: neck, head, and left/right Shoulder, Hand, Toes.
- `spine`, `neck`, `fingers`: what was found, for reference.
- `skeleton`: every bone with its parent, so a map can be checked against a character before use.
- `author`, `license`, `source`: for sharing. A shared library must refuse a map that has no licence and author.

`profiles.mjs` holds the reader, writer and checker. A future rig library can serve these files as they are.
