import tempfile, unittest
from pathlib import Path
from handoff import Ledger
class TestHandoff(unittest.TestCase):
    def test_pending(self):
        l=Ledger(); l.submit('1','Summarize a public document'); self.assertEqual(l.receipt('1')['state'],'pending'); l.close()
    def test_duplicate(self):
        l=Ledger(); l.submit('1','A'); self.assertEqual(l.submit('1','A'),'duplicate'); l.close()
    def test_conflict(self):
        l=Ledger(); l.submit('1','A'); self.assertRaises(ValueError,l.submit,'1','B'); l.close()
    def test_decisions(self):
        l=Ledger(); l.submit('1','A'); l.decision('1',False); self.assertEqual(l.receipt('1')['state'],'rejected'); self.assertRaises(ValueError,l.decision,'1',True); l.close()
    def test_explicit(self):
        l=Ledger(); l.submit('1','A'); self.assertRaises(ValueError,l.decision,'1','yes'); l.decision('1',True); self.assertEqual(l.receipt('1')['state'],'approved'); l.close()
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'ledger.db'; l=Ledger(p); l.submit('1','A'); before=l.receipt('1'); l.close(); l=Ledger(p); self.assertEqual(l.receipt('1'),before); l.close()
if __name__=='__main__': unittest.main(verbosity=2)
