// V3: полный проход гостя S1 (локальная сборка adiletgpt6-beep/s1) одним дублем в мобильной эмуляции.
// Портрет 390×844 CSS, DPR 3 (как iPhone 14), touch, мобильный UA → в S1 выбирается уровень видео «high».
// Это эмуляция в Chromium, а не запись с физического телефона.
// Прокрутка: «палец» (контакт → протяжка → отпускание → инерция) пишется в SLOW раз медленнее,
// после каждого шага ждём реального обновления видеокадра (requestVideoFrameCallback), монтаж восстанавливает скорость.
import { chromium } from "playwright";
import fs from "node:fs";
import { isolate, personalUrl, fx } from "./s1-net.mjs";
import { startCast } from "./cast.mjs";
const DPR = Number(process.env.DPR || 2), W = 390, H = 844, SLOW = 2.5;
const dir = process.argv[2] || "build/capture/s1v3";
fs.rmSync(dir, { recursive: true, force: true });
const UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36";
const b = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", `--force-device-scale-factor=${DPR}`, "--hide-scrollbars"] });
const ctx = await b.newContext({ viewport: { width: W, height: H }, screen: { width: W, height: H }, deviceScaleFactor: DPR, isMobile: true, hasTouch: true, userAgent: UA, locale: "ky-KG", timezoneId: "Asia/Bishkek" });
const log = []; await isolate(ctx, log);
const p = await ctx.newPage();
await p.clock.setFixedTime(new Date(fx.fixedTime));
// Эмуляция флагманского Android (8 ГБ, 8 ядер): S1 сам выбирает уровень «high» (detectTier), как на сильном телефоне.
await p.addInitScript(() => { Object.defineProperty(navigator, "deviceMemory", { get: () => 8 }); Object.defineProperty(navigator, "hardwareConcurrency", { get: () => 8 }); });
// Демо-кнопки шаблона скрыты: на клиентских приглашениях их нет (OrderButton.isTemplateDemo). Музыку S1 в ролик не берём.
await p.addInitScript(() => addEventListener("DOMContentLoaded", () => { const s = document.createElement("style"); s.textContent = ".demo-bar{display:none!important}"; document.head.append(s); }));
await p.goto(personalUrl("http://localhost:3101/"), { waitUntil: "load" });
await p.evaluate(() => document.fonts.ready);
await p.evaluate(() => Promise.race([Promise.all([...document.images].filter((i) => i.loading !== "lazy").map((i) => i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; }))), new Promise((r) => setTimeout(r, 8000))]));
await p.waitForTimeout(3500);
const env = await p.evaluate(() => ({ dpr: devicePixelRatio, iw: innerWidth, ih: innerHeight, vv: [visualViewport.width, visualViewport.height], sw: screen.width,
  tier: document.documentElement.dataset.tier, overflowX: document.documentElement.scrollWidth > innerWidth, ua: navigator.userAgent }));
console.log("env", JSON.stringify(env));
const c = await startCast(p, dir, { maxWidth: W * DPR, maxHeight: H * DPR });
const wait = (ms) => p.waitForTimeout(ms);
const frameSettled = () => p.evaluate(() => new Promise((r) => { const v = document.querySelector("video");
  if (!v || !v.requestVideoFrameCallback || v.paused && v.readyState < 2) return requestAnimationFrame(() => requestAnimationFrame(r));
  let done = false; v.requestVideoFrameCallback(() => { done = true; r(); }); setTimeout(() => !done && r(), 400); }));
async function tap(locator, label) {
  await locator.scrollIntoViewIfNeeded().catch(() => {});
  const bb = await locator.boundingBox(); const x = bb.x + bb.width / 2, y = bb.y + bb.height / 2;
  c.mark(label, { x, y, w: bb.width, h: bb.height, bx: bb.x, by: bb.y, scrollY: await p.evaluate(() => scrollY) }); await p.touchscreen.tap(x, y);
}
// свайп: 62% пути «под пальцем» (линейно с мягким стартом), затем инерция (ease-out) до цели
async function swipe(targetY, ms, label) {
  const from = await p.evaluate(() => scrollY);
  c.mark(label + ":start", { y: from, to: targetY, ms, slow: SLOW });
  await p.evaluate(([from, to, ms]) => new Promise((done) => { const t0 = performance.now();
    const ease = (u) => u < .45 ? 0.62 * (u / .45) ** 1.6 : 0.62 + 0.38 * (1 - (1 - (u - .45) / .55) ** 3);
    (function step(now) { const u = Math.min(1, (now - t0) / ms); scrollTo(0, from + (to - from) * ease(u)); u < 1 ? requestAnimationFrame(step) : done(); })(t0); }), [from, targetY, ms * SLOW]);
  await frameSettled();
  c.mark(label + ":end", { y: targetY, release: 0.45 });
}
const topOf = (sel, frac = 0) => p.evaluate(([sel, frac]) => { const el = document.querySelector(sel); const r = el.getBoundingClientRect();
  return Math.round(scrollY + r.top - innerHeight * frac); }, [sel, frac]);
