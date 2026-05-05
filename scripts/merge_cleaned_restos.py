import csv
from pathlib import Path


def normalize_key(k: str) -> str:
    return k.strip().lower().replace(' ', '_') if k else k


def read_cleaned_files(clean_dir: Path):
    data = {}
    all_keys = set()
    for p in sorted(clean_dir.glob('cleaned_my_*_restos.csv')):
        with p.open(newline='', encoding='utf-8') as fh:
            reader = csv.DictReader(fh)
            # normalize fieldnames
            fieldnames = [normalize_key(fn) for fn in reader.fieldnames or []]
            for raw in reader:
                row = {normalize_key(k): (v or '').strip() for k, v in raw.items()}
                sid = row.get('store_id') or row.get('storeid') or row.get('storeid'.lower())
                if not sid:
                    # try common alternatives
                    sid = row.get('store') or row.get('id')
                if not sid:
                    continue
                sid = sid.strip()
                if sid in data:
                    # keep first occurrence from cleaned files (do not introduce new data)
                    continue
                data[sid] = row
                all_keys.update(row.keys())
    return data, all_keys


def write_master(data: dict, all_keys: set, out_path: Path):
    # prefer common ordering
    preferred = ['store_id', 'complete_store_name', 'food_type', 'average_rating', 'review_count', 'city']
    extra = [k for k in sorted(all_keys) if k not in preferred]
    fieldnames = [k for k in preferred if k in all_keys] + extra
    if 'store_id' not in fieldnames:
        fieldnames = ['store_id'] + [k for k in fieldnames if k != 'store_id']
    with out_path.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for sid, row in sorted(data.items()):
            outrow = {k: row.get(k, '') for k in fieldnames}
            # ensure store_id present
            if not outrow.get('store_id'):
                outrow['store_id'] = sid
            writer.writerow(outrow)


def main():
    root = Path('.')
    clean_dir = root / 'cleaned'
    out_path = root / 'master_restos.csv'

    data, all_keys = read_cleaned_files(clean_dir)
    if not data:
        print('No cleaned restos found under', clean_dir)
        return
    write_master(data, all_keys, out_path)
    print('Wrote', out_path)


if __name__ == '__main__':
    main()
