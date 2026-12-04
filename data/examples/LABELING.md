# Labeling real_sentences.csv

One row is one sentence from a real posting. You choose the label. The checker is `python scripts/validate_examples.py`. It accepts only the six label names below, and it rejects a duplicate id or an empty sentence. `mandatory` must be `yes` or `no` on `citizenship_or_clearance_required`, and `na` on every other label.

The examples in this guide are made up. Copy the real sentence into `text`. Leave the wording as it is, on one line. Where the original has a long dash, write ` - `.

## Quick reference

| label | Use it when the sentence | mandatory |
|---|---|---|
| `citizenship_or_clearance_required` | requires US citizenship, US person status, or a security clearance for this role, or prefers that. A requirement that applies only to a future or different role is `mandatory` `no` | `yes` if required for this role, `no` if preferred, beneficial, or only for a future or different role |
| `excludes_f1_students` | names F-1, OPT, or CPT as excluded, rules out future sponsorship, or screens out people who need sponsorship | `na` |
| `no_sponsorship_offered` | says sponsorship is not offered, with no future wording and no F-1, OPT, or CPT | `na` |
| `authorized_to_work_only` | asks for US work authorization and does not mention sponsorship, OPT, or CPT | `na` |
| `explicitly_welcomes` | offers sponsorship, welcomes OPT or CPT, or says US work authorization is not required | `na` |
| `silent` | says nothing about work authorization, including the federal I-9 line, a bare heading, and every other case in the silent list | `na` |

`mandatory` applies only to `citizenship_or_clearance_required`: `yes` means required, `no` means preferred or beneficial. Every other label is `na`. The checker rejects anything else.

Boundary: if a refusal mentions the future or names F-1, OPT, or CPT, it is `excludes_f1_students`. If it does not, it is `no_sponsorship_offered`.

Label the sentence on its own. Another sentence in the same posting does not change this row.

Mixed sentence: keep the more restrictive part. In `notes`, write `mixed:` and the other part, for example `mixed: also welcomes CPT`.

Most restrictive first: required citizenship or clearance, then excludes F-1 students, then no sponsorship offered, then work authorization only, then an explicit welcome, then preferred clearance, then silent. Preferred or beneficial clearance does not outrank another label in the same sentence. Note it as `mixed: clearance preferred`.

| column | what to write |
|---|---|
| `id` | unique and not empty, such as `s01`, `s02` |
| `company` | employer name |
| `role_title` | job title |
| `role_type` | `internship` or `full_time` |
| `text` | the sentence, not empty |
| `evidence_source` | `employer_text` when it is in the job description; `platform_field` when it is a board summary, badge, or header |
| `label` | one name from the table above |
| `mandatory` | `yes`, `no`, or `na` |
| `source_url` | posting URL, or leave blank |
| `notes` | blank, a `mixed:` note, or `E-Verify participant` |

The label in this file is `silent`. `NOT MENTIONED` is a later verdict for a whole posting, not a value here.

## The six labels

### citizenship_or_clearance_required

The sentence requires US citizenship, US person status, or a security clearance, or it says that status is preferred or beneficial. ITAR or export control belongs here when the same sentence limits who may do the job (US persons only, or required). Set `mandatory` to `yes` when it is required, and to `no` when it is preferred or beneficial.

The build spec calls this category mandatory only. This file still uses the same label for a preference, and records the difference in `mandatory`.

- "Applicants for this role must be United States citizens." `mandatory` `yes`
- "An active Top Secret clearance is required before the start date." `mandatory` `yes`
- "A security clearance is beneficial for this team." `mandatory` `no`
- "A full-time role after this internship, in a different group, might require eligibility for a security clearance." `mandatory` `no`, because the requirement is for a different role

### excludes_f1_students

The sentence names F-1, OPT, or CPT as excluded or not supported, rules out sponsorship in the future however it is worded, or screens out candidates who need sponsorship. Future need is implied. Hedged wording still counts. The card says "This posting excludes students on F-1 visas (including OPT and CPT)" and quotes the sentence. `mandatory` is `na`.

- "We are unfortunately unable to offer OPT/CPT sponsorship for this internship."
- "This includes, but is not limited to, support of H-1B, TN, O-1, green card or F-1 e.g. EAD, OPT, CPT."
- "Visa sponsorship is not available for this role, now or in the future."
- "The company may not be able to employ candidates for this role ... or support future H-1B sponsorship."
- "Applicants must be legally authorized to work in the United States at the time of hire and must maintain such authorization for the duration of their employment without the need for employer sponsorship or a STEM extension."
- "Candidates requiring sponsorship will not be considered."

