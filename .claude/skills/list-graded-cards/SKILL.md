---
name: list-graded-cards
description: List graded sports cards (PSA / SGC / CGC / BGS slabs, e.g. Rittenhouse WNBA) on eBay from photos dropped in chat, using the card template and settings that uploaded successfully on 2026-12-12 - ingest, trim photos tight to the slab, price, build the upload .xlsx, validate, hand over, track. Use when the user drops card slab photos, asks for a card upload file, or asks to trim card photos.
---

# List graded sports cards (proven process, 2026-12-12)

On 2026-12-12 the 12 WNBA cards of batch `2026-12-12_cards-261328_12` uploaded live from eBay's sports-card template with **no errors**, after six failed attempts with other files. This skill is that exact recipe. Don't swap in another file type or layout unless the seller asks; the list of what failed is at the end.

Pipeline: **ingest → trim photos → price → build → validate → hand over → mark uploaded.**

## Setup
- Repo `vb2tech/ebay-images` at `/home/claude/ebay-images` (attach with push access and clone if missing; `git pull --ff-only` first). Run scripts with `python3 -I` from the repo root; before pushing, `git fetch origin main && git rebase origin/main`.
- Listing group **`cards-261328`** (eBay Trading Card Singles):
  - `templates/cards-261328/template.xlsx` = the **proven template**, eBay's category listing template downloaded **2026-12-12** (82 columns, header on row 4, empty BusinessPolicy sheet). Older copy: `template_2026-12-10.xlsx` (had policy names; don't use).
  - `listing_defaults.json` = seller choices (below). `field_rules.json` = validator rules. Field guide: `docs/templates/cards-261328-fields.md`.
- If the seller sends a newer eBay template: compare it with the proven one first (header columns, Categories row for 261328, BusinessPolicy sheet). Adopt it only if the header matches or you update the builder mapping, and keep the old one as `template_<date>.xlsx`.

## 1. Ingest the photos
Follow `.claude/skills/upload-lot-photos/SKILL.md`. For cards:
- One item = one slab; front first, back second. Rotate sideways photos upright and show the seller before saving.
- Read every label: year, set, card number, player, grader, grade (and auto grade), cert. Research team, league, season, rookie status. Folder: `photos/<Set>/<Set>-<num>_<Player>_<Grader>-<grade>_<cert>/`, SKU `<Grader>-<cert>`.
- **No count words in titles.** eBay rejects a Trading Card Singles title that reads like a lot (error 240, "It looks like you're listing multiple cards"). On 2026-12-19, 7 of 42 cards failed only because their titles ended in "CT Sun" (eBay read "10 CT" as a card count). Spell out team names ("Connecticut Sun") and never use ct / count / lot / cards / set of / bundle / 2x. The validator fails such titles.
- **One player name only.** eBay rejects a listing that looks like more than one card. 2010 Rittenhouse WNBA cards show two players (e.g. PSA label `MNTGMRY/JKBSN-ZGTA`), and PSA-87377829 was rejected on 2026-12-12 for that reason. For any card from that set, or any other card that names two players, **ask the seller which name to use**. Put only that name in the title, Player/Athlete and Card Name. Keep the second name out of the description too: store it under `item.internal_notes`, not `key_notes`, and never use "A / B" in any field.
- `required_item` in `listing_defaults.json` lists the fields every card needs (series, issue, player, sport, league, team, manufacturer, season, grader, grade, cert).
- Record a label read for every photo (`photo_check.py record`); no photo goes into an upload without one.

