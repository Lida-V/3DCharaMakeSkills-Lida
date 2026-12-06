# Elyse — Production reference model r1 (Blend with facial rig)

[日本語](README.md) · English

© 2026 Lida · [Official source](https://github.com/Lida-V/3DCharaMakeSkills-Lida)

This is the finished model behind "the Elyse example" in the documentation. Separate from the China Wafuku VRM, it is bundled as an **editable Blend** so the facial bones, control bones, drivers, and shape keys can be read as they are. Extract the [official complete Skills ZIP](https://github.com/Lida-V/3DCharaMakeSkills-Lida/releases/latest) and install the entire skill folder; the Blend and its model-specific terms are placed in the same folder.

**Redistribution of the model and sale of modified versions are prohibited. Users must not redistribute a complete ZIP containing the model.** See the [model terms](MODEL-TERMS.en.md). Documentation, diagrams, and code separated from the model can be used and redistributed under their individual licenses.

## How to use it

1. Check the downloaded ZIP against the release's `.zip.sha256`.
2. Open `assets/model-reference/elyse/Elyse-Reference-r1.blend` from the skill in a Blender session separate from your working file. It was saved with Blender 5.3; earlier versions may not open it.
3. Look only at the parts you need: bone collections, weights, shape keys, drivers, and materials. Continue to the [detailed observation guide](https://github.com/Lida-V/3DCharaMakeSkills-Lida/blob/main/skills/lida-avatar-workflow/references/en/model-reference.md).
4. Do not copy values, meshes, or the character's design. Build the structure you read to fit your own model, save adjustments as new candidates, and check them by appearance and motion too.

## Contents and verification scope

| Item | Details |
| --- | --- |
| Format | Blend (Blender 5.3, compressed, all images packed, no external references) |
| Bones | 109 in 4 collections (body 55, face controls 9, face-side hair 16, face detail 29; face detail is hidden at first) |
| Face | 138 face shape keys (VRM standard, anime expressions, camera-angle corrections, the 52 ARKit shapes, and others), synchronized with the same number in the mouth interior; 1,334 drivers, all of the kind that runs no Python expression |
| Poses | 13 bone-pose actions (vowels, smile, grin, and others) |
| Effects | Parts and keys for blush, tears, sweat, and similar effects |
| Removed | Two unused spare parts, the expression-panel script that was embedded in the Blend, production-environment paths, and the production name |
| Not included | VRM, FBX, reference motion, production history, or working data |
| Retention check | Compared with the production Blend: vertices, shape keys, and vertex group names of the 56 kept meshes, bone positions, and driver count all match; every driver is valid |
| Limits | Without the expression panel, its buttons (such as reset) are not available. Appearance and motion after VRM export, and display in Unity or UE, are not guaranteed |

The materials include node groups made with the separately distributed LidaAngelToon. The values are recorded in `reference-manifest.json`.
