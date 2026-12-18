# Structural review — Sleep Duration and Recall Accuracy in Healthy Adults

- **case_id**: `SYN-STRUCT-001`
- **Manuscript**: `manuscript.md` (sha256 `8745035c496fbf4e…`)
- **Stats**: 317 words · 12 paragraphs · 7 sections · 29 sentences
- **Design cue**: observational
- **Deliverable type**: diagnosis + executable edit plan (editable JSON + this Markdown); the manuscript itself is not rewritten.

## 1. Overall assessment

**Verdict**: major_structural_revision

The manuscript asks a clear association question and reports one effect with a p value, but the narrative order is broken (Discussion before Results), the contribution promises a model that is never delivered, a causal claim is made from a cross-sectional survey, the closing over-generalises and introduces new numbers, and there is no limitations statement. Fix section order and claim scope first, then remove the duplicate and add the missing transitions.

**What works**
- Clear association question and a single primary outcome.
- Effect size and p value are reported consistently in Abstract and Results.
- The cross-sectional design is explicitly described in Methods.

**Main problems**: D2 (Discussion appears before Results), D6 (Universal causal conclusion with no limitations), D3 (Causal claim from a cross-sectional survey), D1 (Contribution claim promises an architecture model that the Results never deliver)

## 2. Six-dimension coverage

| Dimension | Status | Issues | Note |
|---|---|---|---|
| 研究问题与贡献主张对齐 (`research_question_alignment`) | issues_found | D1 | Contribution claim vs delivered results checked; the question itself is stated and echoed in the closing. |
| 章节结构与叙事顺序 (`section_structure`) | issues_found | D2 | Section order anomaly; all six main sections are present. |
| 论证链与论据对应 (`argument_chain`) | issues_found | D3 | Causal claim from a cross-sectional design; other claims carry a citation or a statistic in the same paragraph. |
| 段落关系与衔接 (`paragraph_relations`) | issues_found | D5 | Abrupt Discussion -> Results boundary; within-paragraph structure otherwise readable. |
| 重复内容 (`redundancy`) | issues_found | D4 | One verbatim duplicate across Introduction and Discussion. |
| 结论边界与表述尺度 (`conclusion_boundary`) | issues_found | D6, D7 | Universal/causal language, no limitations, and new numbers in the Conclusion. |

Legend: `issues_found` = locator-addressed issues raised; `no_material_issue` = checked and no structural problem found in this manuscript/version; `not_applicable` = dimension does not apply here.

## 3. Issues (priority order)

### D2 — Discussion appears before Results
- **Category**: 章节结构与叙事顺序 (`section_structure`) · **Severity**: high · **Confidence**: high
- **Location**: §Discussion ¶1 · paragraph `P6` · sentence `P6.S1`

> Recall accuracy was 0.82 after a full night of sleep compared with 0.71 after restricted sleep (p = 0.003, n = 48).

**Observation**: The top-level order is Introduction > Methods > Discussion > Results > Conclusion; the Discussion interprets findings that have not been presented yet.

**Why this is structural (not style)**: The narrative order breaks the question -> method -> evidence -> interpretation chain.

- Evidence: "Recall accuracy was 0.82 after a full night of sleep compared with 0.71 after restricted sleep (p = 0.003, n = 48)." — `P6.S1`
- Evidence: "Participants with a full night of sleep recalled more words than participants with restricted sleep." — `P10.S3`

**Recommended edit E2** (`reorder_section`)
- From: §Results (whole section) — "Participants with a full night of sleep recalled more words than participants with restricted sleep."
- To: After §Methods and before §Discussion
- Instruction: Move the entire §Results section (including its subsections) to sit immediately after §Methods and before §Discussion; keep the order of paragraphs inside Results unchanged.
- Expected effect: Evidence is presented before interpretation (Introduction > Methods > Results > Discussion > Conclusion).
- Author check: Check that any cross-references to section numbers are updated after the move.

**Author decision**: accept / partially accept / reject — Check the target journal order (Results then Discussion) and whether subsections move with the section.

### D3 — Causal claim from a cross-sectional survey
- **Category**: 论证链与论据对应 (`argument_chain`) · **Severity**: high · **Confidence**: high
- **Location**: §Discussion ¶4 · paragraph `P9` · sentence `P9.S1`

> Sleep architecture causes the observed difference in recall.

