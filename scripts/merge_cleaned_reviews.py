import csv
from pathlib import Path


def normalize_key(k: str) -> str:
    return k.strip().lower().replace(' ', '_') if k else k


def read_review_files(clean_dir: Path):
    rows = []
    all_keys = set()
    for p in sorted(clean_dir.glob('cleaned_my_*_reviews.csv')):
        with p.open(newline='', encoding='utf-8') as fh:
            reader = csv.DictReader(fh)
            for raw in reader:
                row = {normalize_key(k): (v or '').strip() for k, v in raw.items()}
                rows.append(row)
                all_keys.update(row.keys())
    return rows, all_keys


def write_master(rows, all_keys, out_path: Path):
    # prefer common review fields ordering
    preferred = ['review_id','store_id','user_id','rating','review_text','review_date']
    extra = [k for k in sorted(all_keys) if k not in preferred]
    fieldnames = [k for k in preferred if k in all_keys] + extra
    with out_path.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, '') for k in fieldnames})


def main():
    root = Path('.')
    clean_dir = root / 'cleaned'
    out_path = root / 'master_reviews.csv'

    rows, all_keys = read_review_files(clean_dir)
    if not rows:
        print('No cleaned review files found under', clean_dir)
        return
    write_master(rows, all_keys, out_path)
    print('Wrote', out_path, 'with', len(rows), 'rows')


if __name__ == '__main__':
    main()
