/* What the verdict means for this student.
   Keyed by verdict, category, and situation. The card has no category field.
   categoryFor reads the verdict, the note, and the situation warnings the card already stores.
   Edit a sentence here. Do not add a card field. */
const MEANS = {
  'OPEN|citizenship_or_clearance_required|CPT': 'The card reads Open, for a student on CPT.',
  'OPEN|citizenship_or_clearance_required|OPT': 'The card reads Open, for a student on OPT.',
  'OPEN|citizenship_or_clearance_required|STEM OPT': 'The card reads Open, for a student on STEM OPT.',
  'OPEN|excludes_f1_students|CPT': 'The card reads Open, for a student on CPT.',
  'OPEN|excludes_f1_students|OPT': 'The card reads Open, for a student on OPT.',
  'OPEN|excludes_f1_students|STEM OPT': 'The card reads Open, for a student on STEM OPT.',
  'OPEN|no_sponsorship_offered|CPT': 'The card reads Open, for a student on CPT.',
  'OPEN|no_sponsorship_offered|OPT': 'The card reads Open, for a student on OPT.',
  'OPEN|no_sponsorship_offered|STEM OPT': 'The card reads Open, for a student on STEM OPT.',
  'OPEN|authorized_to_work_only|CPT': 'The card reads Open, for a student on CPT.',
  'OPEN|authorized_to_work_only|OPT': 'The card reads Open, for a student on OPT.',
  'OPEN|authorized_to_work_only|STEM OPT': 'The card reads Open, for a student on STEM OPT.',
  'OPEN|explicitly_welcomes|CPT': 'The posting welcomes students who need sponsorship, so this internship can be done on CPT.',
  'OPEN|explicitly_welcomes|OPT': 'The posting welcomes students who need sponsorship, so this job can be done on OPT.',
  'OPEN|explicitly_welcomes|STEM OPT': 'The posting welcomes students who need sponsorship, so this job can be done on STEM OPT.',
  'OPEN|silent|CPT': 'The card reads Open, for a student on CPT.',
  'OPEN|silent|OPT': 'The card reads Open, for a student on OPT.',
  'OPEN|silent|STEM OPT': 'The card reads Open, for a student on STEM OPT.',
  'OPEN WITH RISK|citizenship_or_clearance_required|CPT': 'The card reads Open, with risk, for a student on CPT.',
  'OPEN WITH RISK|citizenship_or_clearance_required|OPT': 'The card reads Open, with risk, for a student on OPT.',
  'OPEN WITH RISK|citizenship_or_clearance_required|STEM OPT': 'The card reads Open, with risk, for a student on STEM OPT.',
  'OPEN WITH RISK|excludes_f1_students|CPT': 'The card reads Open, with risk, for a student on CPT.',
  'OPEN WITH RISK|excludes_f1_students|OPT': 'The card reads Open, with risk, for a student on OPT.',
  'OPEN WITH RISK|excludes_f1_students|STEM OPT': 'The card reads Open, with risk, for a student on STEM OPT.',
  'OPEN WITH RISK|no_sponsorship_offered|CPT': 'You could do this internship on CPT, but they say they will not sponsor, so a return offer would be at risk.',
  'OPEN WITH RISK|no_sponsorship_offered|OPT': 'You could start on OPT, but they say they will not sponsor, so the job would likely end when OPT ends.',
  'OPEN WITH RISK|no_sponsorship_offered|STEM OPT': 'You could start on STEM OPT, but they say they will not sponsor, so the job would likely end when STEM OPT ends.',
  'OPEN WITH RISK|authorized_to_work_only|CPT': 'You can likely do this internship on CPT, since CPT is work authorization, but the posting never says whether they sponsor.',
  'OPEN WITH RISK|authorized_to_work_only|OPT': 'You can likely start this job on OPT, since OPT is work authorization, but the posting never says whether they sponsor.',
  'OPEN WITH RISK|authorized_to_work_only|STEM OPT': 'You can likely start this job on STEM OPT, since STEM OPT is work authorization, but the posting never says whether they sponsor.',
  'OPEN WITH RISK|explicitly_welcomes|CPT': 'The card reads Open, with risk, for a student on CPT.',
  'OPEN WITH RISK|explicitly_welcomes|OPT': 'The card reads Open, with risk, for a student on OPT.',
  'OPEN WITH RISK|explicitly_welcomes|STEM OPT': 'The card reads Open, with risk, for a student on STEM OPT.',
  'OPEN WITH RISK|silent|CPT': 'The card reads Open, with risk, for a student on CPT.',
  'OPEN WITH RISK|silent|OPT': 'The card reads Open, with risk, for a student on OPT.',
  'OPEN WITH RISK|silent|STEM OPT': 'The card reads Open, with risk, for a student on STEM OPT.',
  'CLOSED|citizenship_or_clearance_required|CPT': 'This posting requires US citizenship or a clearance, so it is closed for a student on CPT.',
  'CLOSED|citizenship_or_clearance_required|OPT': 'This posting requires US citizenship or a clearance, so it is closed for a student on OPT.',
  'CLOSED|citizenship_or_clearance_required|STEM OPT': 'This posting requires US citizenship or a clearance, so it is closed for a student on STEM OPT.',
  'CLOSED|excludes_f1_students|CPT': 'This posting excludes students on F-1 visas, so it is closed for CPT.',
  'CLOSED|excludes_f1_students|OPT': 'This posting excludes students on F-1 visas, so it is closed for OPT.',
  'CLOSED|excludes_f1_students|STEM OPT': 'This posting excludes students on F-1 visas, so it is closed for STEM OPT.',
  'CLOSED|no_sponsorship_offered|CPT': 'The card reads Closed, for a student on CPT.',
  'CLOSED|no_sponsorship_offered|OPT': 'The card reads Closed, for a student on OPT.',
  'CLOSED|no_sponsorship_offered|STEM OPT': 'The card reads Closed, for a student on STEM OPT.',
  'CLOSED|authorized_to_work_only|CPT': 'The card reads Closed, for a student on CPT.',
  'CLOSED|authorized_to_work_only|OPT': 'The card reads Closed, for a student on OPT.',
  'CLOSED|authorized_to_work_only|STEM OPT': 'The card reads Closed, for a student on STEM OPT.',
  'CLOSED|explicitly_welcomes|CPT': 'The card reads Closed, for a student on CPT.',
  'CLOSED|explicitly_welcomes|OPT': 'The card reads Closed, for a student on OPT.',
  'CLOSED|explicitly_welcomes|STEM OPT': 'The card reads Closed, for a student on STEM OPT.',
  'CLOSED|silent|CPT': 'The card reads Closed, for a student on CPT.',
  'CLOSED|silent|OPT': 'The card reads Closed, for a student on OPT.',
  'CLOSED|silent|STEM OPT': 'The card reads Closed, for a student on STEM OPT.',
  'NOT MENTIONED|citizenship_or_clearance_required|CPT': 'The card reads Not mentioned, for a student on CPT.',
  'NOT MENTIONED|citizenship_or_clearance_required|OPT': 'The card reads Not mentioned, for a student on OPT.',
  'NOT MENTIONED|citizenship_or_clearance_required|STEM OPT': 'The card reads Not mentioned, for a student on STEM OPT.',
  'NOT MENTIONED|excludes_f1_students|CPT': 'The card reads Not mentioned, for a student on CPT.',
  'NOT MENTIONED|excludes_f1_students|OPT': 'The card reads Not mentioned, for a student on OPT.',
  'NOT MENTIONED|excludes_f1_students|STEM OPT': 'The card reads Not mentioned, for a student on STEM OPT.',
  'NOT MENTIONED|no_sponsorship_offered|CPT': 'The card reads Not mentioned, for a student on CPT.',
  'NOT MENTIONED|no_sponsorship_offered|OPT': 'The card reads Not mentioned, for a student on OPT.',
  'NOT MENTIONED|no_sponsorship_offered|STEM OPT': 'The card reads Not mentioned, for a student on STEM OPT.',
  'NOT MENTIONED|authorized_to_work_only|CPT': 'The card reads Not mentioned, for a student on CPT.',
  'NOT MENTIONED|authorized_to_work_only|OPT': 'The card reads Not mentioned, for a student on OPT.',
  'NOT MENTIONED|authorized_to_work_only|STEM OPT': 'The card reads Not mentioned, for a student on STEM OPT.',
  'NOT MENTIONED|explicitly_welcomes|CPT': 'The card reads Not mentioned, for a student on CPT.',
  'NOT MENTIONED|explicitly_welcomes|OPT': 'The card reads Not mentioned, for a student on OPT.',
  'NOT MENTIONED|explicitly_welcomes|STEM OPT': 'The card reads Not mentioned, for a student on STEM OPT.',
  'NOT MENTIONED|silent|CPT': 'This posting does not mention sponsorship, CPT, or OPT, so it does not say whether you can apply.',
  'NOT MENTIONED|silent|OPT': 'This posting does not mention sponsorship, OPT, or CPT, so it does not say whether you can apply.',
  'NOT MENTIONED|silent|STEM OPT': 'This posting does not mention sponsorship or STEM OPT, so it does not say whether you can apply.',
  'UNCLEAR|citizenship_or_clearance_required|CPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on CPT.',
  'UNCLEAR|citizenship_or_clearance_required|OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on OPT.',
  'UNCLEAR|citizenship_or_clearance_required|STEM OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on STEM OPT.',
  'UNCLEAR|excludes_f1_students|CPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on CPT.',
  'UNCLEAR|excludes_f1_students|OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on OPT.',
  'UNCLEAR|excludes_f1_students|STEM OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on STEM OPT.',
  'UNCLEAR|no_sponsorship_offered|CPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on CPT.',
  'UNCLEAR|no_sponsorship_offered|OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on OPT.',
  'UNCLEAR|no_sponsorship_offered|STEM OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on STEM OPT.',
  'UNCLEAR|authorized_to_work_only|CPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on CPT.',
  'UNCLEAR|authorized_to_work_only|OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on OPT.',
  'UNCLEAR|authorized_to_work_only|STEM OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on STEM OPT.',
  'UNCLEAR|explicitly_welcomes|CPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on CPT.',
  'UNCLEAR|explicitly_welcomes|OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on OPT.',
  'UNCLEAR|explicitly_welcomes|STEM OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on STEM OPT.',
  'UNCLEAR|silent|CPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on CPT.',
  'UNCLEAR|silent|OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on OPT.',
  'UNCLEAR|silent|STEM OPT': 'The wording did not resolve to one reading, so this card does not say whether you can apply on STEM OPT.',
};

