#!/usr/bin/env python3
"""Build an eBay bulk upload .xlsx from items in the repo, validate it, and mark the items exported.

Usage (from the repo root):
  python3 -I .claude/skills/create-bulk-upload/scripts/build_bulk_upload.py
        [--group comics-259104] [--status priced] [--sku SKU ...] [--batch NAME]
        [--action Draft|Add] [--location "City, ST"] [--dry-run] [--allow-warnings]

Picks items whose listing.json has status 'priced' (approved price, never exported) unless --sku is given.
Writes uploads/<batch>/<batch>.xlsx + validation.md + validation.json + manifest.json.
With action Draft it also writes uploads/<batch>/<batch>_drafts.csv in eBay's drafts layout (first line
'#INFO,Version=0.0.2,Template= eBay-draft-listings-template_US'): eBay's category template rejects Draft
(BAF.Error.5), so the CSV is the file to upload; the .xlsx stays as the validated source of the same rows.
Only when the strict validation passes (no errors) are the items marked 'exported' (skip with --dry-run).
Exit code: 0 ok, 1 validation failed, 3 nothing to build.
"""
import argparse, html, json, os, re, shutil, subprocess, sys, tempfile, zipfile, io

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools"))
import ebaylib as L  # noqa: E402
from python_calamine import CalamineWorkbook  # noqa: E402

VALIDATOR = os.path.join(L.ROOT, ".claude/skills/bulk-upload-validator/scripts/validate.py")


def col_letter(i):
    s, i = "", i + 1
    while i:
        i, r = divmod(i - 1, 26); s = chr(65 + r) + s
    return s


DRAFT_INFO = [
    "#INFO,Version=0.0.2,Template= eBay-draft-listings-template_US",
    "#INFO Action and Category ID are required fields. Set Action to Draft.",
    "#INFO After the upload, finish the drafts at https://www.ebay.com/sh/lst/drafts",
]
DRAFT_ACTION = "Action(SiteID=US|Country=US|Currency=USD|Version=1193|CC=UTF-8)"
# eBay's drafts file wants the condition as a word, not the numeric Condition ID.
DRAFT_CONDITION = {"1000": "NEW", "1500": "NEW_OTHER", "2750": "LIKE_NEW", "3000": "USED_EXCELLENT",
                   "4000": "USED_VERY_GOOD", "5000": "USED_GOOD", "6000": "USED_ACCEPTABLE"}


def write_drafts_csv(path, rows, cols):
    """rows: the same dicts that fill the .xlsx; cols: the C: item-specific columns in use."""
    import csv
    base = ["Custom label (SKU)", "Category ID", "Title", "Price", "Quantity", "Item photo URL", "Condition ID",
            "Description", "Format", "Duration", "Best Offer Enabled", "Location",
            "Shipping profile name", "Return profile name", "Payment profile name"]
    used = [c for c in base + cols if any(_plain(r.get(_src(c))) not in ("", None) for r in rows)]
    with open(path, "w", newline="", encoding="utf-8") as f:
        for line in DRAFT_INFO:
            f.write(line + "\r\n")
        w = csv.writer(f)
        w.writerow([DRAFT_ACTION] + used)
        for r in rows:
            out = []
            for c in used:
                v = _plain(r.get(_src(c)))
                if c == "Condition ID":
                    v = DRAFT_CONDITION.get(str(v).split("-")[0], v)
                out.append("" if v is None else v)
            w.writerow(["Draft"] + out)



