import { chromium } from "playwright";
import { isolate, personalUrl, fx } from "./s1-net.mjs";
const out = process.argv[2];
const b = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "ky-KG", timezoneId: "Asia/Bishkek" });
const log = []; await isolate(ctx, log);
const p = await ctx.newPage();
await p.clock.setFixedTime(new Date(fx.fixedTime));
await p.addInitScript(() => { addEventListener("DOMContentLoaded", () => { const s = document.createElement("style"); s.textContent = ".demo-bar{display:none!important}"; document.head.append(s); }); });
await p.goto(personalUrl("http://localhost:3101/"), { waitUntil: "load" });
await p.waitForTimeout(2500);
const seal = p.getByRole("button", { name: "Чакыруу баракчасын ачыңыз" });
console.log("seal box", await seal.boundingBox());
await seal.tap();
for (const t of [1, 3, 5, 7, 9]) { await p.waitForTimeout(t === 1 ? 1000 : 2000); await p.screenshot({ path: `${out}/02-open-${t}s.png` }); }
const H = await p.evaluate(() => document.documentElement.scrollHeight); console.log("scrollHeight", H);
const secs = await p.evaluate(() => [...document.querySelectorAll("section,[data-scene]")].map((s) => ({ id: s.id, scene: s.dataset.scene, top: Math.round(s.getBoundingClientRect().top + scrollY), h: Math.round(s.offsetHeight) })));
console.log(JSON.stringify(secs));
let i = 0;
for (let y = 0; y < H; y += 700) { await p.evaluate((y) => scrollTo(0, y), y); await p.waitForTimeout(1200); await p.screenshot({ path: `${out}/03-scroll-${String(i++).padStart(2, "0")}.png` }); }
await b.close(); console.log(JSON.stringify(log));
