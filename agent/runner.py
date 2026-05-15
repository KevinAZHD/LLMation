# Runner RPA de workflows con Playwright.

from __future__ import annotations

import time
from typing import Any

from playwright.sync_api import sync_playwright

from shared.config import FORM_URL, RPA_HEADLESS


STEP_DELAY_MS = 600


def _target_selector(step: dict[str, Any]) -> str:
    target = step.get("target") or {}
    if target.get("by") != "css":
        raise ValueError(f"Selector no soportado: {target}")
    return target["value"]


def run_workflow_by_id(
    workflow_id: str,
    params: dict[str, Any],
    headless: bool | None = None,
) -> dict[str, Any]:
    from shared.templating import render_workflow
    from shared.workflow_store import load_workflow

    workflow = load_workflow(workflow_id)
    rendered = render_workflow(workflow, {**params, "FORM_URL": FORM_URL})
    steps = rendered.get("steps", [])
    url = rendered.get("url", FORM_URL)
    start = time.perf_counter()
    last_text: str | None = None

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=RPA_HEADLESS if headless is None else headless,
            )
            page = browser.new_page()
            page.goto(url)

            page.wait_for_timeout(800)

            for index, step in enumerate(steps, start=1):
                step_type = step.get("type")
                print(f"[RPA] Step {index}/{len(steps)}: {step_type} ", end="")

                if step_type == "wait":
                    ms = int(step.get("ms", 0))
                    print(f"({ms}ms)")
                    page.wait_for_timeout(ms)

                elif step_type == "click":
                    sel = _target_selector(step)
                    print(f"-> {sel}")
                    page.wait_for_timeout(STEP_DELAY_MS)
                    page.locator(sel).click()

                elif step_type == "type":
                    sel = _target_selector(step)
                    value = str(step.get("value", ""))
                    print(f"-> {sel} = '{value}'")
                    page.wait_for_timeout(STEP_DELAY_MS)
                    locator = page.locator(sel)
                    locator.click()
                    locator.fill(value)

                elif step_type == "select":
                    sel = _target_selector(step)
                    value = str(step.get("value", ""))
                    print(f"-> {sel} = '{value}'")
                    page.wait_for_timeout(STEP_DELAY_MS)
                    page.locator(sel).select_option(value)

                elif step_type == "wait_for_text":
                    sel = _target_selector(step)
                    contains = step.get("contains", "")
                    print(f"-> {sel} contiene '{contains}'")
                    locator = page.locator(sel)
                    locator.wait_for(state="visible", timeout=5000)
                    page.wait_for_function(
                        "(args) => document.querySelector(args.selector)"
                        "?.textContent?.includes(args.text)",
                        arg={"selector": sel, "text": contains},
                        timeout=5000,
                    )
                    last_text = locator.text_content()

                else:
                    print("(NO SOPORTADO)")
                    raise ValueError(f"Tipo de step no soportado: {step_type}")

            page.wait_for_timeout(2000)
            print("[RPA] Workflow completado. Cerrando navegador.")
            browser.close()

        return {
            "ok": True,
            "workflow_id": workflow_id,
            "duration_ms": int((time.perf_counter() - start) * 1000),
            "last_text": last_text,
            "error": None,
        }
    except Exception as exc:
        return {
            "ok": False,
            "workflow_id": workflow_id,
            "duration_ms": int((time.perf_counter() - start) * 1000),
            "last_text": last_text,
            "error": str(exc),
        }
