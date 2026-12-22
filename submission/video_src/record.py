"""Record each prototype scene with Playwright, timed to its narration (meta.json)."""
import asyncio, json, sys, time
from playwright.async_api import async_playwright

U = "http://127.0.0.1:8765"
P = "http://127.0.0.1:8770"
META = json.load(open("meta.json"))
W, H = 1600, 900

CURSOR = """
(() => { if (window.__cur) return; window.__cur = 1;
 const mk = () => { const c = document.createElement('div'); c.id='__c';
  c.style.cssText='position:fixed;z-index:2147483647;left:0;top:0;width:22px;height:22px;margin:-4px 0 0 -4px;pointer-events:none;transition:transform .12s';
  c.innerHTML='<svg width="22" height="22" viewBox="0 0 22 22"><path d="M3 2 L3 18 L7.5 14 L10.5 20.5 L13 19.3 L10.2 13 L16 13 Z" fill="#13202a" stroke="#fff" stroke-width="1.4"/></svg>';
  document.body.appendChild(c);
  document.addEventListener('mousemove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; }, true);
  document.addEventListener('mousedown', e => { c.style.transform='scale(.8)'; const r=document.createElement('div');
    r.style.cssText=`position:fixed;z-index:2147483646;left:${e.clientX-18}px;top:${e.clientY-18}px;width:36px;height:36px;border-radius:50%;border:3px solid #d9481c;pointer-events:none;opacity:.9;transition:all .45s`;
    document.body.appendChild(r); requestAnimationFrame(()=>{r.style.transform='scale(1.7)';r.style.opacity='0';}); setTimeout(()=>r.remove(),500); }, true);
  document.addEventListener('mouseup', () => { c.style.transform=''; }, true); };
 if (document.body) mk(); else document.addEventListener('DOMContentLoaded', mk);
})();
"""


class Scene:
    def __init__(self, page, name):
        self.page, self.name, self.meta = page, name, META[name]
        self.t0 = None
        self.mx, self.my = W * 0.6, H * 0.5

    def cap(self, i):
        return self.meta["caps"][i]["start"]

    async def until(self, t):
        d = self.t0 + t - time.monotonic()
        if d > 0:
            await asyncio.sleep(d)

    async def move(self, x, y, steps=25):
        await self.page.mouse.move(x, y, steps=steps)
        self.mx, self.my = x, y

    async def point(self, sel, nth=0, click=False, dx=0.5, dy=0.5):
        loc = self.page.locator(sel).nth(nth)
        await loc.scroll_into_view_if_needed()
        b = await loc.bounding_box()
        x, y = b["x"] + b["width"] * dx, b["y"] + b["height"] * dy
        await self.move(x, y)
        if click:
            await asyncio.sleep(0.15)
            await self.page.mouse.down(); await asyncio.sleep(0.08); await self.page.mouse.up()
            await asyncio.sleep(0.25)

    async def scroll_to(self, sel, offset=90, nth=0):
        await self.page.evaluate("([s,o,n]) => { const e=document.querySelectorAll(s)[n]; if(!e) return; const y=e.getBoundingClientRect().top+scrollY-o; scrollTo({top:y,behavior:'smooth'}); }", [sel, offset, nth])
        await asyncio.sleep(0.9)

    async def scroll_by(self, dy):
        await self.page.evaluate(f"scrollBy({{top:{dy},behavior:'smooth'}})")
        await asyncio.sleep(0.8)


async def s_shelf(s):
    await s.until(1.0); await s.point(".rail .sec", 0)
    await s.until(s.cap(1) - 0.3); await s.point('[data-m="raw"]', click=True)
    await s.until(s.cap(1) + 4); await s.scroll_by(260)
    await s.until(s.cap(2) - 0.5); await s.scroll_by(-260); await s.point('[data-m="shelf"]', click=True)
    await s.until(s.cap(2) + 4); await s.point(".card .trap", 0)


async def s_same(s):
    await s.until(0.5); await s.point(".card [data-open]", 0, click=True)
    await s.until(1.6); await s.point('.dtabs button[data-t="same"]', click=True)
    await s.scroll_to(".dtabs", 120)
    await s.until(s.cap(1)); await s.point(".dbody table tr", 1)
    await s.until(s.cap(1) + 3); await s.point(".dbody svg")
    await s.until(s.cap(2) + 2); await s.point(".dbody .note")


async def s_rooms(s):
    await s.until(0.6); await s.scroll_to(".room", 100)
    await s.point(".room .raw", 0)
    await s.until(s.cap(0) + 3.5); await s.point(".room .raw", 1)
    await s.until(s.cap(1) - 0.2); await s.point(".room tr.clickable", 2, click=True)
    await s.scroll_to(".waterfall", 260)
    await s.point(".wf-row", 1)
    await s.until(s.cap(1) + 5); await s.point(".wf-row", 4)
    await s.until(s.cap(2)); await s.point(".room tr.clickable", 0)