def write_listing_csv(xlsx_path, csv_path, action=None):
    """Plain-CSV copy of a filled category template, in the exact layout of the comics file eBay accepted
    (eBay-listing-upload-102-comics-17.99-shipping-2026-10-31.csv, uploaded as drafts):
    the template's header is line 1 (no #INFO rows above it), one row per listing, every value plain text,
    Condition ID as the bare number (2750, not 2750-Graded), LF line endings. action overrides the Action
    column (e.g. "Draft"); Drafts carry no Schedule Time."""
    import csv
    from python_calamine import CalamineWorkbook
    L = CalamineWorkbook.from_path(xlsx_path).get_sheet_by_name("Listings").to_python(skip_empty_area=False)
    hdr_i = next(i for i, r in enumerate(L) if r and "Action(" in str(r[0]))
    width = max(j for j, c in enumerate(L[hdr_i]) if c not in ("", None)) + 1

    def txt(v):
        if v is None:
            return ""
        if isinstance(v, float):
            return str(int(v)) if v.is_integer() else f"{v:.2f}".rstrip("0").rstrip(".")
        return str(v)

    def trim(r):
        r = [txt(c) for c in r]
        while r and r[-1] == "":
            r.pop()
        return r

    head = [txt(c) for c in L[hdr_i][:width]]
    cond = next((j for j, h in enumerate(head) if h == "Condition ID"), None)
    sched = next((j for j, h in enumerate(head) if h == "Schedule Time"), None)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        for r in L[hdr_i + 1:]:
            if r and r[0] not in ("", None):
                row = [txt(c) for c in r[:width]]
                if action:
                    row[0] = action
                if cond is not None and row[cond]:
                    row[cond] = row[cond].split("-")[0].strip()
                if sched is not None and action == "Draft":
                    row[sched] = ""
                w.writerow(row)
    return csv_path

def _src(c):
    return "Start price" if c == "Price" else c


