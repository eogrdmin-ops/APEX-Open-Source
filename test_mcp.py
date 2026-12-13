import json,subprocess,sys,tempfile,unittest
from pathlib import Path
class TestMCP(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.db=str(Path(self.tmp.name)/'ledger.db')
 def tearDown(self): self.tmp.cleanup()
 def run_requests(self,*requests):
  lines='\n'.join(json.dumps(r) for r in requests)+'\n'
  p=subprocess.run([sys.executable,'mcp_server.py','--db',self.db],input=lines,text=True,capture_output=True,check=True,timeout=5)
  return [json.loads(x) for x in p.stdout.splitlines()]
 def req(self,i,method,params=None):return {'jsonrpc':'2.0','id':i,'method':method,'params':params or {}}
 def tool(self,i,name,args):return self.req(i,'tools/call',{'name':name,'arguments':args})
 def test_initialize(self):self.assertEqual(self.run_requests(self.req(1,'initialize',{'protocolVersion':'2025-03-26'}))[0]['result']['protocolVersion'],'2025-03-26')
 def test_notification(self):self.assertEqual(self.run_requests({'jsonrpc':'2.0','method':'notifications/initialized'}),[])
 def test_tools(self):self.assertEqual({x['name'] for x in self.run_requests(self.req(1,'tools/list'))[0]['result']['tools']},{'propose_task','get_receipt'})
 def test_propose_persist(self):
  a=self.run_requests(self.tool(1,'propose_task',{'task_id':'a','description':'test task'}))[0];self.assertFalse(a['result']['isError']); b=self.run_requests(self.tool(2,'get_receipt',{'task_id':'a'}))[0];self.assertEqual(json.loads(b['result']['content'][0]['text'])['state'],'pending')
 def test_approval_unavailable(self):self.assertTrue(self.run_requests(self.tool(1,'approve',{'task_id':'a'}))[0]['result']['isError'])
 def test_invalid(self):self.assertTrue(self.run_requests(self.tool(1,'propose_task',{'task_id':'a','description':' ','approve':True}))[0]['result']['isError'])
 def test_conflict(self):
  a,b=self.run_requests(self.tool(1,'propose_task',{'task_id':'a','description':'one'}),self.tool(2,'propose_task',{'task_id':'a','description':'two'}));self.assertFalse(a['result']['isError']);self.assertTrue(b['result']['isError'])
if __name__=='__main__':unittest.main()
