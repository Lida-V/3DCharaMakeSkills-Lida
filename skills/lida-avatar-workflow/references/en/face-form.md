# Adjust eye corners, jaw width and the transparent lens

## Check jaw symmetry, dents and hair occlusion

Compare front, matched left and right obliques, high and low angles with ink on and off. Compare opposite silhouettes and local slope changes separately. A centered chin can still have two inward folds. Exclude the cheek arc and rounded chin tip. Use the front half of the lower face where the neck interferes. Measure intermediate offsets from the chord on each side. Preserve natural curvature.

If a dent survives removal of the outlines, test a small forward adjustment on a copy. Protect the lips and chin tip. Compare adjacent bulges, relative key deltas and lip thickness during speech. Record closed-mouth evidence separately if motion is unavailable. In Studio use the chin close-up with the same camera when a face crop is defined.

Use iris ID masks with and without bangs. For each eye compare the fraction of originally visible pixels still visible, then inspect lashes and corners in normal color. Check crown height and scalp clearance from above and behind with the hair fixed. Retain the scalp until hair motion and removal have been tested.

[日本語](../face-form.md) · [Eye modeling](eye-modeling.md) · [Chin height and depth](adjustment-methods.md)


![Eye depth, nose lines and iris dropout](../../assets/face-angle-check.png)

**01** looks down on one eye, front at the bottom. Hold the inner corner and center fixed. Bridge the yellow wedge with the lid and turn only the outer corner back along the red arrow. **02** marks the nose stroke in green. Favor the silhouette in profile. **03** compares an open eye, lid occlusion and a red-edged dropout. Test gaze, blink and both together at 0, 25, 50, 75 and 100 percent and back. If the gap does not follow the lid, use ID colors on sclera, iris and lids. Isolate overlapping surfaces, backface culling, transparency order and UVs. Recheck pupil and highlight tracking after export.

Check for inner-corner steps first in 4-2, 8-1A and 8-1C with [eye-base]. Set up optional external footage in 8-1A only. Require [eye-lids] and eye_detail at 8-1A and again after integration in 8-1C. In 8-1A and 8-1C require a continuous orbit showing actual view deformation. See [video checks](eye-modeling.md).

## Isolate angle-dependent defects

- Decide the eye surface separately from iris styling. Place the globe or curved sclera first. Hold the inner corner and gaze, then wrap only the outer corner toward the temple in top view. Fit both lids and lashes. Check half and full closure and far-side sclera from both sides. Temporarily color the socket backing to diagnose spots breaking through skin.
- Compare cheek to chin from the front, the far contour at an angle, and lower lip to chin in profile. Recede the jaw only where evidence warrants a change.
- Separate the nose silhouette from the interior line. Orbit in Standard Toon under fixed light. Fade the inner stroke gradually where it doubles the contour in high or low views. Toggle outlines and color the teeth and cavity separately to diagnose white streaks on the upper lip.
- Test a moving head with a fixed camera and an orbit around a still head. Anchor side locks and delay mid and tip joints. Check for view corrections leaking into hair.

## Compare the same face

Close the mouth, aim the gaze straight ahead relative to the head and disable camera tracking. Use matching orthographic scale and lighting for the front, both 45° and 90° views, low and high angles. Compare a plain head with hair hidden and the complete shaded face. Work on copies, change only the affected areas and compare zero, half and full strength. Choose the smallest correction that matches the art.

## Both eyes look equally wide in a three-quarter view

1. Measure each visible opening horizontally from corner to corner at ±45°. Record far width divided by near width for each view. Note occlusion by the nose. Use the art as a guide and avoid universal ratio targets.
2. In a top view, pin the inner corners, pupil centers and eye axes. Increase the upper and lower lid weights toward the outer corners and curve them back along the globe. Tilting a flat eye can expose nasal sclera in profile and make the eyes diverge from below. Preserve frontal width and corner height. Protect the original lashes and bangs. Fit the lashes during expression work.
3. Check nasal sclera in profile, gaze convergence and drooping corners from below, and lid thickness from above. Turn the gaze in four directions and inspect the socket walls and rim for gaps. For isolated gaze errors, also examine iris placement, eye bones and tracking separately.

