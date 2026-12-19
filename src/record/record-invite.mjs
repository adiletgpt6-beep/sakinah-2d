// Запись экрана приглашения S1 (мобильный вид 390x844, DPR 3) через CDP-скринкаст.
// Кадры с реальными таймштампами -> src/record/assemble.py собирает ровные 30 fps.
// Запуск: node src/record/record-invite.mjs [url] [outDir]
import { createRequire } from "node:module";
import fs from "node:fs";
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("/opt/node22/lib/node_modules/playwright")); }

const URL = process.argv[2] || "https://sakinah-s1.vercel.app/?lang=ky";
const dir = process.argv[3] || "build/rec";
const W = 390, H = 844, DPR = 3;
fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });

const b = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required", "--hide-scrollbars"] });
const ctx = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR, isMobile: true, hasTouch: true, locale: "ky-KG", timezoneId: "Asia/Bishkek" });
const p = await ctx.newPage();
// Демо-кнопки шаблона («Шаблондор», «Буйрутма берүү») в приглашениях клиентов не показываются — прячем.
await p.addInitScript(() => addEventListener("DOMContentLoaded", () => { const s = document.createElement("style"); s.textContent = ".demo-bar{display:none!important}"; document.head.append(s); }));
await p.goto(URL, { waitUntil: "load", timeout: 90000 });
await p.evaluate(() => document.fonts.ready);
// ждём, пока фоновое видео сможет играть
await p.waitForFunction(() => [...document.querySelectorAll("video")].every((v) => v.readyState >= 3), null, { timeout: 60000 }).catch(() => console.warn("video readyState wait timed out"));
await p.waitForTimeout(2500);

const cdp = await ctx.newCDPSession(p);
const frames = []; const marks = []; let n = 0;
cdp.on("Page.screencastFrame", (f) => {
  const name = `${String(n++).padStart(5, "0")}.jpg`;
  fs.writeFileSync(`${dir}/${name}`, Buffer.from(f.data, "base64"));
  frames.push({ name, t: f.metadata.timestamp });
  cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
});
const mark = (label) => marks.push({ label, t: Date.now() / 1000 });
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 95, maxWidth: W * DPR, maxHeight: H * DPR, everyNthFrame: 1 });

const wait = (ms) => p.waitForTimeout(ms);
async function glide(to, ms) {
  await p.evaluate(([to, ms]) => new Promise((done) => {
    const from = scrollY, t0 = performance.now();
    const ease = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
    (function step(now) { const u = Math.min(1, (now - t0) / ms); scrollTo(0, from + (to - from) * ease(u)); u < 1 ? requestAnimationFrame(step) : done(); })(t0);
  }), [to, ms]);
}
const yOf = (sel, frac) => p.locator(sel).first().evaluate((el, frac) => { const r = el.getBoundingClientRect(); return Math.round(scrollY + r.top + r.height / 2 - innerHeight * frac); }, frac);

mark("start"); await wait(1500);
mark("tap"); await p.getByRole("button", { name: "Чакыруу баракчасын ачыңыз" }).tap();
await wait(8000); mark("names");
await wait(1500);
mark("scroll1"); await glide(await yOf(".date-accent", 0.5), 3200); await wait(1200);
mark("scroll2"); await glide(await yOf("h3:has-text(\"АК САРАЙ\")", 0.42), 3600); await wait(1500);
mark("end");
await cdp.send("Page.stopScreencast"); await wait(300);
fs.writeFileSync(`${dir}/frames.json`, JSON.stringify({ frames, marks }, null, 1));
console.log("frames:", frames.length, "dur:", (frames.at(-1).t - frames[0].t).toFixed(2), "s");
await b.close();
