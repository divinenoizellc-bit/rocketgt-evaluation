import sqlite3, os, json, sys

root = r'C:\Users\psand\Desktop\Sports RocketGT'


def ro(p):
    return sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro', uri=True, timeout=20)


# --- history.sqlite3: schema only + rowid-range estimate + small-table exact counts
h = os.path.join(root, 'calculator', 'data', 'history.sqlite3')
print('=' * 30, 'history.sqlite3', round(os.path.getsize(h) / 1e9, 2), 'GB')
con = ro(h)
rows = list(con.execute("select name, sql from sqlite_master where type in ('table','index') order by type desc, name"))
for name, sql in rows:
    print(('  ' + name + ' ::') if sql and sql.upper().startswith('CREATE TABLE') else ('     [idx] ' + name))
    if sql and sql.upper().startswith('CREATE TABLE'):
        print('      ', ' '.join(sql.split())[:300])
con.close()

for name, p in [('srgt_nba', os.path.join(root, 'nba_daily', 'data', 'srgt_nba.db')),
                ('srgt_nhl', os.path.join(root, 'nhl_daily', 'data', 'srgt_nhl.db')),
                ('sports_stats', os.path.join(root, 'Database', 'sports_stats.db')),
                ('pregame_nba', os.path.join(root, 'nba_daily', 'data', 'pregame.sqlite')),
                ('lines_nhl', os.path.join(root, 'nhl_daily', 'data', 'lines.sqlite'))]:
    if not os.path.exists(p):
        print('=' * 30, name, 'MISSING'); continue
    print('=' * 30, name, round(os.path.getsize(p) / 1e6, 1), 'MB')
    c = ro(p)
    ts = [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
    for t in ts:
        try:
            n = c.execute('select count(*) from "%s"' % t).fetchone()[0]
        except Exception as e:
            n = 'ERR'
        print('   %-30s %s' % (t, n))
    c.close()
