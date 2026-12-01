"""Validates extracted policy records and categorises failures.

The validator only handles semantic and consistency errors. JSON-syntax errors
are eliminated upstream by tool_choice-forced structured tool calls — the SDK
enforces the schema before this validator runs.
"""
from __future__ import annotations

from typing import Any

from policy_extractor.records import ValidationError

_REQUIRED_FIELDS = (
    "premium_amount",
    "deductible",
    "coverage_limit",
    "endorsements",
    "exclusions",
)

_NUMERIC_RANGE_SPECS: tuple[tuple[str, str, str], ...] = (
    (
        "premium_amount",
        "negative_premium",
        "Premium amount must be non-negative.",
    ),
    (
        "deductible",
        "negative_deductible",
        "Deductible must be non-negative.",
    ),
    (
        "coverage_limit",
        "negative_coverage_limit",
        "Coverage limit must be non-negative.",
    ),
)

def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def validate_extraction(extraction: dict[str, Any]) -> ValidationError | None:
    """Return the first ValidationError found, or None if extraction is clean.

    Checks run in this order:
      1. Required fields absent (null) → missing_source
      2. Numeric fields out of legal range (negative premium, etc.) → format
      3. Cross-field consistency (premium vs sum of components) → consistency
    """
    # TODO: Run the three checks in order and return the first error found
    # (or None when all three pass).
    if err := _check_required_present(extraction):
        return err
    if err := _check_numeric_ranges(extraction):
        return err
    if err := _check_premium_components_consistency(extraction):
        return err
    return None

def _check_required_present(extraction: dict[str, Any]) -> ValidationError | None:
    """Return missing_source ValidationError for the first null required field, else None."""
    # TODO: For each field in _REQUIRED_FIELDS, if extraction.get(field) is None
    # return a ValidationError with category="missing_source" and
    # detected_pattern=f"{field}_absent". The message should explain that retry is
    # futile because the source document does not contain this information.
    for field in _REQUIRED_FIELDS:
        if extraction.get(field) is None:
            return ValidationError(
                field=field,
                category="missing_source",
                detected_pattern=f"{field}_absent",
                observed_value=None,
                message=(
                    f"Required field '{field}' is absent because the source document "
                    "does not contain this information; retry is futile."
                ),
            )
    return None

def _check_numeric_ranges(extraction: dict[str, Any]) -> ValidationError | None:
    """Return format ValidationError for any negative numeric field, else None."""
    # TODO: Reject negative premium_amount, deductible, coverage_limit.
    # Use detected_patterns "negative_premium", "negative_deductible",
    # "negative_coverage_limit". category="format" — these are recoverable, so the
    # retry loop should feed the offending value back to the model.
    for field_name, pattern, message in _NUMERIC_RANGE_SPECS:
        value = extraction.get(field_name)
        if _is_number(value) and value < 0:
            return ValidationError(
                field=field_name,
                category="format",
                detected_pattern=pattern,
                observed_value=value,
                message=message,
            )
    return None

def _check_premium_components_consistency(
    extraction: dict[str, Any],
) -> ValidationError | None:
    """Return consistency ValidationError when stated premium ≠ sum(components), else None."""
    # TODO: If premium_components is non-empty AND premium_amount is a number,
    # compare sum(components.amount) to premium_amount and emit a consistency error
    # when they diverge.
    #
    # ⚠ Use a tolerance on the comparison (e.g., abs(delta) > 0.01) — components
    # carry cents and strict floating-point equality will fire false positives on
    # every itemised policy. detected_pattern="premium_does_not_match_components".
    components = extraction.get("premium_components")
    premium = extraction.get("premium_amount")

    if isinstance(components, list) and len(components) > 0 and _is_number(premium):
        component_sum = round(
            sum(
                float(item["amount"])
                for item in components
                if isinstance(item, dict) and _is_number(item.get("amount"))
            ),
            2,
        )
        if abs(component_sum - float(premium)) > 0.01:
            return ValidationError(
                field="premium_amount",
                category="consistency",
                detected_pattern="premium_does_not_match_components",
                observed_value=premium,
                message=(
                    f"Stated premium ({premium}) does not match the sum of "
                    f"itemised premium components ({component_sum})."
                ),
            )

    return None