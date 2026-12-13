#!/usr/bin/env python3
import os
from PIL import Image
import render

os.makedirs("out/test", exist_ok=True)
sources = {
    "interior1": render.prepare_interior(os.path.join(render.HERE, "interior1.jpg")),
    "interior2": render.prepare_interior(os.path.join(render.HERE, "interior2.jpg")),
}
vigs = render.vignette_cache()
grain = render.make_grain()

starts = []
acc = 0.0
for s in render.SCENES:
    starts.append(acc); acc += s["dur"]

tests = [
    (0, 1.5, "s1_hook"),
    (1, 2.0, "s2_cheeks"),
    (2, 2.2, "s3_speed"),
    (3, 2.0, "s4_beautiful"),
    (4, 2.0, "s5_question"),
    (5, 1.2, "s6_ornot"),
    (6, 1.8, "s7_winter"),
    (7, 2.5, "s8_ending"),
    # also test the "zoomed in to painting" moments
    (0, 3.5, "s1_zoomed_in"),
    (2, 3.8, "s3_zoomed_in"),
]

for idx, local, name in tests:
    scene = render.SCENES[idx]
    t = starts[idx] + local
    frame = render.render_scene_frame(sources, scene, local, t)
    frame.alpha_composite(render.get_vig(vigs, scene.get("vig", 0.75)))
    frame.alpha_composite(grain)
    frame = render.composite_text(frame, idx, local)
    path = f"out/test/{name}.jpg"
    frame.convert("RGB").save(path, quality=92)
    print("saved", path)
