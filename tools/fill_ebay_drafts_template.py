#!/usr/bin/env python3
"""Fill eBay's own drafts template (Seller Hub > Reports > Uploads > drafts template, "eBay-draft-listings-template_US")
with the listings of one of our batch CSVs, without touching the template's header.

Usage (repo root):
  python3 -I tools/fill_ebay_drafts_template.py --template <eBay-draft-listing-template.csv> \
      --source uploads/<batch>/<batch>.csv --out uploads/<new-batch>/<new-batch>_ebay-drafts.csv

- Every line up to and including the column-header line (the one starting "Action(") is copied byte for byte.
- eBay's sample row(s) under the header (e.g. "Test Draft Shoe") are dropped.
- One row per listing in the template's own columns only; nothing is added to the header, so the grader / grade /
  cert descriptors and item specifics are left for the seller to complete in Seller Hub > Listings > Drafts.
- Condition ID is written the way the drafts template wants it: a word (2750 -> LIKE_NEW, which is "Graded" for
  trading cards), as in the comics drafts eBay accepted in Nov 2026.
- Line endings follow the template (CRLF for eBay's download).
"""
import argparse, csv, io, sys

DRAFT_CONDITION = {"1000": "NEW", "1500": "NEW_OTHER", "2750": "LIKE_NEW", "3000": "USED_EXCELLENT",
                   "4000": "USED_VERY_GOOD", "5000": "USED_GOOD", "6000": "USED_ACCEPTABLE"}

# drafts-template column -> our category-template column
FROM = {"Custom label (SKU)": "Custom label (SKU)", "Category ID": "Category ID", "Title": "Title", "UPC": "P:UPC",
        "Price": "Start price", "Quantity": "Quantity", "Item photo URL": "Item photo URL",
        "Condition ID": "Condition ID", "Description": "Description", "Format": "Format"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    raw = open(a.template, "rb").read()
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    lines = raw.split(nl)
    hi = next(i for i, ln in enumerate(lines) if ln.startswith(b"Action(") or ln.startswith(b"*Action("))
    head_bytes = nl.join(lines[: hi + 1]) + nl
    header = next(csv.reader([lines[hi].decode("utf-8")]))

    src = list(csv.reader(open(a.source, encoding="utf-8-sig")))
    si = next(i for i, r in enumerate(src) if r and "Action(" in r[0])
    sh = src[si]
    rows = [dict(zip(sh, r)) for r in src[si + 1:] if r and r[0]]

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator=nl.decode())
    for r in rows:
        out = []
        for col in header:
            if col.startswith("Action("):
                out.append("Draft")
            elif col == "Condition ID":
                code = (r.get("Condition ID") or "").split("-")[0].strip()
                out.append(DRAFT_CONDITION.get(code, code))
            else:
                out.append(r.get(FROM.get(col, col), ""))
        w.writerow(out)
    body = buf.getvalue().encode("utf-8")
    open(a.out, "wb").write(head_bytes + body)
    print(f"{len(rows)} drafts -> {a.out} (header lines 1-{hi + 1} copied unchanged; {len(header)} columns)")


if __name__ == "__main__":
    sys.exit(main())
