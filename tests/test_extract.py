import unittest
from scripts.extract_notices import canonical, allowed, evidence, collect
class ExtractTests(unittest.TestCase):
 def test_canonical(self):
  self.assertEqual(canonical("https://example.gov.in/a.pdf#page=3"),"https://example.gov.in/a.pdf")
 def test_hosts(self):
  self.assertTrue(allowed("https://example.gov.in/a.pdf",{"example.gov.in"}))
  self.assertFalse(allowed("https://example.gov.in.evil.com/a.pdf",{"example.gov.in"}))
  self.assertFalse(allowed("http://example.gov.in/a.pdf",{"example.gov.in"}))
 def test_evidence(self):
  result=evidence(["Unrelated page","Essential qualifications: Degree. Last date: 30 December 2026."])
  self.assertEqual(result["deadline"]["page"],2)
  self.assertIn("30 December 2026",result["deadline"]["excerpt"])
  self.assertNotIn("fee",result)
 def test_dedup(self):
  queue={"sources":[{"name":"Example","url":"https://example.gov.in/","candidates":[{"title":"Recruitment notification 2026","url":"https://example.gov.in/a.pdf"},{"title":"Recruitment notification 2026","url":"https://example.gov.in/a.pdf#page=2"},{"title":"Recruitment notification 2026","url":"https://untrusted.example/a.pdf"}]}]}
  self.assertEqual(len(collect(queue)),1)
if __name__=="__main__":unittest.main()
