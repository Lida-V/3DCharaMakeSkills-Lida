# Build dental arches and shape the visible smile

Build in 8-1B and review deformation in 8-1C and 9. Skip toothless designs. See [mouth poses](mouth-shapes.md) and the [helper](../../scripts/lida_dental_arch.py).

**Check existing geometry first.** The following construction steps apply to new separate arches. For the integrated teeth in [Elyse r4](expression-adjustment.md), inspect the existing vertex groups and keyed motion. Use `intersections` only for distinct meshes. It cannot detect self-intersection within one mesh.

![Top, side, front and half-smile sections](../../assets/dental-build.png)

[Scalable schematic](../../assets/dental-build.svg)

## 01　Measure inside the lips

Duplicate neutral and use one unit throughout. X runs across the mouth, +Y goes back and +Z goes up. Along the green dashed sections at the center, both canines and molars, measure space from the inner lip to tongue, cheek and palate in open and closed poses. Preserve the closure line, corners and frontal chin width.

## 02　Build two separate arches

1. Place the front faces behind the lips. Turn successive sections back from the incisors toward the chewing surfaces. Round the edge between front and back, close each section through the root, bridge adjacent sections and cap both ends. Check normals on both arches.
2. Bind blue upper teeth to the head and green lower teeth to the jaw. With the jaw bone alone the upper arch must stay still and the lower must follow the jaw exactly. Add local expression corrections afterward without duplicating jaw rotation.
3. In `arch`, set incisor depth with `front_y`, curvature toward the rear with `sweep`, side height relative to center with `rise`, and posterior height with `rear_lift`. Keep section count and vertex order constant across keys. Check rounded edges and molar thickness against measured sections.

## 03　Separate aperture and exposure

Match yaw, pitch, roll and scale. H spans the inside lip edges including teeth and tongue. T measures exposed upper tooth height at center. Record H/face width, aperture width/face width and T/H. At closure check leaks and omit T/H. For example, if the central top and bottom are +4 and −4 and the reference exposure fraction is 1/8, start the cutting edge at +3. Projection and lip coverage will change the visible result.

## 04　Correct the half smile

| Symptom | Adjustment |
| --- | --- |
| Long upper teeth | Hold H and raise the central cutting edge. Blend into neighboring sections. |
| White center or floating blocks | Trace the green edge to both corners. Vary lateral depth, height and inner lip overlap separately before shading. |
| Oblique gaps | Distinguish missing molars from lip occlusion. Check tongue and cheek clearance and reproject both sides. |
| Lower incisors merge with tongue | Use separate part colors. When only the center should show, hide lateral sections behind the lower lip and adjust tongue depth. |

Reopen the file and sweep smile to laughter at 0, 25, 50, 75 and 100 percent both ways. Synchronize part colors and toon. Check collisions, visible arc and lower lip to chin distance throughout both profiles, obliques, high and low views. Grade appearance independently of collision counts.
