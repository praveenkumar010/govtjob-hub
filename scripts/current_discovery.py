"""Current-first official recruitment discovery. No claim of an open application."""
import collections, hashlib, io, json, re, shutil, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, quote
from urllib.request import Request, build_opener
from scripts.extract_notices import RestrictedRedirect, allowed, evidence, fetch_pdf

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
"UPSC":["https://www.upsc.gov.in/exam-notification/","https://www.upsc.gov.in/advertisements/"],
"TNPSC":["https://www.tnpsc.gov.in/English/Notification1.aspx"],
"ICMR":["https://www.icmr.gov.in/employment-opportunities"],
"SSC":["https://ssc.gov.in/home/notice-board","https://ssc.gov.in/"],
"KeralaPSC":["https://keralapsc.gov.in/index.php/notifications","https://www.keralapsc.gov.in/notifications?tid=All"],
"UKSSSC":["https://sssc.uk.gov.in/recruitment-notification/"],
"BPSC":["https://bpsc.bihar.gov.in/"],
"KarnatakaPSC":["https://kpsc.karnataka.gov.in/"],
"MaharashtraPSC":["https://mpsc.gov.in/advertisements","https://mpsc.gov.in/"],
"UPPSC":["https://uppsc.up.nic.in/"],
"RPSC":["https://recruitment.rajasthan.gov.in/","https://rpsc.rajasthan.gov.in/"],
"ISRO":["https://www.isro.gov.in/Careers.html"],
"DRDO":["https://drdo.gov.in/drdo/offerings/vacancies","https://www.drdo.gov.in/drdo/offerings/vacancies"],
"IBPS":["https://www.ibps.in/index.php/crp-updates/","https://ibps.in/"],
"IndiaPost":["https://www.indiapost.gov.in/"]}
SOURCES["DRDO"].append("https://rac.gov.in/")
SOURCES["IBPS"].insert(0,"https://www.ibps.in/recruitment/")
SOURCES["IBPS"].append("https://www.ibps.in/crp-updates/")
directory=json.loads((ROOT/"data/sources.json").read_text(encoding="utf-8"))
monitored_regions={"Tamil Nadu","Kerala","Bihar","Karnataka","Maharashtra","Uttar Pradesh","Rajasthan"}
for entry in directory["sources"]:
    if entry["scope"]=="State" and entry["state"]!="All India" and entry["state"] not in monitored_regions:
        SOURCES.setdefault(entry["name"],[entry["url"]])
HOSTS={urlsplit(u).hostname for urls in SOURCES.values() for u in urls}
HOSTS.add("cdnbbsr.s3waas.gov.in")
HOSTS|={h[4:] if h.startswith("www.") else "www."+h for h in list(HOSTS)}
RELEVANT=re.compile(r"recruit|vacanc|advertis|notification|gazette|applications? invited|invites? applications?|employment|भर्ती|विज्ञापन|noti[-_]",re.I)
NOISE=re.compile(r"admit card|call letter|answer key|rank(?:ed)? list|merit list|result|shortlist|short.list|syllabus|interview schedule|exam schedule|question paper|mock test|fraudulent|provisional allotment|distribution of vacancies|recruitment requisition|pending litigations|representation on|schedule for recruitment|reprint",re.I)
AMEND=re.compile(r"addendum|corrigendum|amendment|extension|extended",re.I)
YEAR=re.compile(r"(?<!\d)(20(?:1\d|2\d|3\d))(?!\d)")
def canon(url):
    p=urlsplit(url)
    return urlunsplit((p.scheme.lower(),p.netloc.lower(),quote(p.path or "/",safe="/%:@!$&'()*+,;=-._~"),quote(p.query,safe="=&%/:?+,-._~"),""))
class Parser(HTMLParser):
    def __init__(self):
        super().__init__();self.anchor=None;self.links=[];self.row=None;self.rowlinks=[]
    def handle_starttag(self,tag,attrs):
        if tag=="tr":self.row=[];self.rowlinks=[]
        if tag=="a":self.anchor=[dict(attrs).get("href",""),[]]
    def handle_data(self,data):
        if self.anchor is not None:self.anchor[1].append(data)
        if self.row is not None:self.row.append(data)
    def handle_endtag(self,tag):
        if tag=="a" and self.anchor is not None:
            href,parts=self.anchor;title=" ".join(" ".join(parts).split())
            if self.row is not None:self.rowlinks.append((href,title))
            else:self.links.append((href,title,""))
            self.anchor=None
        if tag=="tr" and self.row is not None:
            context=" ".join(" ".join(self.row).split())[:900]
            self.links.extend((h,t,context) for h,t in self.rowlinks)
            self.row=None;self.rowlinks=[]
def classify(title,url,context,year):
    p=urlsplit(url);text=title+" "+p.path
    if NOISE.search(title) or re.search(r"draft recruitment rules|inviting comments|tender notice",title,re.I) or not RELEVANT.search(text+" "+context):return None
    if title.lower().strip() in {"advertisement","advertisements","recruitment","notification","notifications","vacancies","apply","click here","read more","view","download","pdf"} and not context and not p.path.lower().endswith(".pdf"):return None
    explicit=YEAR.findall(text)
    contextual=YEAR.findall(context)
    if explicit and max(map(int,explicit))<year and not (contextual and max(map(int,contextual))>=year):return None
    if not explicit and contextual and max(map(int,contextual))<year:return None
    if AMEND.search(text):return "amendment"
    if explicit or contextual:return "current-year reference"
    return "date unknown"
