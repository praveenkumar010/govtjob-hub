import unittest
from datetime import date
from scripts.source_signal import source_signal
class SignalTests(unittest.TestCase):
 def test_agreement(self):
  r={"organization":"ICMR","context":"Last Date: Jan 4, 2027 Open Permanent Posts Jan. 4, 2027","deadlineHint":"2027-01-04","evidence":{"deadline":{"page":1}}}
  self.assertEqual(source_signal(r,date(2026,12,13))["deadline"],"2027-01-04")
  self.assertIsNone(source_signal(r,date(2027,1,5)))
  r["context"]+=" portal shall be live shortly"
  self.assertIsNone(source_signal(r,date(2026,12,13)))
 def test_mismatch(self):
  r={"organization":"ICMR","context":"Open Temporary Posts Dec. 17, 2026","deadlineHint":"2026-12-18","evidence":{"deadline":{"page":1}}}
  self.assertIsNone(source_signal(r,date(2026,12,13)))
