"""Interactive portfolio explorer. Run with Streamlit in either project."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from portfolio_metrics import filter_complaints, filter_lending, pilot_estimate, score_priorities

DATA = Path(__file__).resolve().parent / "data"
LENDING = (DATA / "scenarios.csv").is_file()
# Chart colours per project, checked for colour-blind separation and contrast on each background.
PALETTE = (["#0F7B5F", "#C06F1C", "#3B6FB6", "#B04A6F", "#7A8B3A"] if LENDING else
           ["#8B7CF6", "#1E9DA8", "#A88418", "#D95887", "#4F86E0"])
ACCENT_RGB = "15,123,95" if LENDING else "139,124,246"


@st.cache_data
def read(table):
    return pd.read_csv(DATA / f"{table}.csv")


def figures(metrics):
    for column, (label, value) in zip(st.columns(len(metrics)), metrics, strict=True):
        column.metric(label, value)


def chart(plot):
    st.altair_chart(plot.properties(height=292).configure_view(strokeWidth=0), width="stretch")


def line(frame, x, y, label, fmt=",", group=None):
    fields = {"x": x, "y": alt.Y(y, title=label, axis=alt.Axis(format=fmt)),
              "tooltip": [alt.Tooltip(x), alt.Tooltip(y, format=fmt)]}
    if group:
        fields["color"] = alt.Color(group, scale=alt.Scale(range=PALETTE))
        fields["tooltip"].append(alt.Tooltip(group))
    return alt.Chart(frame).mark_line(color=PALETTE[0], strokeWidth=2.8, point=False).encode(**fields)


def bars(frame, name, value, label, fmt=",", group=None):
    fields = {"y": alt.Y(name, sort="-x", title=None), "x": alt.X(value, title=label, axis=alt.Axis(format=fmt)),
              "tooltip": [alt.Tooltip(name), alt.Tooltip(value, format=fmt)]}
    if group:
        fields["color"] = alt.Color(group, scale=alt.Scale(range=PALETTE))
        fields["yOffset"] = group
        fields["tooltip"].append(alt.Tooltip(group))
    return alt.Chart(frame).mark_bar(color=PALETTE[0], cornerRadiusEnd=3).encode(**fields)


def table(frame, columns=None):
    st.dataframe(frame, hide_index=True, width="stretch", column_config=columns or {})


def lending():
    yearly = read("funnel_yearly")
    months = read("funnel_monthly")
    months["month"] = pd.to_datetime(months.month)
    scenarios = read("scenarios")
    base = scenarios.iloc[1]
    economics = read("unit_economics").iloc[0]
    overview, segments, cohorts, evidence, planner = st.tabs(["Overview", "Policy boundary", "Loan cohorts", "Evidence", "Pilot planner"])
    with overview:
        selected = st.slider("Issuance and application years", 2007, 2018, (2007, 2018))
        shown = filter_lending(months, selected)
        labeled = yearly[yearly.year.between(*selected)]
        applications, issued = int(shown.applications.sum()), int(shown.issued.sum())
        figures([("Observed applications", f"{applications:,}"), ("Issued loans", f"{issued:,}"),
                 ("Observed issuance rate", f"{issued / applications:.2%}"), ("Base pilot contribution", f"${base.total_profit/1e6:.2f}M")])
        st.info("Test a limited expansion into the 40–45% debt-to-income band. Track credit outcomes before any rollout.")
        left, right = st.columns([1.2, 1])
        with left:
            st.subheader("Observed applications")
            chart(line(shown, "month:T", "applications:Q", "Applications", ","))
        with right:
            st.subheader("Issuance by year")
            labeled = labeled.assign(rate=labeled.issued/labeled.applications)
            chart(bars(labeled, "year:O", "rate:Q", "Issued / observed", ".1%"))
        st.caption("The date filter applies to the funnel. The contribution card uses the fixed historical scenario. Issued records are grouped by issue date and rejects by application date.")
    with segments:
        st.subheader("What changes near the DTI boundary?")
        dti = read("funnel_dti")
        options = sorted(dti.year.unique())
        years = st.multiselect("Compare DTI curves by year", options, default=[2015, 2016, 2018])
        selected_band = dti[dti.year.isin(years)].assign(rate=lambda x: x.issued / x.applications)
        if years:
            chart(line(selected_band, "dti_band:Q", "rate:Q", "Observed issuance", ".1%", "year:N"))
        else:
            st.info("Select one or more years to compare.")
        st.subheader("FICO and DTI on comparable records")
        fico = read("policy_grid_fico_dti")
        year = st.selectbox("Comparable score year", sorted(fico.year.unique()))
        grid = fico[fico.year.eq(year)].assign(rate=lambda x: x.issued / x.applications)
        chart(alt.Chart(grid).mark_rect().encode(x=alt.X("dti_band:O", title="DTI band starts at (%)"),
              y=alt.Y("fico_band:O", title="FICO band"), color=alt.Color("rate:Q", title="Issuance", scale=alt.Scale(scheme="greens"), legend=alt.Legend(format=".0%")),
              tooltip=["fico_band", "dti_band", "applications", "issued", alt.Tooltip("rate", format=".2%")]))
        st.caption("The comparable rejected-file score window ends in October 2013. The highest displayed bands pool the remaining values.")
    with cohorts:
        st.subheader("How charge-off experience changes with loan age")
        loans = read("vintage_curves_quarterly").assign(year=lambda x: x.vintage.str[:4])
        selected_year = st.multiselect("Issue vintages", sorted(loans.year.unique()), default=sorted(loans.year.unique()))
        data = loans[loans.year.isin(selected_year)].assign(weighted=lambda x: x.cum_charge_off * x.loans)
        points = data.groupby(["year", "mob"], as_index=False)[["loans", "weighted"]].sum()
        if len(points):
            points["rate"] = points.weighted / points.loans
            chart(line(points, "mob:Q", "rate:Q", "Weighted cumulative charge-off proxy", ".1%", "year:N"))
        else:
            st.info("Select an issue vintage to inspect the curve.")
        table(read("vintage_final_by_year"))
        st.caption("Curves use month of last payment as the available timing proxy on resolved 36-month vintages.")
    with evidence:
        st.subheader("Out-of-time scorecard")
        fit = read("scorecard_validation").iloc[0]
        figures([("Training loans", f"{fit.train_loans:,}"), ("Holdout loans", f"{fit.holdout_loans:,}"),
                 ("Holdout ROC AUC", f"{fit.roc_auc:.3f}"), ("Brier score", f"{fit.brier_score:.4f}")])
        chart(bars(read("scorecard_coefficients"), "feature:N", "log_odds_per_training_sd:Q", "Log odds per training SD", ".2f"))
        st.subheader("Recorded boundary cases")
        table(read("uat_boundary_cases"))
        st.caption("Scorecard rows are resolved issued loans. Rejected records have no observed repayment outcomes. This supporting check does not determine pilot eligibility.")
    with planner:
        st.subheader("Model the proposed 40–45% DTI pilot")
        c1, c2 = st.columns(2)
        approval = c1.slider("Additional approval rate (%)", 0.0, 15.0, float(economics.approval_35_40_2018 * 100), step=0.01) / 100
        multiplier = c2.slider("Charge-off risk multiplier", 0.5, 2.5, float(economics.rr), step=0.01)
        loans, chargeoff, total = pilot_estimate(economics, approval, multiplier)
        figures([("Incremental loans", f"{loans:,}"), ("Modeled charge-off rate", f"{chargeoff:.2%}"),
                 ("Lifetime contribution", f"${total:,.0f}"), ("Break-even charge-off", f"{economics.break_even_pd:.2%}")])
        scenario_view = scenarios.assign(Case=scenarios.scenario.str.split(" ").str[0], Contribution=scenarios.total_profit)
        chart(bars(scenario_view, "Case:N", "Contribution:Q", "Lifetime contribution (USD)", "$,.0f"))
        st.caption("The model uses one annual intake cohort with historical cash flows over the loan term. Funding costs, operating costs, tax and discounting are excluded.")


def complaints():
    operations = read("dashboard_monthly")
    operations["month"] = pd.to_datetime(operations.month)
    overview, segments, relief, evidence, planner = st.tabs(["Overview", "Segments", "Relief & causes", "Evidence", "Priority planner"])
    with overview:
        segment = st.selectbox("Complaint segment", ["All complaints", *sorted(operations.segment.unique())])
        data = filter_complaints(operations, segment)
        s = data[["complaints", "resolved", "relief", "timely", "timely_known", "narratives"]].sum()
        figures([("Complaints", f"{s.complaints:,}"), ("Recorded outcome relief", f"{s.relief / s.resolved:.2%}"),
                 ("Timely responses", f"{s.timely / s.timely_known:.1%}"), ("Published narrative share", f"{s.narratives / s.complaints:.1%}")])
        st.info("Fraud specialist routing ranks first and dispute evidence guidance second under both template treatments. Validate the root-cause labels before rollout.")
        months = data.groupby(["month", "segment"], as_index=False)[["complaints", "relief", "resolved"]].sum()
        months["rate"] = months.relief / months.resolved
        left, right = st.columns([1.15, 1])
        with left:
            st.subheader("Monthly volume")
            chart(line(months, "month:T", "complaints:Q", "Complaints", ",", "segment:N"))
        with right:
            st.subheader("Monthly relief")
            chart(line(months, "month:T", "rate:Q", "Outcome relief", ".0%", "segment:N"))
        st.caption("The snapshot covers January 2023 through 14 August 2026. August 2026 is partial.")
    with segments:
        st.subheader("Which issues account for complaint volume?")
        segment = st.selectbox("Issue segment", sorted(operations.segment.unique()))
        data = operations[operations.segment.eq(segment)].groupby("issue", as_index=False)[["complaints", "resolved", "relief"]].sum()
        data = data.nlargest(10, "complaints").assign(rate=lambda x: x.relief / x.resolved)
        chart(bars(data, "issue:N", "complaints:Q", "Complaints"))
        table(data, {"rate": st.column_config.NumberColumn("Relief rate", format="percent")})
    with relief:
        st.subheader("Where reported relief differs")
        include = st.toggle("Exclude flagged template complaints", key="relief-templates")
        variant = "exclude_flagged" if include else "all"
        all_causes = read("relief_by_root_cause")
        segment = st.selectbox("Relief segment", list(all_causes.segment.unique()))
        causes = all_causes[(all_causes.variant == variant) & (all_causes.segment == segment)].assign(Cause=lambda x: x.root_cause.str.replace("_", " ").str.capitalize())
        chart(bars(causes, "Cause:N", "relief_rate:Q", "Reported relief", ".0%"))
        st.subheader("Company comparison with a common issue mix")
        companies = read("relief_company_adjusted")
        company_segment = st.selectbox("Company comparison segment", sorted(companies.segment.unique()))
        firms = companies[(companies.variant == variant) & (companies.segment == company_segment)].copy()
        table(firms[["company", "raw_rate", "adjusted_rate", "standard_coverage", "company_coverage"]], {
            key: st.column_config.NumberColumn(label, format="percent") for key, label in {
                "raw_rate": "Raw relief", "adjusted_rate": "Issue-adjusted relief", "standard_coverage": "Standard coverage", "company_coverage": "Company coverage"}.items()})
        st.caption("Only recorded outcomes enter the relief denominator. The adjustment holds supported issue weights constant within each segment.")
    with evidence:
        st.subheader("Spikes and narrative coverage")
        spike = read("spike_flags").sort_values("excess", ascending=False)
        figures([("Flagged issue-months", f"{len(spike):,}"), ("Rules-tagged narratives", f"{operations.narratives.sum():,}"),
                 ("Template flags", f"{operations.template_flags.sum():,}")])
        table(spike[["month", "segment", "issue", "complaints", "baseline", "excess"]].head(12))
        st.caption("Repeated complaint campaigns can contribute to spikes. The archives alone do not establish company misconduct or case-level causes.")
    with planner:
        st.subheader("Prioritize recovery and servicing interventions")
        remove = st.toggle("Exclude flagged template complaints", key="planner-templates")
        override = st.toggle("Override measured confidence", key="planner-confidence")
        confidence = st.slider("Confidence for every fix (%)", 0, 100, 50) / 100 if override else None
        fixes = read("rice_priorities")
        variant = "exclude_flagged" if remove else "all"
        current = fixes[fixes.variant.eq(variant)]
        effort = st.selectbox("Vary effort for", current.fix.tolist())
        estimated = st.slider("Selected intervention effort (person-months)", 1.0, 12.0,
                              float(current.loc[current.fix.eq(effort), "effort_person_months"].iloc[0]), 0.5)
        current = score_priorities(fixes, variant, confidence, effort, estimated)
        chart(bars(current, "fix:N", "Score:Q", "RICE score", ".1f"))
        table(current[["fix", "reach", "impact", "confidence", "effort_person_months", "Score"]])
        st.caption("Impact is the share of tagged complaints closed without relief. Confidence is each rule's precision "
                   "in the blinded 200-case review. Effort is an assumption. The score ranks investigation, not revenue.")


TITLE = "Lending Club · Credit Policy" if LENDING else "CFPB · Complaint Operations"
st.set_page_config(page_title=TITLE, layout="wide")
st.markdown("""<style>
.block-container {max-width:1480px;padding-top:2.5rem}
[data-testid="stMetric"] {background:rgba(ACCENT,.06);border:1px solid rgba(ACCENT,.22);border-radius:14px;padding:18px}
h1 {letter-spacing:-.045em} h3 {letter-spacing:-.025em}
[data-testid="stTabs"] {margin-top:1.4rem}
</style>""".replace("ACCENT", ACCENT_RGB), unsafe_allow_html=True)
st.title(TITLE)
st.caption("Historical loan application, funding and performance data" if LENDING else "Public card, digital wallet and domestic transfer complaints")
if LENDING:
    lending()
else:
    complaints()
