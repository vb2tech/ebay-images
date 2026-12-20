# Bulk upload check: ⚠️ PASS WITH WARNINGS

**File:** `2026-12-19_cards-261328_42.xlsx`  
**Listings:** 42  
**Mode:** strict (project standard enforced)  
**Errors:** 0 · **Warnings:** 2 · **Notes:** 0

Safe to upload. Review the warnings; they won't block eBay but may hurt the listing.

## Warnings

| Rows | SKU | Column | Problem | Fix |
|---|---|---|---|---|
| 14 |  | Title | '2007 Topps McDonald's All American #MM Maya Moore PSA 10 Gem' appears on 3 rows (14, 15, 16). | Identical titles are allowed but make listings harder to tell apart. |
| 24 |  | Title | '2019 Donruss WNBA #95 Napheesa Collier Rated Rookie RC SGC 9' appears on 2 rows (24, 25). | Identical titles are allowed but make listings harder to tell apart. |

## Field coverage

| Column | Tier | Filled |
|---|---|---|
| Action | required | 42/42 |
| Category ID | required | 42/42 |
| Category name | required | 42/42 |
| Condition ID | required | 42/42 |
| Description | required | 42/42 |
| Duration | required | 42/42 |
| Format | required | 42/42 |
| Item photo URL | required | 42/42 |
| Location | required | 42/42 |
| Quantity | required | 42/42 |
| Start price | required | 42/42 |
| Title | required | 42/42 |
| CD:Grade - (ID: 27502) | conditional | 42/42 |
| CD:Professional Grader - (ID: 27501) | conditional | 42/42 |
| Max dispatch time | conditional | 42/42 |
| Returns accepted option | conditional | 42/42 |
| Shipping service 1 cost | conditional | 42/42 |
| Shipping service 1 option | conditional | 42/42 |
| Best Offer Enabled | standard | 42/42 |
| C:Autographed | standard | 42/42 |
| C:Card Number | standard | 42/42 |
| C:Features | standard | 42/42 |
| C:League | standard | 42/42 |
| C:Manufacturer | standard | 42/42 |
| C:Parallel/Variety | standard | 42/42 |
| C:Player/Athlete | standard | 42/42 |
| C:Season | standard | 42/42 |
| C:Set | standard | 42/42 |
| C:Sport | standard | 42/42 |
| C:Team | standard | 42/42 |
| C:Type | standard | 42/42 |
| CDA:Certification Number - (ID: 27503) | standard | 42/42 |
| Custom label (SKU) | standard | 42/42 |
| C:Card Name | recommended | 42/42 |
| Shipping service 1 priority | optional | 42/42 |

**Ready to raise the bar:** these are filled on every row but aren't part of the project standard yet: `C:Card Name`. Move them to `standard` in this group's field_rules.json if we can fill them every time.
