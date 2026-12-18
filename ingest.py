import argparse
import csv
import sys
from pathlib import Path

from app.db import DB_PATH, connect
from app.ingestion import MissingHeaderError, ingest_csv


def main() -> None:
    parser = argparse.ArgumentParser(description="Load a Statcast CSV into SQLite")
    parser.add_argument("csv", type=Path, nargs="?", default=Path("data/savant_data.csv"))
    parser.add_argument("--db", type=Path, default=DB_PATH)
    parser.add_argument("--rejects", type=Path, default=Path("rejected_rows.jsonl"))
    parser.add_argument(
        "--names-from", choices=["pitcher", "batter"], default="pitcher",
        help="whose name is in player_name: the searched-for player type on Baseball Savant",
    )
    args = parser.parse_args()

    # Checked before connect(), which would create an empty database.
    if not args.csv.is_file():
        sys.exit(f"error: no such file: {args.csv}")

    conn = connect(args.db)
    try:
        report = ingest_csv(conn, args.csv, args.rejects, args.names_from)
    except (MissingHeaderError, UnicodeDecodeError, csv.Error) as error:
        # sys.exit with a string prints it to stderr and exits with code 1.
        sys.exit(f"error: {args.csv}: {error}")
    finally:
        conn.close()

    print(f"{args.csv} -> {args.db}")
    for name, count in vars(report).items():
        print(f"  {name:<10}{count:>6}")
    if report.rejected:
        print(f"Rejected rows and reasons: {args.rejects}")


if __name__ == "__main__":
    main()
