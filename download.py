"""Fetch Olist CSVs and verify the exact bytes used for the published analysis."""
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent

def expected_manifest():
    return json.loads((ROOT / 'data/manifest.json').read_text())

def verify_inputs():
    for name, expected in expected_manifest()['files'].items():
        path = ROOT / 'data/raw' / name
        if not path.exists():
            raise FileNotFoundError(f'{name}: run python download.py or obtain the CSV from Kaggle.')
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f'{name}: SHA-256 mismatch; input differs from the published dataset.')

def main():
    manifest = expected_manifest()
    request = urllib.request.Request(manifest['download_url'], headers={'User-Agent': 'olist-price-review-analysis/1.0'})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
    if not zipfile.is_zipfile(io.BytesIO(payload)):
        raise RuntimeError('Kaggle did not return a ZIP. Download the three CSVs manually from the source URL in data/manifest.json.')
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        contents = {name: archive.read(name) for name in manifest['files']}
    # Validate all files before replacing local inputs; never rewrite the pinned manifest.
    for name, content in contents.items():
        if hashlib.sha256(content).hexdigest() != manifest['files'][name]:
            raise ValueError(f'{name}: source changed; refusing to overwrite the published data version.')
    raw = ROOT / 'data/raw'
    raw.mkdir(parents=True, exist_ok=True)
    for name, content in contents.items():
        (raw / name).write_bytes(content)
    verify_inputs()
    print('Three original CSV files downloaded and SHA-256 verified.')

if __name__ == '__main__':
    main()
