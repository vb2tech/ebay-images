# Bulk upload check: ⚠️ PASS WITH WARNINGS

**File:** `2026-12-17_cards-261328_30.xlsx`  
**Listings:** 30  
**Mode:** strict (project standard enforced)  
**Errors:** 0 · **Warnings:** 3 · **Notes:** 0

Safe to upload. Review the warnings; they won't block eBay but may hurt the listing.

## Warnings

| Rows | SKU | Column | Problem | Fix |
|---|---|---|---|---|
| 22 |  | Title | '2024 Leaf Metal Women of Sport PROMO03 Paige Bueckers Promo ' appears on 2 rows (22, 23). | Identical titles are allowed but make listings harder to tell apart. |
| 27 |  | Title | '2024 Panini Prizm WNBA #146 Nika Muhl Rookie RC SGC 8.5 NM-M' appears on 2 rows (27, 28). | Identical titles are allowed but make listings harder to tell apart. |
| 33 |  | Title | '2024 Panini Select WNBA #72 Caitlin Clark Concourse RC PSA 1' appears on 2 rows (33, 34). | Identical titles are allowed but make listings harder to tell apart. |

## Field coverage

| Column | Tier | Filled |
|---|---|---|
| Action | required | 30/30 |
| Category ID | required | 30/30 |
| Category name | required | 30/30 |
| Condition ID | required | 30/30 |
| Description | required | 30/30 |
| Duration | required | 30/30 |
| Format | required | 30/30 |
| Item photo URL | required | 30/30 |
| Location | required | 30/30 |
| Quantity | required | 30/30 |
| Start price | required | 30/30 |
| Title | required | 30/30 |
| CD:Grade - (ID: 27502) | conditional | 30/30 |
| CD:Professional Grader - (ID: 27501) | conditional | 30/30 |
| Max dispatch time | conditional | 30/30 |
| Returns accepted option | conditional | 30/30 |
| Shipping service 1 cost | conditional | 30/30 |
| Shipping service 1 option | conditional | 30/30 |
| Best Offer Enabled | standard | 30/30 |
| C:Autographed | standard | 30/30 |
| C:Card Number | standard | 30/30 |
| C:Features | standard | 30/30 |
| C:League | standard | 30/30 |
| C:Manufacturer | standard | 30/30 |
| C:Parallel/Variety | standard | 30/30 |
| C:Player/Athlete | standard | 30/30 |
| C:Season | standard | 30/30 |
| C:Set | standard | 30/30 |
| C:Sport | standard | 30/30 |
| C:Team | standard | 30/30 |
| C:Type | standard | 30/30 |
| CDA:Certification Number - (ID: 27503) | standard | 30/30 |
| Custom label (SKU) | standard | 30/30 |
| C:Card Name | recommended | 30/30 |
| Shipping service 1 priority | optional | 30/30 |

**Ready to raise the bar:** these are filled on every row but aren't part of the project standard yet: `C:Card Name`. Move them to `standard` in this group's field_rules.json if we can fill them every time.
