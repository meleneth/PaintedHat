# Painted Hat • 2D skeletal puppet

## Build
Requires Blender 4.x (recommended 4.2 LTS or newer). Extract the ZIP first. In a terminal in this directory:

    blender -b --python build_hat.py

Or open Blender, switch to Scripting, open build_hat.py and Run Script in a disposable scene. The script resets the scene and saves PaintedHat.blend beside itself. The artwork is packed into the resulting blend. No external Python packages are required by the Blender builder. The optional extraction script requires Pillow, NumPy, SciPy; already-extracted PNGs are included.

## Animate
Open PaintedHat.blend, select HAT • Pose Controls, enter Pose Mode. The stage lies in XY, camera looks down Z. Rotate controls with R Z (global Z); ROOT supports planar translation and scale. Use the camera view (Numpad 0) for playback. The material is unlit so the pigment colors remain independent of stage lighting.

- ROOT: translation, squash and stretch, whole-character rotation.
- BRIM.center: tilt the brim independently.
- BRIM.L / BRIM.R: asymmetric gestures, droop, perk, recoil.
- CROWN.lean: body language.
- CURL: hook / head gesture.
- TIP: independent final tip flick.
- Four hidden follow bones counter-bend automatically in response to their parent and add phase-offset idle motion. Enable the second bone collection to inspect them.

Select ROOT and look in Bone Properties > Custom Properties (or the viewport Item tab if available). Elasticity controls counter-bend strength, Idle controls procedural flutter, Tempo controls its speed. Set Idle to zero for a completely stationary pose. The response is analytical and deterministic, not a physical spring simulation: no true inertia, collisions, or history dependence. The demo adds authored anticipation and recovery.

## Demo and starting fresh
Press Space for the 96-frame acting demo. The demo action is retained with a fake user. To start your own animation, unlink the demo action in the Action Editor (do not delete all animation data; that would also delete the follow drivers), select all visible pose bones and clear transforms with Alt-G, Alt-R, Alt-S. Create a new action. The demo is not a mathematically seamless loop when Idle is nonzero; set Idle to zero for a matching first/last pose.

## Artwork
Original photograph, transparent full cutout, and four full-canvas transparent layers (brim, crown, curl, tip). All layers share UV registration and identical normalized skin weights across their overlapping edges. The extracted source is approximate; the dark painted edge retains some original dark backing pixels. No invented hidden artwork; extreme folds may show overlap or stretching.

## Verification
PNG extraction and Python syntax verified. Blender is not installed in the authoring environment; the builder has not been executed in Blender, and a native .blend is not included. If Blender reports an error, retain the traceback for troubleshooting.