def candidates(html,base,name,year):
    p=Parser();p.feed(html);rows={}
    for href,title,context in p.links:
        if not href or not title:continue
        try:
            url=canon(urljoin(base,href))
            if not allowed(url,HOSTS) or url==canon(base):continue
        except ValueError:continue
        kind=classify(title,url,context,year)
        if not kind:continue
        if (title.lower() in {"notification","advertisement","click here","view","download","pdf",".pdf"} or re.match(r"^(view|download|accessible version|pdf)\b",title,re.I)) and context:title=context[:250]
        if len(title)<10 and context:title=context[:250]
        if len(title)<10:continue
        rows.setdefault(url,{"id":hashlib.sha256(url.encode()).hexdigest()[:20],"title":title[:250],"url":url,"organization":name,"status":"unreviewed","freshness":kind,"context":context[:300]})
    return list(rows.values())
def fetch_html(url):
    opener=build_opener(RestrictedRedirect(HOSTS))
    req=Request(url,headers={"User-Agent":"GovtJobHub/0.3 public recruitment discovery","Accept":"text/html,application/xhtml+xml"})
    with opener.open(req,timeout=12) as response:
        return response.read(4_000_000).decode(response.headers.get_content_charset() or "utf-8","replace"),response.geturl()
def scan(item,year):
    name,urls=item;errors=[];rows={};accessible=False
    for url in urls:
        for attempt in range(2):
            try:
                html,base=fetch_html(url);accessible=True
                for row in candidates(html,base,name,year):rows.setdefault(row["url"],row)
                break
            except Exception as exc:
                errors.append(type(exc).__name__+": "+str(exc)[:180])
                if not attempt:time.sleep(1)
        if rows:break
    ranked=sorted(rows.values(),key=lambda r:{"current-year reference":0,"amendment":1,"date unknown":2}[r["freshness"]])[:40]
    return {"name":name,"url":urls[0],"status":"review required" if ranked else "no candidates; check manually" if accessible else "fetch failed","count":len(ranked),"errors":errors,"candidates":ranked}
def extract(row):
    from pypdf import PdfReader
    try:
        raw=fetch_pdf(row["url"],HOSTS)
        pages=[]
        try:
            reader=PdfReader(io.BytesIO(raw))
            pages=[(p.extract_text() or "")[:40000] for p in reader.pages[:12]]
        except Exception:pass
        fields=evidence(pages)
        if len(fields)<2 and shutil.which("pdftotext"):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"notice.pdf";path.write_bytes(raw)
                proc=subprocess.run(["pdftotext","-f","1","-l","12","-layout",str(path),"-"],capture_output=True,timeout=12,check=False)
                if proc.returncode==0:
                    fields.update({k:v for k,v in evidence(proc.stdout.decode("utf-8","replace").split("\f")).items() if k not in fields})
        row["evidence"]=fields
        from scripts.deadlines import deadline_hint
        row["deadlineHint"]=deadline_hint(fields.get("deadline",{}).get("excerpt",""))
        row["extraction"]="extracted" if fields else "no evidence found"
    except Exception as exc:row["extraction"]="unavailable: "+type(exc).__name__
def choose_pdfs(rows,limit=36):
    pools=collections.defaultdict(collections.deque)
    for r in rows:
        if urlsplit(r["url"]).path.lower().endswith(".pdf"):pools[r["organization"]].append(r)
    selected=[]
    while len(selected)<limit and any(pools.values()):
        for pool in pools.values():
            if pool and len(selected)<limit:selected.append(pool.popleft())
    return selected
def main():
    now=datetime.now(timezone.utc)
    with ThreadPoolExecutor(max_workers=8) as pool:scans=list(pool.map(lambda item:scan(item,now.year),SOURCES.items()))
    rows=list({r["url"]:r for s in scans for r in s["candidates"]}.values())
    rows.sort(key=lambda r:{"current-year reference":0,"amendment":1,"date unknown":2}[r["freshness"]])
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(extract,choose_pdfs(rows)))
    from scripts.source_signal import source_signal
    for row in rows:
        match=source_signal(row,now.date())
        if match:row["sourceSignal"]=match
    snapshot={"checked":now.isoformat(),"noticeCount":len(rows),"sources":[{k:v for k,v in s.items() if k!="candidates"} for s in scans],"notices":rows[:300]}
    (ROOT/"data/review-queue.json").write_text(json.dumps({"checked":now.isoformat(),"sources":scans},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (ROOT/"data/discovered.json").write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Candidates:",len(rows),"PDFs with evidence:",sum(r.get("extraction")=="extracted" for r in rows))
    for s in scans:print(s["name"],s["status"],s["count"],"; ".join(s["errors"]))
if __name__=="__main__":main()
