"""Record the TechBazaar demo video (muted) with Playwright.

Real browser recording of the actual running Django store: normal-size
arrow cursor (20x28) at brisk human speed, natural typing pace
(95-175ms/keystroke), feature captions, vibrant colours, NO audio.
Flow shows: home/categories -> Wearables -> smart watch + reviews ->
add to cart -> coupon WELCOME10 -> guest checkout blocked -> signup ->
checkout -> wrong phone error -> fix -> order confirmed.
Usage: .venv/bin/python demo/record_demo.py   (needs playwright + chromium)
"""
import asyncio
import math
import random
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8003"
OUT_DIR = Path("/tmp/tb-demo-rec")

INIT_JS = """
window.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('demo-cursor')) return;
  const c = document.createElement('div');
  c.id = 'demo-cursor';
  c.innerHTML = `<svg width="20" height="28" viewBox="0 0 20 28"><path d="M2 1 L2 22 L7.5 17.5 L10.5 25 L13.5 23.8 L10.6 16.4 L17 16.4 Z" fill="white" stroke="black" stroke-width="1.6"/></svg>`;
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:999999;pointer-events:none;filter:drop-shadow(1px 2px 2px rgba(0,0,0,.4))';
  document.body.appendChild(c);
  document.addEventListener('mousemove', e => {
    c.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`;
  }, true);
  document.addEventListener('mousedown', e => {
    const r = document.createElement('div');
    r.style.cssText = `position:fixed;left:${e.clientX-14}px;top:${e.clientY-14}px;width:28px;height:28px;border:3px solid #db2777;border-radius:50%;z-index:999998;pointer-events:none;transition:all .45s ease-out;opacity:1`;
    document.body.appendChild(r);
    requestAnimationFrame(() => { r.style.transform = 'scale(1.9)'; r.style.opacity = '0'; });
    setTimeout(() => r.remove(), 500);
  }, true);
});
"""

CARD_CSS = """
body{margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;
font-family:'Poppins','Segoe UI',system-ui,sans-serif;color:#fff;text-align:center;
background:linear-gradient(120deg,#4c1d95,#be185d 55%,#ea580c)}
h1{font-size:80px;margin:0 0 16px} h2{font-size:42px;margin:0 0 12px;font-weight:600}
p{font-size:29px;opacity:.95;margin:6px 0}
.pill{display:inline-block;background:rgba(255,255,255,.2);border:2px solid rgba(255,255,255,.6);
border-radius:999px;padding:8px 22px;margin:6px;font-size:24px;font-weight:700}
"""


class Demo:
    def __init__(self, page):
        self.page = page
        self.x, self.y = 960, 540

    async def caption(self, text):
        for _ in range(10):
            try:
                await self.page.evaluate("""(text) => {
                  let el = document.getElementById('demo-caption');
                  if (!el) {
                    el = document.createElement('div'); el.id = 'demo-caption';
                    el.style.cssText = 'position:fixed;left:50%;bottom:34px;transform:translateX(-50%);z-index:999997;' +
                      'background:linear-gradient(90deg,#7c3aed,#db2777);color:#fff;font:700 30px Poppins,Segoe UI,system-ui,sans-serif;' +
                      'padding:14px 34px;border-radius:999px;box-shadow:0 12px 32px rgba(0,0,0,.35);white-space:nowrap';
                    document.body.appendChild(el);
                  }
                  el.textContent = text;
                }""", text)
                return
            except Exception:
                await asyncio.sleep(0.4)

    async def move(self, x, y):
        dist = math.hypot(x - self.x, y - self.y)
        duration = min(0.7, max(0.2, dist / 3400))  # brisk normal speed
        steps = max(8, int(duration * 30))
        for i in range(1, steps + 1):
            t = i / steps
            ease = 1 - (1 - t) ** 3
            await self.page.mouse.move(self.x + (x - self.x) * ease,
                                       self.y + (y - self.y) * ease)
            await asyncio.sleep(duration / steps)
        self.x, self.y = x, y

    async def click(self, locator, pause=0.45):
        await locator.scroll_into_view_if_needed()
        await asyncio.sleep(0.22)
        box = await locator.bounding_box()
        await self.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        await asyncio.sleep(0.18)
        await self.page.mouse.click(self.x, self.y)
        await asyncio.sleep(pause)

    async def hover(self, locator, pause=0.55):
        await locator.scroll_into_view_if_needed()
        await asyncio.sleep(0.2)
        box = await locator.bounding_box()
        await self.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        await asyncio.sleep(pause)

    async def type_text(self, locator, text):
        await self.click(locator, pause=0.2)
        for ch in text:
            await self.page.keyboard.press(ch)
            await asyncio.sleep(random.uniform(0.095, 0.175))

    async def scroll(self, dy, duration=0.85):
        steps = 20
        for _ in range(steps):
            await self.page.mouse.wheel(0, dy / steps)
            await asyncio.sleep(duration / steps)


