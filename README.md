# Render Skill Lab

**A video skill earns its place by rendering a scene and catching a deliberately bad version.**

Forty-seven original, editable studies. No borrowed footage, font downloads, sample packs, API keys or hosted rendering. Choose a skill, change its JSON brief, render locally, then inspect the decoded frames and the failed control.

| Study | What happens | What the test caught |
|---|---|---|
| [Seedling](skills/seedling/SKILL.md) · [proof](evidence/seedling/proof.json) | A cloud misses the planter, moves, then waters it. 7 s · landscape · silent. | A flower missing for a single frame, F303. |
| [Aperture](skills/aperture/SKILL.md) · [proof](evidence/aperture/proof.json) | A moving product shot separates the camera move from an opening iris. 6 s · landscape · silent. | An aperture obscured for one frame, F152. |
| [Resonance](skills/resonance/SKILL.md) · [proof](evidence/resonance/proof.json) | Two carp pass under six flowers. An original stereo phrase opens them in sequence. 8 s · portrait. | Audio shifted 3,200 samples while every video frame was untouched. |
| [Tideprint](skills/tideprint/SKILL.md) · [proof](evidence/tideprint/proof.json) | A coastal panorama parts for two rows of hand-cut lettering. 6 s · portrait · silent. | A 128-frame shift kept the two word exposures intact but collapsed their overlap from 107 frames to zero. |
| [Orbit Cup](skills/orbitcup/SKILL.md) · [proof](evidence/orbitcup/proof.json) | A synthetic points race separates changing values from changing rank. 6 s · landscape · silent. | The leaders exchanged colours for 18 frames. First and last identities, every emblem, score and position still checked out. |
| [Starstitch](skills/starstitch/SKILL.md) · [proof](evidence/starstitch/proof.json) | A felt fox stitches a constellation with a wand. A 60 fps camera follows the sleeve at 15 poses per second. 6 s · portrait · silent. | The sleeve missed its lift at F160–163. The camera kept moving and no adjacent frames were identical. |
| [Sunstride](skills/sunstride/SKILL.md) · [proof](evidence/sunstride/proof.json) | A runner transfers a CC0 jog rhythm to an original coastal illustration. 6 s · landscape · silent. | [A distorted torso](evidence/sunstride/control.jpg) missed the guide by 11.69° at F150. All 255 support checks still passed. A separate fault tests shoe slide. |
| [Shelfmark](skills/shelfmark/SKILL.md) · [proof](evidence/shelfmark/proof.json) | A pointer saves an animated cat print in a fictional catalogue. 6 s · landscape · silent. | The shelf count showed one at F108–119, before the first press at F120. The button, duration and final count were correct. |
| [Encore](skills/encore/SKILL.md) · [proof](evidence/encore/proof.json) | A cut-paper dancer raises both arms as a star passes over the stage. 4 s · landscape · silent. | [A smooth lean](evidence/encore/comparison.jpg) missed the upright pose on all 30 held frames. The **same file** matched a deliberately tilted brief. |
| [Portico](skills/portico/SKILL.md) · [proof](evidence/portico/proof.json) | A tiled pier passes in front of a harbour light. 5 s · landscape · silent. | A rigid pan kept every foreground step but erased depth. It passed as a mural. A separate one-frame leak exposed the light at F157. |
| [Gullpost](skills/gullpost/SKILL.md) · [proof](evidence/gullpost/proof.json) | A letter crosses six uneven stretches of a fictional sea chart. 6 s · landscape · silent. | At three seconds, the seal had covered 50.1% of the route by distance but only 24.6% with equal time per leg. Both versions start and finish together. |
| [Afterbeat](skills/afterbeat/SKILL.md) · [proof](evidence/afterbeat/proof.json) | Four spring-mounted tin birds play a swung percussion break. 5.87 s · landscape · stereo. | [Five early releases](evidence/afterbeat/comparison.jpg) cut 100 ms each from the light and sound. All 28 felt contacts, flashes and audio attacks stayed on time. |
| [Glasshouse](skills/glasshouse/SKILL.md) · [proof](evidence/glasshouse/proof.json) | Six numbered rings reveal clues in a greenhouse. 7 s · landscape · silent. | [Two independent errors](evidence/glasshouse/paired.json) at F330: a winking cat with every ring correct, and a wrong ring on unchanged art. |
| [Fireside](skills/fireside/SKILL.md) · [proof](evidence/fireside/proof.json) | Two neighbours share a tray of cocoa for 53 frames before one lets go. 5 s · landscape · silent. | [The tray lifted 40 px or slipped 20 px sideways](evidence/fireside/paired.json). Both versions passed every sleeve check. The slide left no vertical gap. |
| [Moonchime](skills/moonchime/SKILL.md) · [proof](evidence/moonchime/proof.json) | A ruby swings twice while a turquoise planet circles a sleeping moon. 5 s · landscape · silent. | [Swapping two nearby poses](evidence/moonchime/paired.json) kept both endpoint pictures and the join step identical, yet reversed the ruby on each side. |
| [Bloomwork](skills/bloomwork/SKILL.md) · [proof](evidence/bloomwork/proof.json) | Two enamel flowers wind and reverse together. 6 s · landscape · silent. | A half-tooth slip passed every speed check but failed the mesh test in all 360 frames. |
| [Stillwater](skills/stillwater/SKILL.md) · [proof](evidence/stillwater/proof.json) | A sunbird hovers between two flights over a mirror lake. 5 s · landscape · silent. | [A two-frame echo](evidence/stillwater/comparison.jpg) failed in motion. During the hover an old reflected wing failed for one frame even with the eyes in sync. |
| [Sidekick](skills/sidekick/SKILL.md) · [proof](evidence/sidekick/proof.json) | Two illustrated records part, spin independently and rejoin. 5 s · landscape · silent. | A fixed phase rule would reject the entire return. The new gate caught [one late contact and six slipping rim frames](evidence/sidekick/comparison.jpg). |
| [Highwire](skills/highwire/SKILL.md) · [proof](evidence/highwire/proof.json) | A circus cat jumps from one supporting paw to the other as a ball rolls across a rail. 5 s · landscape · silent. | [The wrong end of the rail](evidence/highwire/comparison.jpg) failed on nine frames despite identical shoes and an upright torso. |
| [Inkfold](skills/inkfold/SKILL.md) · [proof](evidence/inkfold/proof.json) | Two carp face each other as a printed curtain folds in a lantern shop. 5 s · landscape · silent. | [The prints slipped apart](evidence/inkfold/comparison.jpg) for five frames. Their average position stayed exactly the same. |
| [Crosslight](skills/crosslight/SKILL.md) · [proof](evidence/crosslight/proof.json) | Focus passes from a coral cable car to a jade one at sunset. 5 s · landscape · silent. | [The sharp glass goes to the wrong cabin](evidence/crosslight/comparison.jpg) for five frames. Their combined window detail stays the same. |
| [Umbra](skills/umbra/SKILL.md) · [proof](evidence/umbra/proof.json) | Two lamps draw a moon hare’s shadows together, then apart. 5 s · landscape · silent. | [Swapping the colours](evidence/umbra/comparison.jpg) left every luma sample unchanged. A separate notch in one ear passed both whole-shape checks. |
| [Wayfinder](skills/wayfinder/SKILL.md) · [proof](evidence/wayfinder/proof.json) | A brass magnifier follows three island stops on a drifting sea chart. 5 s · landscape · silent. | [The old view](evidence/wayfinder/comparison.jpg) kept the right zoom, but the islands missed their positions by over 50 px on five frames. |
| [Upstage](skills/upstage/SKILL.md) · [proof](evidence/upstage/proof.json) | A rabbit plays a concertina as a miniature stage rises and returns. 5 s · landscape · silent. | [The pink button](evidence/upstage/comparison.jpg) slipped 24 px for five frames. Both painted bars, their four endpoints and the stage height stayed correct. |
| [Hedgerow](skills/hedgerow/SKILL.md) · [proof](evidence/hedgerow/proof.json) | Two lovebirds meet above a painted ribbon. It pauses, then winds back. 5 s · landscape · silent. | [The print stopped](evidence/hedgerow/comparison.jpg) for five frames. Both reels kept turning correctly. The first correct picture still had a bad incoming step. |
| [Heartline](skills/heartline/SKILL.md) · [proof](evidence/heartline/proof.json) | Two sleepy hearts wake as their gold seams close. 6 s · landscape · silent. | [A line crossed the cut](evidence/heartline/comparison.jpg) for five frames. A separate four-frame flash gave the second heart a stitch too soon. Both endings and both needle paths were right. |
| [Skybraid](skills/skybraid/SKILL.md) · [proof](evidence/skybraid/proof.json) | A paper sun and moon swing inside a two-colour braid. 5 s · landscape · silent. | [The middle crossing flipped](evidence/skybraid/comparison.jpg) for five frames. Both paths, all four flower centres and the final picture stayed the same. |
| [Seaglass](skills/seaglass/SKILL.md) · [proof](evidence/seaglass/proof.json) | A seabird ferries a whale in a half-full flask on a rocking paper boat. 5 s · landscape · silent. | [The surface followed the cork](evidence/seaglass/comparison.jpg) for five frames. The amount of water, the flask and the distant horizon still matched. |
| [Overtone](skills/overtone/SKILL.md) · [proof](evidence/overtone/proof.json) | Two peacocks frame a silver-blue string. One arch rises while the other dips. 5 s · landscape · silent. | [Both arches point up](evidence/overtone/comparison.jpg) for five frames. All 360,000 distances from rest still matched. |
| [Inkfall](skills/inkfall/SKILL.md) · [proof](evidence/inkfall/proof.json) | A bead of ink pinches off a moving glass pen above a paper boat. 5 s · landscape · silent. | [A thread held on](evidence/inkfall/comparison.jpg) for five extra frames. Every ink area, outer box and pair of anchors matched. |
| [Fanlight](skills/fanlight/SKILL.md) · [proof](evidence/fanlight/proof.json) | A painted fan opens to reveal two cranes over the mountains, then folds again. 5 s · landscape · silent. | [Two inner tips slipped](evidence/fanlight/comparison.jpg) for five frames. All twelve were visible and the outer opening stayed exactly right. |
| [Daybeam](skills/daybeam/SKILL.md) · [proof](evidence/daybeam/proof.json) | A desk lamp reaches out to wake a flower. 5 s · landscape · silent. | [The elbow flipped](evidence/daybeam/comparison.jpg) for five frames. The blue and green centres never left their paths and both link lengths still passed. |
| [Windrose](skills/windrose/SKILL.md) · [proof](evidence/windrose/proof.json) | A flower rides on a red paper kite above the tea terraces. 5 s · landscape · silent. | [The flower slid left](evidence/windrose/comparison.jpg) for five frames. It landed closer to the average of the four studs, but farther from the actual centre. |
| [Nightleaf](skills/nightleaf/SKILL.md) · [proof](evidence/nightleaf/proof.json) | A paper forest slides across an owl in a pop-up book. 5 s · landscape · silent. | [An eye on the wrong side](evidence/nightleaf/comparison.jpg). The two windows, ink area, bounding box and centre still agree. |
| [Turnover](skills/turnover/SKILL.md) · [proof](evidence/turnover/proof.json) | A stadium scoreboard rolls from 099 to 100 and back. 5 s · landscape · silent. | [The left digit changes early](evidence/turnover/comparison.jpg). The counter flashes 199 even though each wheel travels exactly 560 px and returns to the right stop. |
| [Tintango](skills/tintango/SKILL.md) · [proof](evidence/tintango/proof.json) | Two translucent paddles trade places over a moving checkerboard. 5 s · landscape · silent. | [A square of the wrong mixture](evidence/tintango/comparison.jpg) moved through the crossing for five frames. Both rims and all uncovered colours were unchanged. |
| [Twinrise](skills/twinrise/SKILL.md) · [proof](evidence/twinrise/proof.json) | Two paper balloons pass above a valley in a brass stereoscope. 5 s · landscape · silent. | [The star balloon switches sides](evidence/twinrise/comparison.jpg) for five frames. Its midpoint, size and unsigned separation stay exactly right. |
| [Slipstream](skills/slipstream/SKILL.md) · [proof](evidence/slipstream/proof.json) | Two express trains cross a seaside station in opposite directions. 5 s · landscape · silent. | [One light panel scans backwards](evidence/slipstream/comparison.jpg) at F148–152. Every row stays 32 px wide. The two trains keep their speed and position. |
| [Starwake](skills/starwake/SKILL.md) · [proof](evidence/starwake/proof.json) | Two comets leave fading hourglasses on a printed sky chart. 4 s · landscape · silent. | [The oldest echo shines brightest](evidence/starwake/comparison.jpg) for five frames. The head tracks, all 1,296 echo positions and the sum of each frame’s luma stay the same. |
| [Footlights](skills/footlights/SKILL.md) · [proof](evidence/footlights/proof.json) | Two velvet curtains rise, pause and fall over a paper harbour. 4 s · landscape · silent. | [The pendants shift in opposite directions](evidence/footlights/comparison.jpg). The curtain hems stay aligned and the total cord length never changes, but each cord is wrong by 32 px. |
| [Larkspur](skills/larkspur/SKILL.md) · [proof](evidence/larkspur/proof.json) | A broad gold nib loops a signature, lifts and crosses it twice. 5 s · landscape · silent. | [Ink appears ahead of the pen](evidence/larkspur/comparison.jpg) for five frames. The tip, pressure cue, visible ink area on every frame and final drawing are identical. |
| [Cadenza](skills/cadenza/SKILL.md) · [proof](evidence/cadenza/proof.json) | A seated cellist changes strings as the bow reverses. 4 s · landscape · silent. | [One wrong crossing](evidence/cadenza/comparison.jpg) leaves the arm and bow on cue. Pulling the elbow out of place leaves both strings correct. |
| [Frostline](skills/frostline/SKILL.md) · [proof](evidence/frostline/proof.json) | Two skaters trace bright loops on a frozen pond. 4 s · landscape · silent. | [A near graze](evidence/frostline/comparison.jpg) slips past every frame and the halfway check under linear blocking. |
| [Glowplay](skills/glowplay/SKILL.md) · [proof](evidence/glowplay/proof.json) | A sliding lamp makes a paper rabbit wave its ears across the screen. 4 s · landscape · silent. | [The moon and star trade places](evidence/glowplay/comparison.jpg) for five frames. The wrist, shadow area and both unlabelled tips still pass. |
| [Yolkdrop](skills/yolkdrop/SKILL.md) · [proof](evidence/yolkdrop/proof.json) | A jelly chick bounces in two enamel instruments. 4 s · landscape · silent. | [The chick swells in profile](evidence/yolkdrop/comparison.jpg) for one frame. Every front pixel and the landing tests still match. |
| [Robinpress](skills/robinpress/SKILL.md) · [proof](evidence/robinpress/proof.json) | Two toy rollers pass a crowned bird onto a postage stamp. 4 s · landscape · silent. | [One reversed impression](evidence/robinpress/comparison.jpg) keeps the centre and all three edge lengths. The same direction is correct through the back. |
| [Pearlwake](skills/pearlwake/SKILL.md) · [proof](evidence/pearlwake/proof.json) | Two painted koi counters glance off one another. 4 s · landscape · silent. | [Swapping their velocities](evidence/pearlwake/comparison.jpg) preserves every separation, total momentum and energy but gives each puck a sideways kick. |

