import asyncio
import json
import os
import time
import uuid
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse

import yaml
from playwright.async_api import async_playwright, BrowserContext, Page


@dataclass
class TabResult:
    wave: int
    tab: int
    url: str
    ok: bool
    status: Optional[int]
    duration_ms: int
    error: Optional[str] = None
    screenshot: Optional[str] = None


def load_config(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def add_query_params(url: str, extra_params: Dict[str, str]) -> str:
    parsed = urlparse(url)
    params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    params.update(extra_params)
    new_query = urlencode(params, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


def build_preview_url(cfg: Dict[str, Any]) -> str:
    base_url: str = cfg["base_url"]
    return base_url.format(
        entry_id=cfg.get("entry_id", ""),
        locale=cfg.get("locale", ""),
        env=cfg.get("env", ""),
    )


async def wait_ready(page: Page, cfg: Dict[str, Any]) -> None:
    wait_until = cfg.get("wait_until", "domcontentloaded")
    timeout_ms = int(cfg.get("timeout_ms", 30000))

    # NEW: optional mode for selector waiting: "visible" (default) or "hidden"
    wait_mode = cfg.get("wait_mode", "visible")

    if wait_until == "selector":
        selector = cfg.get("ready_selector", "")
        if not selector:
            raise ValueError("wait_until=selector requires ready_selector")

        # visible -> wait until it appears
        # hidden  -> wait until it disappears (or is hidden)
        if wait_mode == "hidden":
            await page.wait_for_selector(selector, state="hidden", timeout=timeout_ms)
        else:
            await page.wait_for_selector(selector, state="visible", timeout=timeout_ms)
    else:
        await page.wait_for_load_state(wait_until, timeout=timeout_ms)


async def run_single_tab(
    *,
    context: BrowserContext,
    url: str,
    cfg: Dict[str, Any],
    wave: int,
    tab: int,
    output_dir: str,
) -> TabResult:
    start = time.perf_counter()
    page = await context.new_page()

    status = None
    ok = False
    err = None
    screenshot_path = None

    try:
        response = await page.goto(url, wait_until="domcontentloaded")
        status = response.status if response else None

        await wait_ready(page, cfg)
        ok = True

    except Exception as e:
        err = str(e)
        screenshot_path = os.path.join(output_dir, f"wave{wave}_tab{tab}.png")
        await page.screenshot(path=screenshot_path, full_page=True)

    duration_ms = int((time.perf_counter() - start) * 1000)
    await page.close()

    return TabResult(wave, tab, url, ok, status, duration_ms, err, screenshot_path)


async def run_stress(cfg: Dict[str, Any]) -> List[TabResult]:
    output_dir = cfg["artifacts"]["output_dir"]
    ensure_dir(output_dir)

    base_preview_url = build_preview_url(cfg)

    concurrency = cfg["concurrency"]
    waves = cfg["waves"]

    run_id = str(uuid.uuid4())[:8]
    results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=cfg["headless"])
        context = await browser.new_context()

        for wave in range(1, waves + 1):
            tasks = []

            for tab in range(1, concurrency + 1):
                url = add_query_params(
                    base_preview_url,
                    {
                        "run": run_id,
                        "wave": wave,
                        "tab": tab,
                        "ts": int(time.time() * 1000),
                    },
                )

                tasks.append(
                    run_single_tab(
                        context=context,
                        url=url,
                        cfg=cfg,
                        wave=wave,
                        tab=tab,
                        output_dir=output_dir,
                    )
                )

            results.extend(await asyncio.gather(*tasks))

        await browser.close()

        report = os.path.join(output_dir, f"results_{run_id}.json")
    with open(report, "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in results], f, indent=2)

    print("DONE. Report saved:", report)


def main():
    cfg = load_config("config.yaml")
    asyncio.run(run_stress(cfg))


if __name__ == "__main__":
    main()

