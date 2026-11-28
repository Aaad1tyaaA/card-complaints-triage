"""Build data/parquet/*.parquet and complaints.duckdb from the CFPB narrative-archive ZIPs."""
from pathlib import Path
import argparse
import re
import shutil
import zipfile
import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PQ = ROOT / "data" / "parquet"
TMP = ROOT / "data" / "tmp"
DB = ROOT / "complaints.duckdb"

RENAME = {
    "Date received": "date_received", "Product": "product", "Sub-product": "sub_product",
    "Issue": "issue", "Sub-issue": "sub_issue", "Consumer complaint narrative": "narrative",
    "Company public response": "company_public_response", "Company": "company",
    "State": "state", "ZIP code": "zip_code", "Tags": "tags", "Submitted via": "submitted_via",
    "Date sent to company": "date_sent", "Company response to consumer": "company_response",
    "Timely response?": "timely_response", "Complaint ID": "complaint_id",
}


def export_no(path):
    return int(re.search(r"Export_(\d+)_", path.name).group(1))


def main(raw=RAW, parquet=PQ, database=DB):
    parquet.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    settings = {"threads": 1, "memory_limit": "850MB", "preserve_insertion_order": "false",
                "temp_directory": str(TMP / "spill")}
    con = duckdb.connect(config=settings)
    sel = ", ".join(f'"{k}" as {v}' for k, v in RENAME.items())
    for z in sorted(raw.glob("CCDB_Export_*.zip"), key=export_no):
        n = export_no(z)
        out = parquet / f"export_{n:02d}.parquet"
        if out.exists():
            continue
        csv_path = TMP / f"export_{n:02d}.csv"
        staging = out.with_suffix(".partial")
        try:
            with zipfile.ZipFile(z) as zf:
                member, = [entry for entry in zf.infolist() if entry.filename.lower().endswith(".csv")]
                with zf.open(member) as source, csv_path.open("wb") as target:
                    shutil.copyfileobj(source, target, length=128 * 1024)
            con.sql(f"""
            copy (select {n} as export_no, {sel}
                  from read_csv('{csv_path.as_posix()}', header=true, all_varchar=true))
            to '{staging.as_posix()}' (format parquet, compression zstd)
            """)
            staging.replace(out)
        finally:
            csv_path.unlink(missing_ok=True)
            staging.unlink(missing_ok=True)
        rows = con.sql(f"select count(*) from '{out.as_posix()}'").fetchone()[0]
        print(f"export {n:>2}: {rows:>9,} rows")
    con.close()

    for n in range(4, 22):
        if not (parquet / f"export_{n:02d}.parquet").is_file():
            raise FileNotFoundError(f"CFPB export {n} is missing from {raw}")
    db = duckdb.connect(str(database), config=settings)
    archive_path = (parquet / "export_*.parquet").as_posix().replace("'", "''")
    db.sql("begin transaction")
    db.sql(f"""
        create or replace view archive_complaints as
        select export_no, file_row_number as archive_row,
               try_strptime(date_received, ['%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y'])::date as date_received,
               product, sub_product, issue, sub_issue, narrative, company_public_response,
               company, state, zip_code, tags, submitted_via,
               try_strptime(date_sent, ['%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y'])::date as date_sent,
               company_response, timely_response, try_cast(complaint_id as bigint) as complaint_id
        from read_parquet('{archive_path}', file_row_number = true)
    """)
    db.sql("create or replace view raw_complaints as select * exclude (archive_row) from archive_complaints")
    raw_n, nonnull, uniq = db.sql("select count(*), count(complaint_id), count(distinct complaint_id) from archive_complaints").fetchone()
    if nonnull == uniq:
        # The analyzed archives have one row per complaint ID already.
        db.sql("create or replace table complaints as select * from raw_complaints where complaint_id is not null")
    else:
        # Rank only the identifying keys so narrative text need not enter the window sort.
        db.sql("""
            create temp table latest as
            select export_no, archive_row from archive_complaints where complaint_id is not null
            qualify row_number() over (partition by complaint_id order by export_no desc, date_received desc, archive_row) = 1
        """)
        db.sql("""
            create or replace table complaints as
            select a.* exclude (archive_row) from archive_complaints a join latest using (export_no, archive_row)
        """)
    db.sql("commit")
    final_n = db.sql("select count(*) from complaints").fetchone()[0]
    if final_n != uniq:
        raise ValueError(f"Distinct complaint IDs ({uniq:,}) differ from published rows ({final_n:,})")
    db.close()
    print(f"raw rows {raw_n:,} | distinct ids {uniq:,} | duplicates removed {raw_n - final_n:,} | complaints {final_n:,}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=RAW)
    parser.add_argument("--parquet-dir", type=Path, default=PQ)
    parser.add_argument("--database", type=Path, default=DB)
    args = parser.parse_args()
    main(raw=args.raw_dir.resolve(), parquet=args.parquet_dir.resolve(), database=args.database.resolve())
