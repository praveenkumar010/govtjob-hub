import json, unittest
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1]
class DatasetTests(unittest.TestCase):
 def test_dataset(self):
  d=json.loads((ROOT/'data/jobs.json').read_text(encoding='utf-8'))
  ids=set()
  for j in d['jobs']:
   self.assertNotIn(j['id'],ids);ids.add(j['id'])
   self.assertTrue(j['qualification'])
   self.assertIn(j['scope'],['Central','State'])
   self.assertEqual(urlparse(j['source']).scheme,'https')
   for k in ['start','end']:
    if j.get(k): datetime.fromisoformat(j[k])
   if j.get('start') and j.get('end'): self.assertLessEqual(datetime.fromisoformat(j['start']),datetime.fromisoformat(j['end']))
 def test_directory(self):
  d=json.loads((ROOT/'data/sources.json').read_text(encoding='utf-8'))
  self.assertEqual(len(set(d['states'])),36)
  self.assertEqual(len({s['name'] for s in d['sources']}),len(d['sources']))
if __name__=='__main__':unittest.main()