async def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen(
        [str(ROOT / ".venv/bin/python"), "manage.py", "runserver", "127.0.0.1:8003", "--noreload"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            time.sleep(0.3)
            try:
                urllib.request.urlopen(BASE, timeout=2)
                break
            except Exception:
                continue
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                record_video_dir=str(OUT_DIR),
                record_video_size={"width": 1920, "height": 1080})
            await context.add_init_script(INIT_JS)
            page = await context.new_page()
            d = Demo(page)
            await page.mouse.move(960, 540)

            # Title card
            await page.set_content(f"<style>{CARD_CSS}</style>"
                "<h1>TechBazaar E-Store</h1>"
                "<h2>Zohaib Bin Naseer</h2>"
                "<p>BSCS — Lahore Leads University, Main Campus</p>"
                "<div><span class='pill'>Python</span><span class='pill'>Django</span>"
                "<span class='pill'>Sale &amp; Offers</span><span class='pill'>Secure Login Checkout</span></div>")
            await asyncio.sleep(1.5)

            # Home + categories
            await page.goto(BASE)
            await page.wait_for_load_state("domcontentloaded")
            await d.caption("TechBazaar — Mega Sale home page")
            await asyncio.sleep(0.7)
            await d.scroll(760, duration=0.7)
            await d.caption("Shop by Category — 5 categories")
            await asyncio.sleep(0.6)
            for name in ["Wearables"]:
                await d.hover(page.locator(".catcard", has_text=name).first, pause=0.5)
            await d.click(page.locator(".catcard", has_text="Wearables").first, pause=0.4)
            await page.wait_for_load_state("domcontentloaded")

            # Category page -> smart watch
            await d.caption("Wearables category — real photos & prices")
            await asyncio.sleep(0.7)
            await d.click(page.locator(".card h3 a", has_text="Smart Watch").first, pause=0.4)
            await page.wait_for_load_state("domcontentloaded")

            # Product page + reviews
            await d.caption("Smart Watch — Rs 8,999 · 40% OFF · In Stock")
            await asyncio.sleep(0.8)
            await d.scroll(1250, duration=0.6)
            await d.caption("Customer reviews & ratings")
            await asyncio.sleep(0.8)
            await page.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
            await asyncio.sleep(0.6)
            await d.caption("Add to cart (guest can browse & add)")
            await d.click(page.get_by_role("button", name="Add to Cart").first, pause=0.4)
            await page.wait_for_load_state("domcontentloaded")

            # Cart + coupon
            await d.caption("Cart — apply coupon WELCOME10")
            await asyncio.sleep(0.5)
            await d.type_text(page.locator(".couponform input[name=code]"), "WELCOME10")
            await d.click(page.locator(".couponform button"), pause=0.4)
            await page.wait_for_load_state("domcontentloaded")
            await d.caption("Coupon applied — 10% OFF")
            await asyncio.sleep(0.9)

            # Guest checkout -> login required
            await d.caption("Checkout — login is required to buy")
            await d.click(page.get_by_role("link", name="Proceed to Checkout"), pause=0.4)
            await page.wait_for_load_state("domcontentloaded")
            await d.caption("Please login or create an account")
            await asyncio.sleep(0.8)
            await d.click(page.get_by_role("link", name="Create account"), pause=0.4)
            await page.wait_for_load_state("domcontentloaded")

            # Signup
            await d.caption("Create your free account")
            await d.type_text(page.locator("#id_username"), "zohaib.d")
            await d.type_text(page.locator("#id_email"), "zohaib@demo.pk")
            await d.type_text(page.locator("#id_password1"), "Demo123!")
            await d.type_text(page.locator("#id_password2"), "Demo123!")
            await d.click(page.get_by_role("button", name="Create Account"), pause=0.4)
            await page.wait_for_url("**/checkout/")
            await page.wait_for_load_state("domcontentloaded")

            # Checkout form with wrong phone first
            await d.caption("Checkout — Cash on Delivery")
            await asyncio.sleep(0.5)
            await d.type_text(page.locator("#id_full_name"), "Zohaib Bin Naseer")
            await d.type_text(page.locator("#id_phone"), "12345")
            await d.type_text(page.locator("#id_city"), "Lahore")
            await d.type_text(page.locator("#id_address"), "House 1, Model Town")
            await d.click(page.locator("button", has_text="Place Order"), pause=0.6)
            await d.caption("Wrong number — error shown, order not placed")
            await asyncio.sleep(1.0)
            # Fix phone
            phone = page.locator("#id_phone")
            await d.click(phone, pause=0.25)
            await page.keyboard.press("Control+a")
            for ch in "0300-1234567":
                await page.keyboard.press(ch)
                await asyncio.sleep(random.uniform(0.095, 0.175))
            await d.caption("Correct number — place the order")
            await d.click(page.locator("button", has_text="Place Order"), pause=0.4)
            await page.wait_for_load_state("domcontentloaded")
            await d.caption("Order confirmed!")
            await asyncio.sleep(1.2)

            # Final overview
            await page.set_content(f"<style>{CARD_CSS}</style>"
                "<h1>TechBazaar E-Store</h1>"
                "<p>Categories • Sale &amp; Offers • Wishlist • Reviews • Coupons</p>"
                "<p>Login-required checkout • Validation • Order tracking • SEO</p>"
                "<p><b>Python • Django • SQLite • HTML/CSS/JavaScript</b></p>"
                "<p>34 automated tests passing</p>"
                "<h2>Zohaib Bin Naseer — Lahore Leads University, Main Campus</h2>")
            await asyncio.sleep(1.9)

            await context.close()
            await browser.close()
        videos = sorted(OUT_DIR.glob("*.webm"), key=lambda p: p.stat().st_mtime)
        print("RECORDING:", videos[-1])
    finally:
        server.terminate()


if __name__ == "__main__":
    asyncio.run(main())
