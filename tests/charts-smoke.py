import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("XPFT_BASE_URL", "http://127.0.0.1:8000/")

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

        page.locator("#xpftAirportSearch").fill("ULLI")
        page.locator("#xpftAirportSearch").press("Enter")
        page.wait_for_function(
            """() => [...document.querySelectorAll('#xpftAirportResults .xpftAirportResult')]
                .some(button => button.innerText.includes('ULLI'))""",
            timeout=60000,
        )

        page.locator("#xpftAirportResults .xpftAirportResult").first.click()
        page.wait_for_selector("#xpftChartProviders .xpftProviderCard", timeout=15000)

        hrefs = page.locator("#xpftChartProviders .xpftProviderCard").evaluate_all(
            "(nodes) => nodes.map(node => node.href)"
        )
        assert any("aero-atlas.net/airports/ULLI" in href for href in hrefs), (
            "Airport-specific AeroAtlas fallback link is missing"
        )
        assert any("aip.aero" in href for href in hrefs), "AIP.aero fallback is missing"
        assert any("chartfox.org" in href for href in hrefs), "ChartFox fallback is missing"
        assert not page_errors, "Uncaught browser errors: " + " | ".join(page_errors)

        print("PASS: charts workspace initializes, global ULLI search works, and worldwide provider links render.")
        browser.close()

if __name__ == "__main__":
    main()