**Observation**: The Discussion states that sleep architecture 'causes' the observed difference, while the Methods describe a cross-sectional survey with a linear regression; no design feature supports a causal attribution.

**Why this is structural (not style)**: The claim exceeds the inferential reach of the design; the argument chain jumps from association to causation without an identifying strategy.

- Evidence: "Sleep architecture causes the observed difference in recall." — `P9.S1`
- Evidence: "We used a linear regression to test the association." — `P5.S3`

**Recommended edit E3** (`qualify_claim`)
- From: §Discussion ¶4 — "Sleep architecture causes the observed difference in recall."
- To: §Discussion ¶4 (in place)
- Instruction: In the Discussion sentence that says sleep architecture 'causes' the difference, replace the causal verb with an associational hedge and add one clause stating that the cross-sectional survey cannot establish causation; do not introduce new data or citations.
- Suggested replacement (local): Sleep architecture may be associated with the observed difference in recall, although the cross-sectional survey cannot establish causation.
- Expected effect: The claim matches the inferential reach of the design.
- Author check: Confirm whether sleep architecture was measured; if not, delete the mechanism sentence instead of hedging it.

**Author decision**: accept / partially accept / reject — Confirm the design description; if sleep architecture was not measured, remove the mechanism sentence rather than only hedging it.

### D6 — Universal causal conclusion with no limitations
- **Category**: 结论边界与表述尺度 (`conclusion_boundary`) · **Severity**: high · **Confidence**: high
- **Location**: §Conclusion ¶1 · paragraph `P11` · sentence `P11.S1`

> These results demonstrate that sleep duration drives memory consolidation in all populations.

**Observation**: The Conclusion claims that sleep duration 'drives' consolidation 'in all populations' and that the effect is universally applicable, without hedging, without a limitations statement and from a single-site cross-sectional survey.

**Why this is structural (not style)**: The conclusion exceeds the data and the sampling frame; scope limits and the associational nature of the design are omitted.

- Evidence: "These results demonstrate that sleep duration drives memory consolidation in all populations." — `P11.S1`
- Evidence: "Participants with a full night of sleep recalled more words than participants with restricted sleep." — `P10.S3`

**Recommended edit E6** (`qualify_claim`)
- From: §Conclusion ¶1 first sentence — "These results demonstrate that sleep duration drives memory consolidation in all populations."
- To: §Conclusion ¶1 (in place)
- Instruction: In the Conclusion, replace the universal causal claim ('drives ... in all populations') with a hedged association limited to this sample, and add one limitation sentence naming the cross-sectional, single-site design and self-reported sleep; do not add new data.
- Suggested replacement (local): In this sample, longer sleep duration was associated with higher recall accuracy; the cross-sectional, single-site design limits causal and general claims.
- Expected effect: The conclusion stays within the data and the sampling frame and states its limits.
- Author check: Confirm the sampling frame and that sleep was self-reported before accepting the wording.

**Author decision**: accept / partially accept / reject — Confirm the sampling frame and measures; narrow the conclusion to the sample and state the cross-sectional limitation.

### D1 — Contribution claim promises an architecture model that the Results never deliver
- **Category**: 研究问题与贡献主张对齐 (`research_question_alignment`) · **Severity**: medium · **Confidence**: high
- **Location**: §Introduction ¶3 · paragraph `P4` · sentence `P4.S1`

> We propose a three-stage consolidation architecture model of sleep-dependent memory.

**Observation**: The Introduction promises a 'three-stage consolidation architecture model', but the Results only report an association between sleep duration and recall accuracy; the model is never tested or reported.

**Why this is structural (not style)**: The stated contribution is not aligned with the reported evidence; readers are promised a model that the paper does not deliver.

- Evidence: "We propose a three-stage consolidation architecture model of sleep-dependent memory." — `P4.S1`
- Evidence: "Participants with a full night of sleep recalled more words than participants with restricted sleep." — `P10.S3`

**Recommended edit E1** (`align_claim`)
- From: §Introduction ¶3 — "We propose a three-stage consolidation architecture model of sleep-dependent memory."
- To: §Introduction ¶3 (in place)
- Instruction: In the Introduction paragraph that proposes the three-stage architecture model, replace the unreported model promise with the question/association the paper actually tests; do not add new citations or data.
- Suggested replacement (local): We examine whether sleep duration is associated with recall accuracy in healthy adults.
- Expected effect: The contribution claim matches the reported association and no longer promises an untested model.
- Author check: Confirm whether the model is reported elsewhere; if so, cite that section instead.

