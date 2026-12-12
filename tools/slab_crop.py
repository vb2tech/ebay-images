#!/usr/bin/env python3
"""Trim slab photos close to the slab's plastic edge without cutting any of the slab, label or card.

Proven on the 26 WNBA card photos, 2026-12-12 (carbon-fibre background). Automatic edge detection failed on that
background (threshold, texture and Hough attempts all mis-boxed), so the method is: measure each edge by eye on
zoomed sheets, crop with a margin, then check every edge strip before saving. Run from the repo root with python3 -I.

  1. grid    photos...                      --out <dir>   coarse gridded sheets (3 photos per sheet, 100 px grid)
                                                          -> write rough edges into est.json (see FORMAT)
  2. bands   --edges est.json               --out <dir>   one sheet per 2 photos: each side's band +-110 px around the
                                                          estimate, full resolution across the edge, squeezed along
                                                          it, ruled every 10 px. Read the OUTERMOST rim point of each
                                                          side (a tilted slab's corner sticks out furthest)
                                                          -> write measured edges into edges.json
  3. strips  --edges edges.json [--pad 30 --bottom-extra 15] --out <dir>
                                                          edge-strip sheets (outer 60 px of each side) for the crop
                                                          those settings would make. Carbon must show beyond the rim
                                                          on every side; at the ends of left/right strips the bottom
                                                          rim crossing the corner is normal. Where a rim touches,
                                                          add to that side ("extra") in edges.json and run again.
  4. apply   --edges edges.json [--pad 30 --bottom-extra 15] --backup <dir>
                                                          crops each photo IN PLACE (same file name, so photo URLs
                                                          stay valid), quality 95, keeps EXIF. Originals are copied
                                                          to --backup first and are also in git history. Always
                                                          crops from the backup if one exists, so re-running with
                                                          new numbers never compounds crops.
  5. labels  photos...                      --out <dir>   label close-ups of the cropped photos for the re-read the
                                                          photo-label gate requires (photo_check.py record).

FORMAT of est.json / edges.json (pixels of the ORIGINAL photo):
  {"photos/.../PSA-123-1.jpg": {"top": 145, "bottom": 1858, "left": 206, "right": 1275,
                                "extra": {"bottom": 25}}, ...}
"extra" is optional per-side padding added on top of --pad (and --bottom-extra for the bottom).

Lessons from 2026-12-12: eyeball readings ran 10-20 px tight, worst on slab bottoms (thicker base) and on tilted
slabs, so a 12 px margin clipped rims; 30 px all round + 15 px more at the bottom (+25 more on thick PSA bases)
cleared every edge and still left only ~20-60 px of background.
"""
import argparse, json, os, shutil, sys

import cv2
import numpy as np

W_WHITE = (255, 255, 255)


def load(path):
    return cv2.imread(path)


def boxes_for(edges, pad, bottom_extra, size_of):
    out = {}
    for p, e in edges.items():
        h, w = size_of(p)
        x = e.get("extra", {})
        out[p] = [max(0, e["left"] - pad - x.get("left", 0)),
                  max(0, e["top"] - pad - x.get("top", 0)),
                  min(w, e["right"] + pad + x.get("right", 0)),
                  min(h, e["bottom"] + pad + bottom_extra + x.get("bottom", 0))]
    return out


def source_of(p, backup):
    b = os.path.join(backup, p) if backup else None
    return b if b and os.path.exists(b) else p


