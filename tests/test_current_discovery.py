import unittest
from scripts.current_discovery import canon, classify, candidates, choose_pdfs
class CurrentTests(unittest.TestCase):
 def test_encoding(self):
  self.assertEqual(canon("https://www.tnpsc.gov.in/a b.pdf#x"),"https://www.tnpsc.gov.in/a%20b.pdf")
 def test_archive(self):
  self.assertIsNone(classify("Recruitment 2024","https://example.gov.in/2024.pdf","",2026))
  self.assertIsNone(classify("Recruitment result 2026","https://example.gov.in/result.pdf","",2026))
  self.assertEqual(classify("Recruitment notification 2026","https://example.gov.in/a.pdf","",2026),"current-year reference")
 def test_context(self):
  self.assertEqual(classify("Notification","https://example.gov.in/a.pdf","Recruitment 2026",2026),"current-year reference")
 def test_fairness(self):
  rows=[{"organization":"A","url":"https://a.gov.in/"+str(i)+".pdf"} for i in range(4)]+[{"organization":"B","url":"https://b.gov.in/1.pdf"}]
  self.assertEqual({x["organization"] for x in choose_pdfs(rows,2)},{"A","B"})
