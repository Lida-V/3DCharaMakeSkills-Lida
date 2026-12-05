# Move sleeves, hakama, and skirts with Blender's cloth simulation

[日本語 / Japanese](../cloth-simulation.md)

[Process index](process-index.md) · [Secondary motion](secondary-motion.md) · [Mesh and weights](mesh-weight.md) · [Penetration check](penetration-check.md)

This chapter is for moving kimono sleeves, hakama, and skirts naturally in large movements such as dance or sword dance, using Blender's cloth simulation (Cloth). Generated clothing has overlapping layers and inner tubes, so the basic approach is **not to simulate it directly, but to simulate a clean proxy cloth and attach the displayed clothing to it**. Cloth simulation results exist only inside Blender. For VRM or game engines, use [secondary motion (spring bones)](secondary-motion.md).

## First: finish skirts for VRM and games with weights and spring bones (the Elyse example)

If the destination is VRM or a game engine, a skirt can be finished without cloth simulation. In the Elyse example, with the steps below, the exported VRM was read back and every frame of a motion including knee raises and squats (216 frames) showed 0 intersections between the thighs and the skirt's outer layer, lining, and hanging panels.

1. **Connect the weights of the skirt parts (outer layer, hem, lining, hanging panels) smoothly from the hips to each leg.** Moving the lower-leg weights onto the thigh and moving part of the thigh weight (60% in the example) onto the hips keeps the hem from swinging up when the leg is raised.
2. **Add a little ease to the cloth where the legs hit most** (one hanging panel and the lining in the example).
3. **Make the hem and hanging panels spring chains with leg colliders** ([secondary motion](secondary-motion.md)). Leave an initial gap of a few millimeters so the rest shape is not inside a collider.
4. **Read the exported VRM back and count intersections in every frame of the motion.** Select the leg points in the rest shape, and exclude things that come to the same height, such as the hands, before counting.

The cloth simulation below is for video rendered and finished inside Blender (large movements such as dance or sword dance) when weights and spring bones are not enough.

## What to decide at the start

- The motion to use, and whether the result is rendered and finished in Blender.
- Which parts to simulate: sleeves, hakama or skirt, a hagoromo shawl, and so on. Each is built differently.
- The feel of the cloth's weight: thin silk, or a heavy lined kimono.

## 1. Make the proxy cloth

- **Skirt or hakama**: make a clean tube grid around the hip axis (48 columns × 31 rows in the example). Set the radius per height from the distribution of the displayed clothing's points, and smooth it. Pin the hip row. Attach the displayed clothing to the proxy with Surface Deform.
- **Layers more than a few centimeters inside the proxy** (such as inner tubes wrapping the legs) are not attached to the proxy; they keep moving by the leg bones' weights. **Do not mix points driven by leg bones and points driven by the proxy within one part.** When the legs open wide, the faces in between stretch dozens of times and tear. Split the part and drive each piece by one or the other.
- **Sleeves**: Surface Deform makes them crumple. Simulate a proxy cloth, and drive the display by pointing the sleeve's spring bones at the proxy's joint points (Damped Track). Attach the sleeve root (the pinned row of the proxy) to the line through the center of the arm bone, not to the underside of the arm. Attached to the underside, the bag gets caught between arm and body when the arm is lowered and wraps around the arm.

## 2. Decide the values

| Item | How to think about it |
| --- | --- |
| Mass | Blender's `mass` is per point. With many points, the whole cloth becomes very heavy |
| Stiffness and bending | A heavy lined sleeve hangs below the arm when mass, bending, and damping are raised (example: mass 1.0, bending 50, damping 15). Thin-silk values leave it stretched sideways like a flag after a swing |
| Colliders | Thin for the torso and head; thick up to about the outer surface of the hakama for the thighs the sleeves hit. With the default collision friction the sleeve rests on them and does not fall, so compare 0-0.4. `collision.damping` has no effect on cloth |
| Self-collision | With a single-surface proxy, self-collision can keep adding motion. Turn it off and compare |

- **Do not make colliders thicker than the body.** When the arm is lowered the upper arm goes inside the torso collider, the sleeve attached to the arm keeps being pushed out, and it sways even when stopped.
- **A closed-tube skirt rides up when the legs open wide**, because the circumference sets how low the hem can go. Making only the hem part stretch more easily around its circumference (lowering the tension weight at the hem) brings it down. For upside-down motions (cartwheels and the like), key a stronger spring pulling back toward the legs only for that interval.

## 3. Simulate

- **Start the simulation before frame 1.** Cloth starts from its built shape, so it sags from frame 1 onward. Start the simulation dozens of frames earlier, and hold the body in the frame-1 pose during that time.
- Simulation also works in background mode (`bpy.ops.ptcache.bake_all`). To re-simulate only one cloth, bake with that cloth's cache specified.

## 4. Fix display breakage

- **Fine jitter in sleeves**: smooth the proxy result with Corrective Smooth before the sleeve bones read it. This keeps jitter in the proxy points just below the arm from spreading to several centimeters at the hem.
- **Sleeve bone direction flipping**: Damped Track flips the twist by about 180° when the target comes near the opposite side. Bake the bone directions into keys with a calculation that carries them from the previous frame's direction by the smallest rotation. Smooth over time, shorter where motion is fast and longer where it is slow.
- **Sleeves wrapping around the arm on an upswing**: pulling the displayed sleeve bones about halfway between the proxy-following direction and straight down makes the hem drop right away. Adding rotation limits (Limit Rotation) to the bones keeps the display from rotating past the arm even if the proxy loops.
- **Sleeves catching in front of the skirt**: a thick collider attached to a bone can stick out of the skirt like a log. Render the proxy and colliders color-coded and see what the sleeve is resting on. Adding a collider shaped like the skirt's outer surface (a tube closed at top and bottom) to the proxy fixed it.

## 5. Check

- **Motion while stopped** (mm per frame): in an interval with the body stopped, whether the cloth is still moving.
- **Wrapping around the arm**: the angle that the sleeve proxy's columns turned around the arm axis. Exclude points hanging along the arm.
- **Count stretched edges and intersections with the body and other cloth.** Intersection counts change a lot with the frame spacing used, so compare before and after on the same frames.
- Cloth simulation results swing with small differences. Changing a single value can move the counts a lot, so choose with numbers and images side by side.
- Render the check motion not only from the front but also from the side, back, and top.

## Short instruction for the AI

> In [motion], move [sleeves / hakama / skirt] with Blender's cloth simulation. Do not simulate the displayed clothing directly; simulate a clean proxy cloth and attach the display with Surface Deform for the skirt and spring bones for the sleeves. Do not mix leg weights and the proxy within one part. Start the simulation before frame 1, count motion while stopped, wrapping around the arm, stretched edges, and intersections on the same frames, and report them alongside images.

## Scope

This chapter collects the steps and failures from cloth simulation in several of Lida's productions (kimono sleeves, hakama, skirts, a hagoromo shawl). Observations are from Blender 5.2 and 5.3, and the values are example values.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
