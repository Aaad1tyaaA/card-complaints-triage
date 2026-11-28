"""LLM root-cause tagger (Claude Message Batches API, fixed prompt, JSON schema output, on-disk cache).

Usage:
  python scripts/05_tag_llm.py --estimate                 # cost estimate only, no API calls
  python scripts/05_tag_llm.py --estimate-gold            # estimate the 200-case batch only
  python scripts/05_tag_llm.py --gold                     # tag the 200-narrative gold set
  python scripts/05_tag_llm.py --all                      # tag every unique in-scope narrative
  add --model claude-haiku-5-5 to use a cheaper model
Needs ANTHROPIC_API_KEY (or `ant auth login`).
"""
import argparse
import hashlib
import json
import time

import pandas as pd
from common import ROOT, TAXONOMY, connect

TAGS = ROOT / "data" / "tags"
CACHE = TAGS / "llm_cache.jsonl"
PROMPT_VERSION = "v1"

SYSTEM = (
    "You classify US consumer complaints about credit cards and digital wallets / money transfers "
    "by their ROOT CAUSE: the underlying thing that went wrong, not the product.\n\n"
    "Categories:\n"
    + "\n".join(f"- {k}: {v}" for k, v in TAXONOMY.items())
    + "\n\nRules:\n"
    "- Pick the single category that best describes what the consumer wants fixed.\n"
    "- scam_authorized = the consumer sent or approved the payment because they were deceived; "
    "fraud_unauthorized = someone else made the charge or opened the account.\n"
    "- A complaint about the company's handling of a fraud claim is still fraud_unauthorized or scam_authorized.\n"
    "- Use service_access_other only when no other category fits.\n"
    "- confidence is your probability (0-1) that the category is right.\n"
    "Text like XXXX is redaction by the CFPB; ignore it."
)
SCHEMA = {
    "type": "object",
    "properties": {
        "root_cause": {"type": "string", "enum": list(TAXONOMY)},
        "confidence": {"type": "number"},
    },
    "required": ["root_cause", "confidence"],
    "additionalProperties": False,
}
# Standard prices per million tokens. The estimate applies the batch discount once.
PRICE = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}


def key(text, model):
    return hashlib.sha1(f"{PROMPT_VERSION}|{model}|{text}".encode()).hexdigest()


def load_cache():
    if not CACHE.exists():
        return {}
    with CACHE.open(encoding="utf-8") as f:
        return {r["key"]: r for r in map(json.loads, f)}


def texts(which):
    if which == "gold":
        return pd.read_csv(ROOT / "docs" / "labelling" / "gold_set.csv")[["complaint_id", "narrative"]]
    con = connect()
    return con.sql("""select min(complaint_id) as complaint_id, narrative from scope
                      where has_narrative group by narrative""").df()


def estimate(df, model):
    inp, out = PRICE[model]
    # ~4 characters per token; system prompt counted on every request (cache reads would lower this).
    in_tok = (df.narrative.str.len().sum() + len(SYSTEM) * len(df)) / 4
    out_tok = 150 * len(df)  # JSON answer plus short adaptive thinking at low effort (assumption)
    cost = (in_tok * inp + out_tok * out) / 1e6 * 0.5
    print(f"{len(df):,} texts | ~{in_tok:,.0f} input tokens | ~{out_tok:,.0f} output tokens "
          f"| batch cost ~${cost:,.2f} on {model}")


def run(df, model):
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    cache = load_cache()
    todo = df[~df.narrative.map(lambda t: key(t, model) in cache)]
    print(f"{len(df) - len(todo):,} cached, {len(todo):,} to send")
    client = anthropic.Anthropic()
    TAGS.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(todo), 10_000):
        chunk = todo.iloc[start:start + 10_000]
        by_id = {}
        reqs = []
        for t in chunk.narrative:
            k = key(t, model)
            by_id[k] = t
            reqs.append(Request(custom_id=k[:64], params=MessageCreateParamsNonStreaming(
                model=model, max_tokens=1024,
                system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": f"Complaint:\n{t}"}],
            )))
        batch = client.messages.batches.create(requests=reqs)
        print(f"batch {batch.id}: {len(reqs):,} requests")
        while client.messages.batches.retrieve(batch.id).processing_status != "ended":
            time.sleep(60)
        with CACHE.open("a", encoding="utf-8") as f:
            for r in client.messages.batches.results(batch.id):
                row = {"key": r.custom_id, "model": model, "status": r.result.type}
                if r.result.type == "succeeded":
                    msg = r.result.message
                    if msg.stop_reason == "refusal":
                        row["status"] = "refusal"
                    else:
                        row.update(json.loads(next(b.text for b in msg.content if b.type == "text")))
                f.write(json.dumps(row) + "\n")
    cache = load_cache()
    df = df.assign(**{"root_cause_llm": df.narrative.map(lambda t: cache.get(key(t, model), {}).get("root_cause")),
                      "llm_confidence": df.narrative.map(lambda t: cache.get(key(t, model), {}).get("confidence"))})
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--estimate", action="store_true")
    g.add_argument("--estimate-gold", action="store_true")
    g.add_argument("--gold", action="store_true")
    g.add_argument("--all", action="store_true")
    ap.add_argument("--model", default="claude-opus-5-5", choices=list(PRICE))
    a = ap.parse_args()
    if a.estimate_gold:
        estimate(texts("gold"), a.model)
    elif a.estimate:
        for which in ["gold", "all"]:
            estimate(texts(which), a.model)
    else:
        which = "gold" if a.gold else "all"
        out = run(texts(which), a.model)
        out.drop(columns="narrative").to_csv(TAGS / f"llm_tags_{which}.csv", index=False)
        print(out.root_cause_llm.value_counts(dropna=False).to_string())
