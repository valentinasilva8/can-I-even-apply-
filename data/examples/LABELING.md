# Labeling real_sentences.csv

One row is one sentence from a real posting. You choose the label. The checker is `python scripts/validate_examples.py`. It accepts only the five label names below, and it rejects a duplicate id or an empty sentence.

The examples in this guide are made up. Copy the real sentence into `text`. Leave the wording as it is, on one line. Where the original has a long dash, write ` - `.

## Quick reference

| label | Use it when the sentence | mandatory |
|---|---|---|
| `citizenship_or_clearance_required` | requires US citizenship, US person status, or a security clearance, or prefers that | `yes` if required, `no` if preferred or beneficial |
| `no_sponsorship_now_or_future` | says the employer will not sponsor | `na` |
| `authorized_to_work_only` | asks for US work authorization and does not mention sponsorship, OPT, or CPT | `na` |
| `explicitly_welcomes` | offers sponsorship, or welcomes OPT or CPT | `na` |
| `silent` | says nothing about work authorization, including every case in the silent list | `na` |

`mandatory`: `yes` means required, `no` means preferred or beneficial, `na` means any other label. The checker allows `yes`, `no`, and `na` on every label. Follow this column anyway.

Label the sentence on its own. Another sentence in the same posting does not change this row.

Mixed sentence: keep the more restrictive part. In `notes`, write `mixed:` and the other part, for example `mixed: also welcomes CPT`.

Most restrictive first: required citizenship or clearance, then no sponsorship, then work authorization only, then an explicit welcome, then preferred clearance, then silent. Preferred or beneficial clearance does not outrank another label in the same sentence. Note it as `mixed: clearance preferred`.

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

## The five labels

### citizenship_or_clearance_required

The sentence requires US citizenship, US person status, or a security clearance, or it says that status is preferred or beneficial. ITAR or export control belongs here when the same sentence limits who may do the job (US persons only, or required). Set `mandatory` to `yes` when it is required, and to `no` when it is preferred or beneficial.

The build spec calls this category mandatory only. This file still uses the same label for a preference, and records the difference in `mandatory`.

- "Applicants for this role must be United States citizens." `mandatory` `yes`
- "An active Top Secret clearance is required before the start date." `mandatory` `yes`
- "A security clearance is beneficial for this team." `mandatory` `no`

### no_sponsorship_now_or_future

The sentence says the employer will not sponsor, now or later. For OPT that is a risk. For a CPT internship the internship itself may still be possible, and a return offer is the risky part. `mandatory` is `na`.

- "Visa sponsorship is not available for this role, now or in the future."
- "We are unable to sponsor employment visas."
- "Please apply only if you will not need immigration sponsorship."

### authorized_to_work_only

The sentence asks for US work authorization and does not mention sponsorship, OPT, or CPT. Students on CPT and OPT are authorized to work, so this sentence is not a citizenship block. `mandatory` is `na`.

- "You must already be authorized to work in the United States."
- "Proof of US work authorization is a condition of employment."
- "The person hired will need current authorization to work in the US."

### explicitly_welcomes

The sentence offers sponsorship, or it welcomes OPT or CPT. `mandatory` is `na`.

- "Students on OPT and CPT are welcome to apply."
- "The team sponsors H-1B status for qualified new hires."
- "STEM OPT candidates are encouraged to apply for this internship."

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
| "We cannot sponsor visas, though CPT is welcome for the internship." | `no_sponsorship_now_or_future` | `na` | `mixed: also welcomes CPT` |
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
| Heading or fragment | "Work authorization" or "What you will bring" | |

A product name that only looks like a visa term, such as a tool called H1 Connect, follows the F1 Query row.

## Check the file

From the repo root:

```
python scripts/validate_examples.py
```

A clean file prints a count for each of the five labels, including zeroes, and exits 0.
