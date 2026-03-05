from __future__ import annotations
import argparse
import json

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--selftest', action='store_true')
    parser.parse_args()
    print(json.dumps({'ok': True, 'agent': 'forbidden_agent'}))
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