<table><tr>
<td width="25%"><a href="evidence/seedling/sheet.jpg"><img src="evidence/seedling/sheet.jpg" alt="Droplet misses a sad planter, then a second drop makes the flower bloom"></a></td>
<td width="25%"><a href="evidence/aperture/sheet.jpg"><img src="evidence/aperture/sheet.jpg" alt="The turquoise opening grows then shrinks as the framing changes"></a></td>
<td width="25%"><a href="evidence/orbitcup/sheet.jpg"><img src="evidence/orbitcup/sheet.jpg" alt="Moon's blue crescent overtakes Sun's orange disc in a fictional points race"></a></td>
<td width="25%"><a href="evidence/sunstride/sheet.jpg"><img src="evidence/sunstride/sheet.jpg" alt="A runner in orange moves over mint track markers beside a coastal sunrise"></a></td>
</tr></table>

<table><tr>
<td width="25%"><a href="evidence/resonance/sheet.jpg"><img src="evidence/resonance/sheet.jpg" alt="Carp and illuminated lotus flowers in an indigo pond"></a></td>
<td width="25%"><a href="evidence/tideprint/sheet.jpg"><img src="evidence/tideprint/sheet.jpg" alt="Hand-cut STAY WILD title revealed between mountains and ocean"></a></td>
<td width="25%"><a href="evidence/starstitch/sheet.jpg"><img src="evidence/starstitch/sheet.jpg" alt="A felt fox lifts a star wand to sew a golden constellation above the hills"></a></td>
<td width="25%"><a href="evidence/shelfmark/sheet.jpg"><img src="evidence/shelfmark/sheet.jpg" alt="A yellow pointer clicks Add to shelf next to an orange cat under a full moon"></a></td>
</tr></table>

