import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / '01_SYSTEM' / 'templates' / 'content'
DEFAULT_OUT = Path('output')

# Utility: deterministic sha256
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(8192)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

def load_template(name):
    with open(TEMPLATE_DIR / name, encoding='utf-8') as f:
        return f.read()

def render_template(template, context):
    for k, v in context.items():
        template = template.replace(f'{{{{{k}}}}}', str(v))
    return template

def load_content_queue(ssot_root):
    path = Path(ssot_root) / 'registers' / 'content_queue.csv'
    with open(path, encoding='utf-8') as f:
        reader = list(csv.DictReader(f))
    return reader, path

def save_content_queue(rows, path):
    if not rows:
        return
    fieldnames = rows[0].keys()
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def build_artifacts(row, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    # Heuristic fields
    context = {
        'title': row.get('title', 'Content'),
        'hook': row.get('hook', 'Schau dir das an!'),
        'beats': row.get('beats', 'Intro, Hauptteil, Schluss'),
        'cta': row.get('cta', 'Folge für mehr!'),
        'hashtags': row.get('hashtags', '#lernen #tipps'),
        'length_s': row.get('length_s', '30'),
    }
    # prompt.md
    prompt = render_template(load_template('prompt.md'), context)
    (out_dir / 'prompt.md').write_text(prompt, encoding='utf-8')
    # script.md
    script = render_template(load_template('tiktok_script.md'), context)
    (out_dir / 'script.md').write_text(script, encoding='utf-8')
    # metadata.json
    meta = {
        'platform': row.get('platform', 'tiktok'),
        'format': row.get('format', 'short'),
        'title': context['title'],
        'hashtags': context['hashtags'],
        'cta': context['cta'],
        'length_s': int(context['length_s']),
        'language': 'de',
    }
    (out_dir / 'metadata.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    # Manifests + sha256
    artifacts = ['prompt.md', 'script.md', 'metadata.json']
    for art in artifacts:
        sha = sha256_file(out_dir / art)
        manifest = {
            'artifact': art,
            'sha256': sha,
            'generated_at': datetime.now().isoformat(),
        }
        (out_dir / f'{art}.manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
        (out_dir / f'{art}.sha256').write_text(sha, encoding='utf-8')

def update_row(row, out_dir):
    row['status'] = 'ready'
    # Make artifact_path relative to ssot-root for privacy and sandbox compatibility
    # Always set as 'output/content/<id>/' for privacy/determinism
    row['artifact_path'] = f'output/content/{row["id"]}/'
    row['updated_at'] = datetime.now().isoformat()

def main():
    parser = argparse.ArgumentParser(description='Build content artifacts from content_queue')
    parser.add_argument('--ssot-root', required=True)
    parser.add_argument('--id')
    parser.add_argument('--next', action='store_true')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--out', default='output')
    parser.add_argument('--rebuild', action='store_true')
    args = parser.parse_args()

    rows, path = load_content_queue(args.ssot_root)
    # Select rows
    selected = []
    if args.id:
        selected = [r for r in rows if r['id'] == args.id]
    elif args.next:
        new_rows = [r for r in rows if r['status'] == 'new']
        new_rows.sort(key=lambda r: (int(r.get('priority', 0)), r.get('created_at', '')))
        if args.limit:
            selected = new_rows[:args.limit]
        else:
            selected = new_rows[:1]
    elif args.limit:
        new_rows = [r for r in rows if r['status'] == 'new']
        new_rows.sort(key=lambda r: (int(r.get('priority', 0)), r.get('created_at', '')))
        selected = new_rows[:args.limit]
    else:
        parser.error('Must specify --id, --next, or --limit')

    changed = False
    for row in selected:
        out_dir = Path(args.out) / 'content' / row['id']
        if row.get('status') == 'ready' and not args.rebuild:
            print(f"[SKIP] {row['id']} already ready. Use --rebuild to force.")
            continue
        build_artifacts(row, out_dir)
        update_row(row, out_dir)
        print(f"[OK] Built content for {row['id']} -> {out_dir}")
        changed = True
    # Write back
    if changed:
        save_content_queue(rows, path)

if __name__ == '__main__':
    main()
