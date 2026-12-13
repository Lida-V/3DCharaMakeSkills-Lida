# Build a toon shader for the current model

[日本語](../model-toon.md) · [Mouth topology and normals](mouth-topology.md) · [Target appearance](cross-engine-look.md)

After finalizing UVs and textures, use the artwork and mesh to build **new shading for this model**. Existing shader presets and viewer values serve only as comparisons. Keep the original materials.

## Derive the design from the artwork

1. Choose a full figure and a face close-up. Render the original under fixed exposure, color management and lighting. Compare light direction, face and fringe shadows, hair bands and line widths. Mark estimates where art is missing.
2. Sample original albedo and target lit and shaded colors at corresponding locations per part. Record level counts, thresholds, outline colors and widths, highlight shapes and evidence. Avoid applying lighting twice over painted shadows.
3. Check edited normals across cheeks and mouth corners. Create a face shadow mask if necessary. Shape hair bands along the strands with UVs or masks, keep fabric patterns and separate metal and jewel highlights. Separate the values of teeth, tongue and cavity. Manage iris layers, lashes, lens and transparency independently.
4. Fit outlines to model scale and viewing distance. Control width and tint by part, exclude lip turns and lenses, and add rim lighting selectively.

## Blender EEVEE candidate

Put the [helper](../../scripts/lida_model_toon.py) directory on the Python path. This example is fictional. Measure the slot indices, parts, colors and thresholds for the actual model. There is no built-in palette.

```python
import bpy
from lida_model_toon import toon_candidate
profiles = {
    0: dict(part="Face", evidence="neutral portrait", albedo="#ffe2c1",
            bands=[[0, "#bf7966"], [.38, "#ffe2c1"]]),
    1: dict(part="Hair", evidence="side portrait", albedo="#603322",
            bands=[[0, "#2b1222"], [.18, "#442222"], [.48, "#603322"]],
            gloss=["#d78a60", .3, .4], rim=["#ffeec1", .85]),
}
print(toon_candidate(bpy.data.objects["Head"], "Example", profiles))
```

- `albedo` is a representative source color. `bands` lists lower light bounds and target sRGB hex colors from darkest to brightest. Ratios in linear color modulate the original paint to retain patterns. Optional `gloss` takes color, cutoff and roughness. Optional `rim` takes color and cutoff.
- The helper copies image, UV and normal inputs from selected opaque Principled materials. It builds light evaluation, color bands, requested reflection and rim branches, and an emission output. Each material stores its `toon_recipe`. For complex shaders, first extract clean base and normal inputs on a working copy. Add special masks, hull outlines and transparent layers separately.
- Show source and candidate separately. Compare the original, bands, gloss, rim and outlines in stages. Inspect the body and face from front, both obliques and profile under front, side and back lights. Open the mouth, blink and turn the head. Resolve black layers, clipping, flickering shadows and double lines.

## Output

Keep editable nodes, per-part settings and comparison images separately. EEVEE nodes require translation. Map colors and boundaries to MToon for VRM, build target materials for Unity or UE, and prepare supported or baked materials for GLB. Verify requested targets and record differences after reload and unverified items in the material notes.
