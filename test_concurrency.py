import concurrent.futures
import tempfile
import threading
import unittest
from pathlib import Path
from handoff import Ledger

class ConcurrentLedgerTests(unittest.TestCase):
    def test_duplicate_across_connections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite"
            Ledger(path).close()
            barrier=threading.Barrier(8)
            def submit():
                ledger=Ledger(path)
                try:
                    barrier.wait(timeout=5)
                    return ledger.submit("shared","synthetic example")
                finally:
                    ledger.close()
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                results=list(pool.map(lambda _:submit(),range(8)))
            self.assertEqual(results.count("pending"),1)
            self.assertEqual(results.count("duplicate"),7)
            ledger=Ledger(path)
            try:
                self.assertEqual(ledger.receipt("shared")["state"],"pending")
            finally:
                ledger.close()

    def test_conflict_across_connections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite"
            Ledger(path).close()
            barrier=threading.Barrier(2)
            def submit(description):
                ledger=Ledger(path)
                try:
                    barrier.wait(timeout=5)
                    return ledger.submit("shared",description)
                except ValueError:
                    return "conflict"
                finally:
                    ledger.close()
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(submit,["first","second"]))
            self.assertCountEqual(results,["pending","conflict"])
