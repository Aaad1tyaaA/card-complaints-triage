import importlib
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from common import DB, TAXONOMY

relief = importlib.import_module("07_relief_gap")
rice = importlib.import_module("08_rice")


@pytest.fixture(scope="module")
def complaints():
    return pd.read_csv(ROOT / "tests" / "fixtures" / "complaint_outcomes.csv")


def test_fixture_grain(complaints):
    assert len(complaints) == 450
    assert complaints.complaint_id.is_unique
    assert complaints.is_template.any()
    assert set(complaints.root_cause.dropna()) == set(TAXONOMY)


def assert_outcome_totals(complaints):
    causes = relief.cause_rates(complaints)
    for variant, records in [("all", complaints), ("exclude_flagged", complaints[~complaints.is_template])]:
        cohorts = causes.query("segment == 'All' and variant == @variant")
        assert cohorts.complaints.sum() == records.root_cause.notna().sum()
        assert cohorts.resolved.sum() == (records.root_cause.notna() & records.resolved).sum()
        assert cohorts.relief_rate.dropna().between(0, 1).all()
        assert (cohorts.relief <= cohorts.resolved).all()
    return causes


def test_cause_denominators(complaints):
    assert_outcome_totals(complaints)


def test_adjusted_company_rates(complaints):
    comparisons, weights = relief.company_rates(complaints, top_firms=2, min_cell=2)
    for segment, firms in comparisons.groupby("segment"):
        reference = weights.loc[weights.segment.eq(segment)].set_index("issue")
        assert reference.weight.sum() == pytest.approx(1)
        assert reference.loc[~reference.common_support, "weight"].eq(0).all()
        assert (firms.supported_resolved <= firms.resolved).all()
        for row in firms.itertuples():
            subset = complaints.loc[complaints.resolved & complaints.segment.eq(segment) &
                                    complaints.company.eq(row.company)]
            if row.variant == "exclude_flagged":
                subset = subset[~subset.is_template]
            expected_rate = sum(item.weight * subset.loc[subset.issue.eq(issue), "relief"].mean()
                                for issue, item in reference[reference.common_support].iterrows())
            assert row.adjusted_rate == pytest.approx(expected_rate)
            assert 0 <= row.adjusted_rate <= 1


def test_rice_formula_and_ranking(complaints):
    result = rice.prioritize(relief.cause_rates(complaints))
    for _, group in result.groupby("variant"):
        assert len(group) == 6
        assert group.rice.is_monotonic_decreasing
        for row in group.itertuples():
            assert row.impact == pytest.approx(1 - row.relief_rate)
            assert 0 < row.confidence <= 1
            assert row.rice == pytest.approx(row.reach * row.impact * row.confidence /
                                             row.effort_person_months)


@pytest.mark.skipif(not DB.is_file() or not relief.TAGS.is_file(), reason="Full CFPB data unavailable")
def test_full_population():
    complaints = relief.load_complaints(DB, relief.TAGS)
    assert len(complaints) == 393_108
    assert complaints.complaint_id.is_unique
    assert complaints.root_cause.notna().sum() == 207_780
    assert complaints.is_template.sum() == 37_170
    assert_outcome_totals(complaints)
    monthly = relief.dashboard_monthly(complaints)
    assert monthly.complaints.sum() == 393_108
    assert monthly.narratives.sum() == 207_780
    assert monthly.template_flags.sum() == 37_170
    assert monthly.relief.sum() / monthly.resolved.sum() == pytest.approx(0.2626, abs=0.00005)
