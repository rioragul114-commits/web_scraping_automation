import json
import re
from pathlib import Path
from collections import defaultdict

DATE_FOLDER_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")  # 2026-12-08
INPUT_FILE_NAME = "cleaned.jsonl"
DIVISOR = 45


def add_gmv_gdp(record: dict) -> dict:
    """Add gmv_gdp = overall_gmv / 75 to each item inside record['data']."""
    data = record.get("data")
    items = data if isinstance(data, list) else [data] if isinstance(data, dict) else []

    for item in items:
        gmv = item.get("overall_gmv")
        item["gmv_gdp"] = (gmv / DIVISOR) if isinstance(gmv, (int, float)) else None
    return record


def process_folder(folder: Path, output_dir: Path) -> None:
    src = folder / INPUT_FILE_NAME
    if not src.is_file():
        print(f"[SKIP] {folder.name}: {INPUT_FILE_NAME} not found")
        return

    # group records by created_date (normally just one date per file)
    grouped = defaultdict(list)
    with src.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"[WARN] {src} line {line_no}: invalid JSON ({e})")
                continue

            record = add_gmv_gdp(record)
            created_date = record.get("created_date") or folder.name
            grouped[created_date].append(record)

    for created_date, records in grouped.items():
        # 2026-11-30 -> cleaned_2026_11_30.jsonl
        out_name = f"cleaned_{created_date.replace('-', '_')}.jsonl"
        out_path = output_dir / out_name

        # avoid overwriting if two folders share the same created_date
        if out_path.exists():
            out_path = output_dir / f"cleaned_{created_date.replace('-', '_')}__{folder.name}.jsonl"

        with out_path.open("w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        print(f"[OK] {folder.name} -> {out_path.name} ({len(records)} rows)")


def main(base_dir: str, output_dir: str) -> None:
    base = Path(base_dir)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    folders = sorted(
        p for p in base.iterdir() if p.is_dir() and DATE_FOLDER_RE.match(p.name)
    )
    if not folders:
        print("No date folders found.")
        return

    for folder in folders:
        process_folder(folder, out)


if __name__ == "__main__":
    # change these two paths
    BASE_DIR = r"C:\Users\PixDev\Downloads\processed\1dcddc01-29ad-4597-9500-9dda60371544"
    OUTPUT_DIR = BASE_DIR
    main(BASE_DIR, OUTPUT_DIR)