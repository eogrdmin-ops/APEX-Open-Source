"""Experimental local MCP stdio handoff adapter; no network or execution tools."""
import argparse, json, sys
from handoff import Ledger

VERSIONS={'2024-11-05','2025-03-26','2025-06-18','2025-11-25'}
TOOLS=[
 {'name':'propose_task','description':'Record a proposed task. Does not approve or execute it.', 'inputSchema':{'type':'object','properties':{'task_id':{'type':'string','minLength':1,'maxLength':128},'description':{'type':'string','minLength':1,'maxLength':4000}},'required':['task_id','description'],'additionalProperties':False}},
 {'name':'get_receipt','description':'Read the receipt for a task by ID.', 'inputSchema':{'type':'object','properties':{'task_id':{'type':'string','minLength':1,'maxLength':128}},'required':['task_id'],'additionalProperties':False}}]

def call(ledger, name, args):
    if not isinstance(args,dict): raise ValueError('Expected object')
    expected={'task_id','description'} if name=='propose_task' else {'task_id'}
    if name not in {'propose_task','get_receipt'} or set(args)!=expected: raise ValueError('Unknown tool or invalid arguments')
    for key, value in args.items():
        if not isinstance(value,str) or not value.strip() or len(value)>(128 if key=='task_id' else 4000): raise ValueError('Invalid text field')
    if name=='propose_task':
        status=ledger.submit(args['task_id'],args['description'])
        return {'status':status,'receipt':ledger.receipt(args['task_id'])}
    return ledger.receipt(args['task_id'])

def dispatch(ledger,msg):
    if not isinstance(msg,dict): return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in msg: return None
    out={'jsonrpc':'2.0','id':msg['id']}; method=msg.get('method'); p=msg.get('params',{})
    try:
        if method=='initialize':
            ver=p.get('protocolVersion'); result={'protocolVersion':ver if ver in VERSIONS else '2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'apex-local-handoff','version':'0.2.0'}}
        elif method=='ping': result={}
        elif method=='tools/list': result={'tools':TOOLS}
        elif method=='tools/call':
            try:
                val=call(ledger,p.get('name'),p.get('arguments',{})); result={'content':[{'type':'text','text':json.dumps(val,ensure_ascii=False)}],'isError':False}
            except (ValueError, KeyError): result={'content':[{'type':'text','text':'Invalid task, conflicting ID or unknown tool.'}],'isError':True}
        else: return {**out,'error':{'code':-32601,'message':'Method not found'}}
        return {**out,'result':result}
    except (TypeError,AttributeError): return {**out,'error':{'code':-32602,'message':'Invalid params'}}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--db',required=True); args=ap.parse_args(); ledger=Ledger(args.db)
    try:
        for line in sys.stdin:
            try: reply=dispatch(ledger,json.loads(line))
            except json.JSONDecodeError: reply={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
            if reply is not None: print(json.dumps(reply,ensure_ascii=False),flush=True)
    finally: ledger.close()
if __name__=='__main__': main()
