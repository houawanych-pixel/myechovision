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

AI vision check, 28 Dec: the site's only model that sees (qwen3.8-27b on Groq) judged 3 of 8 test skeletons correctly and hits its limit after about two pictures a minute, so it is not used.
