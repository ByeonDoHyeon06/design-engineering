"""Measure a horizontal pointer gesture on a trusted local page, in CSS pixels."""
from pathlib import Path
import json

# Use one browser clock for both pointer boundaries and the presented DOM geometry.
# Events are sampled in capture phase, before the component processes the new input.
RECORDER = """el => {
  const start = performance.now(), samples = [];
  let active = true, pointer;
  window.addEventListener('pointermove', e => { pointer = e.clientX; }, true);
  function record(phase, event) {
    const box = el.getBoundingClientRect();
    samples.push({phase, t: performance.now() - start, x: box.x + box.width / 2,
      pointer: event?.clientX ?? pointer, hit: event && el.contains(event.target)});
  }
  for (const type of ['pointerdown','pointerup','pointercancel'])
    window.addEventListener(type, event => record(type,event), true);
  function sample() {
    if (!active) return;
    if (!el.isConnected) { active = false; return; }
    record('frame');
    requestAnimationFrame(sample);
  }
  sample();
  window.__deMotionEnd = () => {
    if (!active || !el.isConnected) throw Error('Motion target was replaced');
    active = false;
    return samples;
  };
}"""


def summarize(samples, interrupted, direction):
    """Describe observations without a universal settling time or smoothness grade."""
    events = [s for s in samples if s["phase"] != "frame"]
    expected = ["pointerdown", "pointerup"] * (2 if interrupted else 1)
    if [s["phase"] for s in events] != expected or any(
            not e["hit"] for e in events if e["phase"] == "pointerdown"):
        raise ValueError("Pointer gesture missed the target or was cancelled.")
    press, release = events[:2]
    frames = [s for s in samples if s["phase"] == "frame"]
    coast = [s for s in frames if release["t"] < s["t"]
             and (not interrupted or s["t"] < events[2]["t"])]
    if not coast or frames[-1]["t"] <= events[-1]["t"]:
        raise ValueError("Insufficient frames. Increase the observation or re-entry delay.")
    peak = max([release, *coast], key=lambda s: direction * s["x"])
    result = {
        "drag_px": round(release["x"] - press["x"], 3),
        "travel_after_release_px": round(direction * (peak["x"] - release["x"]), 3),
        "peak_after_release_ms": round(peak["t"] - release["t"], 2),
        "end_offset_px": round(frames[-1]["x"] - press["x"], 3),
        "largest_frame_gap_ms": round(max(b["t"] - a["t"] for a, b in zip(frames, frames[1:])), 2),
    }
    if interrupted:
        again = events[2]
        following = next((s for s in frames if again["t"] < s["t"] < events[3]["t"]), None)
        if following is None:
            raise ValueError("No frame was sampled while holding the target again.")
        result.update(reentry_ms=round(again["t"] - release["t"], 2),
                      reentry_step_px=round(following["x"] - again["x"], 3))
    return result


def _trial(browser, page_url, args, reduced, interrupted):
    page = browser.new_page(viewport={"width": args.width, "height": 900},
                            reduced_motion="reduce" if reduced else "no-preference",
                            service_workers="block")
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", lambda route: route.continue_() if
               route.request.url.startswith(("file:", "data:", "blob:")) else route.abort())
    page.goto(page_url)
    page.evaluate("document.fonts.ready")
    el = page.locator(args.target)
    el.scroll_into_view_if_needed()
    box = el.bounding_box()
    if not box:
        raise ValueError("Motion target must be visible.")
    x, y = box["x"] + box["width"]/2, box["y"] + box["height"]/2
    if not 0 < x + args.drag_x < args.width:
        raise ValueError("Drag ends outside the viewport. Use a smaller --drag-x.")
    page.mouse.move(x, y)
    el.evaluate(RECORDER)
    page.mouse.down()
    for i in range(1, 9):
        page.evaluate("() => new Promise(requestAnimationFrame)")
        page.mouse.move(x + i * args.drag_x / 8, y)
    page.mouse.up()
    if interrupted:
        page.wait_for_timeout(args.reenter_ms)
        current = el.bounding_box()
        if not current:
            raise ValueError("Target disappeared before re-entry.")
        page.mouse.move(current["x"] + current["width"]/2, current["y"] + current["height"]/2)
        page.mouse.down()
        page.wait_for_timeout(80)
        page.mouse.up()
    page.wait_for_timeout(args.observe_ms)
    samples = page.evaluate("window.__deMotionEnd()")
    page.close()
    if errors:
        raise ValueError("Page error during gesture: " + errors[0])
    return {"reduced_motion": reduced, "interrupted": interrupted, "samples": samples,
            "metrics": summarize(samples, interrupted, 1 if args.drag_x > 0 else -1)}


def capture(args):
    if not args.out or not args.target:
        raise ValueError("Motion QA needs --target CSS_SELECTOR and --out DIRECTORY.")
    if not (args.width > 0 and args.drag_x and 50 <= args.reenter_ms <= 5000 and 100 <= args.observe_ms <= 10000):
        raise ValueError("Use a positive width, nonzero drag, 50–5000 ms re-entry and 100–10000 ms observation.")
    page_url = Path(args.html).resolve(strict=True).as_uri()
    out = Path(args.out) / "motion.json"
    if out.exists():
        raise FileExistsError(f"Use a fresh output directory. Already exists: {out}")
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError as exc:
        raise ValueError("NOT TESTED. Motion QA needs Playwright and Chromium.") from exc
    from ux_scenarios import _browser
    try:
        with sync_playwright() as pw:
            browser = _browser(pw)
            trials = [_trial(browser, page_url, args, reduced, interrupted)
                      for reduced in (False, True) for interrupted in (False, True)]
            browser.close()
    except Error as exc:
        raise ValueError(f"Motion capture incomplete: {exc}") from exc
    report = {"schema_version": 1, "target": args.target, "width": args.width,
              "drag_x": args.drag_x, "reenter_ms": args.reenter_ms,
              "observe_ms": args.observe_ms, "trials": trials,
              "scope": "Horizontal DOM center in CSS pixels, time in ms. Review the trace manually."}
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return {"report": str(out), "trials": [{k: v for k, v in row.items() if k != "samples"}
                                           for row in trials], "scope": report["scope"]}
