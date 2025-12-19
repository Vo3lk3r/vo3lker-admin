import os
import shutil
import tempfile
import csv
import json
from pathlib import Path
import subprocess

def make_sandbox_ssot(tmpdir):
    ssot = Path(tmpdir) / 'ssot'
    ssot.mkdir()
    (ssot / 'registers').mkdir()
    # Minimal content_queue.csv
    rows = [
        {'id': 'c1', 'title': 'Test Content', 'hook': 'Test Hook', 'beats': 'Intro, Info, Outro', 'cta': 'Jetzt folgen!', 'hashtags': '#test #demo', 'length_s': '30', 'platform': 'tiktok', 'format': 'short', 'status': 'new', 'created_at': '2025-12-18T00:00:00', 'priority': '1', 'artifact_path': ''}
    ]
    with open(ssot / 'registers' / 'content_queue.csv', 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return ssot

def test_content_build_artifacts():
    with tempfile.TemporaryDirectory() as tmpdir:
        ssot = make_sandbox_ssot(tmpdir)
        outdir = Path(tmpdir) / 'output'
        # Run content_build
        subprocess.check_call([
            'python', '-m', 'src.content_build',
            '--ssot-root', str(ssot),
            '--id', 'c1',
            '--out', str(outdir)
        ])
        # Check output files
        bundle = outdir / 'content' / 'c1'
        assert (bundle / 'prompt.md').exists()
        assert (bundle / 'script.md').exists()
        assert (bundle / 'metadata.json').exists()
        # Check manifests and sha256
        for art in ['prompt.md', 'script.md', 'metadata.json']:
            assert (bundle / f'{art}.manifest.json').exists()
            assert (bundle / f'{art}.sha256').exists()
        # Check status update
        with open(ssot / 'registers' / 'content_queue.csv', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        print('artifact_path:', rows[0]['artifact_path'])  # DEBUG
        assert rows[0]['status'] == 'ready'
        assert rows[0]['artifact_path'].startswith('output/content/c1')

def test_content_build_idempotency():
    with tempfile.TemporaryDirectory() as tmpdir:
        ssot = make_sandbox_ssot(tmpdir)
        outdir = Path(tmpdir) / 'output'
        subprocess.check_call([
            'python', '-m', 'src.content_build',
            '--ssot-root', str(ssot),
            '--id', 'c1',
            '--out', str(outdir)
        ])
        # Second run should skip
        result = subprocess.run([
            'python', '-m', 'src.content_build',
            '--ssot-root', str(ssot),
            '--id', 'c1',
            '--out', str(outdir)
        ], capture_output=True, text=True)
        assert '[SKIP]' in result.stdout
        # --rebuild should force
        result2 = subprocess.run([
            'python', '-m', 'src.content_build',
            '--ssot-root', str(ssot),
            '--id', 'c1',
            '--out', str(outdir),
            '--rebuild'
        ], capture_output=True, text=True)
        assert '[OK]' in result2.stdout

if __name__ == '__main__':
    test_content_build_artifacts()
    test_content_build_idempotency()
    print('All content_build tests passed.')
