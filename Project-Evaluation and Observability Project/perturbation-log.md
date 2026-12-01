# Perturbation Log

For each system, make one deliberate change to an input or configuration, predict the outcome, run
it, and record what actually happened. See the starters in the Instructions, or design your own (your
own experiment earns more credit).

---

### System 1 — validated, routed pipeline

- **Change I made (file + what I changed):** :

Swapped `DEFAULT_EXTRACTOR_MODEL` from `"claude-haiku-4-5"` to `"claude-sonnet-4-6"` in `policy_extractor/batch.py` (line 38), `policy_extractor/retry.py` (line 26), and `policy_extractor/reviewer.py` (line 22) inside `04-hitl-routing\solution` (and/or ran the offline routing/retry tests).

- **Command I ran:** 

sed -i 's/claude-haiku-4-5/claude-sonnet-4-6/g' policy_extractor/batch.py policy_extractor/retry.py policy_extractor/reviewer.py

.venv/Scripts/policy-extractor pipeline data/policies/ --routing-out "$ev/system1/routing_decisions.json" --seed 42 2>&1 \vert{} tee "$ev/system1/pipeline_sonnet.txt"

- **What I predicted:** 

Replacing the unavailable claude-haiku-4-5 default with claude-sonnet-4-6 should bypass the organization/proxy model-availability error on live policy-extractor pipeline calls and allow routing decisions to be generated (while unit tests asserting DEFAULT_EXTRACTOR_MODEL == "claude-haiku-4-5" in tests/test_us02_batch.py and tests/test_us03_review.py would either need updating or be excluded with -m "not live").

- **What actually happened (paste the key output line):** 

Pipeline output recorded decisions_written: 9, auto_approve: 0, human_review: 9, spot_check: 0, escalations: 1, endorsements_absent (count: 1, policies: ["POL-2025-009"], categories: ["missing_source"]), and premium_does_not_match_components (count: 1, policies: ["POL-2025-010"], categories: ["consistency"]), with reviewer disagreements on POL-2025-001 (['deductible', 'coverage_limit']) and other policies (while live Haiku calls on https://claude.vocareum.com/v1/messages returned HTTP/1.1 400 Bad Request for claude-haiku-4-5).

- **How this differs from the unperturbed run:** 

In the unperturbed baseline run using claude-haiku-4-5 against https://claude.vocareum.com/v1/messages, policy-extractor pipeline and the two @pytest.mark.live tests (test_live_extracts_well_formed_policy, test_live_dry_run_sample_against_real_api) failed with anthropic.BadRequestError: Error code: 400 for claude-haiku-4-5, whereas non-live tests (including tests/test_us04_routing.py) ran without calling the unavailable Haiku model.

---

### System 2 — schema-enforced two-pass extraction

- **Change I made (file + what I changed):** 

Contrasted replay extraction across three fixtures in 04-validate-mathematical-consistency\solution\fixtures\documents\: income_sum_mismatch.txt (inconsistent stated monthly total) vs. appraisal_informal_sqft.txt (informal phrasing "about 2,400 sq ft") and income_missing_bonus.txt (omitted bonus fields).

- **Command I ran:**

.venv/Scripts/mortgage-extract fixtures/documents/income_sum_mismatch.txt --mode replay 2>&1 | tee "$ev/system2/income_sum_mismatch.txt"

.venv/Scripts/mortgage-extract fixtures/documents/appraisal_informal_sqft.txt --mode replay 2>&1 | tee "$ev/system2/appraisal_informal_sqft.txt"

.venv/Scripts/mortgage-extract fixtures/documents/income_missing_bonus.txt --mode replay 2>&1 | tee "$ev/system2/income_missing_bonus.txt"

- **What I predicted:** 

income_sum_mismatch.txt should set "consistent": false and report the arithmetic discrepancy between calculated and stated monthly income, while appraisal_informal_sqft.txt should normalize "about 2,400 sq ft" to integer 2400 and income_missing_bonus.txt should keep bonus_monthly and bonus_ytd as null rather than inventing numbers.

- **What actually happened (paste the key output line):**

"consistent": false with "field": "total_monthly_income", "calculated": 9642.17, "stated": 10892.17, "delta": -1250.0 in income_sum_mismatch.txt (alongside "gross_living_area_sqft": 2400 and "consistent": true in appraisal_informal_sqft.txt, and "bonus_monthly": null, "bonus_ytd": null with "consistent": true in income_missing_bonus.txt).

- **How this differs from the unperturbed run:** 

Unlike well-formed/clean documents (appraisal_informal_sqft.txt and income_missing_bonus.txt) that pass validation with "consistent": true and [] discrepancies, income_sum_mismatch.txt triggers the mathematical consistency check and surfaces a -$1,250.00 delta (9642.17 calculated vs. 10892.17 stated).
---

### System 3 — multi-source synthesis

- **Change I made (file + what I changed):**

Passed --simulate-timeout to supply-chain-investigate for meridian in --offline mode inside 03-resilient-coordinator\solution (with PYTHONIOENCODING=utf-8 PYTHONUTF8=1 for Git Bash cp1252 compatibility).

- **Command I ran:** 

PYTHONIOENCODING=utf-8 PYTHONUTF8=1 .venv/Scripts/supply-chain-investigate meridian --offline --simulate-timeout 2>&1 | tee "$ev/system3/briefing_timeout.txt"

- **What I predicted:**

Simulating a timeout on a source (logistics) should mark the affected source/metric as incomplete rather than fabricating data, and remove any conflicting claim that only came from the timed-out source.

- **What actually happened (paste the key output line):**

> Sources unavailable: logistics, Contested becomes _none_, and Incomplete includes late_shipment_count  _[missing source: Source logistics failed (timeout)]_ (alongside production_capacity_utilization  _[missing source: no source reported this metric]_  ⚠️ ESCALATE).

- **How this differs from the unperturbed run:**

In the unperturbed --offline run (briefing_meridian.txt), logistics succeeded: on_time_delivery_rate appeared under Contested (⚠️ ESCALATE) comparing 95.0 percent (supplier_audit, 2026-04-10) against 78.0 percent (logistics, 2026-04-05), late_shipment_count (11.0 shipments) appeared under Well-Established, and average_lead_time_days (12.0 days) was corroborated across two sources (supplier_audit and logistics) instead of single-source supplier_audit only.