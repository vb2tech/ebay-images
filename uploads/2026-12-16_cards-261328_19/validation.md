# Bulk upload check: ⚠️ PASS WITH WARNINGS

**File:** `2026-12-16_cards-261328_19.xlsx`  
**Listings:** 19  
**Mode:** strict (project standard enforced)  
**Errors:** 0 · **Warnings:** 2 · **Notes:** 0

Safe to upload. Review the warnings; they won't block eBay but may hurt the listing.

## Warnings

| Rows | SKU | Column | Problem | Fix |
|---|---|---|---|---|
| 16 |  | Title | '2024 Leaf Metal Women of Sport PROMO03 Paige Bueckers Promo ' appears on 2 rows (16, 17). | Identical titles are allowed but make listings harder to tell apart. |
| 22 |  | Title | '2024 Panini Select WNBA #72 Caitlin Clark Concourse RC PSA 1' appears on 2 rows (22, 23). | Identical titles are allowed but make listings harder to tell apart. |

## Field coverage

| Column | Tier | Filled |
|---|---|---|
| Action | required | 19/19 |
| Category ID | required | 19/19 |
| Category name | required | 19/19 |
| Condition ID | required | 19/19 |
| Description | required | 19/19 |
| Duration | required | 19/19 |
| Format | required | 19/19 |
| Item photo URL | required | 19/19 |
| Location | required | 19/19 |
| Quantity | required | 19/19 |
| Start price | required | 19/19 |
| Title | required | 19/19 |
| CD:Grade - (ID: 27502) | conditional | 19/19 |
| CD:Professional Grader - (ID: 27501) | conditional | 19/19 |
| Max dispatch time | conditional | 19/19 |
| Returns accepted option | conditional | 19/19 |
| Shipping service 1 cost | conditional | 19/19 |
| Shipping service 1 option | conditional | 19/19 |
| Best Offer Enabled | standard | 19/19 |
| C:Autographed | standard | 19/19 |
| C:Card Number | standard | 19/19 |
| C:Features | standard | 19/19 |
| C:League | standard | 19/19 |
| C:Manufacturer | standard | 19/19 |
| C:Parallel/Variety | standard | 19/19 |
| C:Player/Athlete | standard | 19/19 |
| C:Season | standard | 19/19 |
| C:Set | standard | 19/19 |
| C:Sport | standard | 19/19 |
| C:Team | standard | 19/19 |
| C:Type | standard | 19/19 |
| CDA:Certification Number - (ID: 27503) | standard | 19/19 |
| Custom label (SKU) | standard | 19/19 |
| C:Card Name | recommended | 19/19 |
| Shipping service 1 priority | optional | 19/19 |

**Ready to raise the bar:** these are filled on every row but aren't part of the project standard yet: `C:Card Name`. Move them to `standard` in this group's field_rules.json if we can fill them every time.
