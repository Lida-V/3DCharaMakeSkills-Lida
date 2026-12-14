# Build a toon shader for the current model

[日本語](../model-toon.md) · [Mouth topology and normals](mouth-topology.md) · [Target appearance](cross-engine-look.md)

After base retexturing and before rigging or expressions, use the artwork and mesh to build **new shading for this model**. Existing shader presets and viewer values serve only as comparisons. Keep the original materials.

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
result = toon_candidate(bpy.data.objects["Head"], "Example", profiles)
print(result)
```

- `albedo` is a representative source color. `bands` lists lower light bounds and target sRGB hex colors from darkest to brightest. Ratios in linear color modulate the original paint to retain patterns. Optional `gloss` takes color, cutoff and roughness. Optional `rim` takes color and cutoff.
- The helper copies image, UV and normal inputs from selected opaque Principled materials. It builds light evaluation, color bands, requested reflection and rim branches, and an emission output. Each material stores its `toon_recipe`. For complex shaders, first extract clean base and normal inputs on a working copy. Add special masks, hull outlines and transparent layers separately.
- Show source and candidate separately. Compare the original, bands, gloss, rim and outlines in stages. Inspect the body and face from front, both obliques and profile under front, side and back lights. Record the neutral face. Resolve black layers, clipping, flickering shadows and double lines.

## Before and during expression review

Keep the pre-rig graph, edited normals, slot mapping and neutral images. Rig a transfer copy. After FBX or VRM transfer, restore materials and compare the neutral face under identical lighting. If missing, build the shader on a copy before posing.

At 0, 50 and 100 percent for vowels, smiles and blinks, keep the pose, camera, exposure and lighting fixed across the three views. Check volume in clay, folds in wireframe and shadow breaks, lines and eye transparency in toon. Test intermediate extended expressions too. Fix shape or weights if clay also fails. Check normals, masks and thresholds if only toon fails.

Use this on the visible EEVEE candidate. The default selects slots carrying `toon_recipe`. For a hand-built graph, pass only opaque face indices in `slots`. Keep eyes and transparent layers separate. Wireframe shows render triangulation. Inspect the original edges in Edit Mode when judging loop flow.

```python
from lida_model_toon import expression_view
face = bpy.data.objects[result["candidate"]]
cache = {}
for mode in ("clay", "wire", "toon"):
    with expression_view(face, mode, slots=[0], cache=cache):
        bpy.ops.render.render()
        # Inspect or capture Render Result here before the next pass.
```

After review, adjust only affected areas. Repeat neutral and expression comparisons, including side light and head turns. Record the changes.

## Output

Keep editable nodes, per-part settings and comparison images separately. EEVEE nodes require translation. Map colors and boundaries to MToon for VRM, build target materials for Unity or UE, and prepare supported or baked materials for GLB. Verify requested targets and record differences after reload and unverified items in the material notes.
