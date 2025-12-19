import hashlib
from datetime import datetime

def build_chain(inventory: dict) -> dict:
    records = []
    prev = '<genesis>'
    for idx, entry in enumerate(inventory['entries']):
        s = f"{idx}\n{entry['path_rel']}\n{entry['sha256']}\n{entry['bytes']}\n{prev}"
        h = hashlib.sha256(s.encode('utf-8')).hexdigest()
        records.append({
            'idx': idx,
            'path_rel': entry['path_rel'],
            'sha256': entry['sha256'],
            'bytes': entry['bytes'],
            'prev': prev,
            'hash': h,
        })
        prev = h
    return {
        'version': 1,
        'created_at': datetime.now().isoformat(),
        'algo': 'sha256',
        'records': records,
        'root': prev
    }

def verify_chain(inventory: dict, chain: dict):
    recs = chain.get('records', [])
    if len(recs) != len(inventory['entries']):
        return False, 'record count mismatch'
    prev = '<genesis>'
    for idx, entry in enumerate(inventory['entries']):
        c = recs[idx]
        if c['idx'] != idx or c['path_rel'] != entry['path_rel'] or c['sha256'] != entry['sha256'] or c['bytes'] != entry['bytes']:
            return False, f'mismatch at idx {idx}'
        s = f"{idx}\n{entry['path_rel']}\n{entry['sha256']}\n{entry['bytes']}\n{prev}"
        h = hashlib.sha256(s.encode('utf-8')).hexdigest()
        if c['hash'] != h:
            return False, f'hash mismatch at idx {idx}'
        prev = h
    if chain.get('root') != prev:
        return False, 'root hash mismatch'
    return True, 'ok'
