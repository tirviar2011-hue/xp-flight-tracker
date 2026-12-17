import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("XPFT_BASE_URL", "http://127.0.0.1:8000/")
GLOBAL_AIRPORTS = ["KJFK", "EGLL", "RJTT", "YSSY", "ULLI"]

def search_code(page, code):
    field = page.locator("#xpftAirportSearch")
    field.fill(code)
    field.press("Enter")
    page.wait_for_function(
        """code => [...document.querySelectorAll('#xpftAirportResults [data-airport-index]')]
            .some(button => button.innerText.toUpperCase().includes(code))""",
        arg=code,
        timeout=60000,
    )

def main():
    page_errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        response = page.goto(BASE, wait_until="domcontentloaded", timeout=30000)
        assert response and response.status == 200, "XP Flight Tracker did not load"
        page.locator('nav button[data-tab="charts"]').click()
        page.wait_for_selector("#tab-charts .xpftChartsWorkspace", timeout=15000)
        for code in GLOBAL_AIRPORTS:
            search_code(page, code)
        search_code(page, "EFHK")
        page.locator("#xpftAirportResults [data-airport-index]").first.click()
        page.wait_for_selector("#xpftAirportChartList [data-chart-ref]", timeout=15000)
        assert page.locator("#xpftChartProviders").count() == 0, "External chart catalog cards should not be rendered"
        assert page.locator("#xpftAirportChartList [data-chart-ref]").count() == 6, "EFHK official AIP chart sections are missing"
        assert page.locator('#xpftAirportChartList [data-chart-ref*="IAC"]').is_visible(), "EFHK approach charts are missing"
        page.locator('#xpftAirportChartList [data-chart-ref*="IAC"]').click()
        page.wait_for_function(
            """() => {
                const frame = document.querySelector('#xpftChartPdfViewer');
                return frame && !frame.hidden && frame.src.includes('ais.fi/eaip/006-2026_2026_11_26');
            }""",
            timeout=15000,
        )
        assert "просмотр внутри XP Flight Tracker" in page.locator("#xpftSelectedChartMeta").inner_text(), "EFHK chart is not presented as an embedded view"
        original_link = page.locator("#xpftChartOriginalLink")
        assert original_link.is_visible() and "ais.fi/eaip/006-2026_2026_11_26" in original_link.get_attribute("href"), "Official AIS fallback link is missing"

        search_code(page, "OMDB")
        page.locator("#xpftAirportResults [data-airport-index]").first.click()
        page.wait_for_function(
            """() => document.querySelector('#xpftChartPdfViewer')?.src.includes('docs.google.com/gview')""",
            timeout=15000,
        )
        assert page.locator("#xpftChartOpenOriginal").is_visible(), "Original PDF fallback link is missing"
        page.wait_for_selector("#xpftApproachBrief details.xpftBriefDisclosure", timeout=60000)
        assert page.locator("#xpftApproachBrief details.xpftBriefDisclosure").count() == 1, "Briefing is not collapsible"
        assert not page_errors, "Uncaught browser errors: " + " | ".join(page_errors)
        print("PASS: worldwide airport search, EFHK official AIP charts, OMDB PDF viewer fallback, original PDF link and collapsible briefing.")
        browser.close()

if __name__ == "__main__":
    main()
