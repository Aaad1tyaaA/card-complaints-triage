# RBI Ombudsman complaint timing

The Reserve Bank recorded 13.34 lakh complaints in FY 2024–25, up 13.55% from the prior year under RB-IOS 2021. That figure is the all-complaint national intake across the RBI channels covered in the report. [RBI FY 2024–25 annual report](https://rbi.org.in/Scripts/PublicationsView.aspx?id=23441)

RB-IOS 2026 took effect on July 1, 2026. For new cases under that scheme, the customer first raises the complaint with the regulated entity. For cases without a reply, the Ombudsman window opens after the higher of 30 days and the applicable RBI, NPCI or card-network timeline. The customer can also file after receiving an unsatisfactory reply or resolution, subject to the scheme's maintainability requirements. RBI describes the transition rules for earlier cases and appeals in its FAQ. [RBI RB-IOS 2026 FAQ, questions 1, 11 and 17](https://www.rbi.org.in/commonman/English/Scripts/PressReleases.aspx?Id=3407)

| Required capability | Acceptance criterion |
| --- | --- |
| Capture first complaint | Store the date the regulated entity received the case and retain proof of submission. |
| Apply the right timeline | Store scheme version and any applicable issue-level regulatory or network duration, with the source and effective date. |
| Track a response | Record the reply date, resolution and whether the customer disputed it. Make the relevant complaint route visible. |
| Measure service separately | Track internal service SLAs and Ombudsman eligibility with separate fields. A handoff or reopened task preserves the original receipt time. |

The CFPB archive lacks the internal event history needed to measure these controls. The India requirements are a proposed operational design.
