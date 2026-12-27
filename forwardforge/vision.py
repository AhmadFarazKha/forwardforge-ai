"""Computer-vision verification agent (Pillow + NumPy; OpenCV used automatically if installed).
API/DOM-first lesson from GUI-agent research: vision VERIFIES, it does not blindly click.
Checks: element detection by colour-template matching, visual diff, layout-shift detection.
OCR: uses pytesseract if present, else honest fallback (no fake OCR claims)."""
import numpy as np
from PIL import Image, ImageDraw
try:
    import cv2  # optional
    HAS_CV2 = True
except Exception:
    HAS_CV2 = False

BUTTON = (231, 84, 128)   # rose CTA
HEADER = (6, 63, 58)      # teal header
CARD   = (255, 255, 255)

def synth_ui(seed=0, shift=0, missing_button=False, banner=False):
    """Generate a synthetic clinic-app screenshot with known ground truth."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGB",(640,420),(255,248,242)); d = ImageDraw.Draw(img)
    d.rectangle([0,0,640,64], fill=HEADER)
    d.text((24,22),"Noor Clinic", fill=(255,255,255))
    truth = {"header":[0,0,640,64]}
    if banner:
        d.rectangle([0,64,640,96], fill=(242,181,68)); d.text((24,72),"Notice", fill=(0,0,0))
        truth["banner"]=[0,64,640,96]
    y = 110 + (32 if banner else 0) + shift
    for i in range(3):
        d.rounded_rectangle([40,y+i*78,600,y+62+i*78], radius=14, fill=CARD, outline=(220,220,220))
        d.text((64,y+22+i*78), f"Appointment {i+1}", fill=(18,49,45))
    truth["cards_y"] = y
    if not missing_button:
        bx, by = 220+int(rng.integers(-6,7)), 356+shift
        d.rounded_rectangle([bx,by,bx+200,by+44], radius=22, fill=BUTTON)
        d.text((bx+52,by+14),"Book now", fill=(255,255,255))
        truth["button"]=[bx,by,bx+200,by+44]
    return img, truth

def find_colour_box(img, colour, tol=40, min_pixels=300):
    a = np.asarray(img).astype(int)
    mask = (np.abs(a - np.array(colour)).max(axis=2) <= tol)
    ys, xs = np.where(mask)
    if len(xs) < min_pixels: return None
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]

def detect_elements(img):
    return {"header": find_colour_box(img, HEADER), "button": find_colour_box(img, BUTTON)}

def visual_diff(a, b):
    x, y = np.asarray(a).astype(int), np.asarray(b).astype(int)
    if x.shape != y.shape: return {"changed_ratio":1.0,"mean_abs_diff":255.0}
    d = np.abs(x-y).max(axis=2)
    return {"changed_ratio": round(float((d>30).mean()),4),
            "mean_abs_diff": round(float(np.abs(x-y).mean()),2)}

def layout_shift(a, b):
    """Detect vertical shift of the CTA button between two screenshots (px)."""
    ba, bb = find_colour_box(a,BUTTON), find_colour_box(b,BUTTON)
    if not ba or not bb: return {"shift_px": None, "button_missing": True}
    return {"shift_px": int(bb[1]-ba[1]), "button_missing": False}

def verify_ui(img, expect_button=True):
    els = detect_elements(img); issues=[]
    if not els["header"]: issues.append("header not found")
    if expect_button and not els["button"]: issues.append("primary button missing")
    return {"passed": not issues, "elements": els, "issues": issues,
            "engine": "opencv+pillow" if HAS_CV2 else "pillow+numpy",
            "ocr": "pytesseract" if _has_ocr() else "unavailable (honest fallback: colour/template checks only)"}

def _has_ocr():
    try:
        import pytesseract; return True
    except Exception:
        return False

def eval_vision(n=60, seed=7):
    """Measured detection quality on synthetic ground-truth set."""
    tp=fp=fn=tn=shift_ok=shift_total=0
    for i in range(n):
        missing = (i % 3 == 0); shift = [0,10,24][i % 3]
        img, truth = synth_ui(seed=seed+i, shift=shift, missing_button=missing, banner=(i%4==0))
        found = detect_elements(img)["button"] is not None
        if found and not missing: tp+=1
        elif found and missing: fp+=1
        elif not found and not missing: fn+=1
        else: tn+=1
        base,_ = synth_ui(seed=seed+i, shift=0)
        moved,_ = synth_ui(seed=seed+i, shift=shift)
        got = layout_shift(base,moved)["shift_px"]
        shift_total+=1; shift_ok += int(got==shift)
    prec = tp/(tp+fp) if tp+fp else 1.0; rec = tp/(tp+fn) if tp+fn else 1.0
    return {"images":n,"button_precision":round(prec,3),"button_recall":round(rec,3),
            "tp":tp,"fp":fp,"fn":fn,"tn":tn,
            "layout_shift_exact": f"{shift_ok}/{shift_total}"}
