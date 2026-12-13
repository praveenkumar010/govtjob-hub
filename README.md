# GovtJob Hub

Independent Indian government recruitment tracker. Static site and installable mobile web app, with no paid dependencies. Initial dataset reviewed 13 December 2026; coverage is limited. Calendar entries are tentative. Official notices and amendments take precedence.

Run locally: `python -m http.server 8000`. Deploy main/root via GitHub Pages. The discovery script produces candidates for human review, not verified listings. No login, payment or application credentials collected.

## Automated discovery

The scheduled workflow runs at 02:15 UTC (07:45 IST) and on changes to the pipeline. It validates the curated job dataset, scans configured source pages, deduplicates official-host candidate URLs, and extracts short labelled evidence snippets from up to 24 linked text PDFs (first eight pages each). The generated `data/discovered.json` is a separate unreviewed feed in the Sources page. The browser reads the current public repository snapshot with a local fallback, so scheduled bot commits need not trigger a GitHub Pages build. No automatic inference of eligibility, deadlines or open status occurs. Scanned PDFs, inaccessible sources, amendments and incomplete or ambiguous fields require review. The workflow needs repository contents-write access; no paid API or secret is required.

Expanded monitoring is configured for regional PSC and UT portals; configuration does not guarantee successful retrieval. Deadline hints remain unverified. Profile matching is qualification/location only. Application statuses are local, and calendar exports require import in the user's calendar app.

The publishing workflow retries against current main without force pushing, and ignores an older discovery snapshot. New site pages include standalone recruitment details, eligibility self-checks, local tracker backups, install prompt and searchable discovery.
