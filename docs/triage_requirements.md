# Card complaint smart triage requirements

## Decision and scope

Servicing Operations owns a specialist triage pilot for authorised scam claims and card disputes. Its goals are to reduce time to the first specialist, reduce transfers and give customers accurate status. Complaint narratives, initial decision, human overrides and queue events need distinct audit entries. Keep pre-existing fraud and network deadlines as independent priority inputs.

## Complaint flow

**Current process assumption.** Customer submits a complaint. Intake creates a case and routes it for manual review. A handler requests evidence, transfers the case if necessary, records a resolution and replies. Validate transfer rules, service deadlines and network dependencies with the operating team.

**Proposed process.** Intake validates the case and stores the original receipt time. Rules flag urgency and a taxonomy proposes a category. A specialist queue receives clear cases. Ambiguous cases and low-confidence tags enter a manual triage queue. The agent records acceptance or override, starts evidence collection and tracks deadlines. The case closes when the reply and outcome are recorded. Escalation checks run throughout the case.

## Stories and acceptance traceability

| Requirement | Story | Given / when / then | UAT check |
| --- | --- | --- | --- |
| BR-01 Unique intake | CT-01, Intake agent | Given a valid submission, when it reaches intake, then create one case ID and retain the receipt time. | CT-UAT-01 case created and event timestamp retained |
| BR-02 Duplicate protection | CT-02, Intake agent | Given the same source case ID, when a retry arrives, then return its existing case and log the retry. | CT-UAT-02 repeated intake maintains one case |
| BR-03 Taxonomy suggestion | CT-03, Triage analyst | Given an available narrative, when tagging succeeds, then display a cause, tagger version and reason evidence. | CT-UAT-03 compare suggestion to blinded labels |
| BR-04 Manual fallback | CT-04, Triage analyst | Given an absent, ambiguous or low-confidence tag, when routing runs, then send it to manual triage. | CT-UAT-04 verify unlabelled and no-narrative paths |
| BR-05 Urgent fraud protection | CT-05, Fraud specialist | Given an urgency signal under existing rules, when a conflicting tag is present, then route according to the urgency rule. | CT-UAT-05 verify eligibility is independent of tag |
| BR-06 Scam queue | CT-06, Scam specialist | Given an agent-confirmed authorised scam complaint, when review begins, then assign the scam queue and its checklist. | CT-UAT-06 check assignment and checklist |
| BR-07 Dispute evidence | CT-07, Disputes agent | Given a purchase dispute, when the case is assigned, then show the evidence requirements and any active network deadline. | CT-UAT-07 verify request and deadline display |
| BR-08 Override audit | CT-08, Quality analyst | Given a handler disagrees with a suggestion, when they reassign, then persist the original tag and override reason. | CT-UAT-08 verify audit history |
| BR-09 Preserve receipt time | CT-09, Servicing lead | Given a case changes queues, when service metrics refresh, then keep the initial receipt timestamp. | CT-UAT-09 verify elapsed time through transfer |
| BR-10 Track escalation | CT-10, Compliance analyst | Given a valid India scheme version and applicable deadline, when eligibility changes, then expose the reason and evidence for review. | CT-UAT-10 assert rule version and qualifying date |
| BR-11 Record final response | CT-11, Complaints agent | Given a case is ready to close, when the agent submits a reply, then record outcome, response time and follow-up status. | CT-UAT-11 verify reply evidence and reopening history |
| BR-12 Report performance | CT-12, Operations analyst | Given a release or queue filter, when the dashboard refreshes, then show counts, denominators and rate definitions. | CT-UAT-12 reconcile to the case and event tables |

The public complaint archive supports analysis of classification and reported outcomes. UAT execution for the workflow above needs the servicing application or a test environment. Use the blinded gold set for CT-UAT-03 after human labels are complete.

## Service level measures

| KPI | Definition | Required source |
| --- | --- | --- |
| Time to first specialist | First eligible specialist queue timestamp minus original case receipt time. Show median and 90th percentile. | Intake and queue history |
| Correct first queue | Blinded reviewers' correct first specialist assignments divided by audited routed cases. | Review sample and queue events |
| Manual override rate | Automated suggestions with a first human override divided by cases receiving a suggestion. | Suggestion and override history |
| Internal SLA adherence | Eligible cases meeting the approved response deadline divided by eligible cases with an observed or elapsed deadline. | Case events and versioned SLA policy |
| Relief rate | Monetary or non-monetary relief divided by complaints with a usable final response. | Final case disposition |
| Reopen rate | Cases reopened within the measurement window divided by closures with a complete window. | Case events and closure date |

Set queue targets after sizing staffing and establishing the baseline. `india_ombudsman.md` records the separate external escalation criteria.
