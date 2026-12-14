# Bulk upload check: ⚠️ PASS WITH WARNINGS

**File:** `2026-12-13_cards-261328_bueckers23.xlsx`  
**Listings:** 23  
**Mode:** strict (project standard enforced)  
**Errors:** 0 · **Warnings:** 4 · **Notes:** 0

Safe to upload. Review the warnings; they won't block eBay but may hurt the listing.

## Warnings

| Rows | SKU | Column | Problem | Fix |
|---|---|---|---|---|
| 5 |  | Title | '2023-24 Bowman U Chrome #90 Paige Bueckers 1st Bowman SGC 10' appears on 2 rows (5, 6). | Identical titles are allowed but make listings harder to tell apart. |
| 12 |  | Title | '2023-24 ONIT UConn #52 Paige Bueckers Holo Pink SGC 9 MT Dal' appears on 2 rows (12, 13). | Identical titles are allowed but make listings harder to tell apart. |
| 17 |  | Title | '2023-24 ONIT UConn #69 Paige Bueckers Sticker Series PSA 10 ' appears on 2 rows (17, 18). | Identical titles are allowed but make listings harder to tell apart. |
| 24 |  | Title | '2024 Panini NIL UConn Paige Bueckers White Jersey SGC 9.5 MT' appears on 2 rows (24, 25). | Identical titles are allowed but make listings harder to tell apart. |

## Field coverage

| Column | Tier | Filled |
|---|---|---|
| Action | required | 23/23 |
| Category ID | required | 23/23 |
| Category name | required | 23/23 |
| Condition ID | required | 23/23 |
| Description | required | 23/23 |
| Duration | required | 23/23 |
| Format | required | 23/23 |
| Item photo URL | required | 23/23 |
| Location | required | 23/23 |
| Quantity | required | 23/23 |
| Start price | required | 23/23 |
| Title | required | 23/23 |
| CD:Grade - (ID: 27502) | conditional | 23/23 |
| CD:Professional Grader - (ID: 27501) | conditional | 23/23 |
| Max dispatch time | conditional | 23/23 |
| Returns accepted option | conditional | 23/23 |
| Shipping service 1 cost | conditional | 23/23 |
| Shipping service 1 option | conditional | 23/23 |
| Best Offer Enabled | standard | 23/23 |
| C:Autographed | standard | 23/23 |
| C:Card Number | standard | 23/23 |
| C:Features | standard | 23/23 |
| C:League | standard | 23/23 |
| C:Manufacturer | standard | 23/23 |
| C:Parallel/Variety | standard | 23/23 |
| C:Player/Athlete | standard | 23/23 |
| C:Season | standard | 23/23 |
| C:Set | standard | 23/23 |
| C:Sport | standard | 23/23 |
| C:Team | standard | 23/23 |
| C:Type | standard | 23/23 |
| CDA:Certification Number - (ID: 27503) | standard | 23/23 |
| Custom label (SKU) | standard | 23/23 |
| C:Card Name | recommended | 23/23 |
| Shipping service 1 priority | optional | 23/23 |

**Ready to raise the bar:** these are filled on every row but aren't part of the project standard yet: `C:Card Name`. Move them to `standard` in this group's field_rules.json if we can fill them every time.
