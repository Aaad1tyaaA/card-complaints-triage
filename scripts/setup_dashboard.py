"""Prepare a separate Power BI report with an absolute CSV data path."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]


def prepare_dashboard(root=ROOT, replace=False):
    dashboard = root.resolve() / "dashboard/powerbi"
    (project,) = sorted(dashboard.glob("*.pbip"))
    model = dashboard / f"{project.stem}.SemanticModel"
    report = dashboard / f"{project.stem}.Report"
    data = dashboard / "data"
    models = list((model / "definition/tables").glob("*.tmdl"))
    if not models or any(not (data / f"{table.stem}.csv").is_file()
                         for table in models if " = m\n" in table.read_text(encoding="utf-8")):
        raise ValueError("The Power BI semantic model or an input CSV is missing")
    local = root.resolve() / "dashboard/.local"
    if replace and local.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup = root.resolve() / "data/dashboard_backups" / stamp
        if not (local.resolve().is_relative_to(root.resolve()) and backup.resolve().is_relative_to(root.resolve())):
            raise ValueError("The backup and local copy must stay inside the project folder")
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(local), str(backup))
    if not local.exists():
        local.mkdir()
        for folder in (model, report):
            shutil.copytree(folder, local / folder.name, ignore=shutil.ignore_patterns(".pbi"))
        shutil.copy2(project, local)
    target = local / model.name / "definition/expressions.tmdl"
    path = str(data.resolve()).replace('"', '""')
    edited, count = re.subn(r'^expression DataFolder = "(?:[^"]|"")*" meta ',
        lambda _: f'expression DataFolder = "{path}" meta ', target.read_text(encoding="utf-8"), flags=re.MULTILINE)
    if count != 1:
        raise ValueError("Expected one DataFolder parameter")
    target.write_text(edited, encoding="utf-8", newline="\n")
    return local / project.name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replace", action="store_true", help="Back up the local copy and apply the shared design")
    arguments = parser.parse_args()
    print(prepare_dashboard(replace=arguments.replace))