<table><tr>
<td width="25%"><a href="evidence/encore/sheet.jpg"><img src="evidence/encore/sheet.jpg" alt="A paper dancer reaches for a star"></a></td>
<td width="25%"><a href="evidence/portico/sheet.jpg"><img src="evidence/portico/sheet.jpg" alt="Pier columns pass a distant harbour clock"></a></td>
<td width="25%"><a href="evidence/gullpost/sheet.jpg"><img src="evidence/gullpost/sheet.jpg" alt="A sealed envelope traces a dotted sea route"></a></td>
<td width="25%"><a href="evidence/afterbeat/sheet.jpg"><img src="evidence/afterbeat/sheet.jpg" alt="Four tin birds play drums with glowing lamps"></a></td>
</tr></table>

**Sunstride: [original vs revised](evidence/sunstride/revision.jpg) · [posture checks and sources](docs/posture.md).** The drawing uses a rig and visible garment details. For single-person footage, a separate offline MediaPipe screen reports visibility gaps rather than treating missing evidence as approval.

**Encore: [decoded frames](evidence/encore/sheet.jpg) · [same beat, different direction](evidence/encore/comparison.jpg) · [how to specify a pose](docs/posture.md#encore-a-target-for-one-beat).** Continuity detects abrupt changes. A shot-specific target can also catch a smooth move to the wrong place.

**Portico: [decoded frames](evidence/portico/sheet.jpg) · [paired measurements](evidence/portico/paired.json).** The pier moves four times as far as the clock. Run `python -m lab run portico` and `python -m tools.portico_pair` to compare the layered shot and a single-plane pan at the same instant.

**Gullpost: [decoded frames](evidence/gullpost/sheet.jpg) · [two clocks](evidence/gullpost/paired.json).** Run `python -m lab run gullpost` and `python -m tools.gullpost_pair`. Compare the two envelopes at F180 in `build/gullpost/comparison.jpg`. One travels evenly along a curve; the other hits each buoy on a beat. The brief decides which clock is right.

**Afterbeat: [decoded frames](evidence/afterbeat/sheet.jpg) · [light and waveform](evidence/afterbeat/comparison.jpg) · [measurements](evidence/afterbeat/paired.json).** Run `python -m lab run afterbeat` and `python -m tools.afterbeat_pair`. Listen for the kick at F174. At F178 its lamp should still glow and its sound should still ring. A separate control tests whether both audio channels have become identical.

**Glasshouse: [decoded frames](evidence/glasshouse/sheet.jpg) · [paired controls](evidence/glasshouse/paired.json).** Pause on the picture before the kite is circled at three seconds. Run `python -m lab run glasshouse` and `python -m tools.glasshouse_pair`. In `build/glasshouse/comparison.jpg`, check the cat's eye and the letter on the seed box. Closing the eye passed every ring check. Shifting just the last ring passed the artwork test.

**Fireside: [decoded frames](evidence/fireside/sheet.jpg) · [two prop errors](evidence/fireside/paired.json).** Run `python -m lab run fireside` and `python -m tools.fireside_pair`. Compare the three F150 crops in `build/fireside/comparison.jpg`. The same yellow and lilac mittens support the tray, miss it from below or meet it in the wrong place. Watch the right palm arrive at F124 and the left palm withdraw at F177. This tests [visible attachment](docs/posture.md#fireside-a-pose-is-not-a-grip), not full-body posture.

**Moonchime: [decoded frames](evidence/moonchime/sheet.jpg) · [two loops](evidence/moonchime/paired.json) · [upper dial](evidence/moonchime/planet.json).** Run `python -m lab run moonchime`, `python -m tools.moonchime_pair` and `python -m tools.moonchime_planet`. Check the two middle columns in `build/moonchime/comparison.jpg`: the first two rows have the same join. Look one frame farther out to see the reversal. The last row is an intentional turn. The [separate upper-dial check](tools/moonchime_planet.py) uses [Pillow channel masks](https://pillow.readthedocs.io/en/stable/reference/ImageChops.html#PIL.ImageChops.logical_and) to track the planet independently. A covered planet returns **unknown**, not a pass.

**Bloomwork: [decoded frames](evidence/bloomwork/sheet.jpg) · [paired controls](evidence/bloomwork/paired.json) · [complex-motion checklist](docs/complex-motion.md).** Run `python -m lab run bloomwork` and `python -m tools.bloomwork_pair`. Compare the two F94 crops in `build/bloomwork/comparison.jpg`. The gold tooth should enter a gap, not cover the turquoise tooth. The normal verifier uses OpenCV on the decoded frames.

**Stillwater: [decoded frames](evidence/stillwater/sheet.jpg) · [paired controls](evidence/stillwater/paired.json) · [how to read a reflection](docs/complex-motion.md#stillwater-a-two-frame-echo).** Run `python -m lab run stillwater` and `python -m tools.stillwater_pair`. Look at the green eye in the F74 crops, then the wing tips at F136. The camera keeps moving when the bird pauses. OpenCV reads the mirror axis from the picture, not the animation clock.

**Sidekick: [decoded frames](evidence/sidekick/sheet.jpg) · [paired controls](evidence/sidekick/paired.json) · [when to test a phase lock](docs/complex-motion.md#sidekick-two-locks-and-a-solo).** Run `python -m lab run sidekick` and `python -m tools.sidekick_pair`. At F228 look for a gap between the two discs. At F245 check that the two green dots on the moon line up. The centre label alone cannot prove the outer band kept up.

**Highwire: [decoded frames](evidence/highwire/sheet.jpg) · [paired controls](evidence/highwire/paired.json) · [one shoe at a time](docs/complex-motion.md#highwire-one-shoe-at-a-time).** Run `python -m lab run highwire` and `python -m tools.highwire_pair`. Follow the dashed line at F58. Only the left shoe is on the floor, so the right shoe cannot count toward the support area. This is a designed visual balance rule, not a physical measurement.

**Inkfold: [decoded frames](evidence/inkfold/sheet.jpg) · [paired controls](evidence/inkfold/paired.json) · [checking the artwork against the cloth](docs/complex-motion.md#inkfold-check-the-cloth-before-the-ink).** Run `python -m lab run inkfold` and `python -m tools.inkfold_pair`. Look between the two ticks above and below each eye at F150. Straightening each leaf by its gold studs reveals a shift that measuring the whole design misses.

**Crosslight: [decoded frames](evidence/crosslight/sheet.jpg) · [paired controls](evidence/crosslight/paired.json) · [measuring the focus handoff](docs/complex-motion.md#crosslight-which-cabin-is-in-focus).** Run `python -m lab run crosslight` and `python -m tools.crosslight_pair`. Find the stars in the two windows at F50. At F150 both cabins should be soft. The lamps locate the cars, but only the window edges decide whether the right glass came into focus.

**Umbra: [decoded frames](evidence/umbra/sheet.jpg) · [paired controls](evidence/umbra/paired.json) · [checking each shadow](docs/complex-motion.md#umbra-one-hare-two-shadows).** Run `python -m lab run umbra` and `python -m tools.umbra_pair`. At F150, trace a line from the rose lamp through the hare. The shadow beyond it should be jade because that is the light still reaching the paper. Look closely at the ear in the second pair.

**Wayfinder: [2×](evidence/wayfinder/sheet.jpg) · [1.6×](evidence/wayfinder/alternate.jpg) · [paired controls](evidence/wayfinder/paired.json) · [measuring the glass](docs/complex-motion.md#wayfinder-the-moving-magnifier).** Run `python -m lab run wayfinder` and `python -m tools.wayfinder_pair`. Compare the pink star to the four ticks in the detail views. The right zoom does not guarantee the right piece of the map.

**Upstage: [even turn](evidence/upstage/sheet.jpg) · [early turn](evidence/upstage/alternate.jpg) · [paired controls](evidence/upstage/paired.json) · [measuring the crossing](docs/complex-motion.md#upstage-the-crossing-under-the-stage).** Run `python -m lab run upstage` and `python -m tools.upstage_pair`. The ticks show where the two coloured stripes meet at F75. The right-hand button is off centre even though the stage keeps moving on cue.

**Hedgerow: [full travel](evidence/hedgerow/sheet.jpg) · [short travel](evidence/hedgerow/alternate.jpg) · [paired controls](evidence/hedgerow/paired.json) · [tracking the ink](docs/complex-motion.md#hedgerow-when-the-print-stops).** Run `python -m lab run hedgerow` and `python -m tools.hedgerow_pair`. Check the swallow’s eye against the mint ticks. At F72 it trails by about 16 pixels on the right. During the beak-to-beak pause, both the reels and the print should stop together.

**Heartline: [first landing](evidence/heartline/sheet.jpg) · [later landing](evidence/heartline/alternate.jpg) · [paired controls](evidence/heartline/paired.json) · [checking the cut](docs/complex-motion.md#heartline-when-the-thread-appears).** Run `python -m lab run heartline` and `python -m tools.heartline_pair`. At F159 look under the lifted pink foot. At F191 check the top of the orange patch. Neither should have a gold line yet.

**Skybraid: [jade first](evidence/skybraid/sheet.jpg) · [rose first](evidence/skybraid/alternate.jpg) · [paired controls](evidence/skybraid/paired.json) · [reading the weave](docs/complex-motion.md#skybraid-which-ribbon-is-on-top).** Run `python -m lab run skybraid` and `python -m tools.skybraid_pair`. Follow the rose ribbon between the sun and moon. In the wrong clip it dips under the jade ribbon at F148, then comes back on top at F153.

**Seaglass: [gentle bank](evidence/seaglass/sheet.jpg) · [steeper bank](evidence/seaglass/alternate.jpg) · [paired controls](evidence/seaglass/paired.json) · [checking the waterline](docs/complex-motion.md#seaglass-a-sea-inside-a-sea).** Run `python -m lab run seaglass` and `python -m tools.seaglass_pair`. At F150 the far sea slopes down to the right. The whale’s sea should do the same, even though the bottle leans the other way.

**Overtone: [second mode](evidence/overtone/sheet.jpg) · [fundamental](evidence/overtone/alternate.jpg) · [paired controls](evidence/overtone/paired.json) · [reading the string](docs/complex-motion.md#overtone-the-sign-of-a-string).** Run `python -m lab run overtone` and `python -m tools.overtone_pair`. Watch where the string crosses the line from the moon to the sun. In the second mode it stays halfway between them. In the fundamental it sweeps up and down.

**Inkfall: [early release](evidence/inkfall/sheet.jpg) · [late release](evidence/inkfall/alternate.jpg) · [paired controls](evidence/inkfall/paired.json) · [checking the gap](docs/complex-motion.md#inkfall-the-last-thread).** Run `python -m lab run inkfall` and `python -m tools.inkfall_pair`. Check the narrow space above the ink at F152. Adding a thin thread there and cutting a fleck out of the bead changes the number of bodies without changing the number of ink pixels.

**Fanlight: [regular folds](evidence/fanlight/sheet.jpg) · [paired folds](evidence/fanlight/alternate.jpg) · [paired controls](evidence/fanlight/paired.json) · [checking the angles](docs/complex-motion.md#fanlight-between-the-outer-ribs).** Run `python -m lab run fanlight` and `python -m tools.fanlight_pair`. At F150 look just above the painted sun. The two middle stones nearly halve the angle between them in the faulty version. The step back to the correct spacing at F153 is also too large.

**Daybeam: [elbow above](evidence/daybeam/sheet.jpg) · [elbow below](evidence/daybeam/alternate.jpg) · [paired controls](evidence/daybeam/paired.json) · [testing the bend](docs/complex-motion.md#daybeam-two-ways-to-reach-the-same-flower).** Run `python -m lab run daybeam` and `python -m tools.daybeam_pair`. Look at the pink pivot against the dashed line at F150. Either side works for a whole shot. Switching sides in the middle does not.

**Windrose: [centred](evidence/windrose/sheet.jpg) · [low print](evidence/windrose/alternate.jpg) · [paired controls](evidence/windrose/paired.json) · [checking the projection](docs/complex-motion.md#windrose-the-centre-is-not-the-average).** Run `python -m lab run windrose` and `python -m tools.windrose_pair`. At F75, trace a line from the blue stud to the green one. In the right crop the flower sits to the left of that line even though it looks centred between the side studs.

**Nightleaf: [original](evidence/nightleaf/sheet.jpg) · [wider cutouts](evidence/nightleaf/alternate.jpg) · [paired trace](evidence/nightleaf/paired.json) · [checking visibility](docs/complex-motion.md#nightleaf-which-side-of-the-paper).** Run `python -m lab run nightleaf` and `python -m tools.nightleaf_pair`. At F103 the upper window should reveal a dark red pupil. In the faulty crop it sits on the green paper instead. Both images contain 24,155 warm pixels in the owl region.

**Turnover: [locked wheels](evidence/turnover/sheet.jpg) · [staggered wheels](evidence/turnover/alternate.jpg) · [decoded trace](evidence/turnover/paired.json) · [carry and borrow](docs/complex-motion.md#turnover-when-does-the-score-change).** Run `python -m lab run turnover` and `python -m tools.turnover_pair`. At F69 the pink handle points in the same direction in both crops, but the hundreds wheel is 228 px ahead in one. The second pair shows a single bad frame on the way back. The staggered version moves the units first by design, under a different brief.

**Tintango: [coral in front](evidence/tintango/sheet.jpg) · [lagoon in front](evidence/tintango/alternate.jpg) · [paired results](evidence/tintango/paired.json) · [checking the mix](docs/complex-motion.md#tintango-which-gel-is-in-front).** Run `python -m lab run tintango` and `python -m tools.tintango_pair`. Look inside the pale square at F75. A patch of blue travels to the right even though the red gel is in front. The average colour in the overlap shifts by less than two levels per channel.

**Twinrise: [star near](evidence/twinrise/sheet.jpg) · [star far](evidence/twinrise/alternate.jpg) · [paired results](evidence/twinrise/paired.json) · [registering the views](docs/complex-motion.md#twinrise-which-side-of-the-frame).** Run `python -m lab run twinrise` and `python -m tools.twinrise_pair`. At F150, line up the white screws on the brass frames. The star should sit 12 px to the right of centre in the left picture and 12 px to the left in the right picture. The bad edit exchanges them.

**Slipstream: [top first](evidence/slipstream/sheet.jpg) · [bottom first](evidence/slipstream/alternate.jpg) · [paired results](evidence/slipstream/paired.json) · [how to read the stripes](docs/complex-motion.md#slipstream-which-row-came-first).** Run `python -m lab run slipstream` and `python -m tools.slipstream_pair`. At F150 the coral train is heading right, the teal one left. The same scan order gives opposite slants. In the faulty version both stripes lean left.

**Starwake: [short trail](evidence/starwake/sheet.jpg) · [long trail](evidence/starwake/alternate.jpg) · [paired results](evidence/starwake/paired.json) · [how to read the light](docs/complex-motion.md#starwake-how-old-is-the-light).** Run `python -m lab run starwake` and `python -m tools.starwake_pair`. At F120, find the white comet above the sun. Follow its trail backwards. In the faulty version, the hourglasses get brighter rather than dimmer.

**Footlights: [house](evidence/footlights/sheet.jpg) · [tour](evidence/footlights/alternate.jpg) · [paired results](evidence/footlights/paired.json) · [measuring a route](docs/complex-motion.md#footlights-two-curtains-two-cords).** Run `python -m lab run footlights` and `python -m tools.footlights_pair`. At F67 compare the copper and jade pendants. In the faulty house version, the copper pendant is now the lower one. The tour changes the upper wheels as well as the pendant heights.

**Larkspur: [high bar](evidence/larkspur/sheet.jpg) · [low bar](evidence/larkspur/alternate.jpg) · [paired results](evidence/larkspur/paired.json) · [first visible ink](docs/complex-motion.md#larkspur-first-visible-ink).** Run `python -m lab run larkspur` and `python -m tools.larkspur_pair`. Follow the nib to the left at F247. The top of the bar is only now emerging from under the pen. At F254 part of the bar was already dark before this stroke began.

**Cadenza: [standard score](evidence/cadenza/sheet.jpg) · [late change](evidence/cadenza/alternate.jpg) · [paired results](evidence/cadenza/paired.json) · [following the hand and bow](docs/complex-motion.md#cadenza-one-stroke-two-strings).** Run `python -m lab run cadenza` and `python -m tools.cadenza_pair`. Pause at F120. The white ribbon should run across the right blue string. To check the pose separately, watch the rose stone on the elbow at F60.

**Frostline: [close pass](evidence/frostline/sheet.jpg) · [wide pass](evidence/frostline/alternate.jpg) · [paired results](evidence/frostline/paired.json) · [checking the interval](docs/complex-motion.md#frostline-between-two-frames).** Run `python -m lab run frostline` and `python -m tools.frostline_pair`. Look at the hats between F119 and F120. In the tightest pass the centres are 72 px apart halfway through, then only 68.31 px apart a little later. The disks need 70 px. The third column shows calculated positions, not more frames.

**Glowplay: [near lamp](evidence/glowplay/sheet.jpg) · [far lamp](evidence/glowplay/alternate.jpg) · [paired results](evidence/glowplay/paired.json) · [checking the ears](docs/complex-motion.md#glowplay-a-moon-and-a-star).** Run `python -m lab run glowplay` and `python -m tools.glowplay_pair`. Look for the crescent cut into the glove. In the faulty image at F120 the crescent moves to the other ear on the screen alone. Under the second brief it changes sides on both the glove and the screen.

**Yolkdrop: [original](evidence/yolkdrop/sheet.jpg) · [deeper squash](evidence/yolkdrop/alternate.jpg) · [paired results](evidence/yolkdrop/paired.json) · [measuring the third radius](docs/complex-motion.md#yolkdrop-the-missing-radius).** Run `python -m lab run yolkdrop` and `python -m tools.yolkdrop_pair`. In the [F120 comparison](evidence/yolkdrop/comparison.jpg), the first two rows have exactly the same front. The wider profile on the second row reveals the volume pop. The last row lands with a shorter, wider squash in both views and passes its own brief.

**Robinpress: [front](evidence/robinpress/sheet.jpg) · [through the back](evidence/robinpress/alternate.jpg) · [paired results](evidence/robinpress/paired.json) · [reading the press](docs/complex-motion.md#robinpress-which-way-should-the-bird-face).** Run `python -m lab run robinpress` and `python -m tools.robinpress_pair`. In the [F225 comparison](evidence/robinpress/comparison.jpg), look above each bird. The middle and last birds both face left. Only the last has the pink tab on the right, announcing a view through the back.

**Pearlwake: [elastic](evidence/pearlwake/sheet.jpg) · [soft](evidence/pearlwake/alternate.jpg) · [paired results](evidence/pearlwake/paired.json) · [resolving the impact](docs/complex-motion.md#pearlwake-a-sideways-kick).** Run `python -m lab run pearlwake` and `python -m tools.pearlwake_pair`. The counters touch on a slant at F120. In the [middle row](evidence/pearlwake/comparison.jpg) the coral counter leaves too flat. A gentler rebound is fine in the bottom row: it changes speed along the line of centres, not across it.

These are contact sheets from **decoded delivery files**, not storyboard sketches. The forty-seven studies cover 14,572 native frames at 60 fps, 1920 × 1080 or 1080 × 1920. Evidence is specific to the supplied studies, not a claim about every possible prompt.

## Run a study

Use Python 3.11+, Pillow with FreeType for the mock interface, and a local FFmpeg installation with `ffprobe`, libx264 and AAC on your PATH. Tested on Linux with Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0 and FFmpeg 7.1.6. The commands below use a POSIX shell.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -r lab/motion/requirements.txt
python -m lab audit
python -m lab run resonance
python -m lab audit resonance --local
```

The second requirements file pins OpenCV for Bloomwork, Stillwater, Sidekick, Highwire, Inkfold, Crosslight, Umbra, Wayfinder, Upstage, Hedgerow, Heartline, Skybraid, Seaglass, Overtone, Inkfall, Fanlight, Daybeam, Windrose, Nightleaf, Turnover, Tintango, Twinrise, Slipstream, Starwake, Footlights, Larkspur, Cadenza, Frostline, Glowplay, Yolkdrop, Robinpress, Pearlwake and the full test suite. It is not needed to audit existing receipts or run the other fifteen studies. Keep the optional human-footage environment separate.

Open **`build/resonance/resonance.mp4`**. The same folder contains `sheet.jpg` and `proof.json`. A rerun replaces that case's local outputs only after its checks pass. It does not update the repository's reviewed evidence.

- `python -m lab run` runs every current case, including an encoded negative control per case.
- `python -m lab verify aperture --file path/to/aperture.mp4` checks a candidate against that exact brief.
- `python -m lab challenge seedling` injects an error into a temporary copy of the local build. A decoder failure or the wrong error does not count.
- `python -m unittest discover -s tests -v` exercises timeline edits, seeks, malformed stories, wrong motion, sound and workspace ownership.
- `python -m lab audit` checks committed inputs, review links and sheets. It does **not** verify an absent video. Add `--local` after rendering to check local media hashes.

## Try an edit

Change `open_at` in [the camera brief](briefs/aperture.json) from 57 to 73. Now `python -m lab audit aperture` should fail: the old result belongs to another edit. Run `python -m lab run aperture` and inspect the newly timed motion. The local build can pass while the checked-in review is still stale. Restore the original brief to compare versions.

## What is verified?

Astra 6.3 (`gpt-6.3-astra`, `persistent`) authored and exercised these forty-seven studies. The two musical studies used separate visual and audio authoring passes. **Python, Pillow, NumPy, OpenCV and FFmpeg** performed local rasterization, synthesis, encoding and analysis. The forty-seven renders do not need a runtime model call. The optional human-footage screen needs a separately supplied local model. The per-case `review.json` records the original review against a proof hash; a fresh local run does not inherit that claim. These are transparent records, not signed model attestations.

The runner checks rational presentation times, dimensions, stream origins, duration, colour tags and a full RGB decode. Each profile adds its own physical observation. For example, Resonance checks 2,880 flower states against 21 audio attacks, with zero measured sample lag on this build. No adjacent decoded RGB checksums matched. That is not proof of perfect motion or audience comprehension. Different encoders can produce different file hashes.

## Explore and extend

- [Research notes: two starting points and thirteen related projects](docs/related-work.md)
- [Check complex motion and choose an open-source method](docs/complex-motion.md)
- [Add a genre and its acceptance test](docs/adding-a-case.md)
- [Unverified ideas, separate from the gallery](docs/queue.md)
- [Coordinate periodic runs without overlapping work](docs/lease.md)

This is a source-and-evidence repository. Rebuild the MP4s locally; generated media and live workspace state stay out of Git.
