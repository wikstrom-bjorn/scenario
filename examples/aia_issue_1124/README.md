# External-issue pilot: AIA #1124

A public, exploratory comparison of ordinary model review and a Scenario-assisted review of [canada-ca/aia-eia-js#1124](https://github.com/canada-ca/aia-eia-js/issues/1124). The focused, browser-checked feedback was [posted to the issue](https://github.com/canada-ca/aia-eia-js/issues/1124#issuecomment-7554029441). The feedback is not evidence that Scenario outperforms ordinary review; see [comparison.md](comparison.md).

- [evidence.md](evidence.md): issue and source-code excerpts at upstream `b62573389db4946b4d70b7fa62c4ca8d9990dba3`.
- [baseline.md](baseline.md): first ordinary review with source excerpts only.
- [runtime-probe.json](runtime-probe.json): captured SurveyJS states; [probe.cjs](probe.cjs) asserts the central observations against the pinned `survey-vue@1.7.23`. The compact assertion output is not byte-identical to the larger captured snapshot.
- [baseline-enriched.md](baseline-enriched.md) and [scenario-assisted.md](scenario-assisted.md): reviews with the same source and runtime evidence; the Scenario branch additionally had an analyst-authored graph and core trace. This is **not** a blinded, time-matched comparison.
- [project-draft.toml](project-draft.toml): hypothetical, **unreviewed** graph; [trace.py](trace.py) produces the deterministic [trace.json](trace.json). Graph reachability is not causality. The normal `scenario validate/report/compare` workflow rejects the draft.
- [ui-test.md](ui-test.md) and screenshots: two manual browser flows, including a finding that **disproves** the earlier hypothesis that a hidden retained answer appears in final results.

From the Scenario repo root after installing its Python dependencies:

```sh
python3 examples/aia_issue_1124/trace.py
python3 -m unittest discover -s backend/tests -v
# Separately, clone canada-ca/aia-eia-js at the pinned commit, run npm ci there:
node examples/aia_issue_1124/probe.cjs /path/to/aia-eia-js
```

The automated Python test checks the Scenario review boundary and structural trace, **not** the upstream app's UI. The UI flows were manually exercised; PDF downloads and imported assessments remain untested. No private assessment data is included.
