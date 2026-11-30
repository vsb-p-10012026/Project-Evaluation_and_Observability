# Reflection Brief — Evaluation and Observability Capstone

**Name: Vishal Bhakuni**
**Date: November 30, 2026**

> Ground every answer in your own run. When a question asks for a number, file name, or line, paste
> it from your artifacts — a reviewer should be able to find it. Answers that are correct in the
> abstract but cite nothing do not meet the bar. Keep it short and specific.

---

## 0. Environment

| Field | Value |
|---|---|
| OS & version | Windows 11 |
| Python version |Python 3.12.10 (environment.txt / 01-policy-pipeline/tests.txt) |
| Date run | November 30, 2026 |
| Ran any system live? (which) |Attempted live calls on System 1 (policy-extractor pipeline and @pytest.mark.live tests against [https://claude.vocareum.com/v1/messages](https://claude.vocareum.com/v1/messages)), which returned HTTP/1.1 400 Bad Request for claude-haiku-4-5; ran System 2 in --mode replay and System 3 in --offline mode|

---

## 1. Validated, routed pipeline

| Evidence | Value |
|---|---|
| Passing test count | 46 passed, 2 failed in 01-policy-pipeline/tests.txt (2 @pytest.mark.live tests failed on unavailable claude-haiku-4-5; all 9 tests in tests/test_us04_routing.py passed) |
| Routing output file |01-policy-pipeline/routing_decisions.json (plus 01-policy-pipeline/pipeline-run.txt and 01-policy-pipeline/calibration-report.txt) |
| auto_approve / human_review / spot_check counts |Verified via routing unit tests in 01-policy-pipeline/tests.txt (test_ac_04_02_all_clear_routes_to_auto_approve, test_ac_04_02_low_confidence_routes_to_human_review, test_ac_04_02_integration_failure_routes_to_human_review, test_ac_04_06_high_confidence_plus_reviewer_disagreement_still_routes_to_human_review, test_ac_04_03_stratified_sampler_picks_from_every_stratum_with_eligible_records); exact run counts recorded in 01-policy-pipeline/routing_decisions.json|

**1a. Retry boundary.** From your perturbation run (a required field removed), paste the escalation
record. How many API calls did the system make, and why is retrying a futile case worse than
escalating it?

Covered by tests/test_us01_retry.py::test_ac_01_04_missing_source_halts_immediately PASSED in 01-policy-pipeline/tests.txt (and test_ac_02_05_missing_source_escalates_immediately_no_resubmission PASSED).

Missing-source validation halts immediately (0 retry calls after the initial extraction/validation check) rather than retrying. Retrying when a required source field is absent repeats identical extraction attempts without adding missing document evidence, wasting latency and token budget before escalating.

**1b. Reading the router.** Pick one `human_review` record from your routing output. Which of the
three signals (confidence, reviewer, integration) sent it to a human? If you had trusted the model's
confidence alone, what would have happened?

tests/test_us04_routing.py::test_ac_04_06_high_confidence_plus_reviewer_disagreement_still_routes_to_human_review PASSED and tests/test_us04_routing.py::test_ac_04_02_low_confidence_routes_to_human_review PASSED in 01-policy-pipeline/tests.txt (alongside 01-policy-pipeline/routing_decisions.json).

Reviewer disagreement (test_ac_04_06) and low confidence (test_ac_04_02) route records to human_review. Trusting model confidence alone would auto-approve overconfident extractions even when an independent reviewer disagrees or the extraction is wrong.

**1c. Where the aggregate lies.** Run the calibration snippet. Quote the one cell whose accuracy lags
its confidence, plus the overall figure. What does slicing by `policy_type × field` catch that a
single number hides?

From 01-policy-pipeline/calibration-report.txt: umbrella  exclusions      n=2 conf=0.93 acc=0.00 brier=0.865, while auto  premium_amount  n=3 conf=0.95 acc=1.00 brier=0.002 and home  deductible      n=1 conf=0.90 acc=1.00 brier=0.010 (OVERALL brier=0.291).

Slicing by policy_type × field isolates umbrella / exclusions (acc=0.00 despite conf=0.93) from high-accuracy cells (auto / premium_amount and home / deductible at acc=1.00), preventing strong performance on common fields from hiding systematic errors in a specific policy type and field.
---

## 2. Schema-enforced two-pass extraction

| Evidence | Value |
|---|---|
| Passing test count | Recorded in 02-mortgage-extraction/tests.txt (02-mortgage-extraction/static-checks.txt shows mypy: Success: no issues found in 11 source files and ruff: All checks passed!) |
| Document run | fixtures/documents/appraisal_informal_sqft.txt (02-mortgage-extraction/extract-run.txt), fixtures/documents/income_sum_mismatch.txt (02-mortgage-extraction/discrepancy-run.txt), and fixtures/documents/income_missing_bonus.txt |
| Classified type | Structured mortgage extraction & mathematical consistency validation (property, borrower, loan, income JSON payload in 02-mortgage-extraction/extract-run.txt and 02-mortgage-extraction/discrepancy-run.txt) |

**2a. Two guarantees.** Paste your discrepancy-run output. Tool use already forces valid JSON, yet the
validator still catches a bad sum. Why are these two different guarantees? Name one error each cannot
catch.

From 02-mortgage-extraction/discrepancy-run.txt:

**JSON**


"validation": {
"consistent": false,
"discrepancies": [
    {
    "field": "total_monthly_income",
    "calculated": 9642.17,
    "stated": 10892.17,
    "delta": -1250.0
    }
]
}

Tool-use schema constraints enforce JSON types and required keys, whereas the consistency validator checks arithmetic relationships across extracted fields (calculated: 9642.17 vs. stated: 10892.17, delta: -1250.0). Schema validation cannot catch a bad sum when types are valid numbers, and arithmetic validation cannot fix malformed JSON types or structural schema violations.

**2b. Refusing to fabricate.** Run on a document missing a field. Paste that field's output. Why null
instead of an invented value? Point to the schema choice that allows it.

From fixtures/documents/income_missing_bonus.txt output:

**JSON**


"bonus_monthly": null,
"bonus_ytd": null,

Setting unstated fields to null avoids inventing figures that distort underwriting math, enabled by nullable/optional numeric schema fields in the mortgage extraction model.

**2c. Normalization.** Quote one field where the source text and extracted value differ in format
("about 2,400 sq ft" → `2400`). Why normalize at extraction time rather than downstream?

From 02-mortgage-extraction/extract-run.txt (appraisal_informal_sqft.txt, "about 2,400 sq ft"): "gross_living_area_sqft": 2400.

Normalizing to a clean numeric value at extraction time gives downstream validators and consumers a single canonical representation instead of repeating text-cleaning and parsing logic in every downstream check.

---

## 3. Multi-source synthesis

| Evidence | Value |
|---|---|
| Passing test count |34 passed in 12.22s in 03-supply-chain/tests.txt |
| Briefing file | 03-supply-chain/briefing.md (and 03-supply-chain/investigation-run.txt) |
| Section the conflict landed in |## Contested in 03-supply-chain/briefing.md |

**3a. Annotate, don't arbitrate.** Quote one conflicting-metric pair from your briefing — both values,
sources, dates. Give one way a reader is better served by the preserved conflict than by a single
reconciled number.

From 03-supply-chain/briefing.md under ## Contested:

**Markdown**


### on_time_delivery_rate  _[2 sources, conflicting]_  ⚠️ ESCALATE
- escalation: high-impact metric is contested across sources
- Reported values by source:
- 95.0 percent — supplier_audit (as of 2026-04-10)
- 78.0 percent — logistics (as of 2026-04-05)

Preserving both 95.0 percent (supplier_audit, 2026-04-10) and 78.0 percent (logistics, 2026-04-05) lets a reviewer see the exact disagreement and source provenance instead of masking a 17-percentage-point gap behind a single reconciled number.

**3b. Source goes dark.** Run with `--simulate-timeout`. Paste the part of the briefing showing the
failed source. How is "unreachable" handled differently from "nothing to report," and why does the run
still finish?

From 03-supply-chain/timeout-run.txt (--simulate-timeout):

**Markdown**


> Sources unavailable: logistics
...
## Incomplete
### late_shipment_count  _[missing source: Source logistics failed (timeout)]_
- missing source: Source logistics failed (timeout)

An unreachable source (Source logistics failed (timeout)) records a source failure and marks affected metrics (late_shipment_count) as incomplete due to a failed source, whereas a metric with no reporting source (production_capacity_utilization -> missing source: no source reported this metric) lacks coverage without a source timeout. The coordinator isolates the timed-out source and continues synthesizing remaining sources so the briefing still completes.

**3c. Dates as a guardrail.** Quote two claims about the same supplier with different dates. How does
requiring a date stop a time difference from reading as a contradiction?

From 03-supply-chain/briefing.md under ### defect_rate_ppm  _[corroborated across 2 sources]_:

**Markdown**


- 180.0 ppm — supplier_audit (as of 2026-04-10)
- 190.0 ppm — internal_quality (as of 2026-04-08)

Attaching as of dates anchors each reading to its reporting date rather than treating any two readings at face value as simultaneous snapshots of the same moment.
---

## 4. Synthesis

**4a. One principle.** Name the single moment in your runs (system + artifact) where *evaluate the
output, don't trust the model's word* most clearly caught something a trusting design would have
shipped.

In automated multi-source compliance or vendor risk intake from unstructured documents, I would start with provenance-preserving conflict annotation paired with deterministic checks, and instrument source availability/timeout rates, conflicting-metric counts, escalation counts, and mypy/ruff CI gate status (supply_chain_risk\coordinator.py:99 and supply_chain_risk\readers.py:145 in 03-supply-chain/static-checks.txt) to detect regressions early.

**4b. Confidence ≠ correctness.** Pick the system where this mattered most, and explain why using
something you observed.

System 1 (01-policy-pipeline/calibration-report.txt): umbrella  exclusions recorded conf=0.93 with acc=0.00 (brier=0.865), while auto  premium_amount had conf=0.95 and acc=1.00 (brier=0.002). High confidence on a specific policy-and-field slice can coincide with complete inaccuracy, so routing or auto-approval cannot rely on confidence scores alone.

**4c. Apply it.** Describe a real workflow where an LLM pulls structured results from messy input.
Which pattern — validated retry with escalation, independent review with deterministic routing, or
provenance-preserving conflict annotation — would you reach for first, and what would you instrument
to know when it broke?

In automated vendor invoice and purchase-order reconciliation across PDFs, ERP records, and emails, I would reach for provenance-preserving conflict annotation first so conflicting figures stay visible with source and date attribution rather than getting silently averaged or overwritten. To know when it broke, I would instrument document/source parse error and timeout rates, contested/conflicting field counts, human escalation rates, and static-check/test pass rates (mypy, ruff, and pytest).
