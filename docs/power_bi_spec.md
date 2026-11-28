# Power BI complaint operations dashboard

Use CSV UTF-8 imports and type date, whole number, decimal and Boolean fields explicitly. Import the files below as independent tables. Date, issue and segment filters on the first page act on `Operations`. Use page-specific filters for the other tables, whose grains differ. Keep one selected variant on pages two and three and default it to `all`.

| Page | Source tables | Visuals and filters |
| --- | --- | --- |
| Complaint operations | `dashboard_monthly.csv` as `Operations`, `spike_flags.csv` as `Spikes` | Complaints, relief, timely response and narrative-share cards. Monthly complaint and relief trends by segment. Issue counts by segment. Spike table with month, issue, excess and robust z. Use synced Month and Segment fields only after linking each source to verified dimensions. |
| Relief and root causes | `relief_by_root_cause.csv` as `Cause`, `relief_company_adjusted.csv` as `Company` | Cause volume and relief rate by segment. Raw and standardized firm rates with reference and firm coverage. On the firm visual select one segment and show adjusted rate as unavailable where common support is absent. |
| Servicing priorities | `rice_priorities.csv` as `Priorities` | Rank, fix, reach, actual relief rate, benchmark rate, gap, confidence, effort and score. Variant toggles the same six fixes. Display zero-impact candidates as tied on score. |

`Operations` has one row per month, segment and issue. `Cause` includes a pre-aggregated `All` segment. Set the cause table's segment slicer to single select and default it to `All` to prevent double counting. Use August 2026 through the 14th only. The score and company comparison remain fixed to their own historical window.

```dax
Complaints = SUM ( 'Operations'[complaints] )
Recorded Outcomes = SUM ( 'Operations'[resolved] )
Relief Rate = DIVIDE ( SUM ( 'Operations'[relief] ), [Recorded Outcomes] )
Explanation Only Rate = DIVIDE ( SUM ( 'Operations'[explanation_only] ), [Recorded Outcomes] )
Timely Response Rate = DIVIDE ( SUM ( 'Operations'[timely] ), SUM ( 'Operations'[timely_known] ) )
Narrative Share = DIVIDE ( SUM ( 'Operations'[narratives] ), [Complaints] )
Template Flag Share = DIVIDE ( SUM ( 'Operations'[template_flags] ), [Complaints] )

Cause Complaints =
    IF ( HASONEVALUE ( 'Cause'[variant] ) && HASONEVALUE ( 'Cause'[segment] ),
        SUM ( 'Cause'[complaints] ) )
Cause Relief Rate =
    IF ( HASONEVALUE ( 'Cause'[variant] ) && HASONEVALUE ( 'Cause'[segment] ),
        DIVIDE ( SUM ( 'Cause'[relief] ), SUM ( 'Cause'[resolved] ) ) )
Company Adjusted Relief Rate = SELECTEDVALUE ( 'Company'[adjusted_rate] )
Company Raw Relief Rate = SELECTEDVALUE ( 'Company'[raw_rate] )
Reference Coverage = SELECTEDVALUE ( 'Company'[standard_coverage] )
Priority Score = SELECTEDVALUE ( 'Priorities'[rice] )
Priority Relief Gap = SELECTEDVALUE ( 'Priorities'[relief_gap] )
```

With filters cleared, expect 393,108 complaints, 207,780 narratives and approximately 26.26% relief. Wallet and transfer volume should be 112,261. In the RICE visual, fraud specialist routing ranks first and dispute evidence guidance second in both variants. Apply `#2A78D6` to credit card, `#EB6834` to wallet and transfer and `#8A8984` to reference marks. Publish aggregate tables without complaint text. The spec targets Power BI Desktop. Python checks the aggregate control totals.