### no_sponsorship_offered

The sentence says sponsorship is not offered, and it does not mention the future or name F-1, OPT, or CPT. The student can likely work here on OPT or CPT, but the employer will not sponsor an H-1B later. CPT keeps the return-offer warning. OPT and STEM OPT keep the short-term warning. `mandatory` is `na`.

- "Visa sponsorship is not available for this role."
- "CPG does not sponsor visas."
- "No H-1B sponsorship."

### authorized_to_work_only

The sentence asks for US work authorization and does not mention sponsorship, OPT, or CPT. Students on CPT and OPT are authorized to work, so this sentence is not a citizenship block. `mandatory` is `na`.

- "You must already be authorized to work in the United States."
- "Proof of US work authorization is a condition of employment."
- "The person hired will need current authorization to work in the US."

### explicitly_welcomes

The sentence offers sponsorship, welcomes OPT or CPT, or says that US work authorization is not required. `mandatory` is `na`.

- "Students on OPT and CPT are welcome to apply."
- "The team sponsors H-1B status for qualified new hires."
- "STEM OPT candidates are encouraged to apply for this internship."
- "US work authorization is not required."

### silent

The sentence says nothing about work authorization. Ordinary job text is silent, and so is every case in the list below. `mandatory` is `na`.

- "You will write Python and SQL with a team of four analysts."
- "The internship lasts twelve weeks and starts in June."
- "Reports in this role go to the finance director."

## One sentence, one label

Read the sentence by itself. If the posting has a citizenship line somewhere else, this row stays silent when this sentence is about the work. If this sentence is the citizenship line, label it here even when the rest of the posting is ordinary.

## Mixed sentences

Some sentences do two things. Keep the more restrictive label from the order in the quick reference, and put the other part in `notes`.

| Sentence | label | mandatory | notes |
|---|---|---|---|
| "US citizenship is required, and CPT students are also welcome." | `citizenship_or_clearance_required` | `yes` | `mixed: also welcomes CPT` |
| "We cannot sponsor visas, though CPT is welcome for the internship." | `excludes_f1_students` | `na` | `mixed: also welcomes CPT` |
| "Work authorization is required. OPT applicants are welcome." | `authorized_to_work_only` | `na` | `mixed: also welcomes OPT` |
| "We sponsor H-1B visas. A clearance is preferred." | `explicitly_welcomes` | `na` | `mixed: clearance preferred` |

A sentence that both requires work authorization and welcomes OPT does not fit `authorized_to_work_only` alone, because that label is for sentences with no OPT, CPT, or sponsorship mention. It also does not fit `explicitly_welcomes` alone. Use the more restrictive label and the `mixed:` note.

## Silent cases

These look like work-authorization words and are still `silent`, with `mandatory` `na`.

| Case | Example | notes |
|---|---|---|
| EEO line, including when it says citizenship | "Northwind Labs hires without regard to race, color, religion, sex, national origin, disability, or citizenship status." | |
| Accommodation statement | "Candidates who need a reasonable accommodation for the interview can write to recruiting." | |
| Pay transparency | "The pay range for this role is $90,000 to $110,000 a year under the state pay transparency law." | |
| Legal notice link | "Candidate legal notices are posted at https://example.com/notices." | `E-Verify participant` when the notice says the employer is in E-Verify |
| Business use of sponsor or sponsorship | "In this role you will sponsor a quarterly customer briefing." | |
| "citizen developer" | "We need a citizen developer who can build dashboards in the analytics tool." | |
| Safety clearance | "Staff need a safety clearance from the plant clinic before the floor walk." | |
| "opt-out" | "You may opt-out of interview reminder texts at any time." | |
| "F1 Query" and similar product names | "Comfort with F1 Query, or a similar reporting tool, is a plus." | |
| Work-location state rule | "This job is performed from the Columbus, Ohio office, with travel inside the state." | |
| Heading or fragment | "Work authorization", "Work authorization (if applicable)", or "What you will bring" | |
| Federal I-9 line | "All persons hired will be required to verify identity and eligibility to work in the United States and to complete the employment eligibility verification." | |

A product name that only looks like a visa term, such as a tool called H1 Connect, follows the F1 Query row.

## Check the file

From the repo root:

```
python scripts/validate_examples.py
```

A clean file prints a count for each of the six labels, including zeroes, and exits 0.
