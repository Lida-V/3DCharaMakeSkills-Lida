# Elyse reference model r4

[日本語](README.md) · English

`Elyse-Reference-r4.blend` is an editable reference with the head and body combined. Saved in Blender 5.3.1, it contains 151 bones, 360 drivers and 32 packed images. Open it separately from your work and experiment on a copy.

1. Inspect the 52 ARKit shape keys on `Face.Head52`. Set `eyeBlinkLeft` to 1 to check the left lids and lashes, then `jawOpen` to 0.6 to compare the mouth and tongue. Reset both to zero.
2. In Pose Mode, bend `LowerLeg.L` or `LowerLeg.R` around negative local X. Inspect `KneeBend.L`, `KneeBend.R`, the left and right `AFXF_Knee` correctives, and thigh and calf thickness. Check garment overlap in deep flexion.
3. Match hair and hem bones to their weights. When exporting, restore the corrective drivers or bake them into the animation and check playback.
4. Use the pink streaks and accessories as landmarks while checking smiles, open mouths and blinks from both sides. Turn the head or move the camera targeted by the Copy Location constraint on `Elyse.View.Camera`. Orbiting the viewport alone leaves the 12 view correctives unchanged. Toggle `Enabled` on `Elyse.View` between 0 and 1 and compare the cheeks, nose and lips with the same expression. Both helpers are hidden initially.

Embedded text blocks and production paths were removed. The 102 scripted drivers were preserved. The model was reopened and checked with automatic script execution disabled.

Follow the [model-specific terms](MODEL-TERMS.en.md). Redistribution of the model and sale of modified versions are prohibited.
