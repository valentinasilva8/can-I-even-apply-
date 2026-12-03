# Family sample for review (D-047)

DB `fy2023-2026-v1`. 25 families drawn at random from the 3,868 families with more than one legal-entity name, using Python `random.Random(42).sample` over families ordered by `family_id`. Re-run: `python scripts/family_sample.py --seed 42`.

Filings are certified LCAs after dedup (D-020); H-1B is the H-1B subset. `how` says why the names were joined: `fein` (same modal employer ID), `prefix` (big-filer brand prefix), `fein+prefix` (both), or `override` (data/family_overrides.yaml).

To flag a bad merge, note the family number and the names that do not belong.

## 1. Johns Hopkins University (family 212, how: fein+prefix)

3 names, 838 filings, 835 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Johns Hopkins University | 820 | 817 |
| Johns Hopkins University Applied Physics Laboratory | 11 | 11 |
| Johns Hopkins University Applied Physics Lab | 7 | 7 |

## 2. AIRBNB, INC. (family 229, how: prefix)

2 names, 776 filings, 752 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| AIRBNB, INC. | 772 | 748 |
| AIRBNB PAYMENTS, INC. | 4 | 4 |

## 3. PURE STORAGE, INC. (family 261, how: fein)

2 names, 686 filings, 680 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| PURE STORAGE, INC. | 532 | 528 |
| Everpure, Inc. | 154 | 152 |

## 4. Vanderbilt University (family 288, how: prefix)

3 names, 631 filings, 627 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Vanderbilt University | 341 | 341 |
| Vanderbilt University Medical Center | 289 | 285 |
| Vanderbilt University of Medical Center | 1 | 1 |

## 5. Raas Infotek LLC (family 1038, how: fein)

2 names, 201 filings, 201 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Raas Infotek LLC | 196 | 196 |
| Raasinfotek LLC | 5 | 5 |

## 6. KINGSTON TECHNOLOGIES INC (family 1133, how: prefix)

5 names, 188 filings, 188 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| KINGSTON TECHNOLOGIES INC | 181 | 181 |
| KINGSTON INFRASTRUCTURE PARTNERS LLC | 3 | 3 |
| Kingston Alliance LLC | 2 | 2 |
| KINGSTON PETROLEUM LLC | 1 | 1 |
| Kingston Brass Inc. | 1 | 1 |

## 7. ZENSOFT LLC (family 1266, how: prefix)

2 names, 169 filings, 169 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| ZENSOFT LLC | 102 | 102 |
| Zensoft IT Solutions Inc. | 67 | 67 |

## 8. Cloudbridge Solutions Inc (family 1446, how: fein)

2 names, 150 filings, 150 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Cloudbridge Solutions Inc | 106 | 106 |
| Cloud Bridge Solutions Inc | 44 | 44 |

## 9. Moelis & Company Group LP (family 2052, how: prefix)

2 names, 112 filings, 102 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Moelis & Company Group LP | 111 | 101 |
| Moelis Asset Management LP | 1 | 1 |

## 10. Concora Credit Inc. (family 5291, how: fein)

2 names, 45 filings, 45 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Concora Credit Inc. | 28 | 28 |
| Genesis FS Card Services, Inc. | 17 | 17 |

## 11. County of Santa Cruz, Nogales Unified School District 1 (family 5532, how: fein)

3 names, 43 filings, 43 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| County of Santa Cruz, Nogales Unified School District 1 | 39 | 39 |
| County of Santa Cruz, Nogales Unified School District No 1 | 2 | 2 |
| Nogales Unified School District | 2 | 2 |

## 12. Toyota Motor North America, Inc. (TMNA) (family 6029, how: fein)

2 names, 40 filings, 39 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Toyota Motor North America, Inc. (TMNA) | 26 | 25 |
| Toyota Motor North America, Inc. | 14 | 14 |

## 13. Kansas City Southern Railway Company (family 6712, how: fein)

2 names, 35 filings, 35 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Kansas City Southern Railway Company | 34 | 34 |
| Kansas City Southern RailwayCompany | 1 | 1 |

## 14. PE Services (family 8125, how: fein)

2 names, 28 filings, 28 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| PE Services | 18 | 18 |
| Wright Engineers | 10 | 10 |

## 15. Odys Aviation, Inc. (family 15431, how: fein)

2 names, 12 filings, 11 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Odys Aviation, Inc. | 9 | 8 |
| Odys Aviation, Inc. f/k/a Craft Aerospace Technologies, Inc. | 3 | 3 |

## 16. H2 Hospital Associates LLC (family 20256, how: fein)

2 names, 8 filings, 8 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| H2 Hospital Associates LLC | 5 | 5 |
| HHA Associates LLC | 3 | 3 |

## 17. ROUNDUP MEMORIAL HOSPITAL ASSOCIA (family 23135, how: fein)

2 names, 7 filings, 7 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| ROUNDUP MEMORIAL HOSPITAL ASSOCIA | 5 | 5 |
| Roundup Memorial Hospital Association | 2 | 2 |

## 18. SHL Medical LLC (family 26043, how: fein)

3 names, 6 filings, 6 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| SHL Medical LLC | 3 | 3 |
| SHL Medical US Manufacturing LLC | 2 | 2 |
| SHL Medical US Manufacturing LLC f/k/a SHL Medical LLC | 1 | 1 |

## 19. Perelson Weiner Associates CPA (family 29396, how: fein)

3 names, 5 filings, 5 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Perelson Weiner Associates CPA | 3 | 3 |
| Perelson Weiner Accountants and Advisors, Inc. | 1 | 1 |
| Perelson Weiner LLP | 1 | 1 |

## 20. Cato Research LLC (family 26806, how: fein)

2 names, 5 filings, 5 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Cato Research LLC | 4 | 4 |
| Allucent US LLC | 1 | 1 |

## 21. Connecticut Municipal Electrical Energy Cooperative (CMEEC) (family 32147, how: fein)

2 names, 4 filings, 4 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Connecticut Municipal Electric Energy Cooperative (CMEEC) | 2 | 2 |
| Connecticut Municipal Electrical Energy Cooperative (CMEEC) | 2 | 2 |

## 22. Avesta Medical Management LLC (family 38254, how: fein)

2 names, 3 filings, 3 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Avesta Medical Management LLC | 2 | 2 |
| Avesta Mental Health | 1 | 1 |

## 23. American Furniture Rental (family 37760, how: fein)

2 names, 3 filings, 3 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| American Furniture Rental | 2 | 2 |
| American Furniture Rentals, Inc. | 1 | 1 |

## 24. Atlantic Sintered, Inc. (family 38180, how: fein)

2 names, 3 filings, 3 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Atlantic Sintered, Inc. | 2 | 2 |
| Capstan Atlantic | 1 | 1 |

## 25. King Street Mangement LLC (family 59237, how: fein)

2 names, 2 filings, 2 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| King Street Management LLC | 1 | 1 |
| King Street Mangement LLC | 1 | 1 |
