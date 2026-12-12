# Graded sports cards (group `cards-261328`)

eBay category **Trading Card Singles (261328)**, template downloaded 2026-12-10 (`templates/cards-261328/template.xlsx`).
The same template also lists lots, sealed boxes, sealed packs and price guides; we only use singles.

## How a graded card is described to eBay
- **Condition ID** `2750-Graded`, plus *condition descriptors* (not item specifics):
  - `CD:Professional Grader` (required), e.g. `Professional Sports Authenticator (PSA) - (ID: 275010)`
  - `CD:Grade` (required), e.g. `10 - (ID: 275020)`
  - `CDA:Certification Number` (optional for eBay, required by us): the slab cert.
- Raw cards would use `4000-Ungraded` + `CD:Card Condition` instead (not set up yet).
- eBay's drafts CSV has no descriptor columns, so card batches upload with **Action = Add** (rows go live).

## Field tiers (project standard)
| Tier | Fields |
|---|---|
| required (eBay) | Action, Category, Title, Start price, Quantity, Item photo URL, Condition ID, Description, Format, Duration, Location |
| conditional | CD:Professional Grader, CD:Grade (for 2750); shipping/return/payment policies |
| standard (ours) | SKU, Best Offer, CDA:Certification Number, C:Sport, Player/Athlete, Season, Manufacturer, Parallel/Variety, Features, Set, Team, League, Autographed, Card Number, Type |
| recommended | C:Card Name |
| not used | lot/box/pack/price-guide columns (Number of Cards, Configuration, Grade, Publisher…) |

## listing.json fields for a card
`series` = set as printed on the label (e.g. `2018 Rittenhouse WNBA`, or `2015 Rittenhouse WNBA Autographs`), `set` = eBay set value when it differs, `issue` = card number (`NNO` if none), `player`, `sport`, `league`, `team[]`, `manufacturer`, `season`, `grader`, `grade`, `cert`, `parallel`, `features[]` (eBay values: Rookie, Base Set, Autographed…), `autographed`, `key_notes[]`.

Folder: `photos/<Set>/<Set>-<card#>_<Player>_<Grader>-<grade>_<cert>/`. SKU `<Grader>-<cert>`.

Defaults (shipping $4.99 Parcel Select policy, no returns, Best Offer on, Hartford, CT) live in `templates/cards-261328/listing_defaults.json`.


## Template update 2026-12-12
The card template downloaded 2026-12-12 has 82 columns (it dropped the lot/box aspects) and an **empty BusinessPolicy sheet**. With no policy names available, shipping and returns go on each listing: `Shipping service 1 option` USPSParcel, cost 6.99, priority 1, `Max dispatch time` 3, `Returns accepted option` ReturnsNotAccepted. Policy name columns stay blank (never mix the two).
