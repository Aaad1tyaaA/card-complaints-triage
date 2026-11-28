"""Computation shared by the Streamlit controls and their offline checks."""

import pandas as pd


def filter_lending(months, years):
    return months.loc[pd.to_datetime(months.month).dt.year.between(*years)]


def pilot_estimate(economics, approval, risk_multiplier):
    loans = round(float(economics.applicants_40_45_2018) * approval)
    chargeoff = float(economics.pd_base) * risk_multiplier
    lifetime = loans * ((1 - chargeoff) * economics.gain_good + chargeoff * economics.loss_bad)
    return loans, chargeoff, lifetime


def filter_complaints(operations, segment):
    if segment == "All complaints":
        return operations
    return operations.loc[operations.segment.eq(segment)]


def score_priorities(fixes, variant, confidence=None, selected=None, effort=None):
    """RICE score; confidence=None uses each fix's measured rules precision."""
    scores = fixes.loc[fixes.variant.eq(variant)].copy()
    if selected is not None:
        scores.loc[scores.fix.eq(selected), "effort_person_months"] = effort
    if confidence is not None:
        scores["confidence"] = confidence
    scores["Score"] = scores.reach * scores.impact * scores.confidence / scores.effort_person_months
    return scores.sort_values(["Score", "reach"], ascending=False, kind="stable")
