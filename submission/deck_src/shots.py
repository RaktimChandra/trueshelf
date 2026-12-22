import asyncio
from playwright.async_api import async_playwright
U = "http://127.0.0.1:8765"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def page(w=1440, h=900, dpr=2):
            return await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dpr)
        pg = await page()
        await pg.goto(U + "/"); await pg.wait_for_timeout(1200)
        await pg.screenshot(path="shots/list.png")
        await pg.locator(".card").first.screenshot(path="shots/card.png")
        # content view
        await pg.goto(U + "/?open=1&dtab=content"); await pg.wait_for_timeout(2500)
        await pg.locator(".detail").first.screenshot(path="shots/content_full.png")
        await pg.locator(".gal").first.screenshot(path="shots/gallery.png")
        await pg.click(".cv .btn"); await pg.wait_for_timeout(600)
        await pg.locator(".raw-gal").first.screenshot(path="shots/raw.png")
        await pg.locator(".cv .two").first.screenshot(path="shots/amen_desc.png")
        # same hotel
        await pg.goto(U + "/?open=1&dtab=same"); await pg.wait_for_timeout(1200)
        await pg.locator(".dbody").first.screenshot(path="shots/same.png")
        # rooms + waterfall
        await pg.goto(U + "/?open=1&dtab=rooms&sel=2"); await pg.wait_for_timeout(1200)
        await pg.locator(".room").first.screenshot(path="shots/room_wf.png")
        await pg.locator(".waterfall").first.screenshot(path="shots/waterfall.png")
        # sightseeing ranked
        await pg.goto(U + "/?view=ss"); await pg.wait_for_timeout(1200)
        await pg.locator(".panel").nth(1).screenshot(path="shots/ss_ranked.png")
        await pg.locator(".panel").nth(0).screenshot(path="shots/ss_cmp.png")
        await pg.click("[data-s=matrix]"); await pg.wait_for_timeout(600)
        await pg.locator("section.panel").first.screenshot(path="shots/ss_matrix.png")
        # review, ledger, evidence
        await pg.goto(U + "/?view=review"); await pg.wait_for_timeout(1200)
        await pg.screenshot(path="shots/review.png")
        await pg.goto(U + "/?view=ledger"); await pg.wait_for_timeout(1200)
        await pg.screenshot(path="shots/ledger.png")
        await pg.goto(U + "/?view=assume"); await pg.wait_for_timeout(1200)
        await pg.screenshot(path="shots/assume.png")
        await pg.goto(U + "/?view=evidence"); await pg.wait_for_timeout(1200)
        await pg.screenshot(path="shots/evidence.png", full_page=True)
        # phone
        ph = await page(390, 844, 3)
        await ph.goto(U + "/?open=1&dtab=content"); await ph.wait_for_timeout(2500)
        await ph.evaluate("document.querySelector('.gal').scrollIntoView({block:'start'}); window.scrollBy(0,-120)"); await ph.wait_for_timeout(400)
        await ph.screenshot(path="shots/phone_content.png")
        await ph.goto(U + "/"); await ph.wait_for_timeout(1200)
        await ph.screenshot(path="shots/phone_list.png")
        await b.close()
asyncio.run(main())
