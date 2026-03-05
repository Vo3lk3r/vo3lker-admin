from __future__ import annotations

import datetime as dt

AGENT_NAME = 'youtube_trend_agent'
PURPOSE = 'analyze youtube trends'

def run_once() -> dict:
    return {
        'agent_name': AGENT_NAME,
        'purpose': PURPOSE,
        'status': 'running',
        'time': dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec='seconds'),
    }

if __name__ == '__main__':
    print(run_once())
