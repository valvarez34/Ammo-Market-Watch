"""Reads the stores and updates site/data/board.json. Run daily by .github/workflows/update.yml.

Usage: python3 tools/update.py [--if-due]
  --if-due  do nothing when today's prices (Central time) are already saved
Exit code 0 also when the stores could not be read well enough: the old prices then stay, with a note on the page.
"""
import datetime, json, pathlib, subprocess, sys, tempfile
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).resolve().parent
BOARD = HERE.parent / 'site' / 'data' / 'board.json'
DAYS_KEPT = 730

board = json.loads(BOARD.read_text())
today = datetime.datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
if '--if-due' in sys.argv and board['days'] and board['days'][-1]['date'] >= today and not board.get('problem'):
    sys.exit(print('Already up to date for', today))

with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    (d / 'saved.jsonl').write_text(json.dumps({'data': {'rows': board['rows']}}))
    run = subprocess.run([sys.executable, '-I', str(HERE / 'refresh.py'), 'saved.jsonl'], cwd=d, capture_output=True, text=True, timeout=1500)
    print(run.stdout, run.stderr)
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    board['tried'] = now
    if run.returncode == 0 and run.stdout.strip().endswith('OK TO PUBLISH'):
        h = json.loads((d / 'history.json').read_text())
        board['rows'] = json.loads((d / 'state.json').read_text())['rows']
        board['days'] = ([x for x in board['days'] if x['date'] != h['date']] + [{'date': h['date'], 'lows': json.loads(h['lows'])}])[-DAYS_KEPT:]
        board['updated'], board['problem'] = now, ''
    else:
        board['problem'] = 'The latest update could not read enough stores.'
        print('::warning::Prices were not updated: not enough stores could be read.')
BOARD.write_text(json.dumps(board, separators=(',', ':'), ensure_ascii=False) + '\n')
