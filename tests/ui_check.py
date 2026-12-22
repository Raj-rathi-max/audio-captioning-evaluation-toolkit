"""Exercise desktop/mobile functionality and take full-page screenshots; optional --url for deployed app."""
import argparse,os,subprocess,sys,time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
def main():
    p=argparse.ArgumentParser();p.add_argument("--url");p.add_argument("--screenshots",default="test-results");a=p.parse_args()
    out=Path(a.screenshots);out.mkdir(parents=True,exist_ok=True)
    base=a.url or "http://127.0.0.1:8590"; proc=None
    if not a.url:proc=subprocess.Popen([sys.executable,"-m","uvicorn","audiolens.server:app","--host","127.0.0.1","--port","8590"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(50):
            try:
                with urlopen(base+"/api/health",timeout=3) as r:
                    if r.status==200:break
            except Exception:time.sleep(.2)
        else:raise RuntimeError("Server not ready")
        with sync_playwright() as pw:
            launch={"headless":True,"args":["--no-sandbox"]}
            if os.environ.get("CHROMIUM_PATH"):launch["executable_path"]=os.environ["CHROMIUM_PATH"]
            browser=pw.chromium.launch(**launch)
            for label,width,height in [("desktop",1440,1000),("mobile",390,844)]:
                context=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,accept_downloads=True)
                page=context.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                def show(route,heading):
                    page.goto(base+"/#"+route);expect(page.get_by_role("heading",name=heading,exact=True)).to_be_visible(timeout=15000)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),route+" overflows"
                    page.evaluate("window.scrollTo(0,0)")
                    expect(page.get_by_role("heading",name=heading,exact=True)).to_be_in_viewport()
                    assert page.evaluate("Array.from(document.querySelectorAll('.table-wrap')).filter(e=>e.getBoundingClientRect().width>0).every(e=>e.scrollWidth<=e.clientWidth+1)"),route+" table clips"
                    page.screenshot(path=str(out/f"{label}-{route}.png"),full_page=True)
                show("overview","Audio evaluation overview")
                expect(page.locator("#metrics")).to_contain_text("30")
                with page.expect_download() as d:page.locator("#export-benchmark").click()
                assert d.value.suggested_filename=="audiolens-benchmark.json"
                show("lab","Evaluation lab")
                page.locator("#case-select").select_option("AL-03")
                expect(page.locator("#result-verdict")).to_have_text("FAIL")
                page.locator("#candidate").fill("There are twelve boxes and five spare labels.")
                page.locator("#evaluate").click();expect(page.locator("#result-verdict")).to_have_text("PASS",timeout=10000)
                expect(page.locator("#player")).to_have_attribute("src","/api/audio/AL-03")
                page.locator("#case-select").select_option("AL-21");expect(page.locator("#reference-text")).to_contain_text("बैठक")
                page.locator("#custom-switch").click();page.locator("#custom-reference").fill("hello there");page.locator("#candidate").fill("hello");page.locator("#evaluate").click();expect(page.locator("#result-verdict")).to_have_text("FAIL")
                with page.expect_download() as d:page.locator("#export-result").click()
                assert d.value.suggested_filename=="audiolens-result.json"
                show("quality","Audio quality dashboard")
                page.locator("#quality-select").select_option("AL-10");expect(page.locator("#quality-metrics")).to_contain_text("Clipped samples")
                show("cases","Case library")
                page.locator("#task-filter").select_option("Translation");expect(page.locator("#case-count")).to_have_text("10 of 30 cases")
                page.locator("#lang-filter").select_option("Hindi");expect(page.locator("#case-count")).to_have_text("2 of 30 cases")
                with page.expect_download() as d:page.locator("#export-cases").click()
                assert d.value.suggested_filename=="audiolens-cases.csv"
                page.locator("#search").fill("nonexistent");expect(page.locator("#case-table")).to_contain_text("No cases match")
                page.screenshot(path=str(out/f"{label}-empty.png"),full_page=True)
                show("method","Evaluation methodology")
                if errors:raise AssertionError(errors)
                context.close();print(label,"passed")
            browser.close()
    finally:
        if proc:proc.terminate();proc.wait(timeout=10)
if __name__=="__main__":main()
