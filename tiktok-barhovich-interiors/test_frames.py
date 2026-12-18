import os
import render as R

HERE = os.path.dirname(os.path.abspath(__file__))
src1 = R.load_interior(os.path.join(HERE, "interior1.jpg"), warm=0.02)
src2 = R.load_interior(os.path.join(HERE, "interior2.jpg"), warm=0.0)
vig, grain = R.build_overlays()

def frame_at(t, name):
    cur, idx, local = R.get_frame(src1, src2, t)
    fr = R.draw_dust(cur, t)
    fr.alpha_composite(grain)
    if idx < 2:
        fr.alpha_composite(vig)
    fr = R.composite_text(fr, idx, local)
    fr.convert("RGB").save(f"/tmp/tf_{name}.jpg", quality=88)
    print(name, "t=", t, "idx=", idx)

for t, name in [(1.5, "s1_hook"), (6.5, "s1_mid"), (11.5, "s1_zoom"), (15.5, "s1_end"),
                (17.5, "s2_start"), (21.0, "s2_mid"), (25.5, "s2_end"), (30.5, "ending")]:
    frame_at(t, name)
print("ok")
