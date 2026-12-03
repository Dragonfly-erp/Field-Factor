from pathlib import Path
import os
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parent
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH", "/usr/bin/chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 794, "height": 1123})
    page.context.set_offline(True)
    page.set_content((base / "FieldFactor_Report_print.html").read_text(encoding="utf-8"))
    page.emulate_media(media="print")
    page.evaluate("document.fonts.ready")
    page.pdf(path=str(base / "FieldFactor_Report_R4.pdf"), prefer_css_page_size=True, print_background=True)
    browser.close()
