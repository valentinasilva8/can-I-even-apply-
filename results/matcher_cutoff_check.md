# Matcher cutoff check on 20 new names (D-048)

Cutoff `NOT_FOUND_BELOW = 0.6`. Correct: 16 of 20.

| Name typed | Kind | Should resolve to | Status | Confidence | Matcher answer | Outcome |
|---|---|---|---|---:|---|---|
| Etsy | small or mid-size company | Etsy, Inc. | found (exact) | 1.00 | Etsy, Inc. | correct |
| Squarespace | small or mid-size company | SQUARESPACE, INC. | found (exact) | 1.00 | SQUARESPACE, INC. | correct |
| Zocdoc | small or mid-size company | ZOCDOC, INC. | found (exact) | 1.00 | ZOCDOC, INC. | correct |
| Peloton | small or mid-size company | Peloton Interactive, Inc. | found (exact) | 0.72 | Peloton Group, LLC | WRONG family |
| Warby Parker | small or mid-size company | WARBY PARKER INC. | found (exact) | 1.00 | WARBY PARKER INC. | correct |
| Plaid | startup | Plaid, Inc. | found (exact) | 1.00 | Plaid, Inc. | correct |
| Rippling | startup | People Center, Inc. d/b/a Rippling | not_found (fuzzy) | 0.36 | (closest: Tripalink, Corp.) | miss (not found) |
| Mercury | startup | Mercury Technologies, Inc. | found (exact) | 0.89 | Mercury Technologies, Inc. | correct |
| Anduril | startup | Anduril Industries, Inc. | found (fuzzy) | 0.91 | Anduril Industries, Inc. | correct |
| The Washington Post | media | WP Company LLC | not_found (fuzzy) | 0.50 | (closest: TSMC Arizona Corporation) | miss (not found) |
| Conde Nast | media | Advance Magazine Publishers Inc. | not_found (fuzzy) | 0.39 | (closest: SNAP INC.) | miss (not found) |
| NBCUniversal | media | NBCUniversal Media, LLC | found (fuzzy) | 0.74 | NBCUniversal Media, LLC | correct |
| Vox Media | media | Vox Media, LLC | found (exact) | 1.00 | Vox Media, LLC | correct |
| Bain & Company | consulting | BAIN & COMPANY, INC. | found (exact) | 1.00 | BAIN & COMPANY, INC. | correct |
| Oliver Wyman | consulting | Oliver Wyman, LLC | found (exact) | 1.00 | Oliver Wyman, LLC | correct |
| Slalom | consulting | Slalom, Inc. | found (exact) | 1.00 | Slalom, Inc. | correct |
| Booz Allen Hamilton | consulting | Booz Allen Hamilton Inc. | found (exact) | 1.00 | Booz Allen Hamilton Inc. | correct |
| Brimvale Analytics | invented | not found | not_found (fuzzy) | 0.37 | (closest: Kroll Bond Rating Agency, LLC) | correct |
| Quorinth Systems | invented | not found | not_found (fuzzy) | 0.44 | (closest: Orbit Systems Inc) | correct |
| Tessaly Data Works | invented | not found | not_found (fuzzy) | 0.33 | (closest: Arista Networks, Inc.) | correct |
