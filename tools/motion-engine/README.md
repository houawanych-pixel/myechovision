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

Precision and stability phase, 28 Dec night (version 6c88967 -> now). flick.py (one-frame jumps, same ruler on the true motion), flow.py (joint steps against the film's own pixel movement), plant.py (feet that truly stand still), dep.py, fast.py, stg.py (strike speed per stage), charf = the same ruler on the finished characters.
- Where the jolts came from: the rig, at the moment a limb goes out of sight. It jumped to an average of the last moments and trusted the last bad readings. Now it leaves from where it was, arrives where it is, and drops swings that go out and back within a tenth of a second. No extra smoothing.
- Muay Thai: one-frame jumps 4.85 -> 3.21 per person-second, shake 8.2 -> 5.5 mm, worst jolt 27 -> 15 cm, bone flips 0.18 -> 0 a second. On the characters: jumps 5.56 -> 3.74. Known-answer fights: jumps 6.7 -> 5.1, worst jolt still 40 cm (a crouch the tracker misreads).
- Steps the film's pixels do not support: 660 -> 642 of 17,600 (hardly better; this count also flags real fast kicks). Joints blinking between seen and hidden: 0.48 -> 0.51 a second (not better).
- Planted feet are anchors for depth (space.anchored: the foot's place is one unknown for as long as it stands). Depth error in metres: 0.12 -> 0.10, 0.10 -> 0.10, 0.14 -> 0.13, 0.14 -> 0.13, near-miss 0.11 -> 0.08, along the fight line 0.40 -> 0.30.
- Feet that truly stand still wander 0.4 -> 0.5 cm on average, slide 0.13 cm a frame both, support foot during kicks 7 cm (true 12).
- Strikes keep 77% of true peak speed (76% before). Kicks 90 to 100% in the picture, punches about 60%: the steadying step slows them. Loosening it brought jolts back, so it stays.
- Hits: kicks and knees 11 of 13 both, right area 7 of 11 both; punches 11 -> 9 of 14 (worse: one is thrown behind his guard, one moved to too close to call); known-answer touches found 4 -> 5 of 7, false 4 -> 4. Strikes on the wrong side 3 -> 2 of 32. Swapped frames 0. Overlap scene 1 2 -> 5% (worse), others 0 to 8%. Solve time 7.5 -> 7.9 s for a 9 s clip.

Outline phase, 30 Dec (version 2604cc5 -> now). The pose model also draws the outline of the body; until now it was thrown away. pose.mjs lays it back on the film, people.mjs joins all looks of a frame into one small picture per person (long side 160, one bit a point), outline.py uses it. lock.py and arc.py measure it.
- Hidden legs: the thigh is fitted to the part of the outline nothing else explains, then the calf, over the whole clip at once; outside the picture it carries on. Balance rule: with one foot planted to one side of the hips the other foot is on the other side. A leg that appears for a moment on the other person's body is dropped.
- Muay Thai clip: sudden swings of a hidden leg 42 -> 17, side switches 3 -> 1, leg outline explained by the leg bones 93.0 -> 93.9% (worst tenth of frames 84 -> 88%).
- Fall: a body whose outline is flat and low lies down, hips and chest at one height, on the floor. Before he floated about 40 cm up and sat up again. Legs lost from sight while he lies keep their last pose.
- Hips and shoulders: choose.turning finds the turn over the whole clip from the width in the picture, the votes of the looks, and a high kicking leg taking its hip along; the live filter in the solver, which made turns late, is opened for finished clips. Roundhouse hip turn (true 98 degrees): at 45 degrees 28 -> 68, look-alikes 28 -> 74, along the fight line 56 -> 85, but seen straight from the side 35 -> 24 (worse). Hip facing error, average of six fights, 14.0 -> 12.4 degrees, chest 14.7 -> 13.5. On the Muay Thai clip the kicks' paths barely change.
- Hits: kicks and knees 11 -> 12 of 13, right area 7 of 11 -> 8 of 12, false ones 1 -> 0; punches 9 -> 7 of 14 (worse).
- One-frame jumps 3.2 -> 3.7 (worse), worst jolt 15 -> 12 cm. Known-answer fights 5.1 -> 6.2 (true motion 13.8).

Joint limits, 30 Dec (space.limits, outline.knees; ruler crook.py). A knee points to the front of the body within what the hip can turn, and a foot stays in line with its shin. Leg-frames of 3,732 with a knee pointing the wrong way 76 -> 18 (guessed legs 59 -> 2), a twisted foot 94 -> 7. Leg direction on the known-answer fights 13.7 -> 13.5 degrees on average, hits unchanged.

True floor, 30 Dec (stage.py, app/motion/stage.mjs). The film's camera had been treated as standing still; in the Muay Thai clip it turns up to 34 degrees within a shot. stage.mjs follows about 100 spots in the room from frame to frame (people masked out), stage.solve turns them into turn, slide, travel, zoom, roll and nod against the floor plane (fit 0.1 to 0.8 film pixels), and space.room places everybody in a room that stands still.
- swing.py, known-answer fights seen by a camera that swings 14 degrees and slides 35 cm: error of the path across the floor 59 cm when the camera is taken as fixed, 8 cm when followed, 8 cm with a camera that really is fixed.
- floor.py, standing feet put back on the floor from the film: they wander 3.4 to 6.7 cm instead of 4.9 to 9.3.
- The finished body still lands about 33 film pixels off the film's body (median, unchanged). The lens width cannot be read from this clip; portrait films are taken as 56 degrees high.
- Hits: punches 7 -> 10 of 14, area right 7 of 7 -> 10 of 10; kicks and knees 12 -> 11 of 13, area right 7 of 12 -> 6 of 11, one extra.

Weight, 30 Dec (space.physics, ruler weight.py). Both feet up is only believed when the film shows it and it lasts no longer than a throw allows; then the balance point follows gravity exactly. Nobody drops faster than gravity. Someone going down backwards keeps his heels on the floor.
- Frames hanging in the air 92 -> 0 of 1,866, frames dropping faster than gravity 24 -> 10 (the worst, 2.2 g, is the trunk hitting the floor). One-frame jumps 3.6 -> 4.0 a second (worse).

Hair, 30 Dec (app/motion/hair.mjs). Three guide strands (left, back, right), each driving its own locks, simulated once for the whole clip against every body in it; the skull and the thickness of each limb are measured from the character. About a second of work for a 7 s clip. Not in the exported file.

Fighter brain, 30 Dec (brain.py, memory fighters.npz made by teach.py from 29 CMU boxing, punching, blocking and kicking takes, mirrored, 19,390 moments cut to the 5,000 most different). For every frame it finds real poses that look like this one from the film's side, picks a run of them that hangs together over time, and takes only depth from them; what the film shows across the picture stays. Hidden arms follow it fully, hidden legs partly (they also follow the outline). It switches itself on when hands are held up like a fighter's (style).
- Judge: boxaudit.py on three new films of real captured fighters (mk_box.py), each tested with a memory that never saw those people. A few settings were chosen on these same films. Arm direction 29.5 -> 19.0 degrees off, arms pointing the wrong way in depth 11.5 -> 3.1% of the time, hands seen from above 18.9 -> 11.3 cm off, elbows 11.1 -> 9.3, feet 12.3 -> 11.5, knees 7.6 -> 7.8, legs 12.3 -> 12.3, hips and chest facing unchanged (9.7 and 10.5).
- Muay Thai clip: knees pointing the wrong way 28 -> 6 leg-frames. Punches 10 of 14 both; kicks and knees 11 -> 10 of 13, area right 6 of 11 -> 7 of 10. One-frame jumps 4.0 -> 4.2.
- read(): stance and strike names by rule. On this clip both fighters come out orthodox, as in the film.
- The talking brain (coach.mjs) gets text measurements only.

## The right arm from above (30 Dec)
- Complaint: an arm that always looks straight from above. It was the far arm: hidden behind the body, the tracker draws it as a straight stick.
- `refine` used to run again after the brain and lay the raw picture direction back over the arms. It now runs before the brain, and for fighters nothing re-aims a limb afterwards.
- `engine.drawn`: on the film, a hidden arm is drawn where the brain has it, not at the tracker's guess.
- Fight clip, his right elbow from above (180 = straight): 154 before the brain, 96 now; straight more than half the time before, 5% now. Real captured fighters: 93, straight 10%.
- Against the last version: arm jumps 4.5 to 3.5, shake 6.8 to 5.5 mm, wrong-way knee frames 6 to 4. Unseen real boxers: depth flips 3.1 to 2.9, arm error unchanged at 19 degrees. One more false hit (8, was 7).
- Tried and dropped, no gain: folding elbows to the library's bend, distrusting unsure or short-looking arms.
- Left: seen arms still about 10 degrees too open from above.
- Viewer: Arms switch, on by itself in From above (right thick yellow, left thin white).

## Lying down, film cameras, cuts (30 Dec, evening)
- `down.py`: on the back, the joint tracker is worthless (it never saw people lying down) but the outline is good. Hips and both legs are fitted to the outline on the real floor through the film's camera. Rules: knee is the high point, kneecap up or outward, feet rolled outward. Where the tracker is sure of a leg it is listened to. It steps in only when it explains the outline clearly better. Fight clip: outline misfit 0.72 to 0.03. Known-answer knockdowns: leg direction error about 10% lower, mixed per clip. Face down is left alone.
- `shots.py`: `cuts` in the input splits the film. Every shot is solved with its own camera, then turned and slid on the floor so that the fighters stand and face the same way across the cut (still, upright points count most). Known cameras, a cut every 2 s, up to 115 degrees apart: most within 15 degrees, late shots drift to about 20, look-alikes 42 at worst. Errors add up from cut to cut.
- `cuts.mjs` finds cuts (tiles of the old picture that can still be found). `People.recut` searches the whole picture again and tells people apart by clothes (`dress`).
- Camera output has `shots` [{t0,t1,cam,turn,move,gap}]; ask `overlay.shotAt`.
- Viewer: Film camera, Fight and cameras. Like the film follows the cuts.
- Limits: dissolves are not found, a jump zoom from the same camera may be missed, action skipped by an edit is carried as if it went straight on.

## Same shot as the film (31 Dec)
- `match.py`: with the bodies finished, turn, place, zoom, roll and nod of the camera are solved again per frame so the 3D is framed like the film. A close-up is mostly zoom, not travel. `aside` lets a fighter step over sideways, `mimic` turns seen arms onto the film (70%), keeping their side in depth.
- Close-ups: the tracker squeezes the whole body into the picture (hips on the chest). `choose.unsquash` takes the size from the face (trunk is about 7 times eyes to mouth), puts hips and legs back below the edge and stands the trunk up.
- `choose.adopt`: two names on one body go to whoever stood there when they were last apart. `shots.bridge`: someone out of the picture keeps his distance to the other one.
- Page: clothes decide who comes back (`dress`), a small body on somebody's head or chest is refused (`piece`), whip zooms are no cuts.
- Fixed: the line on the film was drawn in the steadied picture instead of the film.
- Fight clip, 3D against tracked points, picture 1280 high: upper body 56/42/78/62/57 px per shot before, 25/23/40/32/31 now. Elbows of real boxers from above: 11 degrees too open before, about 4 now. Feet that stand still wander 0.8 cm (was 0.5).
- Limits: in the tightest close-ups arms are up to about 100 px off, gloves hide the hands; the fighter out of the picture is a guess.

## Kicks (31 Dec)
- `strike.py`: a round kick comes from the side of the kicking leg and stays on the outside of the near leg or the trunk; no crossing to the inside. Only where in and out lies along the line of sight; where the film shows it the film wins. When it lands it touches.
- `give`: hips of the one who is hit move 2 to 4.5 cm away from the kick and back within a third of a second, planted feet stay. This is a made movement, sized by the speed of the kick, not measured from the film.
- Fight clip: 3 of 10 foot kicks crossed inside before, 0 now. Known fights: foot error 19.4 to 20.2 cm, so no gain there.

## Second real film (31 Dec): a crowd, a dozen cuts, a third man
An AI-made fight clip: 24 pictures a second, black bars, spectators and guards behind the fighters, two shots of a man in a white suit. What it broke and what fixed it:
- **Legs thrown away while the camera pans.** `legs_hidden` asked the steadied picture whether the feet were in view. It asks the film now (`engine.py`).
- **High kicks flattened.** With a moving camera limbs were matched to the steadied picture, which stretches whoever is far to the side. They are matched to the film only (`M['use']=0` when `cam['go']`).
- **Fast legs bent.** Calming the path of a swinging foot cut the corner of its arc. A foot in the air keeps the reach it was seen with (`legs.ARC`). No change on captured boxers; two scripted round kicks 2 to 3 cm worse.
- **Punches nobody threw.** Her leg landing on him was read as his arm, by a tracker that was sure of it. `choose.taken`: forearm along the other one's raised leg, or an arm longer than an arm, is not seen. `choose.honest`: an arm out of sight does not strike; away-and-back within 0.13 s, or half sure and somewhere else every frame, is not seen either. On the Muay Thai film three invented strikes of 7 are gone, the four real ones stay. Captured boxers' arms 19.3 to 18.7 degrees. `lab/fake.py` lists strikes, `lab/fakesee.py` lays them over the film.
- **Jumps.** The tracker gives no height, so a flying kick became legs tucked under hips that stay. `space.leap`: while the lower foot is off the floor in the film, the hips rise as the film shows, if it fits a throw and a fall. Her flying kick: 48 cm, body 297 to 30 pixels off. Hops under 20 cm are left out. Films let people float: when somebody is in the air longer than that height allows (a double kick, 1.3 s), the film decides and not gravity.
- **The crowd** (`people.mjs`): the first clear views of the clothes stay in memory for good; size is judged by the face, because a close-up squeezes the body; someone half as big as the other fighter, or in other clothes three checks running, is dropped and searched again; a big person in the right clothes takes a name back.
- **Film speed** (`rate.mjs`): read from the file. 24 or 25 a second is worked at that speed, no repeated pictures.

Still wrong: a guard in black is taken for the man in black in a tight shot that shows mostly arms; faces that fill the picture give no body; black bars are not cut off (the fight was tested on a cropped copy, so feet at a bar may read as seen); cameras after very short shots can point the wrong way.