def cmd_grid(a):
    os.makedirs(a.out, exist_ok=True)
    s = 0.4
    tiles = []
    for n, f in enumerate(a.photos):
        im = cv2.resize(load(f), None, fx=s, fy=s)
        h, w = im.shape[:2]
        for x in range(0, int(w / s) + 1, 100):
            cv2.line(im, (int(x * s), 0), (int(x * s), h), (0, 255, 255) if x % 500 == 0 else (0, 180, 0), 1)
            if x % 200 == 0:
                cv2.putText(im, str(x), (int(x * s) + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
        for y in range(0, int(h / s) + 1, 100):
            cv2.line(im, (0, int(y * s)), (w, int(y * s)), (0, 255, 255) if y % 500 == 0 else (0, 180, 0), 1)
            if y % 200 == 0:
                cv2.putText(im, str(y), (2, int(y * s) - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
        cv2.putText(im, f"#{n} {os.path.basename(f)}", (10, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        tiles.append(im)
    for k in range(0, len(tiles), 3):
        t = tiles[k:k + 3]
        hh = max(x.shape[0] for x in t)
        t = [cv2.copyMakeBorder(x, 0, hh - x.shape[0], 0, 6, cv2.BORDER_CONSTANT, value=W_WHITE) for x in t]
        cv2.imwrite(os.path.join(a.out, f"grid_{k // 3:02d}.jpg"), np.hstack(t), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"{len(tiles)} photos -> {a.out}/grid_*.jpg; write rough edges to est.json")


def _band(im, side, est, R=110):
    H, W = im.shape[:2]
    if side in ("top", "bottom"):
        a0, b0 = max(0, est - R), min(H, est + R)
        s = cv2.resize(im[a0:b0, :], (W // 4, b0 - a0))
    else:
        a0, b0 = max(0, est - R), min(W, est + R)
        s = cv2.rotate(cv2.resize(im[:, a0:b0], (b0 - a0, H // 4)), cv2.ROTATE_90_CLOCKWISE)
    lab = np.full((s.shape[0], 70, 3), 255, np.uint8)
    for v in range(a0 - a0 % 10 + 10, b0, 10):
        yy = v - a0
        cv2.line(s, (0, yy), (s.shape[1], yy), (0, 0, 255) if v % 50 == 0 else (0, 160, 0), 1)
        if v % 20 == 0:
            cv2.putText(lab, str(v), (2, yy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 0), 1)
    return np.hstack([lab, s])


def cmd_bands(a):
    os.makedirs(a.out, exist_ok=True)
    est = json.load(open(a.edges))
    blocks = []
    for n, (p, e) in enumerate(est.items()):
        im = load(source_of(p, a.backup))
        parts = []
        for side in ("top", "bottom", "left", "right"):
            b = _band(im, side, e[side])
            t = np.full((26, b.shape[1], 3), 255, np.uint8)
            cv2.putText(t, f"#{n} {side}", (4, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            parts.append(np.vstack([t, b]))
        h = max(x.shape[0] for x in parts)
        parts = [cv2.copyMakeBorder(x, 0, h - x.shape[0], 0, 12, cv2.BORDER_CONSTANT, value=W_WHITE) for x in parts]
        blocks.append(np.hstack(parts))
    for k in range(0, len(blocks), 2):
        bl = blocks[k:k + 2]
        w = max(b.shape[1] for b in bl)
        bl = [cv2.copyMakeBorder(b, 0, 14, 0, w - b.shape[1], cv2.BORDER_CONSTANT, value=W_WHITE) for b in bl]
        cv2.imwrite(os.path.join(a.out, f"band_{k // 2:02d}.jpg"), np.vstack(bl), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{len(blocks)} photos -> {a.out}/band_*.jpg. Rows are ruled every 10 px (red every 50) and labelled with "
          "original-pixel values; for left/right bands the value runs down the sheet. Record the outermost rim point.")


def cmd_strips(a):
    os.makedirs(a.out, exist_ok=True)
    edges = json.load(open(a.edges))
    imgs = {p: load(source_of(p, a.backup)) for p in edges}
    B = boxes_for(edges, a.pad, a.bottom_extra, lambda p: imgs[p].shape[:2])
    json.dump(B, open(os.path.join(a.out, "boxes.json"), "w"), indent=1)
    names = list(edges)
    for side in ("top", "bottom", "left", "right"):
        rows = []
        for n, p in enumerate(names):
            x0, y0, x1, y1 = B[p]
            c = imgs[p][y0:y1, x0:x1]
            s = {"top": c[:60], "bottom": c[-60:],
                 "left": cv2.rotate(c[:, :60], cv2.ROTATE_90_CLOCKWISE),
                 "right": cv2.rotate(c[:, -60:], cv2.ROTATE_90_COUNTERCLOCKWISE)}[side]
            s = cv2.resize(s, (560, 60))
            s = np.hstack([np.full((60, 60, 3), 255, np.uint8), s])
            cv2.putText(s, f"#{n}", (4, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            rows.append(s)
        half = (len(rows) + 1) // 2
        left, right = rows[:half], rows[half:] + [np.full_like(rows[0], 255)] * (half - len(rows[half:]))
        g = np.hstack([np.vstack(left), np.full((half * 60, 10, 3), 255, np.uint8), np.vstack(right)])
        cv2.imwrite(os.path.join(a.out, f"strip_{side}.jpg"), g, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"{len(names)} photos -> {a.out}/strip_*.jpg. Outer crop edge: top of top/left/right strips, BOTTOM of the "
          "bottom strip. Carbon must show beyond the rim everywhere.")


def cmd_apply(a):
    from PIL import Image
    edges = json.load(open(a.edges))
    sizes = {}
    for p in edges:
        b = os.path.join(a.backup, p)
        if not os.path.exists(b):
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copy2(p, b)
        with Image.open(b) as im:
            sizes[p] = (im.size[1], im.size[0])
    B = boxes_for(edges, a.pad, a.bottom_extra, lambda p: sizes[p])
    for p, box in B.items():
        im = Image.open(os.path.join(a.backup, p))
        kw = {"quality": 95, "subsampling": 0}
        if im.info.get("exif"):
            kw["exif"] = im.info["exif"]
        im.crop(tuple(box)).save(p, "JPEG", **kw)
        print(f"{p}: {sizes[p][1]}x{sizes[p][0]} -> {box[2] - box[0]}x{box[3] - box[1]}")
    print(f"{len(B)} cropped in place; originals in {a.backup}. Re-read labels (photo_check.py) before any upload.")


def cmd_labels(a):
    os.makedirs(a.out, exist_ok=True)
    rows = []
    for n, f in enumerate(a.photos):
        im = load(f)
        h, w = im.shape[:2]
        lab = cv2.resize(im[:int(h * 0.26)], (700, int(h * 0.26 * 700 / w)))
        cv2.putText(lab, f"#{n} {os.path.basename(f)}", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        rows.append(lab)
    hh = max(r.shape[0] for r in rows)
    rows = [cv2.copyMakeBorder(r, 0, hh - r.shape[0] + 4, 0, 4, cv2.BORDER_CONSTANT, value=W_WHITE) for r in rows]
    for k in range(0, len(rows), 8):
        R = rows[k:k + 8] + [np.full_like(rows[0], 255)] * (8 - len(rows[k:k + 8]))
        cv2.imwrite(os.path.join(a.out, f"labels_{k // 8:02d}.jpg"),
                    np.vstack([np.hstack(R[j:j + 2]) for j in range(0, 8, 2)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{len(rows)} label close-ups -> {a.out}/labels_*.jpg")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grid"); g.add_argument("photos", nargs="+"); g.add_argument("--out", required=True)
    for name in ("bands", "strips"):
        s = sub.add_parser(name); s.add_argument("--edges", required=True); s.add_argument("--out", required=True)
        s.add_argument("--backup", default="", help="read originals from here when present")
        if name == "strips":
            s.add_argument("--pad", type=int, default=30); s.add_argument("--bottom-extra", type=int, default=15)
    p = sub.add_parser("apply"); p.add_argument("--edges", required=True); p.add_argument("--backup", required=True)
    p.add_argument("--pad", type=int, default=30); p.add_argument("--bottom-extra", type=int, default=15)
    l = sub.add_parser("labels"); l.add_argument("photos", nargs="+"); l.add_argument("--out", required=True)
    a = ap.parse_args()
    {"grid": cmd_grid, "bands": cmd_bands, "strips": cmd_strips, "apply": cmd_apply, "labels": cmd_labels}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
