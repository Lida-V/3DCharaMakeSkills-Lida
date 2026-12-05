# Make arm and leg IK/FK switchable

[日本語 / Japanese](../ik-fk-switch.md)

[Process index](process-index.md) · [Tripo auto-rigging](tripo-autorig.md) · [Mesh and weights](mesh-weight.md) · [Secondary motion](secondary-motion.md)

FK builds a pose by rotating bones in order from the parent; IK computes the bend of the joints in between once you set the position of a hand or foot. IK is convenient for posing, pinning feet to the floor, or resting a hand on an object. This chapter covers **adding IK to the bones received from auto-rigging while keeping FK, and switching between them with one value**. When the rig arrives, decide first whether IK/FK is needed. Adding it after pose checks have started means redoing work.

## What to decide at the start

- **Always keep FK.** VRM, imported motion, and secondary motion all move by the bones' FK rotation. IK is a tool for building poses; bake it into FK rotation before export.
- **Where to add IK.** Arms and legs are the basics. A legless character (with a tail, for example) does not need foot IK. A tail is basically an FK chain; add a "place the tip at one point" IK as a helper if needed.
- Decide at this point too **whether pose checks use IK, and whether secondary motion is simulated**.
- **If the model is only used as VRM, IK is not needed.** The Elyse example was taken to VRM without IK, using the FK rig and secondary motion. Add IK when there is a use for it, such as making poses and videos inside Blender or making motions that pin the feet to the floor.

## How to build it

1. **Add IK target bones and pole bones that set the elbow and knee direction.** Place targets at the wrist and ankle positions, and poles in front of (or behind) the elbows and knees. If the armature has no `Root` bone, give targets and poles no parent.
2. **Add an IK constraint to the forearm and shin bones.** For an arm, the chain length is two bones: upper arm and forearm.
3. **Create one switch value on the armature object** (0 = FK, default 0). Drive each IK constraint's influence from that value with a driver (SUM type). Simple-type drivers work even where auto-run is disabled.
4. **Make tools that copy the IK result to FK and the FK pose to the IK targets** if needed, so the pose does not jump at the moment of switching.

## Find the pole angle by moving the limb

Do not use a pole angle computed by formula as is. In the example, the formula value was reversed between left and right, and the knees pointed sideways. With IK active, move the hand or foot and find, for each side, the angle at which the elbow or knee points most toward the pole.

## What to check

- **Keep targets within reach.** Measure the arm length (shoulder to wrist) first and place the test targets within that range. In the example, more than half of the targets were placed out of reach, and the hand offset was nearly mistaken for an IK error.
- For both arms and both legs, move the targets forward, sideways, up, and down, and check that elbows and knees bend the right way and that wrists and ankles do not twist. When a bone's twist approaches parallel to the pole direction it can flip 180°, so decide the twist from the normal of the bending plane.
- Switch between IK and FK and check that the pose does not jump.

## Checking poses, and fixes for a single shot

- **Write the pose as a table.** List per bone name what to aim at a world direction (aim), rotate (rot) and curl for fingers (curl), and apply it with a script. It does not depend on bone roll, and a fix is one line. In the first version, put the body direction, palm direction, neck turn and tilt, and gaze into words, and check them in an image next to the reference art. Write left and right as the character's own.
- **Keep a fix for one shot out of the model itself.** Put it in a copy of the posed version as a single shape key (value 0 restores it). Convert the offsets found in the posed shape back to rest offsets with the inverse of each vertex's skinning matrix (the weight blend of "pose × inverse rest"). Only pushing inner vertices out of the surface makes it angular, so smooth the offsets only around edges that stretched or shrank. Give the shot version its own name.

## Notes for Tripo armatures

- **The hip bone may be connected to `Root`.** Then the hip bone's position cannot be moved. In the Elyse example, `Root` (0.05 m long) was placed at the feet and the hip bone's (`J_Bip_C_Hips`) connection (`use_connect`) was turned off so the hips can move freely. In a rig where the connection cannot be removed, move `Root` to lower the hips and move the IK foot targets back by the same amount.
- Switching the rotation mode (Euler / quaternion) does not convert the values. Store the bones' pose (`matrix_basis`) before switching.
- IK constraints, target bones, and pole bones are not exported to VRM. Bake into FK rotation before export, then read it back and check that the pose is the same.

## Short instruction for the AI

> Add arm (and if needed leg) IK to the received rig while keeping FK. Create target and pole bones, put one switch value (0 = FK, default 0) on the armature object, and connect it to the constraint influences with drivers. Find the pole angle for each side by moving the limb, and place test targets within reach after measuring the arm and leg lengths. Report whether switching makes the pose jump, and whether the pose is the same after baking to FK before VRM export.

## Scope

This chapter collects the steps and failures from adding IK/FK in several of Lida's productions (humanoids and a legless character). Observations are from Blender 5.3.

© 2026 Lida · Source: [3DCharaMakeSkills-Lida](https://github.com/Lida-V/3DCharaMakeSkills-Lida)