def _plain(v):
    return v[0] if isinstance(v, tuple) else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group")
    ap.add_argument("--status", default="priced")
    ap.add_argument("--sku", nargs="*")
    ap.add_argument("--batch")
    ap.add_argument("--action")
    ap.add_argument("--location")
    ap.add_argument("--schedule", help="start the listings later, for review in Seller Hub > Listings > Scheduled: "
                    "'+7d' (7 days out, 00:00 GMT = 7 pm Eastern the evening before) or 'YYYY-MM-DD HH:MM:SS' in GMT; max 3 weeks")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--allow-warnings", action="store_true", help="kept for clarity; warnings never block")
    a = ap.parse_args()

    G = L.group(a.group)
    D = G["defaults_data"]
    items = L.load_items(sku=a.sku) if a.sku else L.load_items(status=a.status)
    items = [d for d in items if d.get("template", G["name"]) == G["name"]]
    if not items:
        print(f"Nothing to build: no items with status '{a.status}' in group {G['name']}.")
        sys.exit(3)
    missing_price = [d["sku"] for d in items if not (d.get("pricing") or {}).get("final")]
    if missing_price:
        print("These items have no approved price (pricing.final); run the pricing-proposal skill first:\n  " + "\n  ".join(missing_price))
        sys.exit(1)

    batch = a.batch or f"{L.today()}_{G['name']}_{len(items)}"
    outdir = os.path.join(L.ROOT, "uploads", batch)
    os.makedirs(outdir, exist_ok=True)
    out_xlsx = os.path.join(outdir, f"{batch}.xlsx")

    # ---- lookups from the template
    wb = CalamineWorkbook.from_path(G["template_path"])
    hdr = [str(h) for h in wb.get_sheet_by_name("Listings").to_python(skip_empty_area=False)[3]]
    hdr = [h for h in hdr if h]
    pol = [r for r in wb.get_sheet_by_name("BusinessPolicy").to_python()[1:]]
    asp = {}
    for r in wb.get_sheet_by_name("Aspects").to_python(skip_empty_area=False):
        # a template can cover several categories: keep only this group's category
        if len(r) > 5 and str(r[1]).startswith("C:") and str(r[0]) == str(D["category_id"]):
            asp[str(r[1])] = [str(v) for v in r[5:] if v not in ("", None)]
    cds = {}  # condition descriptors (trading cards): "Grade - (ID: 27502)" -> ["10 - (ID: 275020)", ...]
    if "ConditionDescriptors" in wb.sheet_names:
        for r in wb.get_sheet_by_name("ConditionDescriptors").to_python(skip_empty_area=False)[1:]:
            if len(r) > 2 and str(r[0]) == str(D["category_id"]):
                cds[str(r[2])] = list(dict.fromkeys(str(v) for v in r[7:] if v not in ("", None)))

    def pick(field, v):
        for x in asp.get(field, []):
            if x.lower() == str(v).lower():
                return x
        return None

    ship = next((r[0] for r in pol if r[0] and r[0] == D["shipping"].get("profile_exact")), "") \
        or next((r[0] for r in pol if r[0] and D["shipping"]["profile_contains"] in r[0]), "")
    ret = next((r[1] for r in pol if r[1] and r[1].startswith(D["return_profile_startswith"])), "")
    pay = next((r[2] for r in pol if r[2] and D["payment_profile_contains"] in r[2]), "")
    action = a.action or D["action"]
    location = a.location if a.location is not None else D.get("location", "")
    schedule = ""
    if a.schedule:
        import datetime as _dt
        m = re.fullmatch(r"\+(\d+)d", a.schedule.strip())
        if m:
            day = _dt.datetime.now(_dt.timezone.utc).date() + _dt.timedelta(days=int(m.group(1)))
            when = _dt.datetime.combine(day, _dt.time(0, 0))
        else:
            when = _dt.datetime.strptime(a.schedule.strip(), "%Y-%m-%d %H:%M:%S")
        now = _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None)
        if not (now < when <= now + _dt.timedelta(days=21)):
            sys.exit(f"--schedule {when} GMT must be in the future and within 3 weeks.")
        if action != "Add":
            sys.exit("--schedule only works with Add (scheduled listings).")
        schedule = when.strftime("%Y-%m-%d %H:%M:%S")

    ext_cols = []
    if D.get("include_extension_aspects"):
        ext_cols = [k for k, r in G["rules_data"]["fields"].items() if r.get("tier") == "extension"]
    header = hdr + [c for c in ext_cols if c not in hdr]
    COL = {h: col_letter(i) for i, h in enumerate(header)}
    key = {h: ("Action" if "Action(" in h else h) for h in header}

    def grade_txt(g):
        g = str(g)
        g = "10" if g in ("10", "10.0") else g
        return next((x for x in asp["C:Grade"] if x.split(" ")[0] == g), g)

    def condition(g):
        g = float(g)
        return next(c for lo, c in D["condition_from_grade"] if g >= lo)

    def people(*names):
        out = []
        for n in names:
            for p in re.split(r"\s*(?:&|,| and )\s*", n or ""):
                p = p.strip()
                if p and p not in out:
                    out.append(p)
        return "|".join(out)

    def descriptor(name, text):
        """'Grade - (ID: 27502)', '10' -> '10 - (ID: 275020)' (the template's dropdown text)."""
        for x in cds.get(name, []):
            if x.split(" - (ID:")[0].strip().lower() == str(text).strip().lower():
                return x
        return ""

    def card_row(d):
        it = d["item"]
        g = str(it["grade"]); g = "10" if g in ("10", "10.0") else g
        teams = it.get("team") or []
        teams = [teams] if isinstance(teams, str) else teams
        feats = list(it.get("features") or [])
        hdr_k = lambda pre: next((h for h in hdr if h.startswith(pre)), pre)
        return {
            "Action": action, "Custom label (SKU)": d["sku"], "Category name": D["category_name"],
            "Category ID": D["category_id"], "Title": L.build_title(d),
            "Start price": (L.money(d["pricing"]["final"]), True), "Quantity": (int(d.get("quantity") or D["quantity"]), True),
            "Item photo URL": "|".join(L.photos_of(d)),
            **({"Condition ID": D.get("condition_raw", "4000-Ungraded"),
                hdr_k("CD:Card Condition"): descriptor("Card Condition - (ID: 40001)",
                                                       it.get("card_condition") or D.get("raw_card_condition", "Near mint or better"))}
               if L.is_raw(it) else
               {"Condition ID": D["condition_graded"],
                hdr_k("CD:Professional Grader"): descriptor("Professional Grader - (ID: 27501)",
                                                            D["grader_descriptor"].get(it["grader"], it["grader"])),
                hdr_k("CD:Grade"): descriptor("Grade - (ID: 27502)", g),
                hdr_k("CDA:Certification Number"): it.get("cert", "")}),
            "Description": d.get("listing", {}).get("description") or L.build_description(d, D["description_footer"]),
            "Format": D["format"], "Duration": D["duration"], "Best Offer Enabled": (D["best_offer_enabled"], True),
            **({"Minimum Best Offer Price": (L.money(d["pricing"]["floor"]), True)} if d["pricing"].get("floor") else {}),
            **({"Best Offer Auto Accept Price": (L.money(d["pricing"]["auto_accept"]), True)} if d["pricing"].get("auto_accept") else {}),
            "Location": location, "Shipping profile name": ship, "Return profile name": ret, "Payment profile name": pay,
            "C:Sport": it.get("sport", ""), "C:Player/Athlete": it.get("player", ""), "C:Season": str(it.get("season", "")),
            "C:Manufacturer": it.get("manufacturer", ""), "C:Parallel/Variety": it.get("parallel") or "[Base]",
            "C:Features": "|".join(feats), "C:Set": it.get("set") or it.get("series", ""), "C:Team": "|".join(teams),
            "C:League": D["league_names"].get(it.get("league"), it.get("league", "")),
            "C:Autographed": "Yes" if it.get("autographed") else "No",
            "C:Card Name": it.get("card_name") or it.get("player", ""), "C:Card Number": str(it.get("issue", "")),
            "C:Type": D.get("type", "Sports Trading Card"),
        }

    rows, manifest = [], []
    for d in items:
        it = d["item"]
        if D.get("kind") == "trading_cards":
            v = card_row(d)
            if not ship:
                fb = D["shipping"]["fallback_legacy"]
                v.update({"Shipping profile name": "", "Shipping service 1 option": fb["service"],
                          "Shipping service 1 cost": (L.money(fb["cost"]), True),
                          "Shipping service 1 priority": (fb["priority"], True), "Max dispatch time": (fb["max_dispatch"], True)})
            if not ret:   # template lists no return policy: say it on the listing instead
                v.update({"Return profile name": "", "Returns accepted option": D.get("returns_legacy", "ReturnsNotAccepted")})
            if schedule:
                v["Schedule Time"] = schedule
            rows.append(v)
            manifest.append({"sku": d["sku"], "title": v["Title"], "price": d["pricing"]["final"], "folder": d["_folder"]})
            continue
        fmt = it.get("format", "Single Issue")
        tpb = fmt == "Trade Paperback"
        series = D["series_aliases"].get(it["series"]) or pick("C:Series Title", it["series"]) \
            or pick("C:Series Title", re.sub(r"^The ", "", it["series"])) or it["series"]
        chars = it.get("characters") or []
        v = {
            "Action": action, "Custom label (SKU)": d["sku"], "Category name": D["category_name"],
            "Category ID": D["category_id"], "Title": L.build_title(d),
            "Start price": (L.money(d["pricing"]["final"]), True), "Quantity": (D["quantity"], True),
            "Item photo URL": "|".join(L.photos_of(d)),
            "Condition ID": condition(it["grade"]),
            "Description": d.get("listing", {}).get("description") or L.build_description(d, D["description_footer"]),
            "Format": D["format"], "Duration": D["duration"], "Best Offer Enabled": (D["best_offer_enabled"], True),
            "Location": location,
            "Shipping profile name": ship, "Return profile name": ret, "Payment profile name": pay,
            "C:Series Title": series, "C:Character": "|".join(chars) if isinstance(chars, list) else chars,
            "C:Genre": it.get("genre") or D["genre"],
            "C:Artist/Writer": people(it.get("writer"), it.get("artist"), it.get("cover_artist")),
            "C:Publisher": D["publisher_names"].get(it.get("publisher"), it.get("publisher", "")),
            "C:Superhero Team": it.get("team") or D["team_series"].get(it["series"], ""),
            "C:Publication Year": str(it.get("year", "")),
            "C:Format": "Trade Paperback" if tpb else "Single Issue",
            "C:Era": it.get("era", ""), "C:Type": "Graphic Novel" if tpb else "Comic Book",
            "C:Grade": grade_txt(it["grade"]), "C:Tradition": D["tradition"],
            "C:Professional Grader": D["grader_names"].get(it["grader"], it["grader"]),
            "C:Certification Number": it.get("cert", ""),
            # extension aspects (only written when include_extension_aspects is on)
            "C:Issue Number": str(it.get("issue", "")), "C:Features": "|".join(it.get("features", [])),
            "C:Cover Artist": people(it.get("cover_artist")), "C:Language": "English", "C:Signed": "No",
            "C:Unit of Sale": "Single Unit", "C:Vintage": "Yes" if str(it.get("year", "9999")) < "1992" else "No",
        }
        if not ship:
            fb = D["shipping"]["fallback_legacy"]
            v.update({"Shipping profile name": "", "Shipping service 1 option": fb["service"],
                      "Shipping service 1 cost": (L.money(fb["cost"]), True),
                      "Shipping service 1 priority": (fb["priority"], True), "Max dispatch time": (fb["max_dispatch"], True)})
        if not ret:   # template lists no return policy: say it on the listing instead
            v.update({"Return profile name": "", "Returns accepted option": D.get("returns_legacy", "ReturnsNotAccepted")})
        if schedule:
            v["Schedule Time"] = schedule
        rows.append(v)
        manifest.append({"sku": d["sku"], "title": v["Title"], "price": d["pricing"]["final"], "folder": d["_folder"]})

    # ---- write the sheet XML into a copy of the template (openpyxl can't open eBay's styles)
    work = tempfile.mkdtemp()
    zin = zipfile.ZipFile(G["template_path"])
    zin.extractall(work)
    sp = os.path.join(work, "xl/worksheets/sheet3.xml")
    s = open(sp, encoding="utf-8").read()
    colstyle = {}
    for m in re.finditer(r'<col min="(\d+)" max="(\d+)"[^>]*?(?:style="(\d+)")?[^>]*/>', s[:s.index("</cols>")]):
        if m.group(3):
            for c in range(int(m.group(1)), int(m.group(2)) + 1):
                colstyle[col_letter(c - 1)] = m.group(3)

    def cell(ref, val, num=False):
        col = re.match(r"[A-Z]+", ref).group(0)
        st = f' s="{colstyle[col]}"' if col in colstyle else ""
        if num:
            return f'<c r="{ref}"{st} t="n"><v>{val}</v></c>'
        return f'<c r="{ref}"{st} t="inlineStr"><is><t xml:space="preserve">{html.escape(str(val), quote=False)}</t></is></c>'

    # extension headers
    if len(header) > len(hdr):
        extra = "".join(cell(f"{COL[h]}4", h) for h in header[len(hdr):])
        s = re.sub(r'(<row r="4"[^>]*>.*?)(</row>)', lambda m: m.group(1) + extra + m.group(2), s, count=1, flags=re.S)
    for i, v in enumerate(rows):
        n = 5 + i
        cells = []
        for h in header:
            k, ref = key[h], f"{COL[h]}{n}"
            if k == "Category ID":
                # eBay reads the stored result of this formula and needs it as text, exactly as Excel saves it
                # (a numeric result failed every row with error 37, Dec 2026)
                cells.append(f'<c r="{ref}" s="{colstyle.get("C", "28")}" t="str"><f>IF(NOT(ISBLANK(D{n})), VLOOKUP(D{n},Categories!$A$2:$B$51,2,FALSE), &quot;&quot;)</f><v>{v["Category ID"]}</v></c>')
                continue
            if k in ("C:Issue Number", "C:Features", "C:Cover Artist", "C:Language", "C:Signed", "C:Unit of Sale", "C:Vintage") and h not in ext_cols \
                    and D.get("kind") != "trading_cards":  # comics-only extension aspects
                continue
            val = v.get(k, "")
            if val in ("", None):
                continue
            cells.append(cell(ref, *val) if isinstance(val, tuple) else cell(ref, val))
        rowxml = f'<row r="{n}">' + "".join(cells) + "</row>"
        s, cnt = re.subn(rf'<row r="{n}"[^>]*>.*?</row>', lambda m: rowxml, s, count=1, flags=re.S)
        if not cnt:
            sys.exit(f"Template has no row {n}")
    # show the Category ID column (eBay's template hides it) so the IDs can be checked by eye
    s = re.sub(r'(<col min="3" max="3"[^>]*?) hidden="(?:true|1)"', r"\1", s, count=1)
    # eBay's template caches 0 as the Category ID formula result in every blank row, so viewers that don't
    # recalculate show a column of zeros. Keep the formula, cache an empty result instead.
    s = re.sub(r'<c r="([A-Z]+\d+)"((?: s="\d+")?) t="n"><f>(IF\(NOT\(ISBLANK[^<]*)</f><v>0(?:\.0)?</v></c>',
               r'<c r="\1"\2 t="str"><f>\3</f><v></v></c>', s)
    s = re.sub(r'<dimension ref="[^"]+"/>', f'<dimension ref="A1:{col_letter(len(header)-1)}{4+len(rows)}"/>', s)
    open(sp, "w", encoding="utf-8").write(s)
    wx = os.path.join(work, "xl/workbook.xml")
    w = open(wx, encoding="utf-8").read()
    if "fullCalcOnLoad" not in w:
        w = re.sub(r"<calcPr([^/]*)/>", r'<calcPr\1 fullCalcOnLoad="1"/>', w) if "<calcPr" in w else w.replace("</workbook>", '<calcPr fullCalcOnLoad="1"/></workbook>')
        open(wx, "w", encoding="utf-8").write(w)
    with zipfile.ZipFile(out_xlsx, "w", zipfile.ZIP_DEFLATED) as zo:
        zo.write(os.path.join(work, "[Content_Types].xml"), "[Content_Types].xml")
        for name in zin.namelist():
            if name != "[Content_Types].xml":
                zo.write(os.path.join(work, name), name)
    shutil.rmtree(work, ignore_errors=True)

    out_csv = None
    plain_csv = None
    if action == "Add" or (action == "Draft" and D.get("kind") == "trading_cards"):
        # cards go up as drafts in the category-template layout (that's what worked for the comics);
        # eBay's separate drafts template can't hold the grader / grade / cert descriptors
        plain_csv = write_listing_csv(out_xlsx, os.path.join(outdir, f"{batch}.csv"), action=action)
    if action == "Draft" and D.get("kind") != "trading_cards":
        out_csv = os.path.join(outdir, f"{batch}_drafts.csv")
        cspec = [h for h in header if h.startswith("C:") and (h in hdr or h in ext_cols)
                 and (h not in ("C:Issue Number", "C:Features", "C:Cover Artist", "C:Language", "C:Signed",
                                "C:Unit of Sale", "C:Vintage") or h in ext_cols)]
        write_drafts_csv(out_csv, rows, cspec)

    # ---- validate (strict) against the repo
    md, js = os.path.join(outdir, "validation.md"), os.path.join(outdir, "validation.json")
    r = subprocess.run([sys.executable, "-I", VALIDATOR, out_xlsx, "--strict", "--group", G["name"],
                        "--repo", L.ROOT, "--md", md, "--json", js], capture_output=True, text=True)
    res = json.load(open(js))
    json.dump({"batch": batch, "group": G["name"], "action": action, "file": os.path.relpath(out_csv or out_xlsx, L.ROOT), "validated_xlsx": os.path.relpath(out_xlsx, L.ROOT),
               "verdict": res["verdict"], "plain_csv": os.path.relpath(plain_csv, L.ROOT) if plain_csv else None, "items": manifest, "shipping_profile": ship or "(legacy columns)", "schedule_gmt": schedule or None},
              open(os.path.join(outdir, "manifest.json"), "w"), indent=1)
    print(f"{len(rows)} listings -> {os.path.relpath(out_xlsx, L.ROOT)}")
    if out_csv:
        print(f"Drafts upload file (upload this one) -> {os.path.relpath(out_csv, L.ROOT)}")
    if plain_csv:
        rc = subprocess.run([sys.executable, "-I", VALIDATOR, plain_csv, "--strict", "--group", G["name"], "--repo", L.ROOT,
                             "--md", os.path.join(outdir, "validation_csv.md"), "--json", os.path.join(outdir, "validation_csv.json")],
                            capture_output=True, text=True)
        rcj = json.load(open(os.path.join(outdir, "validation_csv.json")))
        print(f"Plain CSV (upload this one; same listings, no formulas) -> {os.path.relpath(plain_csv, L.ROOT)}: "
              f"{rcj['verdict']} ({rcj['errors']} errors, {rcj['warnings']} warnings)")
        if rcj["verdict"] == "FAIL":
            print("Plain CSV failed validation; items NOT marked exported."); sys.exit(1)
    print(f"Validation: {res['verdict']} ({res['errors']} errors, {res['warnings']} warnings) -> {os.path.relpath(md, L.ROOT)}")
    if res["verdict"] == "FAIL":
        print("Items NOT marked exported. Fix the listing.json files (or defaults) and rebuild.")
        sys.exit(1)
    if not a.dry_run:
        for d in items:
            d["status"] = "exported"
            L.log(d, "exported", batch=batch, action=action)
            L.save_item(d)
        L.rebuild_index()
        print(f"Marked {len(items)} items exported in batch {batch}.")
    sys.exit(0)


if __name__ == "__main__":
    main()
