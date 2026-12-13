# Optional mesh simplification around the mouth

[日本語](../mouth-topology.md) · [Mouth shapes](mouth-shapes.md) · [Custom toon shading](model-toon.md)

Use this when a wide opening requires unnecessary cheek weights and leaves ripples. Run **only when explicitly selected**, on a copy before rigging and expression keys. Inspect existing keyed or rigged faces without changing topology.

## 1. Separate protected lines from the editable area

1. Establish neutral, half and maximum opening from the artwork. Compare matching frontal, both 45° and profile views. Design the lips and cavity first when no opening has been established.
2. Pin both lip rims, turns that provide thickness, multiple corner rows, cavity, nostrils, cheek outline, chin and neck boundary. Keep the corner rows separate. For angular lip edges, see [mouth shapes](mouth-shapes.md).
3. Mark flat, redundant surfaces between upper lip and nose, corners and cheeks, lower lip and chin. Keep a border row and balance both sides. Retain support for cheek inflation, pursing and asymmetric smiles.
4. Dissolve only redundant interior points. Avoid long diagonals and slivers. Judge the result by motion and shape. If doing a full retopology pass, integrate before final UVs and baking and respect quad requirements.

## 2. Review shape and shading separately

- Preserve original per-corner normals on surviving points. If shade bands break, transfer only normals from a smooth aligned proxy and blend toward the cheeks. Exclude lips, mouth interior, nose and silhouettes.
- Test temporary jaw and lip poses on a copy at rest, 25/50/75/100% and return. Compare wireframe and clean views in plain and custom toon shading. Inspect stretching below the nose, corner thickness, cheek dents, teeth clipping, flipped faces, UV distortion and split shadows under side light. Restore support loops for deformation failures. Correct normals for lighting-only defects.
- Recheck vowels, smile and maximum opening during expression work without further reduction. Record counts, protected areas, changes, acceptance and outstanding checks.

## Build a single candidate in Blender

Paint separate vertex groups `Mouth_Field` (patch with perimeter) and `Mouth_Lock` (protected). Any positive weight selects a vertex. Put the [helper](../../scripts/lida_mouth_topology.py) directory on the Python path and run in Object Mode.

```python
import bpy
from lida_mouth_topology import mouth_candidate
print(mouth_candidate(bpy.data.objects["Face"], quads_only=True))
```

The helper selects nonadjacent interior vertices with low curvature and continuous UVs, materials and normals. New faces default to quads. Use `quads_only=False` only when triangles are permitted. Revise the selection if corners flatten. Keep the source when there is no safe candidate, modifiers exist or deformation correspondence fails. Show source and candidate separately because they overlap. The helper does not save, assign weights or choose a result.