**Author decision**: accept / partially accept / reject — Confirm whether the architecture model is reported in a supplementary section; if not, narrow the contribution to the association actually tested.

### D4 — Sentence duplicated verbatim between Introduction and Discussion
- **Category**: 重复内容 (`redundancy`) · **Severity**: medium · **Confidence**: high
- **Location**: §Introduction ¶1 · paragraph `P2` · sentence `P2.S1`

> Sleep is essential for memory consolidation and has been shown to improve recall [1].

**Observation**: The sentence about sleep being essential is repeated verbatim in the Discussion; the second occurrence adds no new function or evidence.

**Why this is structural (not style)**: Verbatim repetition across sections inflates length and blurs which section owns the claim.

- Evidence: "Sleep is essential for memory consolidation and has been shown to improve recall [1]." — `P2.S1`
- Evidence: "Sleep is essential for memory consolidation and has been shown to improve recall [1]." — `P7.S1`

**Recommended edit E4** (`remove_redundant`)
- From: §Discussion ¶2 — "Sleep is essential for memory consolidation and has been shown to improve recall [1]."
- To: §Discussion ¶2 (replace or delete the repeated sentence)
- Instruction: Delete the verbatim repeated sentence in the Discussion or replace it with a short cross-reference to the Introduction, keeping the citation [1] where the claim is first made.
- Suggested replacement (local): As introduced above, sleep is essential for memory consolidation [1].
- Expected effect: The repetition is removed without losing the citation or the argument.
- Author check: Decide whether the Discussion needs a cross-reference or an interpretation of the claim.

**Author decision**: accept / partially accept / reject — Decide whether the Discussion should cross-reference the Introduction or instead interpret the claim.

### D7 — Conclusion introduces a percentage and a derived difference absent from Results
- **Category**: 结论边界与表述尺度 (`conclusion_boundary`) · **Severity**: medium · **Confidence**: high
- **Location**: §Conclusion ¶1 · paragraph `P11` · sentence `P11.S2`

> 30% of participants showed the effect, and it is universally applicable.

**Observation**: The Conclusion reports '30% of participants' and '0.11', neither of which appears in the Results; new evidence appears at the closing.

**Why this is structural (not style)**: Facts introduced only in the Conclusion cannot be checked against the evidence section.

- Evidence: "30% of participants showed the effect, and it is universally applicable." — `P11.S2`
- Evidence: "Participants with a full night of sleep recalled more words than participants with restricted sleep." — `P10.S3`

**Recommended edit E7** (`shorten`)
- From: §Conclusion ¶1 second sentence — "30% of participants showed the effect, and it is universally applicable."
- To: §Conclusion ¶1 (in place)
- Instruction: Rewrite or delete the Conclusion sentence containing '30%' and '0.11' because those values do not appear in Results; if retained in the argument, keep only figures reported in Results (0.82, 0.71, p = 0.003).
- Suggested replacement (local): Participants showed higher recall accuracy after a full night of sleep than after restricted sleep (0.82 vs 0.71).
- Expected effect: No new evidence appears in the Conclusion; the closing only restates reported results.
- Author check: If 30% is a real result, report it in Results with its denominator instead.

**Author decision**: accept / partially accept / reject — If 30% is a real result, report it in Results with its denominator; otherwise remove it.

### D5 — Abrupt transition from Discussion to Results
- **Category**: 段落关系与衔接 (`paragraph_relations`) · **Severity**: low · **Confidence**: medium
- **Location**: §Results ¶1 · paragraph `P10` · sentence `P10.S1`

> We collected recall accuracy for 48 participants across 8 weeks.

**Observation**: The Results section starts directly with data collection, and the preceding Discussion ends without a forward link; the reader is not told why the results follow the interpretation.

**Why this is structural (not style)**: Section-level cohesion is missing: no connective or forward-linking sentence ties the two sections (once D2 is fixed, check the Methods -> Results boundary as well).

- Evidence: "We collected recall accuracy for 48 participants across 8 weeks." — `P10.S1`
- Evidence: "Lower recall after restricted sleep likely reflects reduced attention during encoding." — `P8.S1`