## The cheek and jaw look wide in a three-quarter view

1. Mark the frontal outline and the mandibular line from the chin to below the ear in different colors. In horizontal sections below the mouth, the widest points define the frontal outline. Look from above to verify that this ridge lies in front of the jaw line.
2. If one row defines both, form a separate ridge first. Bring the forward cheek row smoothly out to the original frontal outline. Add geometry on a pre-rig copy if necessary. Stop if vertex correspondence with existing keys would be lost.
3. Pin the front ridge, chin tip, lips, ears and neck. Move only the rear jaw band toward the midline along X. Fade the weights to zero at its ends. Preserve depth and height. Handle frontal chin H/W and profile projection separately.
4. At ±45°, compare the horizontal span from chin tip to the outline below the ear at matching heights and scale. Overlay front and profile silhouettes, then check under the chin from below and for cheek dents from above. Open the mouth, smile and turn the neck.

## A ring appears around the lens

- L2 is the transparent outer lens. Duplicate the entire L1 globe, including sclera and iris, and offset the actual surface outward into one continuous shell. Keep it intact beyond the iris and lid opening. Close the back of partial L1 surfaces first. Avoid stacking the old dome with the new shell.
- Smooth the reflection across recessed irises. Remove normal discontinuities, hard circular alpha boundaries and overlapping faces. Disable outlines, inverted hulls, shadows and strong rim reflections. Start with backface culling, alpha blending, zero metallic and weak specular. Keep L3 lid shade and L4 highlights separate.
- Toggle L2 alone and inspect close views from front, oblique, side, above and below. Check for rings, haze, clipping and gaps at ±20° gaze, surprise, blinks and winks at 25/50/75/100%. Bind each `Lens_Flat` to closure on the same side. Reduce the offset further if necessary. Reload in the destination and review transparency sorting and outlines visually as well as running the eye audit.

## Make candidates in Blender

Import the [helper](../../scripts/lida_face_form.py) in Blender Python with the scripts directory on the search path. These fictional values assume Object Mode, rest pose and world coordinates in mm, facing −Y with Z up and X across. Measure each globe center and radius, including lid clearance in the radius. Fit lids manually where a spherical approximation fails.

```python
import bpy
from lida_face_form import face_candidate, lens_candidate

face = bpy.data.objects["Face"]
print(face_candidate(face, locked="Face_Lock",
    eyes=[("Outer.L", (30, 0, 1500), 20.5, 1.0),
          ("Outer.R", (-30, 0, 1500), 20.5, 1.0)],
    jaw=("Jaw_Band", 1.0, "Front_Ridge"), mid_x=0.0))
print(lens_candidate(bpy.data.objects["Eye.L"], gap_mm=0.15, flat_gap_mm=0.03))
```

- Create vertex groups for protected points, each outer corner, the jaw band and the front ridge. Keep moving groups separate from protected points and each other. Paint weights from 0 to 1. Use a single ridge row on each side spanning all jaw heights. Match split seam weights. The final eye value caps backward travel. Jaw travel is per side. Omit unused options.
- Test `Eye_Wrap` and `Jaw_Inset` independently from 0 to 1 on the copy. The helper skips a wrap with no room to move. Build one lens per closed, connected eyeball. Relative key deltas are preserved. Handle absolute keys, existing Lens_Flat keys and modifiers other than armatures manually. The helper checks for globe intersections and tests source vertices against the lens in the rest shape. Verify closed-eye thickness, expression playback and drivers separately.
- Source and candidate overlap. Inspect one face at a time and show the lens with its original globe. Connect blink controls, recheck rig and expressions, choose and save a separate file manually. The helper writes no files.
