"""Local operator CLI. Not exposed through the MCP tools; requires OS access."""
import argparse,json
from handoff import Ledger
p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('id'); p.add_argument('decision',choices=['show','approve','reject']); a=p.parse_args()
l=Ledger(a.db)
try:
    print(json.dumps(l.receipt(a.id),ensure_ascii=False,indent=2))
    if a.decision!='show':
        if input(f'Type {a.decision} to record your decision: ')!=a.decision: raise SystemExit('Cancelled')
        l.decision(a.id,a.decision=='approve'); print(json.dumps(l.receipt(a.id),ensure_ascii=False))
finally: l.close()
