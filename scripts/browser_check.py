"""Exercise offline reports in installed Edge or Playwright Chromium."""

import sys
import tempfile
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

import copyscope as cs


def main():
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge" if sys.platform == "win32" else None)
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for n in (0, 1, 1000):
            x = np.arange(128, dtype="i4")
            with cs.trace() as report:
                for _ in range(n):
                    y = np.copy(x)
                    np.asarray(y, dtype=float)
                if n:
                    exec(
                        compile("np.asarray(x)", "<svg onload=alert(1)>", "exec"),
                        dict(np=np, x=x),
                    )
            target = Path(work) / f"{n}.html"
            report.write_html(target)
            page.goto(target.as_uri())
            assert page.locator("article").count() == len(report.events)
            assert not page.locator("svg").count()
            if n:
                page.select_option("#sort", index=1)
                assert page.locator("strong").first.inner_text() == "1024 B"
                page.select_option("#op", "cast")
                assert page.locator("article").count() == n
                page.locator("article a").first.click()
                assert page.locator("article:target").count() == 1
                page.select_option("#storage", "shared")
                assert page.locator("article").count() == 1
                page.fill("#search", "nonexistent")
                assert not page.locator("article").count()
            else:
                assert "No operations observed" in page.inner_text("h2")
            assert not errors, errors
            print(browser.version, n, "PASS")
        browser.close()


if __name__ == "__main__":
    main()
