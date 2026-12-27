"""Generate README screenshots from real synthetic UI + vision verification overlay."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import ImageDraw
from forwardforge.vision import synth_ui, detect_elements
out = pathlib.Path(__file__).resolve().parents[1]/"screenshots"; out.mkdir(exist_ok=True)
img,_ = synth_ui(seed=5); img.save(out/"ui_before.png")
els = detect_elements(img); d = ImageDraw.Draw(img)
for name,box in els.items():
    if box: d.rectangle(box, outline=(231,84,128), width=4); d.text((box[0]+6,max(0,box[1]-16)),name,fill=(194,24,91))
img.save(out/"vision_detection.png")
broken,_ = synth_ui(seed=6, missing_button=True, banner=True); broken.save(out/"ui_broken_banner.png")
print("saved", sorted(p.name for p in out.glob("*.png")))
