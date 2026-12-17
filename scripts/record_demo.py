"""Verify and record the running local dashboard using an isolated Chrome session.

Install requirements-dev.txt and run `python -m playwright install ffmpeg` first.
The app must already be running on localhost:8501. No personal browser profile is used.
"""
import argparse
import os
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--out", default="artifacts/demo")
    parser.add_argument("--no-video", action="store_true")
    parser.add_argument("--channel", default="chrome", help="Installed Chrome/Edge channel; or chromium after Playwright installation")
    args = parser.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    if (root / ".playwright").is_dir():
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(root / ".playwright")
    with sync_playwright() as playwright:
        expect.set_options(timeout=60_000)
        browser = playwright.chromium.launch(channel=args.channel, headless=True)
        options = {"viewport": {"width": 1440, "height": 1050}, "device_scale_factor": 1}
        if not args.no_video:
            options.update(record_video_dir=str(out), record_video_size={"width": 1440, "height": 1050})
        context = browser.new_context(**options)
        page = context.new_page()
        page.set_default_timeout(60_000)
        page.goto(args.url)
        expect(page.get_by_role("heading", name="AI Network Intrusion Detection", exact=True)).to_be_visible()
        expect(page.get_by_test_id("stMetric").first).to_be_visible()
        expect(page.get_by_test_id("stException")).to_have_count(0)
        expect(page.get_by_text("DEMO · Synthetic traffic.", exact=False)).to_be_visible()
        expect(page.get_by_role("button", name="Download these predictions", exact=True).first).to_be_visible()
        print("Dashboard loaded", flush=True)
        page.screenshot(path=str(out / "dashboard.png"), full_page=True)
        page.wait_for_timeout(2000)
        page.get_by_text("Alerts only", exact=True).first.click()
        expect(page.get_by_role("radio", name="Alerts only", exact=True).first).to_be_checked()
        print("Alert filter passed", flush=True)
        page.get_by_role("heading", name="Network traffic analysis", exact=True).scroll_into_view_if_needed()
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / "alerts.png"))
        page.get_by_role("tab", name="Analyze a CSV", exact=True).click()
        page.locator('input[type="file"]').set_input_files(str(root / "examples" / "synthetic_flows.csv"))
        expect(page.get_by_role("button", name="Remove synthetic_flows.csv", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Stop", exact=True)).not_to_be_visible()
        expect(page.get_by_role("button", name="Analyze traffic", exact=True)).to_be_enabled()
        page.get_by_role("button", name="Analyze traffic", exact=True).click()
        expect(page.get_by_text("Accuracy against uploaded labels:", exact=False)).to_be_visible()
        print("Labeled CSV analysis passed", flush=True)
        expect(page.get_by_test_id("stException")).to_have_count(0)
        page.screenshot(path=str(out / "csv_analysis.png"), full_page=True)
        page.wait_for_timeout(2500)
        # An unlabeled input must never display a fabricated accuracy.
        import pandas as pd
        unlabeled = pd.read_csv(root / "examples" / "synthetic_flows.csv").drop(columns="Label")
        page.locator('input[type="file"]').set_input_files({
            "name": "unlabeled_flows.csv", "mimeType": "text/csv", "buffer": unlabeled.to_csv(index=False).encode(),
        })
        expect(page.get_by_role("button", name="Remove unlabeled_flows.csv", exact=True)).to_be_visible()
        expect(page.get_by_text("Accuracy against uploaded labels:", exact=False)).not_to_be_visible()
        expect(page.get_by_role("button", name="Stop", exact=True)).not_to_be_visible()
        expect(page.get_by_role("button", name="Analyze traffic", exact=True)).to_be_enabled()
        page.get_by_role("button", name="Analyze traffic", exact=True).click()
        expect(page.get_by_text("Accuracy is unavailable because this file contains no ground-truth labels.")).to_be_visible()
        print("Unlabeled CSV analysis passed", flush=True)
        page.wait_for_timeout(1500)
        page.get_by_role("tab", name="Research & exports", exact=True).click()
        expect(page.get_by_role("heading", name="Reproducible experiment results", exact=True)).to_be_visible()
        page.screenshot(path=str(out / "research.png"), full_page=True)
        page.wait_for_timeout(2000)
        page.get_by_role("tab", name="Traffic overview", exact=True).click()
        page.get_by_role("heading", name="AI Network Intrusion Detection", exact=True).scroll_into_view_if_needed()
        page.wait_for_timeout(1500)
        expect(page.get_by_test_id("stException")).to_have_count(0)
        video = page.video
        context.close()
        if video:
            source = Path(video.path())
            destination = out / "working_demo.webm"
            shutil.copyfile(source, destination)
            source.unlink()
        browser.close()
    print(f"Browser checks passed. Screenshots{' and recording' if not args.no_video else ''}: {out}")


if __name__ == "__main__":
    main()
