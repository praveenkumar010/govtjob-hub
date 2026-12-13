import unittest
from scripts.deadlines import deadline_hint
class DeadlineTests(unittest.TestCase):
 def test_explicit(self):
  self.assertEqual(deadline_hint("Last date: 25 December 2026"),"2026-12-25")
  self.assertEqual(deadline_hint("Closing date: 04/01/2027"),"2027-01-04")
 def test_ambiguous(self):
  self.assertIsNone(deadline_hint("Last date: 25/12/2026. Closing date: 26/12/2026."))
  self.assertIsNone(deadline_hint("Notice issued 12 December 2026"))
  self.assertIsNone(deadline_hint("Last date: 31/02/2026"))