function categoryFor(card) {
  const verdict = card.verdict;
  const note = card.note || "";
  const warnings = (card.situation_warnings || []).map((item) => item.text || "").join(" ");
  if (verdict === "NOT MENTIONED") return "silent";
  if (verdict === "OPEN") return "explicitly_welcomes";
  if (verdict === "CLOSED") {
    if (note.indexOf("excludes students on F-1") !== -1) return "excludes_f1_students";
    return "citizenship_or_clearance_required";
  }
  if (verdict === "OPEN WITH RISK") {
    if (note.indexOf("will not sponsor") !== -1 || warnings.indexOf("will not sponsor") !== -1) {
      return "no_sponsorship_offered";
    }
    return "authorized_to_work_only";
  }
  const agreed = card.run_agreement && card.run_agreement.categories;
  if (agreed && agreed.length && agreed.every((item) => item === agreed[0]) && MEANS[verdict + "|" + agreed[0] + "|" + card.situation]) {
    return agreed[0];
  }
  return "silent";
}

function meansFor(card) {
  const category = categoryFor(card);
  const key = card.verdict + "|" + category + "|" + card.situation;
  return MEANS[key] || "The card reads " + (card.verdict || "unclear") + ", for a student on " + (card.situation || "this status") + ".";
}

if (typeof window !== "undefined") {
  window.MEANS = MEANS;
  window.categoryFor = categoryFor;
  window.meansFor = meansFor;
}
