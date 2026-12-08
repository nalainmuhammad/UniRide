# UniRide — UET Lahore Stop Coordinates Review (Awaiting Approval)

> **Status: RESEARCH COMPLETE — NOT IMPORTED TO DATABASE YET**
> Per project instructions (Phase 6), all stop coordinates in PostgreSQL/SQLite currently remain `NULL`, K-D Tree nearest-stop lookup skips unapproved stops, A\* falls back to timetable-interval Dijkstra routing, and synthetic GPS telemetry generation is paused until you review and approve specific coordinates below.

## Verified Campus Hub Coordinate

- **Stop Name (`UET`)**: `UET` (University of Engineering and Technology, Lahore — Main Campus)
- **Latitude / Longitude**: `31.57993`, `74.35610`
- **Source**: OpenStreetMap (`openstreetmap.org/?mlat=31.57993&mlon=74.35610`) / Wikipedia UET Lahore Main Campus coordinates
- **Used in Map Default Center**: Centered `LiveMap.tsx` viewport on `[31.57993, 74.3561]` (database `Stop` record remains `NULL` until approval below).

## Lookup Coverage Summary (Route-Scoped Stop Entries)

- **VERIFIED**: `20`
- **MATCHED_OSM**: `70`
- **AMBIGUOUS_MULTIPLE_MATCHES**: `37`
- **AMBIGUOUS_SOURCE_LABEL**: `1`
- **NOT_FOUND**: `109`
- **BLANK_SOURCE_LABEL**: `3`
- **NEEDS_CORRIDOR_CONFIRMATION**: `2`

*(Note: Multiline wrapped labels from the Markdown source preserve internal wraps visually using `↵` in the table below; exact database `Stop.name` values preserve the literal newline characters unchanged. Repeated labels across different routes are listed per route so distinct stops like `School Stop` or `Ring Road` are never merged silently.)*

## Complete Researched Stop Coordinate Register

