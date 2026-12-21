"""Puts one night's prices into site/data/board.json. It reads no web pages.

Usage: python3 -I tools/save_prices.py FOLDER     FOLDER holds state.json and history.json from the price reader
       python3 -I tools/save_prices.py --failed   keep the old prices and say on the page that the update failed
"""
import datetime, json, pathlib, re, sys

BOARD = pathlib.Path(__file__).resolve().parent.parent / 'site' / 'data' / 'board.json'
DAYS_KEPT = 730
FIELDS = {'id', 'ammo', 'grade', 'brand', 'product', 'store', 'price', 'rounds', 'stock', 'note', 'checked', 'url', 'read_on'}

board = json.loads(BOARD.read_text(encoding='utf-8'))
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
board['tried'] = now
if sys.argv[1] == '--failed':
    board['problem'] = 'The latest update could not read enough stores.'
    print('SAVED: old prices kept')
else:
    folder = pathlib.Path(sys.argv[1])
    rows = json.loads((folder / 'state.json').read_text(encoding='utf-8'))['rows']
    day = json.loads((folder / 'history.json').read_text(encoding='utf-8'))
    lows = json.loads(day['lows'])
    live = [r for r in rows if r['checked'] == 'live']
    assert re.fullmatch(r'\d{4}-\d\d-\d\d', day['date']) and len(live) >= 100 and len(lows) >= 10, 'too little data'
    assert all(set(r) <= FIELDS and r['url'].startswith('https://') and 0 < r['price'] < 20000 and r['rounds'] > 0 for r in rows), 'unexpected data'
    assert all(r['read_on'] == day['date'] for r in live), 'dates differ'
    board['rows'], board['updated'], board['problem'] = rows, now, ''
    board['days'] = sorted([d for d in board['days'] if d['date'] != day['date']] + [{'date': day['date'], 'lows': lows}], key=lambda d: d['date'])[-DAYS_KEPT:]
    print('SAVED:', len(live), 'live listings for', day['date'])
BOARD.write_text(json.dumps(board, separators=(',', ':'), ensure_ascii=False) + '\n', encoding='utf-8')
