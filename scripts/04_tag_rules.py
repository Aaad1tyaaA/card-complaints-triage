"""Keyword-rules root-cause tagger (works without an API key). First matching rule wins."""
import re
import duckdb
from common import ROOT, TAXONOMY, connect

TAGS = ROOT / "data" / "tags"

# Order matters: the more specific causes are checked before the broad ones.
RULES = [
    ("scam_authorized", r"\bscam|scammer|impersonat|tricked|pretend(ed|ing) to be|fake (seller|buyer|website|job)|romance|"
                        r"phishing|claim(ed|ing) to be from|spoof"),
    ("fraud_unauthorized", r"unauthori[sz]ed|did not authori[sz]e|didn'?t authori[sz]e|fraudulent (charge|transaction|account)|"
                           r"identity theft|stolen (card|phone|identity)|account (was )?(hacked|compromised|taken over)|"
                           r"opened in my name|not (make|made|recogni[sz]e) (these|this|the) (charge|transaction)"),
    ("credit_reporting", r"credit (report|bureau|score)|reporting .{0,30}late|late payment(s)? (reported|on my)|"
                         r"equifax|experian|transunion|15 u\.?s\.?c\.? ?1681|fcra"),
    ("merchant_dispute", r"never (received|arrived|delivered)|not as described|defective|merchant|refund|chargeback|"
                         r"dispute(d)? (the|a|this) (charge|purchase|transaction)|goods|services? not (rendered|provided)"),
    ("account_closed_frozen", r"(account|card) (was |has been )?(closed|frozen|suspended|restricted|locked|limited|deactivated)|"
                              r"(closed|froze|suspended|restricted|locked) my (account|card)|funds? (on )?hold|"
                              r"(lowered|reduced|cut|decreased) my (credit )?limit|credit limit (was )?(lowered|reduced|cut|decreased)"),
    ("payment_posting", r"payment (was )?(not|never) (posted|applied|credited|received)|autopay|auto-pay|"
                        r"misapplied|payment .{0,20}(posted late|returned)|made (my|the) payment"),
    ("rewards_benefits", r"reward|points|cash ?back|bonus|promotion(al)?|sign-?up offer|miles|benefit|insurance claim"),
    ("transfer_problem", r"transfer (is |was |has been )?(pending|stuck|delayed|failed|reversed|cancel)|wrong (person|recipient|account)|"
                         r"wire (transfer )?(was )?(not|never|delayed|pending)|(sent|send) money .{0,40}(never|not) (arrived|received)|"
                         r"(money|funds|payment) (is |are |was |were )?(still )?(pending|missing|not (arrived|received))"),
    ("billing_fees_interest", r"\bfees?\b|interest|apr\b|annual fee|late fee|over-?limit|balance transfer|billing error|"
                              r"overcharg|statement"),
]
COMPILED = [(name, re.compile(pat, re.I)) for name, pat in RULES]
TEMPLATE = re.compile(r"inadequate customer service and unfair practices|"
                      r"concerns regarding zelle'?\s?'?s handling of disputes", re.I)
assert {n for n, _ in RULES} | {"service_access_other"} == set(TAXONOMY)


def tag(text):
    for name, pat in COMPILED:
        if pat.search(text):
            return name
    return "service_access_other"


def main():
    TAGS.mkdir(parents=True, exist_ok=True)
    con = connect()
    df = con.sql("select complaint_id, narrative from scope where has_narrative").df()
    uniq = df.drop_duplicates("narrative").copy()
    uniq["root_cause_rules"] = uniq.narrative.map(tag)
    uniq["is_template"] = uniq.narrative.str.contains(TEMPLATE)
    df = df.merge(uniq[["narrative", "root_cause_rules", "is_template"]], on="narrative")
    out = TAGS / "rules_tags.parquet"
    duckdb.sql(f"copy (select complaint_id, root_cause_rules, is_template from df) to '{out.as_posix()}' (format parquet)")
    print(f"tagged {len(df):,} narratives ({len(uniq):,} unique texts)")
    print(df.root_cause_rules.value_counts().to_string())
    print(f"template campaign texts: {df.is_template.sum():,}")


if __name__ == "__main__":
    main()
