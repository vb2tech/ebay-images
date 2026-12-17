"""Lighten a trimmed slab photo and even out soft shadows, without changing its colours.

Usage (repo root):
  python3 -I tools/slab_enhance.py [--strength 0.8] [--backup DIR] photos/<Set>/<item>/*.jpg

Rewrites each file in place under the same name (listing URLs depend on the path). With --backup, the
unenhanced file is copied there first, and every later run starts from that copy, so re-running with new
settings never compounds.

How it works (2026-12-16, first used on the 19-slab WNBA lot):
  1. Shadow evening, on the lightness channel only (LAB L), so hues stay true:
     the "upper envelope" of lightness (max-filter over ~1/8 of the frame, then a wide blur) traces how
     much light reached each region. Where a shadow dims the envelope, that region is lifted toward the
     bright regions' level. Dark card art next to bright areas is left alone, because the envelope there
     is set by its bright neighbours, not by the art itself. Lift is capped (max 2.2x) and blended by
     --strength so the slab keeps a natural falloff.
  2. Brightening: white point from the centre of the frame, one gain for all channels and a gentle
     midtone lift (same method as tools/brighten_photos.py, used on 110 comic photos in Nov 2026).
"""
import argparse, os, shutil
import cv2
import numpy as np


def even_shadows(bgr, strength=0.8, max_lift=2.2):
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0]
    h, w = L.shape
    sc = 4
    small = cv2.resize(L, (w // sc, h // sc), interpolation=cv2.INTER_AREA)
    k = max(15, (min(small.shape) // 8) | 1)
    env = cv2.dilate(small, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    env = cv2.GaussianBlur(env.astype(np.float32), (0, 0), k * 0.6)
    ref = np.percentile(env, 90)
    gain = np.clip(ref / np.maximum(env, 1.0), 1.0, max_lift) ** strength
    gain = cv2.resize(gain, (w, h), interpolation=cv2.INTER_CUBIC)
    lab[:, :, 0] = np.clip(L.astype(np.float32) * gain, 0, 255).astype(np.uint8)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR), float(gain.max())


def brighten(bgr, target=248, pct=99.5, max_gain=2.6, gamma=0.85):
    h, w = bgr.shape[:2]
    c = cv2.cvtColor(bgr[int(h * .15):int(h * .85), int(w * .2):int(w * .8)], cv2.COLOR_BGR2GRAY)
    wp = float(np.percentile(c, pct))
    gain = min(max_gain, max(1.0, target / max(wp, 1.0)))
    lut = np.array([min(255, round(255 * (min(255, i * gain) / 255) ** gamma)) for i in range(256)], np.uint8)
    return cv2.LUT(bgr, lut), wp, gain


def enhance(src, dst, strength=0.8):
    bgr = cv2.imread(src, cv2.IMREAD_COLOR)
    if strength > 0:
        bgr, lift = even_shadows(bgr, strength)
    else:
        lift = 1.0
    bgr, wp, gain = brighten(bgr)
    cv2.imwrite(dst, bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return lift, wp, gain


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--strength", type=float, default=0.8, help="shadow evening, 0 (off) to 1")
    ap.add_argument("--backup", help="keep unenhanced copies here; later runs start from them")
    a = ap.parse_args()
    for p in a.photos:
        src = p
        if a.backup:
            b = os.path.join(a.backup, p)
            if not os.path.exists(b):
                os.makedirs(os.path.dirname(b), exist_ok=True)
                shutil.copy2(p, b)
            src = b
        tmp = p + ".tmp.jpg"
        lift, wp, g = enhance(src, tmp, a.strength)
        os.replace(tmp, p)
        print(f"shadow lift max {lift:.2f}  white point {wp:5.1f}  gain {g:.2f}  {p}")


if __name__ == "__main__":
    main()
