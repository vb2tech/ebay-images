# Bulk upload check: ⚠️ PASS WITH WARNINGS

**File:** `2026-12-21_cards-261328_strong-fudd-45.xlsx`  
**Listings:** 45  
**Mode:** strict (project standard enforced)  
**Errors:** 0 · **Warnings:** 6 · **Notes:** 0

Safe to upload. Review the warnings; they won't block eBay but may hurt the listing.

## Warnings

| Rows | SKU | Column | Problem | Fix |
|---|---|---|---|---|
| 8 |  | Title | '2024-25 Bowman U Chrome #62 Sarah Strong 1st Bowman SGC 10 G' appears on 2 rows (8, 9). | Identical titles are allowed but make listings harder to tell apart. |
| 12 |  | Title | '2024-25 Bowman U Chrome #62 Sarah Strong 1st Bowman SGC 9.5 ' appears on 3 rows (12, 13, 14). | Identical titles are allowed but make listings harder to tell apart. |
| 27 |  | Title | '2024 Panini NIL UConn Sarah Strong Ball in Hand SGC 9.5 MT+ ' appears on 2 rows (27, 28). | Identical titles are allowed but make listings harder to tell apart. |
| 29 |  | Title | '2024 Panini NIL UConn Sarah Strong SGC 9 Mint Huskies NNO' appears on 2 rows (29, 30). | Identical titles are allowed but make listings harder to tell apart. |
| 37 |  | Title | '2024 Topps Chrome McDonald's All American #10 Sarah Strong R' appears on 2 rows (37, 38). | Identical titles are allowed but make listings harder to tell apart. |
| 41 |  | Title | '2024 Topps Chrome McDonald's All American #60 Sarah Strong R' appears on 2 rows (41, 42). | Identical titles are allowed but make listings harder to tell apart. |

## Field coverage

| Column | Tier | Filled |
|---|---|---|
| Action | required | 45/45 |
| Category ID | required | 45/45 |
| Category name | required | 45/45 |
| Condition ID | required | 45/45 |
| Description | required | 45/45 |
| Duration | required | 45/45 |
| Format | required | 45/45 |
| Item photo URL | required | 45/45 |
| Location | required | 45/45 |
| Quantity | required | 45/45 |
| Start price | required | 45/45 |
| Title | required | 45/45 |
| CD:Grade - (ID: 27502) | conditional | 45/45 |
| CD:Professional Grader - (ID: 27501) | conditional | 45/45 |
| Max dispatch time | conditional | 45/45 |
| Returns accepted option | conditional | 45/45 |
| Shipping service 1 cost | conditional | 45/45 |
| Shipping service 1 option | conditional | 45/45 |
| Best Offer Enabled | standard | 45/45 |
| C:Autographed | standard | 45/45 |
| C:Card Number | standard | 45/45 |
| C:Features | standard | 45/45 |
| C:League | standard | 45/45 |
| C:Manufacturer | standard | 45/45 |
| C:Parallel/Variety | standard | 45/45 |
| C:Player/Athlete | standard | 45/45 |
| C:Season | standard | 45/45 |
| C:Set | standard | 45/45 |
| C:Sport | standard | 45/45 |
| C:Team | standard | 45/45 |
| C:Type | standard | 45/45 |
| CDA:Certification Number - (ID: 27503) | standard | 45/45 |
| Custom label (SKU) | standard | 45/45 |
| C:Card Name | recommended | 45/45 |
| Shipping service 1 priority | optional | 45/45 |

**Ready to raise the bar:** these are filled on every row but aren't part of the project standard yet: `C:Card Name`. Move them to `standard` in this group's field_rules.json if we can fill them every time.
