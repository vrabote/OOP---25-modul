#!/usr/bin/env python3
import os, sys
from PIL import Image
# import render
import render

os.makedirs("out/test", exist_ok=True)
sources = {
    "painting": render.enhance_painting(Image.open(os.path.join(render.HERE, "painting.jpg")).convert("RGB")),
    "interior1": render.enhance_interior(Image.open(os.path.join(render.HERE, "interior1.jpg")).convert("RGB")),
    "interior2": render.enhance_interior(Image.open(os.path.join(render.HERE, "interior2.jpg")).convert("RGB")),
}
vign_cache = render.build_vignette_cache()
grain = render.make_grain()

starts = []
acc = 0.0
for s in render.SCENES:
    starts.append(acc)
    acc += s["dur"]

tests = [
    (0, 1.5, "s1_hook"),
    (1, 2.2, "s2_cheeks"),
    (2, 2.5, "s3_speed"),
    (3, 2.5, "s4_int1"),
    (4, 2.5, "s5_int2"),
    (5, 1.5, "s6_ornot"),
    (6, 1.8, "s7_winter"),
    (7, 2.8, "s8_ending"),
]

for idx, local, name in tests:
    scene = render.SCENES[idx]
    t = starts[idx] + local
    frame = render.render_scene_frame(sources, scene, local, t)
    frame.alpha_composite(render.get_vignette(vign_cache, scene.get("vig", 0.75)))
    frame.alpha_composite(grain)
    frame = render.composite_text(frame, idx, local)
    # global fade not needed
    path = f"out/test/{name}.jpg"
    frame.convert("RGB").save(path, quality=92)
    print("saved", path)
