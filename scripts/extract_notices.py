"""Extract evidence from official-source PDFs. Never infer eligibility or open status."""
import hashlib
import io
import json
import re
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 8_000_000
MAX_PDFS = 24
PATTERNS = {
    "deadline": r"last date|closing date|deadline|last date for submission",
    "eligibility": r"essential qualifications?|educational qualifications?|eligibility criteria",
    "age": r"age limit|upper age|minimum age|maximum age",
    "fee": r"application fee|examination fee|registration fee",
    "vacancies": r"total vacancies|number of vacancies|number of posts",
    "pay": r"pay level|pay scale|salary|remuneration",
    "selection": r"selection process|method of selection|mode of selection",
}
def canonical(url):
    p = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path or "/", p.query, ""))
def allowed(url, hosts):
    p = urllib.parse.urlsplit(url)
    return p.scheme == "https" and p.hostname in hosts and not p.username and not p.password and p.port in (None, 443)
class RestrictedRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl, self.hosts):
            raise ValueError("Redirect outside official-source allowlist")
        return super().redirect_request(req, fp, code, msg, headers, newurl)
def fetch_pdf(url, hosts):
    if not allowed(url, hosts):
        raise ValueError("PDF host not allowlisted")
    opener = urllib.request.build_opener(RestrictedRedirect(hosts))
    req = urllib.request.Request(url, headers={"User-Agent": "GovtJobHub/0.2 notice discovery"})
    with opener.open(req, timeout=15) as response:
        content = response.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES or not content.startswith(b"%PDF-"):
        raise ValueError("Not a supported PDF or exceeds size limit")
    return content
def evidence(pages):
    fields = {}
    for page_number, raw in enumerate(pages, 1):
        normalized = " ".join(raw.split())
        for field, pattern in PATTERNS.items():
            if field in fields:
                continue
            match = re.search(pattern, normalized, re.I)
            if match:
                fields[field] = {"page": page_number, "excerpt": normalized[max(0,match.start()-20):match.end()+180]}
    return fields
def collect(queue):
    hosts = {urllib.parse.urlsplit(s["url"]).hostname for s in queue["sources"]}
    hosts |= {h[4:] if h.startswith("www.") else "www."+h for h in list(hosts) if h}
    rows = {}
    for source in queue["sources"]:
        for c in source["candidates"]:
            url = canonical(c["url"])
            if not allowed(url, hosts):
                continue
            title = c["title"].strip()
            if len(title) < 12 or not re.search(r"recruit|vacanc|advertis|notification|gazette|employment|भर्ती|विज्ञापन",title,re.I):
                continue
            if url == canonical(source["url"]):
                continue
            rows.setdefault(url, {"id": hashlib.sha256(url.encode()).hexdigest()[:20], "title": title[:250], "url": url, "organization":source["name"],"status":"unreviewed"})
    return list(rows.values())
def enrich(row, hosts):
    from pypdf import PdfReader
    try:
        content = fetch_pdf(row["url"],hosts)
        pdf = PdfReader(io.BytesIO(content))
        pages = [(p.extract_text() or "")[:40000] for p in pdf.pages[:8]]
        row["evidence"] = evidence(pages)
        row["extraction"] = "extracted" if row["evidence"] else "no evidence found"
    except Exception as e:
        row["extraction"] = "unavailable: " + type(e).__name__
    return row
def main():
    queue = json.loads((ROOT/"data/review-queue.json").read_text(encoding="utf-8"))
    rows = collect(queue)
    hosts = {urllib.parse.urlsplit(s["url"]).hostname for s in queue["sources"]}
    hosts |= {h[4:] if h.startswith("www.") else "www."+h for h in list(hosts) if h}
    pdfs = [r for r in rows if urllib.parse.urlsplit(r["url"]).path.lower().endswith(".pdf")][:MAX_PDFS]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda row: enrich(row, hosts),pdfs))
    snapshot = {"checked":queue["checked"],"noticeCount":len(rows),"sources":[{"name":s["name"],"status":s["status"],"count":len(s["candidates"])} for s in queue["sources"]],"notices":rows[:300]}
    (ROOT/"data/discovered.json").write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__ == "__main__":
    main()
