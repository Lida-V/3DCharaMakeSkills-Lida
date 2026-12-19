# Keep the cheek silhouette independent of the under-chin accent

Build in 4-4. Review mouth motion in 8-1B and 8-1C and finish in 9. See [toon basics](model-toon.md) and the [shell helper](../../scripts/lida_model_toon.py).

![Four steps for independent silhouette and accent](../../assets/chin-ink.png)

[Scalable schematic](../../assets/chin-ink.svg)

## 01　Protect the primary outline

Save approved neutral front, oblique and profile views in constant light. Record width and color on both cheeks and the chin. Inspect shells, ink materials, vertex groups and weight modifiers on a copy before adding geometry. If disabling a chin correction restores the cheek, check for shared width weights.

## 02　Build an inverted hull

1. Verify normals and uniform scale. Paint `OutlineMask` at 1 along cheeks and chin and 0 on eyes, lashes, inner lips, teeth, tongue and transparent parts. Check shared boundary vertices.
2. Give the ink an emission color and enable backface culling. Add Solidify after deformation. Expand outward with offset +1, flip normals, disable rim fill and match the material offset to the ordered ink slots. If ink covers the face inspect normals and culling.
3. The helper weights `ToonInkWidth` by regional width divided by maximum width times mask. Thickness is maximum millimeters times 0.001 divided by uniform scale and scene unit scale. Set the unweighted factor to zero. Tune at viewing distance. Keep this group independent of the accent.

## 03　Define a separate band

Trace a symmetric arc under the jaw from below the corners toward the chin. Store distance to the arc in a deforming attribute or UV field. Use absolute distance through a Smooth Step Map Range, 1 inside to 0 outside. Exclude the neck, lips and outer cheek edges. Green illustrates the accent. Use a skin shadow color in production.

## 04　Control only the accent

At the end of the skin graph multiply band, low-angle visibility, facing, side mask and gain. Clamp to 0–1 and feed Mix Color between the original skin A and accent B. Expose `ChinAccent` independently. Build and save this graph manually in addition to the shell helper.

- Transform the normalized direction to camera into head space. Smoothly increase visibility from the negative dot with head up. Calibrate the transition on the actual head.
- Fade back faces with the dot of normal and view in the same space. Use the view component along head right and the signed vertex position to fade the far side. Keep the center continuous from directly below.
- Fade only the accent when it approaches the outer edge. If the cheeks fade, inspect the connection to shell width.

Reopen and compare identical frames with no ink, silhouette only and both lines. The last two must match along the cheeks and chin tip. Inspect profiles, high and low views through opening and closing for gaps, doubled edges and neck leakage. Rebuild unsupported drivers in the destination material and record the destination as unverified until tested.