**Recommended edit E5** (`add_transition`)
- From: §Results ¶1 first sentence — "We collected recall accuracy for 48 participants across 8 weeks."
- To: Start of §Results (before the first sentence)
- Instruction: Add one linking sentence at the start of §Results that states why the results follow from the preceding section (e.g., 'To examine whether sleep duration was associated with recall accuracy, we report ...'); do not add new data or citations.
- Suggested replacement (local): To examine whether sleep duration was associated with recall accuracy, we next report the observed group difference.
- Expected effect: The section boundary has an explicit forward link (re-check after E2 moves Results).
- Author check: Re-check this transition after E2, because the neighbouring section changes.

**Author decision**: accept / partially accept / reject — After moving Results before Discussion (E2), re-check whether the transition is still needed at the new boundary.

## 4. Executable edit plan (apply in this order)

| Order | Edit | Action | Issue(s) | Source locator | Target locator | Instruction |
|---:|---|---|---|---|---|---|
| 1 | E1 | align_claim | D1 | §Introduction ¶3 | §Introduction ¶3 (in place) | In the Introduction paragraph that proposes the three-stage architecture model, replace the unreported model promise with the question/association the paper actually tests; do not add new citations or data. |
| 2 | E2 | reorder_section | D2 | §Results (whole section) | After §Methods and before §Discussion | Move the entire §Results section (including its subsections) to sit immediately after §Methods and before §Discussion; keep the order of paragraphs inside Results unchanged. |
| 3 | E3 | qualify_claim | D3 | §Discussion ¶4 | §Discussion ¶4 (in place) | In the Discussion sentence that says sleep architecture 'causes' the difference, replace the causal verb with an associational hedge and add one clause stating that the cross-sectional survey cannot establish causation;  |
| 4 | E4 | remove_redundant | D4 | §Discussion ¶2 | §Discussion ¶2 (replace or delete the repeated sentence) | Delete the verbatim repeated sentence in the Discussion or replace it with a short cross-reference to the Introduction, keeping the citation [1] where the claim is first made. |
| 5 | E5 | add_transition | D5 | §Results ¶1 first sentence | Start of §Results (before the first sentence) | Add one linking sentence at the start of §Results that states why the results follow from the preceding section (e.g., 'To examine whether sleep duration was associated with recall accuracy, we report ...'); do not add n |
| 6 | E6 | qualify_claim | D6 | §Conclusion ¶1 first sentence | §Conclusion ¶1 (in place) | In the Conclusion, replace the universal causal claim ('drives ... in all populations') with a hedged association limited to this sample, and add one limitation sentence naming the cross-sectional, single-site design and |
| 7 | E7 | shorten | D7 | §Conclusion ¶1 second sentence | §Conclusion ¶1 (in place) | Rewrite or delete the Conclusion sentence containing '30%' and '0.11' because those values do not appear in Results; if retained in the argument, keep only figures reported in Results (0.82, 0.71, p = 0.003). |

Notes: move/merge/split/insert edits name a target location; `before`/`after` text is local and introduces no new numbers or citations; ordering respects `depends_on`.

## 5. Checks with no issue found

- **重复内容**: No paragraph-level duplicates beyond the D4 sentence were found.

## 6. Evidence & structure map

- Section order: abstract (Abstract) → introduction (Introduction) → methods (Methods) → discussion (Discussion) → results (Results) → conclusion (Conclusion) → references (References)
- Research question/aim sentences: 1; contribution claims: 1; claim candidates: 8
- Candidate detectors fired: {"research_question_alignment": 2, "section_structure": 3, "argument_chain": 5, "paragraph_relations": 5, "redundancy": 6, "conclusion_boundary": 13}
- Detailed claim→evidence map: see `evidence_map.json`; numeric facts: `preserved_facts.json`.

## 7. Scope, version boundary and what was not changed

- The manuscript (`manuscript.md`, sha256 `8745035c496fbf4e…`) was **not modified**; all edits are proposals.
- No new numbers, citations or references were introduced; edits that add a transition/qualifier are local.
- Not covered: copy-editing, new literature search, external fact-checking, new experiments.
- Confidence is stated per issue; each issue lists what the author should verify before accepting.
- Hidden cases, platform scores and whiteboards are not available locally; no score is claimed.