## 2. Trim the photos tight to the slab (`tools/slab_crop.py`)
The seller wants every card photo cut just outside the slab's plastic edge: almost no background, never any of the slab, label or card. Automatic edge detection does **not** work on the carbon-fibre background (threshold, texture and line detection all failed), so measure by eye:
1. `python3 -I tools/slab_crop.py grid <photos...> --out <scratch>` → look at the gridded sheets and write rough edges per photo into `<scratch>/est.json` (`{"<path>": {"top":..,"bottom":..,"left":..,"right":..}}`, original pixels).
2. `slab_crop.py bands --edges <scratch>/est.json --out <scratch>` → each side zoomed at full resolution across the edge, ruled every 10 px. Read the **outermost** rim point of every side; on a tilted slab that's a corner. Write them to `<scratch>/edges.json`.
3. `slab_crop.py strips --edges <scratch>/edges.json --out <scratch>` (defaults `--pad 30 --bottom-extra 15`) → look at all four strip sheets. Carbon must show beyond the rim on every side. If a rim touches, add per-side padding (`"extra": {"bottom": 25}`) and run again. Thick PSA bases usually need +25 at the bottom. Where a left or right strip touches at its end, that's the bottom rim crossing the corner, which is fine.
4. `slab_crop.py apply --edges <scratch>/edges.json --backup <scratch>/orig` crops **in place** (same file names, so photo URLs never change), copies the originals first, and always crops from the original, so re-running never compounds.
5. `slab_crop.py labels <photos...> --out <scratch>` → re-read every label from the cropped photos and `photo_check.py record` them (the crop changes the picture fingerprint). `photo_check.py audit --sku ...` must end `0 problem(s)`.
6. Make a before/after sheet for the seller, commit the photos and push. Save `edges.json` under `docs/photo-crops/<date>_<lot>_edges.json` (2026-12-12 example: `docs/photo-crops/2026-12-12_wnba-cards_edges.json`).
- Lessons: eyeball readings ran 10–20 px tight (worst at bottoms and tilted corners). A 12 px margin clipped rims; 30 px plus 15–40 px at the bottom cleared every edge and left about 20–60 px of background.
- **Lighten and even shadows** (seller asked 2026-12-16): after trimming, run
  `python3 -I tools/slab_enhance.py --backup <scratch>/pre_enhance <photos...>` (shadow evening on lightness only, strength 0.8, then the centre-white-point brighten). Re-running starts from the backup, so it never compounds. Then re-read labels (step 5); the picture fingerprint changes.
