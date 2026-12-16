---
name: hedgerow
description: Animate a painted ribbon crossing between two changing paper reels. Verify the two prints, both turning speeds and the visible winding independently, including a deliberate stop and reversal.
---

# Hedgerow

Use this for a straight-on paper toy in which a moving print can slip even though both reels look convincing. The [brief](../../briefs/hedgerow.json) and [drawing](../../lab/scenes/hedgerow.py) belong together. The sample is a silent five-second shot at 1920 × 1080 and 60 fps.

1. Leave two dissimilar prints fully visible between the guides. The swallow and rose establish where the paper is; a repeating line of diamonds cannot. Use one distinctive bead on each hub and leave every part of both turquoise rims exposed.
2. Send the gift right, stop it on frames 120 through 153, then bring it home. Stage the birds' kiss during the pause so the stillness reads as a choice. Keep the whole picture alive without faking movement in the ribbon. Set `travel` to 256 or 208 pixels. The return takes longer than the outward run.
3. From the repository root install [the pinned OpenCV wheel](../../lab/motion/requirements.txt) alongside the base requirements. Run `python -m lab run hedgerow`, `python -m lab verify hedgerow`, then `python -m tools.hedgerow_pair`. Inspect `build/hedgerow/hedgerow.mp4`, both sheets and `comparison.jpg`.
4. Check the bead directions and the two print positions against the moving edges. At F72 the altered paper still shows F67, but **neither reel has stopped**. F73 has the right picture and a wrong incoming step. Separately, check that the right winding can lag even with both prints correct.
5. Reject any missed limit or missing observation. A covered rim is not permission to estimate its size from the other reel. When changing the design, recalibrate the [profile](../../lab/cases/hedgerow.py) and repeat the [controls](../../tools/hedgerow_pair.py).

This is a fixed-plane illustration with an invented winding law. It tests the visible print, not hidden routing, tension, paper thickness, physical slip or the birds' anatomy. See the [method and limits](../../docs/complex-motion.md#hedgerow-when-the-print-stops).