| Associated Route | Exact Source Stop Name | Latitude | Longitude | Source | Confidence / Status | Ambiguity / Review Note |
|---|---|---|---|---|---|---|
| Route-1 | Ring Road | 31.575851 | 74.434716 | OpenStreetMap Nominatim (way/1570676651: Ring Road Garden, قلندر پورہ, کوٹلی غازی, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 3 routes (Route-1, Route-2, Route-20); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: Ring Road Garden, قلندر پورہ, کوٹلی غازی, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, پا). |
| Route-1 | Askari 10 | 31.546218 | 74.385755 | OpenStreetMap Nominatim (way/651791044: Block 10, 10, Askari 1, صدر, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 54810,) | `MATCHED_OSM` | — |
| Route-1 | Bahar Shah gol chakar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Chongi 2 Gage | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Joray Pul | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Norani Stop | 31.51666 | 74.431187 | OpenStreetMap Nominatim (way/686607614: Jamia Masjid Norani Faizan Madina, DHA Phase 8 Service Road, پیراگون سٹی, ملک پور, تحصیل لاہور کنٹون) | `MATCHED_OSM` | — |
| Route-1 | Askari 9 | 31.496883 | 74.398563 | OpenStreetMap Nominatim (node/273471442: Askari Flats, Keer, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 54000, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Askari Flats, Keer, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 54000, پاکستان). |
| Route-1 | Sadar gol chakar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Dharam Pura | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Dharam Pura Pul | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Link Road/ Raam Garh | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Shahu Wari Hospital | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-1 | Ganda Nala | 31.584113 | 74.336269 | OpenStreetMap Nominatim (way/27620767: Ganda Nala Road, مصری شاہ, فیض باغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54100, پا) | `MATCHED_OSM` | — |
| Route-1 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-2 | Ring Road | 31.575851 | 74.434716 | OpenStreetMap Nominatim (way/1570676651: Ring Road Garden, قلندر پورہ, کوٹلی غازی, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 3 routes (Route-1, Route-2, Route-20); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: Ring Road Garden, قلندر پورہ, کوٹلی غازی, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, پا). |
| Route-2 | Shad Bagh | 31.59813 | 74.334107 | OpenStreetMap Nominatim (node/304952983: Shad Bagh, تاج پورہ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54100, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Shad Bagh, تاج پورہ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54100, پاکستان). |
| Route-2 | Mughal Pura | 31.486873 | 74.413174 | OpenStreetMap Nominatim (way/674365012: Mughal Plaza Mobile Market, Bedian Road, حاجی پارک, Rehman Villas, Chung Khurad, تحصیل لاہور کنٹونمن) | `MATCHED_OSM` | — |
| Route-2 | Laal Pul | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-2 | Mughal Pura  Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-2 | Singh Pura | 31.571104 | 74.391245 | OpenStreetMap Nominatim (way/489675184: Guzari Singh Bagh Street, نبی پورہ, کوٹلی عبدالرحمان, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, ) | `MATCHED_OSM` | — |
| Route-2 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-2 | Mughal Pura Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | Defence Mor | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | Mian Bolay Wala | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | Adil Hospital | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | Bilal Store | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | Laalak Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | Police Choki | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | LESCO | 31.513785 | 74.27776 | OpenStreetMap Nominatim (way/357189322: LESCO Grid Station, علامہ اقبال ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: LESCO Grid Station, علامہ اقبال ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجا). |
| Route-3 | Total Pump | 31.472161 | 74.302574 | OpenStreetMap Nominatim (node/4916785720: Total Parco Petrol Pump, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town, ) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Total Parco Petrol Pump, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Mo). |
| Route-3 | Punjab Society | 31.434022 | 74.287423 | OpenStreetMap Nominatim (way/177894925: Nazaria-e-Pakistan Avenue, PCSIR, Bagrian Dharam Chand, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنج) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Nazaria-e-Pakistan Avenue, PCSIR, Bagrian Dharam Chand, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ). |
| Route-3 | Kent | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | Girja Chowk | 31.522175 | 74.379048 | OpenStreetMap Nominatim (node/5190390724: Girja Chowk, Abid Majeed Road (Featherston Road), لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور) | `MATCHED_OSM` | — |
| Route-3 | Sadar Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-3 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-4 | R. A. Bazar | 31.500219 | 74.385007 | OpenStreetMap Nominatim (way/1560752340: Mehar Azhar Nursery Farm, R.A Bazar, Lahore Cantt, Nursery No. 3, Ahmed Bukhsh Road, Askari Flats, ل) | `MATCHED_OSM` | — |
| Route-4 | Ali Park Mor | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-4 | Naka CMH | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-4 | Workshop Stop ↵ Walton road | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-4 | Walton Stop | 31.48734 | 74.361717 | OpenStreetMap Nominatim (node/7118877856: والٹن, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 65000, پاکستان) | `MATCHED_OSM` | — |
| Route-4 | School Stop | 31.472326 | 74.302138 | OpenStreetMap Nominatim (node/4916785719: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town,) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 4 routes (Route-11, Route-12, Route-18, Route-4); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, M). |
| Route-4 | Koray Pind | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-4 | Shami Road | 31.5187 | 74.368447 | OpenStreetMap Nominatim (way/618618207: Shami Road (Sir Hugh Rose Road), سینٹ جان پارک, کیولری گراؤنڈ, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع) | `MATCHED_OSM` | — |
| Route-4 | Fortress Stadium | 31.531784 | 74.366064 | OpenStreetMap Nominatim (node/2942839104: Fortress Stadium Lahore, عزیز بھٹی روڈ, سینٹ جان پارک, اپر مال, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضل) | `MATCHED_OSM` | — |
| Route-4 | Zafar Ali Road | 31.538746 | 74.352454 | OpenStreetMap Nominatim (way/660882077: Zafar Ali Road, اپر مال, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 54900, پاک) | `MATCHED_OSM` | — |
| Route-4 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-4 | Workshop, Wolton Stop | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-4 | R.A Bazar | 31.500219 | 74.385007 | OpenStreetMap Nominatim (way/1560752340: Mehar Azhar Nursery Farm, R.A Bazar, Lahore Cantt, Nursery No. 3, Ahmed Bukhsh Road, Askari Flats, ل) | `MATCHED_OSM` | — |
| Route-4 | R. A Bazar | 31.500219 | 74.385007 | OpenStreetMap Nominatim (way/1560752340: Mehar Azhar Nursery Farm, R.A Bazar, Lahore Cantt, Nursery No. 3, Ahmed Bukhsh Road, Askari Flats, ل) | `MATCHED_OSM` | — |
| Route-5 | General Hospital | 31.454903 | 74.350073 | OpenStreetMap Nominatim (way/151735321: Lahore General Hospital, ghazi metro, فیروزپور روڈ, Ismaial Naghar, کوٹ لکھپت, Ghawala Colony, تحصیل) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Lahore General Hospital, ghazi metro, فیروزپور روڈ, Ismaial Naghar, کوٹ لکھپت, Ghawala Col). |
| Route-5 | Chongi Amer Sidhu | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-5 | Kot Lakhpat Station | 31.45961 | 74.338547 | OpenStreetMap Nominatim (node/2433376123: کوٹ لکھپت, Peco Road, شبنم کالونی, کوٹ لکھپت, امر سدھو, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنج) | `MATCHED_OSM` | — |
| Route-5 | Treet Blade Factory | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-5 | Mochi Pura Link road | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-5 | Model Town Perchi | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-5 | R-Block Model Town | 31.473461 | 74.33364 | OpenStreetMap Nominatim (way/317474518: R Block Park (Adnan Park), ماڈل ٹاؤن, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `MATCHED_OSM` | — |
| Route-5 | Link Mor Model Town | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-5 | A-Block Markeet | 31.4828 | 74.330328 | OpenStreetMap Nominatim (node/5263679934: Block A Market Place, سرکلر روڈ, گرو ارجن نگر, اُردو بازار, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور) | `MATCHED_OSM` | — |
| Route-5 | Model Town Mor | 31.496136 | 74.332639 | OpenStreetMap Nominatim (node/3254485561: FR-16 Model Town Mor Stop, B/C Diagonal Road, B Block, ماڈل ٹاؤن, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ) | `MATCHED_OSM` | — |
| Route-5 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-5 | Mochi Pura Link Road | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-6 | Nursery Stop | 31.468837 | 74.414096 | OpenStreetMap Nominatim (way/61671150: Nursery, Rehman Villas, Chung Khurad, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `MATCHED_OSM` | — |
| Route-6 | Green Town Bazar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-6 | Choras Tanki | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-6 | `[BLANK]` | — | — | N/A | `BLANK_SOURCE_LABEL` | Blank stop cell in source table; left unmapped. |
| Route-6 | Nala Girja Stop | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-6 | Nursery | 31.468837 | 74.414096 | OpenStreetMap Nominatim (way/61671150: Nursery, Rehman Villas, Chung Khurad, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `MATCHED_OSM` | — |
| Route-6 | Gool chakar ↵ Model Town | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-6 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-6 | Gool Chakar ↵ Model Town | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-7 | Nishtar Colony | 31.419825 | 74.358384 | OpenStreetMap Nominatim (node/2401358326: نشتر کالونی, فیروزپور روڈ, سیٹلائٹ ٹاون, گرین کیپ ہاؤسنگ سکیم, دولو خورد, تحصیل ماڈل ٹاؤن, ضلع لاہور) | `MATCHED_OSM` | — |
| Route-7 | Waheed Colony | 31.51001 | 74.310926 | OpenStreetMap Nominatim (way/23815058: Mian Abdul Waheed Street, مسلم ٹاؤن, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 54357, پاکستان) | `MATCHED_OSM` | — |
| Route-7 | Venus society | 31.437074 | 74.352017 | OpenStreetMap Nominatim (way/716664491: Venus Housing Society Main Blvd, Ghawala Colony, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 042) | `MATCHED_OSM` | — |
| Route-7 | Atteri | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-7 | Bank Stop | 31.472938 | 74.302267 | OpenStreetMap Nominatim (node/4916785716: MCB Islamic Bank, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town, Lahore,) | `MATCHED_OSM` | — |
| Route-7 | Chungi | 31.4488 | 74.353805 | OpenStreetMap Nominatim (way/582686454: Chungi Amar Sidhu Bike Ring, Ismaial Naghar, کوٹ لکھپت, Ghawala Colony, تحصیل ماڈل ٹاؤن, ضلع لاہور, ) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Chungi Amar Sidhu Bike Ring, Ismaial Naghar, کوٹ لکھپت, Ghawala Colony, تحصیل ماڈل ٹاؤن, ض). |
| Route-7 | Ghazi road | 31.469363 | 74.335103 | OpenStreetMap Nominatim (way/705384340: Ghazi Road, دلکشاء گارڈنز, ماڈل ٹاؤن, امر سدھو, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 5460) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Ghazi Road, دلکشاء گارڈنز, ماڈل ٹاؤن, امر سدھو, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پ). |
| Route-7 | Qainchi قینچی | 31.464367 | 74.348214 | OpenStreetMap Nominatim (node/2401358346: قینچی, فیروزپور روڈ, بوستان کالونی, کوٹ لکھپت, امر سدھو, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پن) | `MATCHED_OSM` | — |
| Route-7 | Ghulab Devi | 31.4825 | 74.342215 | OpenStreetMap Nominatim (node/5254181756: Ghulab Devi Chest Hospital, سروس روڈ, والٹن فیلڈ, کوٹ لکھپت, امر سدھو, تحصیل ماڈل ٹاؤن, ضلع لاہور, ل) | `MATCHED_OSM` | — |
| Route-7 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-8 | Shoukat Khanam | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-8 | Shouq Chowk | 31.471183 | 74.302785 | OpenStreetMap Nominatim (node/2641921982: Shouq Chowk Bus Stop, خیابان فردوسی, جوہر ٹاؤن, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 5580) | `MATCHED_OSM` | — |
| Route-8 | Allah Hoo Chowk | 31.469477 | 74.298975 | OpenStreetMap Nominatim (node/126141561: Allah Hoo Chowk, خیابان فردوسی, جوہر ٹاؤن, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 55800, پا) | `MATCHED_OSM` | — |
| Route-8 | Jinnah Hospital | 31.484623 | 74.297108 | OpenStreetMap Nominatim (way/996202526: Jinnah Hospital Lahore, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town, L) | `MATCHED_OSM` | — |
| Route-8 | Fardoos Markeet | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-8 | Hussain Chowk | 31.507523 | 74.349534 | OpenStreetMap Nominatim (node/2419462315: Hussain Chowk, Noor Jahan Road, گلبرگ, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنج) | `MATCHED_OSM` | — |
| Route-8 | Main Markeet | 31.524243 | 74.346072 | OpenStreetMap Nominatim (way/233581678: Main Market, مین مارکیٹ, شاہ جمال, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 57760, پاکستان) | `MATCHED_OSM` | — |
| Route-8 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-8 | Hussian Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-9 | Wapda Town | 31.436878 | 74.269981 | OpenStreetMap Nominatim (node/304242090: Wapda Town, کھمبے, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 54700, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Wapda Town, کھمبے, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 54700, پاکستان). |
| Route-9 | HBL office | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-9 | Kakes & Bakes bakeri | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-9 | Mosque Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-9 | Govt. College | 31.575027 | 74.325162 | OpenStreetMap Nominatim (way/606605236: Government Islamia College - Civil Lines Campus, پریم سٹریٹ, قلعہ گجر سنگھ, بیگم پورہ, تحصیل شالیمار) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Government Islamia College - Civil Lines Campus, پریم سٹریٹ, قلعہ گجر سنگھ, بیگم پورہ, تحص). |
| Route-9 | Wapda Town ↵ Gool Chakar out side | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-9 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-10 | Ghazi Chowk | 31.483951 | 74.386149 | OpenStreetMap Nominatim (node/3224324964: Ghazi Chowk, DHA, Iqbal Park, Charr, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 54791, پاک) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Ghazi Chowk, DHA, Iqbal Park, Charr, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, ). |
| Route-10 | Gondal Chowk | 31.439954 | 74.292662 | OpenStreetMap Nominatim (node/4387536490: Gondal Chowk, کالج روڈ, جوہر ٹاؤن, سمسانی کھوئی, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 547) | `MATCHED_OSM` | — |
| Route-10 | Butt Chowk | 31.443161 | 74.294319 | OpenStreetMap Nominatim (node/14087802902: Butt Chowk, کالج روڈ, جوہر ٹاؤن, سمسانی کھوئی, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 54770) | `MATCHED_OSM` | — |
| Route-10 | Al jannat chowk | 31.494197 | 74.388119 | OpenStreetMap Nominatim (way/699562704: Al Jannat Milk Shop, Nishat Colony Road, Milad Chowk, Askari Flats, Keer, تحصیل لاہور کنٹونمنٹ, ضلع ) | `MATCHED_OSM` | — |
| Route-10 | U M T | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-10 | Khokhar Chowk | 31.469815 | 74.272827 | OpenStreetMap Nominatim (node/4282462889: Khokhar Chowk, Johar Town, جوہر ٹاؤن, سمسانی کھوئی, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, ) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 2 routes (Route-10, Route-12); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: Khokhar Chowk, Johar Town, جوہر ٹاؤن, سمسانی کھوئی, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژ). |
| Route-10 | Ghangh chowkگھنگ | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-10 | Aslam Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-11 | Akbar Chowk | 31.467621 | 74.306911 | OpenStreetMap Nominatim (node/4282268703: Jalal-ud-Din Akbar Chowk, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town,) | `MATCHED_OSM` | — |
| Route-11 | Gormay chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-11 | Nes Pak | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-11 | School Stop | 31.472326 | 74.302138 | OpenStreetMap Nominatim (node/4916785719: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town,) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 4 routes (Route-11, Route-12, Route-18, Route-4); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, M). |
| Route-11 | Beheeka Mor | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-11 | Naqsha Stop | 31.517253 | 74.316236 | OpenStreetMap Nominatim (node/2874255265: Naqsha Stop, Wahdat Road, نئی شاہ کمال کالونی, رحمان پورہ, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, ) | `MATCHED_OSM` | — |
| Route-11 | Muslim town Mor | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-11 | Achra morاچھرہ موڑ | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-11 | Shama Stop | 31.539988 | 74.319284 | OpenStreetMap Nominatim (node/7121833645: Shama, Ashaq Hussain Road, District Jail, شادمان, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 54) | `MATCHED_OSM` | — |
| Route-11 | Abid Markeet | 31.524594 | 74.344776 | OpenStreetMap Nominatim (way/1560752338: Abid Desi Chicken Shop, Shop Number 28, Main Market, Gulberg II, Lahore, Main Market Gulberg II, تحص) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 2 routes (Route-11, Route-18); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: Abid Desi Chicken Shop, Shop Number 28, Main Market, Gulberg II, Lahore, Main Market Gulbe). |
| Route-11 | Ganga ram markeet | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-11 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-12 | Hussaini Markeet | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-12 | CNG Punp | 31.472642 | 74.302398 | OpenStreetMap Nominatim (node/4916785717: Shell Petrol Pump & CNG Station, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Mode) | `MATCHED_OSM` | — |
| Route-12 | Expo Center | 31.463244 | 74.25976 | OpenStreetMap Nominatim (way/620478074: Expo Center, Expo Centre Road, Lahore Expo Centre, سن فلاور ہاؤسنگ سوسائٹی, جوہر ٹاؤن, رسول پور, تحص) | `MATCHED_OSM` | — |
| Route-12 | Khokhar Chowk | 31.469815 | 74.272827 | OpenStreetMap Nominatim (node/4282462889: Khokhar Chowk, Johar Town, جوہر ٹاؤن, سمسانی کھوئی, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, ) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 2 routes (Route-10, Route-12); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: Khokhar Chowk, Johar Town, جوہر ٹاؤن, سمسانی کھوئی, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژ). |
| Route-12 | School Stop | 31.472326 | 74.302138 | OpenStreetMap Nominatim (node/4916785719: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town,) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 4 routes (Route-11, Route-12, Route-18, Route-4); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, M). |
| Route-12 | Doctor Hospital | 31.550041 | 74.276425 | OpenStreetMap Nominatim (node/14277412024: Doctor's Medical Center, Gulshan-e-Ravi Main Blvd, WASA Office, گلشنِ راوی, لاہور, تحصیل لاہور شہر, ) | `NEEDS_CORRIDOR_CONFIRMATION` | Appears on 2 routes (Route-12, Route-16); physical equivalence not auto-assumed. |
| Route-12 | Wafaqi Colonyوفاقی | 31.481735 | 74.290773 | OpenStreetMap Nominatim (node/304965887: Wafaqi Colony, وفاقی کالونی, سمسانی کھوئی, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 56500, پا) | `MATCHED_OSM` | — |
| Route-12 | Punjab University | 31.569937 | 74.308947 | OpenStreetMap Nominatim (way/291409474: پنجاب یونیورسٹی, Bano Bazaar, Mohallah Biyopiyaran, اُردو بازار, لاہور, تحصیل لاہور شہر, ضلع لاہور, ) | `MATCHED_OSM` | — |
| Route-12 | Laal Puli | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-12 | Mall Road | 31.537679 | 74.356501 | OpenStreetMap Nominatim (way/177864566: مال روڈ Mall Road, اپر مال, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 54900, ) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: مال روڈ Mall Road, اپر مال, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجا). |
| Route-12 | Mayo Garden | 31.554822 | 74.349337 | OpenStreetMap Nominatim (way/27791189: Mayo Garden, Mayo Gardens, میّو گارڈنز, لاہور کینٹ, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پن) | `MATCHED_OSM` | — |
| Route-12 | Asif Center | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-12 | Sardar H/S | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-13 | Multan Chungi | 31.496067 | 74.263701 | OpenStreetMap Nominatim (node/674141731: Multan Chungi, Multan Road, ہنجروال, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54570, پ) | `MATCHED_OSM` | — |
| Route-13 | Hathi Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-13 | Mustafa Town | 31.496866 | 74.273114 | OpenStreetMap Nominatim (way/526514754: Mustafa Town, ہدایت اللہ بلاک, مصطفی ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54) | `MATCHED_OSM` | — |
| Route-13 | Kareem Block | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-13 | Sikandar Block | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-13 | Raza Block | 31.529761 | 74.288213 | OpenStreetMap Nominatim (way/327200056: Bait Raza Street, Sharif Park, غازی پارک, Kamran Block, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈوی) | `MATCHED_OSM` | — |
| Route-13 | Science College | 31.494031 | 74.29275 | OpenStreetMap Nominatim (way/1245162563: Department of Space Science, Punjab University Lahore, Maulana Shaukat Ali Road, دھنا سنگھ والا, تحص) | `AMBIGUOUS_MULTIPLE_MATCHES` | 2 distinct OSM candidates returned in Lahore (top: Department of Space Science, Punjab University Lahore, Maulana Shaukat Ali Road, دھنا سنگھ). |
| Route-13 | Shadman under pas | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-13 | Jinnah Bagh Gate | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-13 | Devas Road | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-13 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-14 | Allama Iqbal Town ↵ 4 # Tainkiٹینکی | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-14 | Moon Markeet | 31.475111 | 74.304896 | OpenStreetMap Nominatim (way/333790345: Moon Market, Faisal Town, فیصل ٹاؤن, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 55800, پاکستان) | `MATCHED_OSM` | — |
| Route-14 | Kali Kothi Stop | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-14 | Darbar Stop Sabza Zar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-14 | Ground Stop | 31.515456 | 74.273187 | OpenStreetMap Nominatim (way/622253467: Ground, اعوان ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `MATCHED_OSM` | — |
| Route-14 | Liaqat Chowk | 31.521161 | 74.270102 | OpenStreetMap Nominatim (node/3536188905: Liaqat Chowk, To From Moterway Exit, sabzazar, اعوان ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ) | `MATCHED_OSM` | — |
| Route-14 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-14 | Allama Iqbal Town | 31.510786 | 74.288007 | OpenStreetMap Nominatim (way/1009521435: علامہ اقبال ٹاؤن, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 54570, پاکستان) | `MATCHED_OSM` | — |
| Route-15 | Akbari Store | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-15 | Dubai Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-15 | Kareem Markeet | 31.503357 | 74.281031 | OpenStreetMap Nominatim (way/1245162548: Kareem Market, علامہ اقبال ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `MATCHED_OSM` | — |
| Route-15 | `[BLANK]` | — | — | N/A | `BLANK_SOURCE_LABEL` | Blank stop cell in source table; left unmapped. |
| Route-15 | Multan Road | 31.515655 | 74.276521 | OpenStreetMap Nominatim (way/347276794: Multan Road, زینت بلاک, غازی پارک, اعوان ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Multan Road, زینت بلاک, غازی پارک, اعوان ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈو). |
| Route-15 | Awan Town | 31.503269 | 74.267761 | OpenStreetMap Nominatim (node/934985254: Awan Town, Awan Town Main Road, اعوان ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 5) | `MATCHED_OSM` | — |
| Route-15 | Shah Noor | 31.557793 | 74.312527 | OpenStreetMap Nominatim (way/27641622: Noor Shah Road, تکیہ سردار شاہ, مزنگ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54100, ) | `MATCHED_OSM` | — |
| Route-15 | Kaleem Mor | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-15 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-16 | Ali Hospital | 31.571742 | 74.381112 | OpenStreetMap Nominatim (node/5259747064: Ali Hospital, Shalimar Link Road, Angoori Bagh, Ramgarh, کوٹلی عبدالرحمان, تحصیل شالیمار, ضلع لاہور,) | `AMBIGUOUS_MULTIPLE_MATCHES` | 2 distinct OSM candidates returned in Lahore (top: Ali Hospital, Shalimar Link Road, Angoori Bagh, Ramgarh, کوٹلی عبدالرحمان, تحصیل شالیمار, ). |
| Route-16 | Rai wand By Pas | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-16 | Pasco Society | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-16 | EME | 31.428861 | 74.213111 | OpenStreetMap Nominatim (way/315369843: EME, Agrics Town, نوازش آباد, تحصیل رائے ونڈ, ضلع لاہور, لاہور ڈویژن, پنجاب, 53710, پاکستان) | `MATCHED_OSM` | — |
| Route-16 | Shah Pur Kanjaraan | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-16 | Park View | 31.451341 | 74.430651 | OpenStreetMap Nominatim (way/1267814863: Lake View Park, Sector B, لاہور, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 54000, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Lake View Park, Sector B, لاہور, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, 5400). |
| Route-16 | Thokar | 31.472022 | 74.240428 | OpenStreetMap Nominatim (node/4503751489: Thokar, Multan Road, ہنجروال, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54570, پاکستان) | `MATCHED_OSM` | — |
| Route-16 | Doctor Hospital | 31.550041 | 74.276425 | OpenStreetMap Nominatim (node/14277412024: Doctor's Medical Center, Gulshan-e-Ravi Main Blvd, WASA Office, گلشنِ راوی, لاہور, تحصیل لاہور شہر, ) | `NEEDS_CORRIDOR_CONFIRMATION` | Appears on 2 routes (Route-12, Route-16); physical equivalence not auto-assumed. |
| Route-16 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-16 | Rai Wand by Pas | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-17 | Orphanage | 31.55661 | 74.302757 | OpenStreetMap Nominatim (way/762198672: Anjuman Himayat-e-Islam Orphanage, راج گڑھ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, پ) | `MATCHED_OSM` | — |
| Route-17 | Shahzan Factory | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-17 | Niazi Adda | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-17 | Band road | 31.608965 | 74.352473 | OpenStreetMap Nominatim (way/231991830: بند روڈ, حنیف پارک, بادامی باغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54890, پاکستا) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: بند روڈ, حنیف پارک, بادامی باغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 548). |
| Route-17 | Double Road | 31.591244 | 74.302 | OpenStreetMap Nominatim (way/1228910397: Double Road, Ravi Park, کریم پارک, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54100, پاک) | `MATCHED_OSM` | — |
| Route-17 | Park Stop Mini Market | 31.520909 | 74.351331 | OpenStreetMap Nominatim (way/543233370: Mini Market Park, گلبرگ, لاہور, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `MATCHED_OSM` | — |
| Route-17 | Park Stop | 31.501442 | 74.408737 | OpenStreetMap Nominatim (way/290174673: باغ, Ali Park, Keer, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: باغ, Ali Park, Keer, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان). |
| Route-17 | Shanai Mall | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-17 | Saman Abad Mor | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-17 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-17 | Park Stop Mini Markeet | 31.520909 | 74.351331 | OpenStreetMap Nominatim (way/543233370: Mini Market Park, گلبرگ, لاہور, تحصیل لاہور کنٹونمنٹ, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `MATCHED_OSM` | — |
| Route-17 | Bouble road | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-17 | Band Road | 31.608965 | 74.352473 | OpenStreetMap Nominatim (way/231991830: بند روڈ, حنیف پارک, بادامی باغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54890, پاکستا) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: بند روڈ, حنیف پارک, بادامی باغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 548). |
| Route-18 | Pehla Gool Chakar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Second Gool Chakar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Bohar Wala Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Choudhry Colony | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Shabab Chowk | 31.531025 | 74.300958 | OpenStreetMap Nominatim (node/1886594156: Shabab Chowk, اسٹریٹ 11, جناح کالونی سمن آباد, پاککی ٹھٹھی, لاہور, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور) | `MATCHED_OSM` | — |
| Route-18 | Pakki Thathi | 31.520038 | 74.29145 | OpenStreetMap Nominatim (node/3536264922: نیشنل بینک آف پاکستان, مین بولیوارڈ علامہ اقبال ٹاؤن, جہانزیب بلاک, غازی پارک, علامہ اقبال ٹاؤن, لاہ) | `MATCHED_OSM` | — |
| Route-18 | Bastami Road | 31.534221 | 74.296405 | OpenStreetMap Nominatim (way/27407898: Bastami Road, جناح کالونی سمن آباد, نواں کوٹ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب,) | `MATCHED_OSM` | — |
| Route-18 | Shairan Wali Kothi ↵ شیرانواں ولالی کوٹھی | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | School Stop | 31.472326 | 74.302138 | OpenStreetMap Nominatim (node/4916785719: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town,) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 4 routes (Route-11, Route-12, Route-18, Route-4); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: American Lycetuff School, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, M). |
| Route-18 | Gool Chakar Nala | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Ponch Road Islamia | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Islamia Park ↵ 1st Gool Chakar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Mosque | 31.501713 | 74.26944 | OpenStreetMap Nominatim (way/1345937259: Mosque, علامہ اقبال ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 2 distinct OSM candidates returned in Lahore (top: Mosque, علامہ اقبال ٹاؤن, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان). |
| Route-18 | Quarter | 31.500086 | 74.383372 | OpenStreetMap Nominatim (node/10248120909: 40 Quarter,R.A.Bazaar, Lahore Cantt, Pakistan, 0, Link RA Bazar Road, Askari Flats, لاہور کینٹ, تحصی) | `AMBIGUOUS_MULTIPLE_MATCHES` | 2 distinct OSM candidates returned in Lahore (top: 40 Quarter,R.A.Bazaar, Lahore Cantt, Pakistan, 0, Link RA Bazar Road, Askari Flats, لاہور ). |
| Route-18 | Chaborji | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Mian Sb | 31.584017 | 74.326137 | OpenStreetMap Nominatim (node/8952895533: Katri Mian Mohammad Nadir, اندرون شہر لاہور, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, ) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Katri Mian Mohammad Nadir, اندرون شہر لاہور, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژ). |
| Route-18 | Abid Markeet | 31.524594 | 74.344776 | OpenStreetMap Nominatim (way/1560752338: Abid Desi Chicken Shop, Shop Number 28, Main Market, Gulberg II, Lahore, Main Market Gulberg II, تحص) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 2 routes (Route-11, Route-18); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: Abid Desi Chicken Shop, Shop Number 28, Main Market, Gulberg II, Lahore, Main Market Gulbe). |
| Route-18 | Waris Road | 31.548622 | 74.319837 | OpenStreetMap Nominatim (way/27641462: Waris Road, شادمان, تحصیل ماڈل ٹاؤن, ضلع لاہور, لاہور ڈویژن, پنجاب, 54100, پاکستان) | `MATCHED_OSM` | — |
| Route-18 | Ganga Raam | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | Shimla Phari | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-18 | `[BLANK]` | — | — | N/A | `BLANK_SOURCE_LABEL` | Blank stop cell in source table; left unmapped. |
| Route-18 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-18 | 0 | — | — | N/A | `AMBIGUOUS_SOURCE_LABEL` | Source cell literally '0' on Route-18 afternoon 4:17; cannot geocode. |
| Route-19 | Local Govt. Complex | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-19 | Main Bazar Islam pura | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-19 | District Kachari | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-19 | Anar Kali | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-19 | Chaman Ice Cream | 31.479489 | 74.300554 | OpenStreetMap Nominatim (node/4916785687: Chaman Ice Cream, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model town, Lahore,) | `AMBIGUOUS_MULTIPLE_MATCHES` | 2 distinct OSM candidates returned in Lahore (top: Chaman Ice Cream, Maulana Shaukat Ali Road, 72 MB Floor Zainab tower, Link road, Model tow). |
| Route-19 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-20 | Kot Abdul Malik | 31.623401 | 74.233962 | OpenStreetMap Nominatim (node/2517404561: کوٹ عبد المالک, تحصیل فیروزوالہ, ضلع شیخوپورہ, لاہور ڈویژن, پنجاب, 54950, پاکستان) | `MATCHED_OSM` | — |
| Route-20 | Baddu Puli | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-20 | Beghum Kot | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-20 | Yousaf Park | 31.571906 | 74.333223 | OpenStreetMap Nominatim (way/905990561: Haji Yousaf Market, Tagore Park, قلعہ گجر سنگھ, بیگم پورہ, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پن) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Haji Yousaf Market, Tagore Park, قلعہ گجر سنگھ, بیگم پورہ, تحصیل شالیمار, ضلع لاہور, لاہور). |
| Route-20 | Rustam Factory | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-20 | 25 # Stop | 31.519138 | 74.31487 | OpenStreetMap Nominatim (way/606849209: To Frm Naqsha Stop Wahat Rd, وحدت کالونی, نئی شاہ کمال کالونی, رحمان پورہ, تحصیل ماڈل ٹاؤن, ضلع لاہو) | `MATCHED_OSM` | — |
| Route-20 | G A Musa | 31.617128 | 74.296839 | OpenStreetMap Nominatim (way/26528465: Old G.T. Road, جیا موسیٰ, شاہدره باغ, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54950, پاکستان) | `MATCHED_OSM` | — |
| Route-20 | Ring Road | 31.575851 | 74.434716 | OpenStreetMap Nominatim (way/1570676651: Ring Road Garden, قلندر پورہ, کوٹلی غازی, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | Appears on 3 routes (Route-1, Route-2, Route-20); physical equivalence not auto-assumed. 3 distinct OSM candidates returned in Lahore (top: Ring Road Garden, قلندر پورہ, کوٹلی غازی, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, پا). |
| Route-20 | Amir Road | 31.606823 | 74.342082 | OpenStreetMap Nominatim (way/322481431: Amir Road, شاد باٰغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54890, پاکستان) | `AMBIGUOUS_MULTIPLE_MATCHES` | 3 distinct OSM candidates returned in Lahore (top: Amir Road, شاد باٰغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54890, پاکستان). |
| Route-20 | Shad Bagh Gol Chakar | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-20 | New Shad Bagh | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-20 | Taj Pura | 31.558986 | 74.399934 | OpenStreetMap Nominatim (way/25237862: Taj Pura, تنویر آباد, غازى آباد, بیگم پورہ, تحصیل شالیمار, ضلع لاہور, لاہور ڈویژن, پنجاب, 54840, پاک) | `MATCHED_OSM` | — |
| Route-20 | Na Khuda Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-20 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-21 | Narowal Chowk | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-21 | Offier Mil | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-21 | Ravi Riyan | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-21 | KSK Pump/ Tool Plaza | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-21 | Imamia Colony/Phatak | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-21 | Lari Adda | 31.596004 | 74.31488 | OpenStreetMap Nominatim (node/4912575643: Ghousia Masjid Lari Adda, سرکلر روڈ, بیلہ بستی رام, قلعہ لچمن سنگھ, تحصیل لاہور شہر, ضلع لاہور, لاہو) | `MATCHED_OSM` | — |
| Route-21 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
| Route-22 | Matchis Factory | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-22 | Thana Stop | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-22 | Shadi Hall | 31.599364 | 74.342176 | OpenStreetMap Nominatim (way/904210065: Noor Mahal Shadi Hall, Triple Road, Shad Bagh, شاد باٰغ, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈو) | `MATCHED_OSM` | — |
| Route-22 | Station Shahdra | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-22 | Kachari Stop | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-22 | Shahdra Mor | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-22 | Kasur Pura | 31.592512 | 74.303201 | OpenStreetMap Nominatim (node/4503796497: Kasur pura, Old Ravi Road, Ravi Park, کریم پارک, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنج) | `MATCHED_OSM` | — |
| Route-22 | Metro Stop | 31.596719 | 74.298147 | OpenStreetMap Nominatim (way/500080231: METRO, گرینڈ ٹرنک روڈ, جیا موسیٰ, شاہدره باغ, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجاب, 54950,) | `AMBIGUOUS_MULTIPLE_MATCHES` | 2 distinct OSM candidates returned in Lahore (top: METRO, گرینڈ ٹرنک روڈ, جیا موسیٰ, شاہدره باغ, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنج). |
| Route-22 | Data Darbar | 31.578932 | 74.303719 | OpenStreetMap Nominatim (relation/8430689: داتا دربار, زیلدار روڈ, محلّہ ہجویری, بلال گنج, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن, پنجا) | `MATCHED_OSM` | — |
| Route-22 | Shalami Markeet | — | — | OpenStreetMap Nominatim | `NOT_FOUND` | No bounding-box match in OSM Nominatim; requires manual coordinate verification. |
| Route-22 | Delhi Gate | 31.582066 | 74.326326 | OpenStreetMap Nominatim (way/468148454: دہلی گیٹ, Shahi Guzargah, چرخ گراں, اندرون شہر لاہور, لاہور, تحصیل لاہور شہر, ضلع لاہور, لاہور ڈویژن) | `MATCHED_OSM` | — |
| Route-22 | UET | 31.57993 | 74.3561 | OpenStreetMap / Wikipedia UET Lahore Main Campus | `VERIFIED` | — |