async def s_content(s):
    await s.until(0.4); await s.point("#c-BKK-L0077 [data-open]", click=True)
    await s.until(1.6); await s.point('#c-BKK-L0077 .dtabs button[data-t="content"]', click=True)
    await asyncio.sleep(1.2); await s.scroll_to("#c-BKK-L0077 .cv", 150)
    await s.until(s.cap(1)); await s.point(".cv-stats b", 0)
    await s.until(s.cap(1) + 2.2); await s.point(".gal figure", 0)
    await s.until(s.cap(2) - 0.3); await s.point(".cv .btn", click=True)
    await s.scroll_to(".raw-gal", 160)
    await s.point(".raw-imgs figure", 2)
    await s.until(s.cap(2) + 4); await s.point(".raw-imgs figure.drop", 0)
    await s.until(s.cap(3)); await s.scroll_to(".gal", 160); await s.point(".gal figure", 0)
    await s.until(s.cap(4) - 0.2); await s.scroll_to(".cv .two", 140); await s.point(".cv .two .chips .chip", 2)
    await s.until(s.cap(4) + 4.5); await s.point(".cv .two .note", 0, dx=0.25)
    await s.until(s.cap(5)); await s.point(".cv .two table tr", 0)


async def s_ss(s):
    await s.until(1.0); await s.point("table.t tr", 2)
    await s.until(s.cap(1)); await s.scroll_to(".panel", 70, 1); await s.point("tbody tr", 4)
    await s.until(s.cap(2) - 0.3); await s.scroll_to(".panel", 70, 0); await s.point("table.t tr", 1)
    await s.until(s.cap(2) + 3.5); await s.point("table.t tr", 4)
    await s.until(s.cap(3)); await s.scroll_to(".trap", 260); await s.point(".trap", 0)
    await s.until(s.cap(3) + 4.5); await s.point(".note", 3)


async def s_review(s):
    await s.until(1.0); await s.point(".qi", 0)
    await s.until(s.cap(1)); await s.point(".qi", 2)
    await s.until(s.cap(1) + 2.5); await s.point('button[data-d="1"]', click=True)


async def s_ledger(s):
    await s.until(1.0); await s.point("tbody tr", 7)
    await s.until(s.cap(0) + 4); await s.point(".ci", 14)
    await s.until(s.cap(1)); await s.point("tbody tr", 9)


async def s_assume(s):
    await s.until(1.0)
    sl = s.page.locator("input[type=range]").nth(6)
    await sl.scroll_into_view_if_needed()
    b = await sl.bounding_box()
    await s.move(b["x"] + b["width"] * 0.42, b["y"] + b["height"] / 2)
    await s.until(s.cap(1))
    await s.page.mouse.down()
    for k in range(24):
        v = 0.42 - 0.012 * (k + 1)
        await s.move(b["x"] + b["width"] * v, b["y"] + b["height"] / 2, steps=2)
        await s.page.evaluate("([i,v]) => { const e=document.querySelectorAll('input[type=range]')[i]; e.value=v; e.dispatchEvent(new Event('input')); }", [6, round(v, 3)])
        await asyncio.sleep(0.09)
    await s.page.mouse.up()
    await s.scroll_by(330)
    await s.point("tbody tr", 2)


async def s_evidence(s):
    await s.until(1.0); await s.point(".kpi", 0)
    await s.until(s.cap(1) - 0.4); await s.scroll_to(".ev-h", 80, 0); await s.point(".kpi", 4)
    await s.until(s.cap(1) + 4); await s.point(".kpi", 5)
    await s.until(s.cap(2)); await s.scroll_to(".two", 80, 0); await s.point(".two .panel", 1)


async def s_proof(s):
    await s.until(0.8); await s.point(".stats div", 0)
    await s.until(s.cap(1)); await s.scroll_to("#verify", 70); await s.point("#runAll")
    await s.until(s.cap(1) + 3.5); await s.scroll_to("#round2", 70); await s.point("#round2 .card", 0)
    await s.until(s.cap(1) + 7); await s.scroll_to("#tests", 70)


SCENES = {"shelf": (U + "/", s_shelf), "same": (U + "/", s_same), "rooms": (U + "/?open=1", s_rooms),
          "content": (U + "/?city=BKK", s_content), "ss": (U + "/?view=ss", s_ss), "review": (U + "/?view=review", s_review),
          "ledger": (U + "/?view=ledger", s_ledger), "assume": (U + "/?view=assume", s_assume),
          "evidence": (U + "/?view=evidence", s_evidence), "proof": (P + "/", s_proof)}
NAME = {"ss": "sightseeing"}


async def run(which):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for key in which:
            url, fn = SCENES[key]
            name = NAME.get(key, key)
            ctx = await b.new_context(viewport={"width": W, "height": H}, record_video_dir=f"raw_{key}", record_video_size={"width": W, "height": H})
            await ctx.add_init_script(CURSOR)
            page = await ctx.new_page()
            await page.goto(url); await page.wait_for_timeout(1800)
            await page.mouse.move(W * 0.6, H * 0.5)
            await page.evaluate("() => { const m=document.createElement('div'); m.id='__mk'; m.style.cssText='position:fixed;inset:0;background:#ff00ff;z-index:2147483647'; document.body.appendChild(m); }")
            await page.wait_for_timeout(500)
            await page.evaluate("() => document.getElementById('__mk').remove()")
            s = Scene(page, name)
            s.t0 = time.monotonic()
            try:
                await fn(s)
            except Exception as e:
                print(key, "action error:", e)
            await s.until(s.meta["dur"] + 0.6)
            await ctx.close()
            print("recorded", key, s.meta["dur"])
        await b.close()

asyncio.run(run(sys.argv[1:] or list(SCENES)))
