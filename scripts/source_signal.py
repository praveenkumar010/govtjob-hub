"""Narrow ICMR board signal: corroborate a labelled deadline against the PDF."""
import re
from datetime import datetime, date
MONTH_DATE=r"([A-Za-z]{3,9}\.?\s+\d{1,2},\s+20\d{2})"
def source_signal(row,today):
    if row.get("organization")!="ICMR":return None
    context=row.get("context","")
    if not re.search(r"\bOpen\s+(?:Permanent|Temporary)\s+Posts\b",context,re.I):return None
    if re.search(r"shall be live shortly|will be live shortly|not yet open|portal.*?coming soon",context,re.I):return None
    hint=row.get("deadlineHint")
    if not hint or not row.get("evidence",{}).get("deadline"):return None
    dates=set()
    for m in re.finditer(MONTH_DATE,context):
        for fmt in ("%B %d, %Y","%b %d, %Y"):
            try:dates.add(datetime.strptime(m.group(1).replace(".",""),fmt).date().isoformat());break
            except ValueError:pass
    try:
        if dates=={hint} and date.fromisoformat(hint)>=today:return {"status":"source-marked-open","deadline":hint,"basis":"Official board marked Open; PDF and board dates agree. Detailed eligibility and amendments are not fully reviewed."}
    except ValueError:pass
    return None
