"""Build the CFPB database when needed and rebuild the local analysis outputs."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("00_profile.py", "01_metric_tree.py", "02_spikes.py", "03_samples.py",
           "04_tag_rules.py", "07_relief_gap.py", "08_rice.py")


def run(script, env, *args):
    """Run one step, echo its output and keep a copy in outputs/logs/<step>.log."""
    print(f"\n{script}", flush=True)
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args], cwd=ROOT, env={**env, "PYTHONUTF8": "1"},
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = "\n".join(line for line in done.stdout.splitlines() if "▕" not in line)
    print(text, flush=True)
    logs = ROOT / "outputs" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / f"{Path(script).stem}.log").write_text(text + "\n", encoding="utf-8")
    if done.returncode:
        print(done.stderr, file=sys.stderr)
        raise SystemExit(f"{script} failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, help="Use an existing DuckDB database in read-only mode")
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    args = parser.parse_args()
    env = os.environ.copy()
    database = args.database or env.get("CFPB_DATABASE")
    if database:
        path = Path(database).resolve()
        if not path.is_file():
            parser.error(f"Database does not exist: {path}")
        env["CFPB_DATABASE"] = str(path)
    elif not (ROOT / "complaints.duckdb").is_file():
        archives = args.raw_dir.resolve()
        parquet = ROOT / "data" / "parquet"
        missing = [n for n in range(4, 22) if not any(archives.glob(f"CCDB_Export_{n}_*.zip"))
                   and not (parquet / f"export_{n:02d}.parquet").is_file()]
        if missing:
            parser.error(f"Missing CFPB exports: {', '.join(map(str, missing))}")
        run("build_db.py", env, "--raw-dir", str(archives))
    for script in MODULES:
        run(script, env)


if __name__ == "__main__":
    main()
