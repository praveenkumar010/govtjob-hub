"""Conservative date extraction; hints are never verified deadlines."""
import re
from datetime import datetime
LABEL=r"(?:last date(?: for (?:submission|receipt)(?: of (?:online )?applications?)?)?|closing date|deadline)"
DATE=r"(\d{1,2}[./-]\d{1,2}[./-]20\d{2}|\d{1,2}\s+[A-Za-z]{3,9}\s+20\d{2})"
def deadline_hint(text):
    found=set()
    for m in re.finditer(LABEL+r"\s*(?:is|:|–|-|on)?\s*"+DATE,text,re.I):
        date=m.group(1)
        for fmt in ("%d/%m/%Y","%d-%m-%Y","%d.%m.%Y","%d %B %Y","%d %b %Y"):
            try:found.add(datetime.strptime(date,fmt).date().isoformat());break
            except ValueError:pass
    return next(iter(found)) if len(found)==1 else None
