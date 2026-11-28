"""Use the existing DuckDB query files or a clearly labeled packaged snapshot."""

import importlib
import os
from pathlib import Path

import pandas as pd


class NotebookData:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.lending = (self.root / "sql/18_scorecard_cohorts.sql").is_file()
        key, default = (("LENDING_DATABASE", "lending.duckdb") if self.lending else
                        ("CFPB_DATABASE", "complaints.duckdb"))
        self.database = Path(os.environ.get(key, self.root / default)).resolve()
        self.tags = Path(os.environ.get("CFPB_RULES_TAGS", self.root / "data/tags/rules_tags.parquet")).resolve()
        requested = os.environ.get("PORTFOLIO_NOTEBOOK_MODE", "auto")
        if requested not in {"auto", "live", "snapshot"}:
            raise ValueError("PORTFOLIO_NOTEBOOK_MODE must be auto, live or snapshot")
        available = self.database.is_file() and (self.lending or self.tags.is_file())
        if requested == "live" and not available:
            raise FileNotFoundError(f"Live mode requires {self.database}" + (f" and {self.tags}" if not self.lending else ""))
        self.live = available and requested != "snapshot"
        self.label = "Live DuckDB SQL" if self.live else "Packaged CSV snapshot"
        self.queries = {p.stem[3:]: p for p in (self.root / "sql").glob("*.sql")}
        self.results = {}
        self.connection = None

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def _open(self):
        import duckdb

        self.connection = duckdb.connect(str(self.database), read_only=True,
                                         config={"threads": 1, "memory_limit": "850MB"})
        if not self.lending:
            self.connection.execute("create temp table rules_tags as select * from read_parquet(?)", [str(self.tags)])
            count, unique = self.connection.execute("select count(*), count(distinct complaint_id) from rules_tags").fetchone()
            if count != unique:
                raise ValueError("Rules tags must have one row per complaint ID")
            self.connection.execute("create temp table review_categories as select * from read_csv(?)",
                                    [str(self.root / "outputs/assistant_review_categories.csv")])
        for name in sorted(self.queries, key=lambda key: self.queries[key].name):
            if name.startswith("setup"):
                self.connection.execute(self.queries[name].read_text(encoding="utf-8"))

    def _query(self, name):
        if self.connection is None:
            try:
                self._open()
            except Exception:
                self.close()
                raise
        frame = self.connection.execute(self.queries[name].read_text(encoding="utf-8")).df()
        for column in frame.select_dtypes(include=["datetime"]).columns:
            frame[column] = frame[column].dt.strftime("%Y-%m-%d")
        return frame

    def read(self, name):
        if name in self.results:
            return self.results[name].copy()
        if not self.live:
            path = (self.root / "docs/uat_boundary_cases.csv" if name == "uat_boundary_cases" else
                    self.root / "outputs" / f"{name}.csv")
            self.results[name] = pd.read_csv(path)
        elif name in self.queries:
            self.results[name] = self._query(name)
        elif name in {"unit_economics", "scenarios"}:
            from lending_economics import summarize_economics
            estimates, scenarios = summarize_economics(self.read("baseline_economics"),
                self.read("pilot_2016_comparison"), self.read("2018_eligible_volume"))
            self.results.update(unit_economics=estimates, scenarios=scenarios)
        elif name in {"scorecard_validation", "scorecard_coefficients"}:
            scorecard = importlib.import_module("07_scorecard")
            metrics, weights = scorecard.fit_scorecard(self.read("scorecard_cohorts"))
            self.results.update(scorecard_validation=metrics, scorecard_coefficients=weights)
        elif name == "test_design":
            pilot = importlib.import_module("05_test_design")
            self.results[name] = pilot.design_pilot(self.read("pilot_early_outcomes"), self.read("unit_economics"))
        else:
            raise KeyError(f"No live notebook query produces {name}")
        return self.results[name].copy()