const centerOf = (loc, frac = .5) => loc.evaluate((el, frac) => { const r = el.getBoundingClientRect(); return Math.round(scrollY + r.top + r.height / 2 - innerHeight * frac); }, frac);

await wait(3000); c.mark("closed");
await tap(p.getByRole("button", { name: "Чакыруу баракчасын ачыңыз" }), "tap_seal");
await wait(8600); c.mark("names");
await wait(1800);
// Секции по реальному порядку Invitation.tsx: NamesHero, InvitationText, Calendar, Program, Venue, Countdown, DressCode, Rsvp, Finale
const plan = [
  ["invite", () => topOf("[data-scene='invite']", 0.04)],
  ["date", () => centerOf(p.locator(".date-accent"), .5)],
  ["program", () => topOf("[data-scene='program']", 0.02)],
  ["program_end", async () => { const t = await topOf("[data-scene='program']", 0); const h = await p.locator("[data-scene='program']").evaluate((e) => e.getBoundingClientRect().height); return t + Math.max(0, h - 844); }],
  ["venue", () => centerOf(p.locator("h3", { hasText: "Ак Сарай" }), .42)],
  ["countdown", () => topOf("[data-scene='countdown']", 0.06)],
  ["dress", () => topOf("[data-scene='dress']", 0.04)],
  ["dress_end", async () => { const t = await topOf("[data-scene='dress']", 0); const h = await p.locator("[data-scene='dress']").evaluate((e) => e.getBoundingClientRect().height); return t + Math.max(0, h - 844); }],
];
for (const [id, fn] of plan) {
  const cur = await p.evaluate(() => scrollY); let to = await fn();
  if (to < cur + 60) { c.mark(`skip_${id}`, { cur, to }); continue; }
  const dist = to - cur;
  await swipe(to, Math.min(1900, 700 + dist * 0.9), `to_${id}`); await wait(id === "invite" || id === "date" || id === "venue" ? 1500 : 1000); c.mark(`${id}_hold`);
  if (id === "venue") { await tap(p.locator('a[href*="2gis"]').first(), "tap_map"); await wait(1400); }
}
const rsvpTop = await topOf("[data-scene='rsvp']", 0);
await swipe(rsvpTop - 10, 1500, "to_rsvp"); await wait(1000);
await tap(p.getByRole("radio", { name: "Ооба, келем" }), "tap_yes"); await wait(1000);
await tap(p.getByRole("button", { name: "Көбөйтүү" }), "plus_1"); await wait(600);
await tap(p.getByRole("button", { name: "Көбөйтүү" }), "plus_2"); await wait(1000);
await swipe(await p.evaluate(() => scrollY) + 170, 800, "to_note"); await wait(300);
await tap(p.locator("#rsvp-note"), "tap_note"); await wait(250);
c.mark("type_start"); await p.keyboard.type(fx.reply.note, { delay: 70 }); c.mark("type_end"); await wait(500);
await p.evaluate(() => document.activeElement?.blur()); await wait(400);
await tap(p.getByRole("button", { name: "Жөнөтүү" }), "tap_submit"); await wait(200);
await p.getByRole("status").filter({ hasText: "Рахмат" }).waitFor(); c.mark("confirmed"); await wait(3200);
const fin = await topOf("[data-scene='finale']", 0);
await swipe(fin + 40, 1800, "to_finale"); await wait(800); c.mark("finale_a");
const finH = await p.locator("[data-scene='finale']").evaluate((el) => el.getBoundingClientRect().height);
const cur2 = await p.evaluate(() => scrollY); const fe = fin + Math.max(0, finH - 844);
if (fe > cur2 + 60) await swipe(fe, 2000, "thru_finale"); await wait(2200); c.mark("finale_b");
await c.stop(); await b.close();
const reply = log.find((e) => e.event === "reply");
fs.writeFileSync(`${dir}/network.json`, JSON.stringify(log, null, 1));
fs.writeFileSync(`${dir}/env.json`, JSON.stringify(env, null, 1));
console.log("reply sent to local stub only:", JSON.stringify(reply));
if (!reply || reply.people !== 3 || reply.attend !== "yes") process.exit(1);