- Wait about 5 minutes after pushing photos before the seller uploads (GitHub's raw-file cache).
- eBay keeps its own copy of a live listing's photos: re-cropping doesn't change listings already up (revise them in Seller Hub).

## 3. Price
Use `.claude/skills/pricing-proposal/SKILL.md` → "Graded sports cards: aggressive method":
- Show the seller the highest 90-day sale and the highest live same-grade ask per card (130point.com is the primary source).
- Propose max(sale × 1.20, or × 1.25 when the last three sales rise; highest ask), snapped to .99.
- Minimum: never below purchase cost × 1.30. Costs live only in the project doc `claude/card-costs.md`, never in the repo.
- Graders: SGC 10 = 95% and CGC 10 = 80% of the PSA 10 price. Autographs are priced separately.
- Fixed price, **no Best Offer**. Nothing is final until the seller approves it.

## 4. Build the upload file (exact proven settings)
```bash
python3 -I .claude/skills/create-bulk-upload/scripts/build_bulk_upload.py --group cards-261328 \
    --batch <YYYY-MM-DD>_cards-261328_<n> --action Add
```
It fills eBay's template by editing the sheet XML. Never open or save it with openpyxl (invalid font setting); read it with python-calamine. What the proven file contains:

| Field | Value |
|---|---|
| Rows 1–4 (#INFO rows + header), all other sheets | eBay's template, **unchanged** |
| Action | `Add` (the template's only value): listings go **live on upload** |
| Category ID | eBay's formula kept, its stored result written **as text** `261328` (`t="str"`, as Excel saves it). Column C unhidden. Blank rows: stored 0s cleared. |
| Category name | `/Sports Mem, Cards & Fan Shop/Sports Trading Cards/Trading Card Singles` |
| Condition ID | `2750-Graded` |
| CD:Professional Grader / CD:Grade | the template's list values, e.g. `Professional Sports Authenticator (PSA) - (ID: 275010)`, `10 - (ID: 275020)` |
| CDA:Certification Number | the cert digits |
| Format / Duration / Quantity / Best Offer | `FixedPrice` / `GTC` / `1` / `0` |
| Location | `Hartford, CT` |
| Shipping | **on the listing**: `Shipping service 1 option` `USPSParcel`, cost `6.99`, priority `1`, `Max dispatch time` `3`; Shipping profile name blank |
| Returns | `Returns accepted option` `ReturnsNotAccepted`; Return/Payment profile names blank (the template lists no policies; never mix policy names with these columns) |
| Item specifics | Sport, Player/Athlete, Season, Manufacturer, Set, Team, League, Card Number, Type, Parallel/Variety, Features, Autographed (+ Card Name) |
| Title | ≤ 80 characters, e.g. `2018 Rittenhouse WNBA #96 Jordin Canada Rookie RC PSA 10 Gem Mint Seattle Storm` |
| Photos | `https://raw.githubusercontent.com/vb2tech/ebay-images/main/photos/...` front then back, `|`-separated |

If the seller asks for a review step, `--schedule +7d` adds a start date (Add only). That hasn't been proven yet; say so.

## 5. Validate (all must pass before handing over)
- The builder runs `bulk-upload-validator` in strict mode. Also run it with `--repo . --check-urls`: **PASS, 0 errors**. It fails a Category ID stored as a number.
- `photo_check.py audit --sku <batch SKUs>` → `0 problem(s)`.
- Compare the file with the template: rows 1–4 and every non-Listings sheet identical, N listing rows, values as in the table above.
- Open it with LibreOffice headless (`soffice --headless --convert-to csv`) to prove it parses.

## 6. Hand over
- Build the batch's preview page and file it in the "eBay listing previews" artifact folder, exactly as in create-bulk-upload's "Preview page" section (`tools/build_preview.py`). Every batch gets one, graded or raw.
- Copy to `/mnt/user-data/outputs/eBay-category-listing-template <what> <date>.xlsx` and send it.
- Tell the seller: it goes **live on upload** (Seller Hub → Reports → Uploads → Upload template); upload only this one file; wait 5 minutes if photos were just pushed; send eBay's results file afterwards.

## 7. After upload
- Success: `mark_uploaded.py --batch <batch> --note "..."` (status `uploaded`, records the date). If they share an active listings report, store the eBay item numbers (`ebay_item_id`).
- Failure: get eBay's results file or the **exact error text** before changing anything, then record it with `mark_uploaded.py --batch <batch> --failed <SKUs> --note "<error>"`. Rows go back to `priced`.
- Update `docs/ecosystem.html` (counts, changelog), republish it to the same artifact URL, and bump `claude/00-START-HERE.md`.

## What failed (don't repeat without new evidence)
| Date | File | Result |
|---|---|---|
| 12-11 | Template .xlsx, Category ID formula result stored as a **number** | all rows: error 37 CategoryID invalid or missing |
| 12-11 | Plain CSV of the category template (#INFO rows, Add, scheduled, policy names) | failed (no results file) |
| 12-12 | Category-template CSV as Draft (header on line 1, condition 2750) | failed |
| 12-12 | eBay's drafts template (11 columns) | failed; can't hold grader/grade/cert anyway |
| 12-19 | 42-card file: 7 titles ending "CT Sun" | those 7 rows: error 240 "listing multiple cards" (the other 35 went live); retitled "Connecticut Sun" |
| 12-12 | Active listings report + new rows | not an upload format (no action/photo/description columns) |
Likely common cause of the failures after the first: the business-policy names those files used no longer existed on the account (the Dec 12 template lists none).

## Rules
- Never rename or move photos in the repo; listings link to the paths. Crops overwrite in place.
- Purchase costs never go in the repo, commits, listing.json or reports.
- No Best Offer on cards; price ≥ cost × 1.30; seller approves prices.
- Ask before anything that publishes. The seller does the upload; the file publishes live.
