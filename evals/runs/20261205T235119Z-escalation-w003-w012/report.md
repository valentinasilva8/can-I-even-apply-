# Escalation re-run 20261205T235119Z-escalation-w003-w012

Estimate $0.0423. Table spend $0.0218. Cap $5.

Both sentences came back `no_sponsorship_offered` on all three low-effort subsets, so the high-effort escalation did not fire. There was no disagreement left to resolve. Call latency was about 2.3s on each low-effort call. Escalation latency is 0. The earlier consistency run had run 1 as `silent` on both, and the high-effort rerun of that run timed out.

| id | gold | verdict | escalation fired | escalation latency | disagreement resolved | timed out | fallback |
|---|---|---|---|---|---|---|---|
| w003 | no_sponsorship_offered / OPEN WITH RISK | OPEN WITH RISK | False | 0.0s | True | False | False |
| w012 | no_sponsorship_offered / OPEN WITH RISK | OPEN WITH RISK | False | 0.0s | True | False | False |
