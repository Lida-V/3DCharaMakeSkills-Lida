# Cheek motion in 8-1B and camera tracking in 8-1C

[Japanese](../camera-review.md) · [Eye orbit](eye-modeling.md) · [Measurement helper](../../scripts/lida_camera_review.py)

Use this procedure independently of Studio. Without a decision to adopt, compare on a separate copy and keep the base. Studio metadata and plan fields apply only to compatible Studio jobs. Record the version, measurements, observations and unverified cases locally.

In 8-1B disable camera tracking on a copy. Preserve the eyes and approved front. Hold jaw angle, mouth pose, cheek lift, corners and time fixed. Vary only the chewing puff at 0, 25, 50, 75 and 100%. Compare both sides at front and ±30°, 45° and 60°. Check the continuous outline from the outer eye through the cheek and mouth level to the chin. Fix excess volume in the base falloff, direction or strength. Avoid a universal percentage. Recheck teeth, tongue and left/right transitions. Test local jaw correctives separately. Defer full-face tracking to C.

In 8-1C reopen the combined copy. First check neutral with tracking off for inner-corner steps and contour defects. Preserve all eye-orbit and lid tests even when declining the extra layer. Compare near and far eye widths, temple, outer corner, lower lid to cheek, nose, mouth and jaw against angle-matched art in face-width units. Correct only the regions that need it. Preserve globe shape, gaze, lash contact and the approved front. Separate shadow and hair effects from geometry.

Match pose, time, camera, lens and lighting. Keep existing eye tracking identical while toggling only the extra layer. Sweep in both directions through front and both 15, 30, 45, 60, 75 and 90 degree views with ±25° elevation and diagonal views. Check intermediate poses during vowels, chewing, smile, seal, blinks and winks for pops, exposed teeth and lid gaps. Check camera motion and head motion separately at equal relative angles. Reopen in the target renderer. Distinguish baked animation, Blender drivers and live Studio weights. A rotating camera alone proves no deformation.

## Implementation

Studio GLBs opt in via asset.extras.faceReview with version 1 and pivot [x,y,z] in rest space. Retain AFXF_Design30_L through Design90_R (30/45/60/90), High25, Low25 and HighOblique25. Use a separate residual layer with the AFXF_Face prefix, e.g. AFXF_FaceDesign45_L or AFXF_FaceHigh25. Do not duplicate base motion. Verify nonzero vertex deltas. The extra checkbox and strength slider preview this layer independently. Existing single-layer rigs retain the original controls.

Use view_angles(direction, basis) with the pivot-to-camera vector (reverse viewing direction for orthographic) and orthonormal head-following axes pointing to character left, up and forward. Write the result of weights(yaw, pitch, gain) to corresponding keys including zero resets. For the extra layer replace AFXF_ with AFXF_Face in output names. Keep expression-specific smile profile separate. sample(index, off, on) compares paired landmark dictionaries indexed by region then stable vertex ID in head-local mm.

## Evidence for new plans

Set face_review.camera_review.mode from plan.cameraReview.mode. Include model_sha256 matching the saved model and a review note.

- inspect only reports existing behavior without edits. For other modes confirm base_checked=true after testing with tracking off.
- baseline requires cheeks with five ascending [percent, left mm, right mm] rows. Measure peak cheek displacement relative to zero puff with identical jaw and mouth poses.
- For 8-1C include notes for eyes, cheeks, nose, mouth, jaw and transitions. Set decision to apply or base. In compare mode this is a recommendation only, with applied=false. In base mode require base and applied=false. In apply mode require apply and applied=true.
- For compare and apply confirm matched=true and reopened=true after synchronized OFF/ON playback and reopening. Align samples with every eye_orbit.samples frame. Each row contains [zero-based frame, eyes, cheeks, nose, mouth, jaw] peak displacement in mm from the extra layer alone. Verify actual motion over 0.001 mm between 30° and 60° on each side and release within 0.001 mm at level front. If no motion exists report the limitation. Recommend base when appropriate.
