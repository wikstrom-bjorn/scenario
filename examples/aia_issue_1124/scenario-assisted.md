# Scenario-assisted review — exploratory draft, not approved for posting

Case: canada-ca/aia-eia-js#1124. Question and base evidence: `evidence.md`. Scenario graph: `project-draft.toml` (review_status=draft), actual core trace and counterfactuals: `trace.json`. Follow-up runtime check on `survey-vue@1.7.23`: `runtime-probe.json`, reproducible with `probe.cjs` against master commit `b62573389db4946b4d70b7fa62c4ca8d9990dba3`. This first analysis predates the subsequent browser UI test in `ui-test.md`.

## What the structured trace made us check

- Challenging `presence_equals_applicability` reaches both false skipped-alerts and score completeness in the authored Scenario graph; mere absence of an answer is not enough to decide status. The graph showed four reachable targets, **not** four verified harms.
- Challenging `zero_equals_no_risk` reaches score completeness and an unqualified impact-level display. The source `getValue(undefined) → 0` and `calculateFinalScore` support the concern, but we have **not** measured a level change; even its direction depends on the fixture and how the engine treats visibility. Do not claim all missing items lower impact levels.
- Challenging `answered_only_review_suffices` reaches review coverage and silently missing items. This repeats the reported issue and is not new.

## Reproducible, more specific observation (runtime probe)

1. With `impact26=item1-0` (0–25%), `impact27` is visible and unanswered; `getPlainData({includeEmpty:false})` contains only `impact26`. This is a genuine missing answer candidate.
2. Set `impact27=item1-1` (yes), then change `impact26=item6-0` (unknown). `impact27.isVisible` becomes false, **but `impact27` retains its value and remains in `getPlainData({includeEmpty:false})`** under the project's pinned `survey-vue@1.7.23`. This exposes a fourth state: *hidden but retaining an old answer*. The existing store feeds `getPlainData` into `answerData`; this suggests a risk of a stale answer in results. Verify in the actual Vue UI and file export before calling that an observed UI defect.
3. For page-level conditions, `consultationDesign1.isVisible` is true even when its page's `isVisible` is false (implementation phase), and the reverse applies to implementation questions in design phase. Checking only `question.isVisible` is therefore insufficient for an unanswered-items list; check ancestor page/panel applicability too. This is measured in the SurveyJS model probe, not the browser UI.

## Original pre-publication proposal (superseded by the posted issue comment)

"For #1124, it may help to classify questions by *effective applicability* before comparing answers: (a) applicable + answered; (b) applicable + blank (show under Unanswered); (c) non-applicable + blank (exclude); (d) non-applicable + retained answer after changing a parent choice (exclude from current answers or explicitly label as historical, depending on intended behavior). In a runtime probe with the pinned survey-vue 1.7.23, `impact26=item1-0`, `impact27=item1-1`, then `impact26=item6-0` makes `impact27` hidden but leaves it in `getPlainData({includeEmpty:false})`. Also a question can have `isVisible=true` when its containing page is hidden. Could tests cover these two cases along with a visible, unanswered scored question? The result and any impact-level warning should match the same applicable-question set; the actual score effect needs separate verification."

## Boundaries

The Scenario model and its links were written by us. Its trace did not discover the retained value; it forced us to check a dependency boundary and we verified that with a separate runtime probe. This is **not proof** that Scenario improves feedback in general. A later corrected comment was posted to [issue #1124](https://github.com/canada-ca/aia-eia-js/issues/1124#issuecomment-7554029441); this quoted proposal was not posted as written.

## Update after actual web UI test

`ui-test.md` supersedes the earlier hypothesis in §2 and the proposal's suggestion that a hidden retained answer could appear in **final** results: in the tested UI flow, `impact27` remains hidden and is **absent** from the final results and the two export DOM sections after Complete. The live form score remains stale at 1 until completion; the result score is 0. This latter behavior is already documented by upstream issue #1143. The missing visible-but-blank `impact27` from the final result **was** verified in the UI for issue #1124. The corrected feedback was posted to the linked issue comment.