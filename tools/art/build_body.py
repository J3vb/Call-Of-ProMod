"""Export the world-body clips of body_motion.py and the owner's climb of mantle_motion.py. Every outfit shares them.

Run from the repository root: python tools/art/build_body.py
Afterwards run verify_body.py, then import_body.py in the Unreal editor.
"""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import body_motion
import mantle_motion
from build import ART, clear, export, skeleton
from motion import create_actions

if __name__ == "__main__":
    scene = clear()
    rig = skeleton("FieldModern")
    folder = ART / "Characters" / "Animations"
    for kind, source in (("Field", body_motion), ("FieldFP", mantle_motion)):
        for clip, action in create_actions(rig, kind, source).items():
            rig.animation_data.action = action
            scene.frame_end = int(action.frame_range[1])
            scene.frame_set(1)
            export(folder / f"AS_{kind}_{clip}.fbx", [rig], animated=True)
        print(f"{len(source.DURATIONS)} clips exported")
