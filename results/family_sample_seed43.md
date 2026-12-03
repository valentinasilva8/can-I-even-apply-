# Family sample for review (D-047)

DB `fy2023-2026-v2`. 25 families drawn at random from the 3,890 families with more than one legal-entity name, using Python `random.Random(43).sample` over families ordered by `family_id`. Re-run: `python scripts/family_sample.py --seed 43`.

Filings are certified LCAs counted once per case, from the latest file in which the case was plain Certified (D-051). H-1B is the H-1B subset. `how` says why the names were joined: `fein` (same modal employer ID), `prefix` (big-filer brand prefix), `fein+prefix` (both), or `override` (data/family_overrides.yaml).

To flag a bad merge, note the family number and the names that do not belong.

## 1. Indiana University Indianapolis (family 166, how: fein)

4 names, 1,061 filings, 1,057 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Indiana University | 436 | 436 |
| Indiana University Indianapolis | 355 | 353 |
| Indiana University Purdue University Indianapolis | 269 | 267 |
| South Carolina Sea Grant Consortium | 1 | 1 |

## 2. Louisiana State University and A&M College (family 447, how: fein)

10 names, 441 filings, 438 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Louisiana State University and A&M College | 278 | 275 |
| LSU Agricultural Center | 84 | 84 |
| Louisiana State University in Shreveport | 40 | 40 |
| LSU - Pennington Biomedical Research Center | 16 | 16 |
| Louisiana State University at Alexandria | 11 | 11 |
| Pennington Biomedical Research Center | 5 | 5 |
| Louisiana State University A&M College | 3 | 3 |
| Louisiana State University | 2 | 2 |
| Louisiana State University and & College | 1 | 1 |
| Louisiana State University at Eunice | 1 | 1 |

## 3. H-TOWN TECHNOLOGIES INC (family 1422, how: fein)

3 names, 158 filings, 158 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| H-TOWN TECHNOLOGIES INC | 156 | 156 |
| H-TOWN TECHNOLOGIES NC | 1 | 1 |
| H-TOWN TECNOLOGIES INC | 1 | 1 |

## 4. LendingTree, LLC (family 2729, how: fein)

2 names, 91 filings, 89 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| LendingTree, LLC | 86 | 84 |
| Lending Tree, LLC | 5 | 5 |

## 5. WEST SUBURBAN MEDICAL CENTER (family 9481, how: fein)

3 names, 24 filings, 24 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| WEST SUBURBAN MEDICAL CENTER | 17 | 17 |
| RESILIENCE HEALTHCARE CHICAGO | 6 | 6 |
| RESILIENCE HEALTHCARE - WEST SUBURBAN MEDICAL CENTER, LLC | 1 | 1 |

## 6. Pike Engineering MI, LLC (family 13535, how: fein)

2 names, 15 filings, 15 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Pike Engineering LLC | 12 | 12 |
| Pike Engineering MI, LLC | 3 | 3 |

## 7. Sony Pictures Television Inc. (family 13614, how: fein)

2 names, 15 filings, 15 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Sony Pictures Television Inc. | 13 | 13 |
| Sony Picture Television, Inc. | 2 | 2 |

## 8. Ivy Tech Solutions, Inc. (family 16708, how: fein)

2 names, 11 filings, 11 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| IvyTech Solutions, Inc | 10 | 10 |
| Ivy Tech Solutions, Inc. | 1 | 1 |

## 9. Wispr AI, Inc. (family 18491, how: fein)

2 names, 10 filings, 10 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Wispr AI, Inc. | 8 | 8 |
| Wispr Al Inc | 2 | 2 |

## 10. LLOYD'S REGISTER NORTH AMERICA, INC. (family 17912, how: fein)

2 names, 10 filings, 10 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| LLOYD'S REGISTER NORTH AMERICA, INC. | 7 | 7 |
| Lloyds Register North America Inc. | 3 | 3 |

## 11. El Paso County Hospital District (family 20631, how: fein)

2 names, 8 filings, 8 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| El Paso County Hospital District | 7 | 7 |
| EL PASO COUNTY HOSPITAL | 1 | 1 |

## 12. Standing Rock - Rock Creek School (family 21497, how: fein)

2 names, 8 filings, 8 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Standing Rock - Rock Creek School | 7 | 7 |
| ROCK CREEK GRANT SCHOOL | 1 | 1 |

## 13. TELUS Agriculture & Consumer Goods US Inc. (family 23984, how: fein)

2 names, 7 filings, 6 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| TELUS Agriculture US Inc. | 4 | 3 |
| TELUS Agriculture & Consumer Goods US Inc. | 3 | 3 |

## 14. Prime Healthcare Services Internal Medicine of Morris County (family 25628, how: fein)

2 names, 6 filings, 6 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Internal Medicine of Morris County, LLC | 5 | 5 |
| Prime Healthcare Services Internal Medicine of Morris County | 1 | 1 |

## 15. advancr smile dental creator llc (family 27324, how: fein)

2 names, 5 filings, 5 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| advancr smile dental creator llc | 3 | 3 |
| ADVANCE SMILE DENTAL CREATOR LLC | 2 | 2 |

## 16. Bozeman Deaconess Health Services (family 27854, how: fein)

2 names, 5 filings, 5 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Bozeman Deaconess Health Services | 3 | 3 |
| Bozeman Health Deaconess Hospital | 2 | 2 |

## 17. Haycon (family 28923, how: fein)

2 names, 5 filings, 5 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Haycon | 3 | 3 |
| Haycon Building LLC | 2 | 2 |

## 18. MAS HVAC Inc. (family 34112, how: fein)

2 names, 4 filings, 4 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| MAS HVAC Inc. | 3 | 3 |
| Gradian, LLC | 1 | 1 |

## 19. Camp IHC, Inc. (family 32577, how: fein)

2 names, 4 filings, 1 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Camp IHC, Inc. | 2 | 0 |
| Penn Camps Inc. | 2 | 1 |

## 20. The Health Care Authority of the City of Anniston (family 34260, how: fein)

2 names, 4 filings, 4 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| THE HEALTHCARE AUTHORITY OF THE CITY OF ANNISTON | 3 | 3 |
| The Health Care Authority of the City of Anniston | 1 | 1 |

## 21. Daydream (family 40805, how: fein)

2 names, 3 filings, 3 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Daydream | 2 | 2 |
| Dahlia Labs Inc | 1 | 1 |

## 22. KTX Group US Corp. (family 43789, how: fein)

2 names, 3 filings, 3 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| KTX Group US Corp. | 2 | 2 |
| KTX America Corporation | 1 | 1 |

## 23. The Burson Group LLC (family 51766, how: fein)

2 names, 2 filings, 2 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| BCW LLC | 1 | 1 |
| The Burson Group LLC | 1 | 1 |

## 24. WRA Engineering LLC (family 70963, how: fein)

2 names, 2 filings, 2 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| WRA Engineering LLC | 1 | 1 |
| Water Resource Associates | 1 | 1 |

## 25. Harrow Health, Inc. (family 58286, how: fein)

2 names, 2 filings, 2 H-1B.

| Name as filed | Filings | H-1B |
|---|---:|---:|
| Harrow Health, Inc. | 1 | 1 |
| Harrow, Inc. | 1 | 1 |
