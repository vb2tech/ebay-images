---
name: pricing-proposal
description: Research current market prices (recent sold comps) for items in the vb2tech/ebay-images repo, propose a listing price per item, show a numbered pricing review report, and record the user's approved prices in the repo. Use after a lot is uploaded, when the user asks to price items, or when they reply to a pricing report ("approve all", "#3 = 45", "hold #5").
---

# Pricing proposal

Step 2 of the pipeline (**upload-lot-photos → pricing-proposal → create-bulk-upload**). Prices are proposed by research, decided by the user, and stored in each item's `listing.json` under `pricing`.

## Setup
Repo at `/home/claude/ebay-images` (attach/clone/pull as needed). Script: `.claude/skills/pricing-proposal/scripts/pricing.py`.

## Propose
1. `python3 -I .claude/skills/pricing-proposal/scripts/pricing.py todo` lists items with status `new` (or pass `--status`). The user may name specific SKUs instead.
2. **Research each item** with web search, item by item, exact grade first:
   - Recent **sold** prices (last ~6 months) for the same book, same grader, same grade; then the nearest grades above and below.
   - Same edition matters: newsstand vs direct, collector's/poly-bag vs regular, variant covers. Don't use a variant's comps for a regular cover.
   - Good sources: eBay sold listings, GoCollect, CovrPrice, Heritage auction results. Asking prices are not comps; use them only as a ceiling and say so.
   - CBCS/PGX usually trade below CGC at the same grade.
3. Set the proposal: around the median of recent same-grade sales; interpolate between neighbouring grades when the exact grade has no sales; the script snaps to the shop's `.99` price points. Confidence: **high** = 3+ recent same-grade sales; **medium** = few sales or interpolated; **low** = estimate with little data (say what's missing in `basis`).
4. Write `proposals.json` in the scratchpad (format in the script docstring, include the comp URLs), then:
   ```bash
   python3 -I .claude/skills/pricing-proposal/scripts/pricing.py propose <scratch>/proposals.json
   python3 -I .claude/skills/pricing-proposal/scripts/pricing.py report --out pricing/review.html
   ```
   `report` numbers the items (#1…#n), saves `pricing/review-<stamp>.json` mapping numbers to SKUs, and writes the HTML page.
5. **Show the report**: publish `pricing/review.html` as an artifact (it's a page the user will review and come back to), and in the reply give a compact table: #, title, proposed, range, confidence. Point out low-confidence rows. Tell the user how to answer: `approve all`, `#3 = 45`, `hold #5`, `approve all except #2`.

## Record the user's decision
Map their reply onto the latest `pricing/review-*.json`:
```bash
python3 -I .claude/skills/pricing-proposal/scripts/pricing.py apply --review pricing/review-<stamp>.json \
   [--accept-all] [--accept 1 4] [--set 3=45 CGC-4402325019=29.99] [--hold 5]
```
`--set` and `--hold` win over `--accept-all`. Approved items get `pricing.final` and status `priced`; held items get `hold`. Anything not mentioned stays as it was and is listed as undecided; ask about those. If the reply is ambiguous (e.g. a number not in the report), ask before applying.

Then commit and push:
```bash
git add -A photos pricing index.csv README.md && git commit -m "Pricing: <n> approved" && git fetch origin main && git rebase origin/main && git push origin HEAD:main
```
Offer the next step: build the bulk upload file for the priced items.

## Graded sports cards: aggressive method (`cards-aggressive-v1`, set by the seller 2026-12-11)
Rittenhouse WNBA and similar limited sets (500 factory sets) trade thinly in a rising market, so cards are priced to the top of the market, not the median, and protected with a Best Offer floor.

1. **Sold comps first**: same card, same grader, same grade, last 90 days (older if nothing newer; say so). wnbacards.com card pages (`/c/<year>-rittenhouse-wnba-<num>-<player>`) list eBay sales with dates.
2. **Live asks second**: current eBay Buy It Now prices for the same card and grade. Asks are not sales and are often stale (ended, or months old), so they set context only: never price below the lowest live same-grade ask, and note the highest.
3. **List price** = highest same-grade sale in the window x **1.20** (x1.25 when the last three sales rise), raised to the lowest live same-grade ask if that's higher; snap to .99.
4. **Floor** (`pricing.floor` -> *Minimum Best Offer Price*, eBay auto-declines below it) = the most recent same-grade sale, never below the median. **Auto-accept** (`pricing.auto_accept`) about 5-8% under list.
5. **Grader ratios (set by the seller 2026-12-11)**: price SGC 10 at **95%** and CGC 10 at **80%** of the PSA 10 list price from steps 1-3. When the card has no PSA 10 sales, build the PSA 10 value from the nearest evidence (same card at other grades or raw, or a peer card in the same set at the same grade) and mark confidence low. Cap: a converted price never goes above the ratio x the lowest live PSA 10 ask, because a buyer can buy that PSA copy instead. Converted cards: floor ~80% of list, auto-accept ~93% of list. Note any real same-grader sale in `basis` even when the ratio sets the price.
6. Autographs: certified (pack-issued) and after-market (PSA/DNA, JSA) signatures are priced separately; dual-10 slabs get a premium over the card-only grade.
7. Re-check prices before every upload; this market moved 2-4x between June and November 2026.

## Rules
- Never set `pricing.final` without the user's approval in chat.
- Re-pricing an item that's already exported/uploaded is fine, but say the eBay listing must be revised separately.
