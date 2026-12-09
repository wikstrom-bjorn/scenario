# Shared case evidence — canada-ca/aia-eia-js#1124

Question for both reviews: What focused, testable feedback (if any) would help the maintainers address issue #1124 without misclassifying conditionally hidden questions as skipped?

Issue URL: https://github.com/canada-ca/aia-eia-js/issues/1124 ; status OPEN, last updated 2024-01-23; no comments at time of retrieval. Repository master snapshot b62573389db4946b4d70b7fa62c4ca8d9990dba3, retrieved 2026-12-09.

Issue text:
> There is no validation in the AIA. It is possible to skip questions or entire sections and this is not reflected in the results page. The answers on that page only show the questions that were answered.
>
> This is problematic because the person filling the AIA may inadvertently miss a question, leading to an incorrect impact level. It also poses problems for a peer reviewer that would have to compare the AIA results side by side with a blank template of all the questions to determine that responses are missing.
>
> Proposed solutions: results page section 'Unanswered questions', or mark unanswered questions alongside answered. This would have to be 'smart' as conditionals via `visibleIf` hide 'please describe' unless 'other' is selected.

Relevant source excerpts, with paths/line numbers from snapshot:
- `src/store.ts:307-330`: `updateResult` sets `state.answerData = result.getPlainData({includeEmpty: false})`; if `questionNames` is empty, it assigns `result.getAllQuestions().filter(question => hasScore(question)).map(question => question.name)`.
- `src/store.ts:61-79`: `getValue(undefined)` returns 0.
- `src/store.ts:147-207`: `calculateFinalScore` iterates `questionNames`, gets the corresponding question, adds `getValue(survey.data[name])` to risk or mitigation score, adds the question's maximum score, applies mitigation-based deduction at >= 80% of max mitigation/2, then assigns impact level from raw-risk maximum thresholds 25/50/75%.
- `src/store.ts:354-455`: `resultDataSections` iterates only `state.answerData`, categorizes project/risk/mitigation results, and returns their arrays.
- `src/views/Results.vue:93-123,175-205,231-270`: web and two export-language result sections render `myResults[0]`, `[1]`, `[2]`.
- `src/views/Results.vue:408-416`: file import sets `this.Survey.data` and commits `updateResult`.
- `src/survey-enfr.json:2997-3039`: `impact26U` comment is visible when `impact26 = item6-0` (Unknown). `impact27` scored radiogroup asking if NOT being subject to tool could negatively affect people, visible only when `impact26` has item1/2/3/4 values. `impact27YN` is a further conditional comment when impact27 is answered.
- `src/survey-enfr.json:1349-1379`: `riskProfile9` appears if project phase item1 (design), `riskProfile10` if item2 (implementation).
- `src/survey-enfr.json` includes pages with `visibleIf` on the page itself, for example `consultationDesign` when phase=item1, `consultationImplementation` when phase=item2.

The first blind ordinary review used only this evidence; the later ordinary and Scenario-assisted reviews also used `runtime-probe.json`. This file is source inspection, NOT a runtime reproduction. Treat any extrapolation about SurveyJS visibility semantics, actual scoring impact, exported content, or applicable policy as a hypothesis until tested. At that stage, no external comment was authorized; the later reviewed feedback is linked from README.md.