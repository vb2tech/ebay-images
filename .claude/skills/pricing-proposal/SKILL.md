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
Rittenhouse WNBA and similar limited sets (500 factory sets) trade thinly in a rising market, so cards are priced to the top of the market, not the median, and listed at a fixed price (no Best Offer).

1. **Highest sale and highest listing, last 90 days (seller rule 2026-12-11)**: for the same card, grader and grade, find the **highest sold price** and the **highest live asking price** in the last 90 days. **Primary source: 130point.com** (search in the seller's Chrome; needs a real browser). It covers eBay, Fanatics Collect, Goldin, Pristine, Heritage and MySlabs, shows the price actually paid when a Best Offer was accepted, and lists live listings. wnbacards.com and most eBay-only trackers show the *asking* price on Best Offer sales (e.g. a $1,999 listing that sold for $1,599), so use them only as a backup. PSA's auction-price pages and Card Ladder need a sign-in. Asks are often stale; say when a listing's date can't be confirmed, and say when there's nothing in 90 days (give the last older sale instead).
2. **Show both to the seller before pricing anything**: a numbered table with highest sale, highest live listing, proposed price and the seller's minimum. The seller approves or adjusts each row ("approve all", "#13 = 279.99"). Nothing is final until approved.
3. **Proposed price** = the higher of (highest 90-day sale x **1.20**, x1.25 when the last three sales rise) and the highest live same-grade ask; snap to .99.
3b. **Seller's minimum: never below purchase cost + 30%** (cost x 1.30, snapped up to .99). Costs are private: they live in the claude.ai project doc `claude/card-costs.md`, never in this public repo (not in listing.json, commits or reports). If a cost is missing, ask for it before proposing.
4. **Fixed price, no offers (seller rule 2026-12-11)**: cards list with Best Offer off, so there is no floor or auto-accept. These cards are rare; the list price is the price.
5. **Grader ratios (set by the seller 2026-12-11)**: price SGC 10 at **95%** and CGC 10 at **80%** of the PSA 10 list price from steps 1-3. When the card has no PSA 10 sales, build the PSA 10 value from the nearest evidence (same card at other grades or raw, or a peer card in the same set at the same grade) and mark confidence low. Cap: a converted price never goes above the ratio x the lowest live PSA 10 ask, because a buyer can buy that PSA copy instead. Note any real same-grader sale in `basis` even when the ratio sets the price.
6. Autographs: certified (pack-issued) and after-market (PSA/DNA, JSA) signatures are priced separately; dual-10 slabs get a premium over the card-only grade.
7. Re-check prices before every upload; this market moved 2-4x between June and November 2026.

## Rules
- Never set `pricing.final` without the user's approval in chat.
- Re-pricing an item that's already exported/uploaded is fine, but say the eBay listing must be revised separately.
