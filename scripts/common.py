"""Shared paths, project scope, database connection and chart style."""
import os
from pathlib import Path
import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("CFPB_DATABASE", ROOT / "complaints.duckdb")).resolve()
OUT = ROOT / "outputs"
CHARTS = ROOT / "charts"

BLUE, ORANGE, AQUA, YELLOW, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#8a8984"
INK, INK2 = "#0b0b0b", "#52514e"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "savefig.bbox": "tight",
    "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.6, "axes.axisbelow": True,
    "lines.linewidth": 2, "legend.frameon": False,
})

START, END = "2023-01-01", "2026-08-14"   # narratives were published up to 14 Aug 2026
CARD_SUBS = ("General-purpose credit card or charge card", "Store credit card")
WALLET_SUBS = ("Domestic (US) money transfer", "Mobile or digital wallet")

# In-scope complaints: credit cards (both product labels) and domestic transfers / digital wallets.
SCOPE = f"""
create or replace temp view scope as
select *,
       case when product = 'Money transfer, virtual currency, or money service'
            then 'Wallet / transfer' else 'Credit card' end                       as segment,
       date_trunc('month', date_received)::date                                  as month,
       coalesce(narrative, '') <> ''                                             as has_narrative,
       company_response in ('Closed with monetary relief', 'Closed with non-monetary relief') as relief,
       company_response = 'Closed with explanation'                              as explanation_only,
       company_response = 'In progress'                                          as in_progress,
       timely_response = 'Yes'                                                   as timely
from complaints
where date_received between '{START}' and '{END}'
  and (product = 'Credit card'
       or (product = 'Credit card or prepaid card' and sub_product in {CARD_SUBS})
       or (product = 'Money transfer, virtual currency, or money service' and sub_product in {WALLET_SUBS}))
"""


def connect(database=DB):
    con = duckdb.connect(str(database), read_only=True, config={"threads": 2, "memory_limit": "1200MB",
                         "temp_directory": str(ROOT / "data" / "duckdb_spill")})
    con.sql("set enable_progress_bar = false")
    con.sql(SCOPE)
    return con


def save(fig, name):
    CHARTS.mkdir(exist_ok=True)
    fig.savefig(CHARTS / f"{name}.png")
    plt.close(fig)


def write(df, name):
    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / f"{name}.csv", index=False)
    return df

# Root-cause taxonomy (built from reading the 600-narrative design sample).
TAXONOMY = {
    "fraud_unauthorized": "Unauthorized charge, account takeover or account opened in my name - not resolved",
    "scam_authorized": "I was tricked into sending money (scam / impersonation) and the firm won't reimburse",
    "merchant_dispute": "Purchase dispute: goods or services not received / not as described, refund not credited",
    "billing_fees_interest": "Billing error, fee, interest, APR or balance-transfer terms",
    "payment_posting": "Payment not posted, misapplied, autopay problem, or late fee from it",
    "account_closed_frozen": "Account closed, frozen, restricted, funds held, or credit limit cut",
    "transfer_problem": "Transfer delayed, stuck, failed, reversed or sent to the wrong person (no scam)",
    "credit_reporting": "Wrong information reported to credit bureaus (late payments, balances, accounts)",
    "rewards_benefits": "Rewards, points, cash back, promotional offer or card benefit not honoured",
    "service_access_other": "Customer service failure, can't log in, card not received, application, or anything else",
}
