"""Exercise the actual UI on a local server, with a deterministic local discovery feed."""
from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
snapshot=(root/"data/discovered.json").read_text(encoding="utf-8")
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True,service_workers="block")
    errors=[]
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.route("https://raw.githubusercontent.com/**",lambda route:route.fulfill(status=200,content_type="application/json",headers={"Access-Control-Allow-Origin":"*"},body=snapshot))
    page.goto("http://127.0.0.1:8000/")
    expect(page.locator("#jobs .job").first).to_be_visible(timeout=15000)
    page.locator("#search").fill("Combined Defence Services")
    expect(page.locator("#jobs .job")).to_have_count(1)
    page.locator("#jobs [data-save]").first.click()
    page.locator("#jobs [data-detail]").first.click()
    expect(page.locator("#detail")).to_be_visible()
    page.locator("#detail [data-check-job]").first.check()
    page.locator("#closeDetail").click()
    page.locator("nav a[href='#tracker']").click()
    expect(page.locator("#trackerJobs .job")).to_have_count(1)
    page.locator("#trackerJobs select").select_option("Applied")
    page.reload()
    expect(page.locator("#trackerJobs select")).to_have_value("Applied")
    with page.expect_download() as download:
        page.locator("#backup").click()
    assert download.value.suggested_filename.endswith(".json")
    page.locator("nav a[href='#sources']").click()
    expect(page.locator("#discoveryCount")).to_contain_text("matching candidate notices")
    page.locator("#discoverSearch").fill("unmatchable-search-token-12345")
    expect(page.locator("#discoveryCount")).to_contain_text("0 matching")
    page.locator("nav a[href='#home']").click()
    page.locator("#reset").click()
    page.locator("#profileQual").select_option("Engineering")
    page.locator("#matchJobs").click()
    expect(page.locator("#qualification")).to_have_value("Engineering")
    page.goto("http://127.0.0.1:8000/jobs/upsc-cds-2027-1/")
    expect(page.locator("h1")).to_contain_text("Combined Defence Services")
    assert not errors,errors
    browser.close()
