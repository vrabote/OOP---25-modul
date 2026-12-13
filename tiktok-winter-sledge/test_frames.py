import sys
from PIL import Image
import render as R

src = R.load_source(); bg = R.build_backdrop(src); card, shadow = R.build_card(src)
vig, scan, grains = R.build_overlays()
starts=[]; acc=0
for s in R.SCENES: starts.append(acc); acc+=s["dur"]
total=acc

def frame_at(t, name):
    idx=0
    for i,st in enumerate(starts):
        if t>=st: idx=i
    local=t-starts[idx]
    fr = R.SCENES[idx]["fn"](src,bg,card,shadow,local,R.SCENES[idx]["dur"])
    TR=0.42
    if idx>0 and local<TR:
        prev=R.SCENES[idx-1]
        pi=prev["fn"](src,bg,card,shadow,prev["dur"]+local,prev["dur"])
        fr=Image.blend(pi,fr,R.smoothstep(local/TR))
    fr = R.draw_snow(fr, t, wind=0.8)
    fr.alpha_composite(vig); fr.alpha_composite(scan)
    fr = R.composite_text(fr, idx, local)
    fr.convert("RGB").save(f"/tmp/tf_{name}.jpg", quality=88)

for t,name in [(2.5,"s1top"),(7.5,"s1bot"),(12.0,"s2top"),(15.5,"s2bot"),(21.5,"s3mid"),(31.0,"s4card"),(38.5,"s5"),(41.5,"s5end")]:
    frame_at(t,name)
print("total",total,"ok")
