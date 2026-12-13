"""Discover candidate notice links for review, never auto-publish."""
import json, re, urllib.request, urllib.parse
from html.parser import HTMLParser
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
TARGETS={"UPSC":"https://www.upsc.gov.in/exam-notification/","TNPSC":"https://www.tnpsc.gov.in/English/Notification1.aspx","ICMR":"https://www.icmr.gov.in/employment-opportunities","SSC":"https://ssc.gov.in/","KeralaPSC":"https://www.keralapsc.gov.in/notifications","UKSSSC":"https://sssc.uk.gov.in/recruitment-notification/","BPSC":"https://bpsc.bihar.gov.in/","KarnatakaPSC":"https://kpsc.karnataka.gov.in/","MaharashtraPSC":"https://mpsc.gov.in/","UPPSC":"https://uppsc.up.nic.in/","RPSC":"https://rpsc.rajasthan.gov.in/","ISRO":"https://www.isro.gov.in/Careers.html","DRDO":"https://www.drdo.gov.in/","IBPS":"https://www.ibps.in/","IndiaPost":"https://www.indiapost.gov.in/"}
class Links(HTMLParser):
 def __init__(self): super().__init__(); self.current=None; self.links=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a': self.current=[dict(attrs).get('href',''),'']
 def handle_data(self,s):
  if self.current is not None: self.current[1]+=s
 def handle_endtag(self,tag):
  if tag=='a' and self.current is not None: self.links.append(self.current); self.current=None
def extract(html,base):
 p=Links();p.feed(html);out={}
 for href,title in p.links:
  url=urllib.parse.urljoin(base,href);title=' '.join(title.split())
  if urllib.parse.urlparse(url).scheme=='https' and title and re.search(r'notif|recruit|vacanc|advertis|examin|apply|\.pdf',title+' '+url,re.I):
   out[url]={'title':title,'url':url}
 return list(out.values())
if __name__=='__main__':
 result={'checked':datetime.now(timezone.utc).isoformat(),'sources':[]}
 for name,url in TARGETS.items():
  entry={'name':name,'url':url,'candidates':[]}
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'GovtJobHub/0.1 recruitment link discovery'})
   with urllib.request.urlopen(req,timeout=20) as response: html=response.read(4000000).decode('utf-8','replace')
   entry['candidates']=extract(html,url)
   entry['status']='review required' if entry['candidates'] else 'no candidates; check manually'
  except Exception as e: entry['status']='fetch failed';entry['error']=str(e)
  result['sources'].append(entry)
 (ROOT/'data'/'review-queue.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
