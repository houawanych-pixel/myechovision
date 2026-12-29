# Motion engine: sources and measurements

Readable copies of what is packed in app/motion/engine.zip, plus the Python version of the tracker used for testing.

Phase 2 test on the martial-arts clip (live version of 27 Dec -> now):

section 1 her: wireframe jump 4.3 -> 0.3, back-and-forth 15.2% -> 0.1%, lost 1% -> 0%, | final shake 11 -> 12, head snaps 0 -> 0, under floor 0.0% -> 0.0% | joints estimated 18% off picture 1%
section 1 him: wireframe jump 4.4 -> 0.2, back-and-forth 18.1% -> 0.1%, lost 1% -> 0%, | final shake 10 -> 6, head snaps 0 -> 0, under floor 0.0% -> 0.0% | joints estimated 26% off picture 0%
section 2 her: wireframe jump 4.1 -> 0.6, back-and-forth 10.0% -> 0.0%, lost 0% -> 0%, | final shake 18 -> 15, head snaps 0 -> 0, under floor 0.0% -> 0.0% | joints estimated 12% off picture 2%
section 2 him: wireframe jump 3.7 -> 0.5, back-and-forth 12.3% -> 0.1%, lost 0% -> 0%, | final shake 14 -> 9, head snaps 0 -> 0, under floor 0.0% -> 0.0% | joints estimated 31% off picture 1%
section 3 her: wireframe jump 3.9 -> 0.6, back-and-forth 13.3% -> 0.3%, lost 0% -> 3%, | final shake 18 -> 15, head snaps 0 -> 0, under floor 0.0% -> 0.0% | joints estimated 14% off picture 4%
section 3 him: wireframe jump 4.7 -> 0.5, back-and-forth 20.0% -> 0.3%, lost 0% -> 0%, | final shake 12 -> 14, head snaps 0 -> 0, under floor 0.0% -> 0.0% | joints estimated 33% off picture 1%
section 4 her: wireframe jump 4.2 -> 0.8, back-and-forth 9.9% -> 0.2%, lost 0% -> 0%, | final shake 20 -> 20, head snaps 0 -> 1, under floor 0.0% -> 0.0% | joints estimated 12% off picture 4%
section 4 him: wireframe jump 4.8 -> 0.6, back-and-forth 15.4% -> 0.4%, lost 0% -> 0%, | final shake 14 -> 13, head snaps 0 -> 3, under floor 0.0% -> 0.0% | joints estimated 30% off picture 1%
section 5 her: wireframe jump 4.2 -> 0.8, back-and-forth 9.9% -> 0.7%, lost 0% -> 0%, | final shake 21 -> 18, head snaps 0 -> 0, under floor 0.0% -> 0.0% | joints estimated 12% off picture 2%
section 5 him: wireframe jump 5.1 -> 0.7, back-and-forth 15.4% -> 0.6%, lost 5% -> 0%, | final shake 22 -> 22, head snaps 10 -> 11, under floor 0.0% -> 0.0% | joints estimated 27% off picture 1%

Known-answer fights, average limb error in degrees: 17.7 -> 17.2 and 18.8 -> 18.1. Tested with one, two and four people (four: stitched clip, no overlap between the pairs).

Shared room, 28 Dec (published version that morning -> now), same Muay Thai clip, five sections: frames where bodies overlap by more than 3 cm 65, 56, 55, 19, 30% -> 9, 4, 3, 3, 4%; average distance between the striking hand or foot and the body at the detected hits 25, 4, 22, 16, 17 cm -> 1, 5, 2, 3, 3 cm (hits are found by our own detector). Known-answer fights: spacing error 1.07 -> 0.19 m and 1.08 -> 0.11 m side-on; from an angle about 0.37 m in depth. After two people in the same uniform walk past each other they get swapped (both angled tests).

AI vision check, 28 Dec: the site's only model that sees (qwen3.8-27b on Groq) judged 3 of 8 test skeletons correctly and hits its limit after about two pictures a minute, so it is not used.

Advanced spatial phase, 28 Dec (version of that noon -> now). Judged by audit.py against six rendered fights whose true 3D is known: side-on, 45 degrees, almost along the fight line, two look-alikes who walk past each other, and one where every strike passes 50 cm behind the target.
- Audit: 2D points are good (2 to 3% of body height). The biggest errors came from people being swapped, and from our own contact step pulling bodies together for strikes that missed (it made depth 2 to 4 times worse). What is left in the limbs is the pose model's own depth guess (legs 8 to 15 degrees, arms 17 to 24), not the rig or the smoothing.
- Frames with people swapped: 212 -> 0 of 1980. Depth between the two people, average error in metres: side 0.18 -> 0.12 and 0.10 -> 0.10, 45 degrees 0.38 -> 0.14, look-alikes 0.27 -> 0.14, near-miss 0.46 -> 0.11, along the fight line 0.38 -> 0.41 (not better).
- Hits called that were not hits: 15 -> 4. Real touches found: 5 -> 4 of 7 (others now show as too close to call or are missed along the fight line).
- Average limb direction error 21.0 -> 19.7 degrees; the striking limb at the moment of the strike 16 to 38 degrees, about 80 along the fight line.
- Muay Thai clip, 27 strikes noted by eye from the plain film: kicks and knees found 12 -> 11 of 13, hands 11 -> 11 of 14, extra hand touches 8 -> 5. Frames with overlap over 3 cm by scene: 9, 4, 3, 3, 4% -> 1, 0, 8, 1, 1%. Planted feet slide 0.02 to 0.2 cm a frame. Bone length changes under 0.1%.
How it works: people are told apart by place, speed, size, colours, and (only while bodies overlap) the way they face; someone hidden is searched for with the front person blurred out; choose.untangle checks the whole clip for trades of place that no body could make. choose.nodrop bridges impossible foot drops during a kick. space.lift checks limb depth against limb length. space.judge grades each hit before anything is moved.

Mirror rule and feet, 28 Dec evening (side.py, feet.py). Two people who face each other: a strike with the right hand, foot or knee comes in on the target's left side and the other way round. It is used as a clue, not forced: it picks the arm or leg that was hit when two are about as near, corrects depth by at most 16 cm, and lowers the grade of a strike far over on the other side (real crossing strikes exist, 2 of 3 roundhouses in the known-answer fights end past the middle).
Muay Thai clip, strikes landing on the wrong side: 7 of 32 -> 3 of 32 (two too close to call, one 3 cm past the middle). Hits found and depth on the known-answer fights unchanged. Frames with a foot sunk in the floor 22% -> 0%; standing feet 1.4 -> 0.8 cm from the floor. Distance between a person's own feet is off by 14 cm (median) against the truth, unchanged.
