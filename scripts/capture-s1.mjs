// Запись настоящего пути гостя S1 (локальная сборка adiletgpt6-beep/s1) одним непрерывным дублем.
// Сеть изолирована (scripts/s1-net.mjs). Отметки действий сохраняются в frames.json для монтажа.
import { chromium } from "playwright";
import fs from "node:fs";
import { isolate, personalUrl, fx } from "./s1-net.mjs";
import { startCast } from "./cast.mjs";
const DPR = 2, W = 390, H = 844;
const dir = process.argv[2] || "build/capture/s1";
fs.rmSync(dir, { recursive: true, force: true });
const b = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", `--force-device-scale-factor=${DPR}`, "--hide-scrollbars"] });
const ctx = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR, isMobile: true, hasTouch: true, locale: "ky-KG", timezoneId: "Asia/Bishkek" });
const log = []; await isolate(ctx, log);
const p = await ctx.newPage();
await p.clock.setFixedTime(new Date(fx.fixedTime));
// Только демо-кнопки шаблона («Шаблондор», «Буйрутма берүү»): на клиентских копиях их нет (OrderButton.isTemplateDemo).
await p.addInitScript(() => addEventListener("DOMContentLoaded", () => { const s = document.createElement("style"); s.textContent = ".demo-bar{display:none!important}"; document.head.append(s); }));
await p.goto(personalUrl("http://localhost:3101/"), { waitUntil: "load" });
await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(3500);
const c = await startCast(p, dir, { maxWidth: W * DPR, maxHeight: H * DPR });
const wait = (ms) => p.waitForTimeout(ms);
async function tap(locator, label) {
  const bb = await locator.boundingBox(); const x = bb.x + bb.width / 2, y = bb.y + bb.height / 2;
  c.mark(label, { x, y, w: bb.width, h: bb.height }); await p.touchscreen.tap(x, y);
}
async function glide(targetY, ms, label) {
  c.mark(label + ":start", { y: await p.evaluate(() => scrollY), slow: SLOW });
  ms *= SLOW;
  await p.evaluate(([to, ms]) => new Promise((done) => { const from = scrollY, t0 = performance.now();
    const ease = (u) => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    (function step(now) { const u = Math.min(1, (now - t0) / ms); scrollTo(0, from + (to - from) * ease(u)); u < 1 ? requestAnimationFrame(step) : done(); })(t0); }), [targetY, ms]);
  c.mark(label + ":end", { y: targetY });
}
const centerOf = async (locator, frac = .5) => { const y = await locator.evaluate((el, frac) => { const r = el.getBoundingClientRect();
  return Math.round(scrollY + r.top + r.height / 2 - innerHeight * frac); }, frac); return y; };
// Прокрутка пишется в SLOW раз медленнее и сжимается обратно в монтаже (scripts/resample24.py) — итоговая скорость естественная.
const SLOW = 2;
await wait(2600); c.mark("closed");
await tap(p.getByRole("button", { name: "Чакыруу баракчасын ачыңыз" }), "tap_seal");
await wait(8200); c.mark("names");
await wait(2400);
await glide(await centerOf(p.locator(".date-accent"), .56), 1500, "to_date"); await wait(2600); c.mark("date_hold_end");
await glide(await centerOf(p.locator("h3", { hasText: "Ак Сарай" }), .42), 1700, "to_venue"); await wait(1400);
await tap(p.locator('a[href*="2gis"]').first(), "tap_map"); await wait(1600);
const rsvpTop = await p.evaluate(() => Math.round(document.getElementById("rsvp").getBoundingClientRect().top + scrollY));
await glide(rsvpTop - 10, 1600, "to_rsvp"); await wait(1200);
await tap(p.getByRole("radio", { name: "Ооба, келем" }), "tap_yes"); await wait(1100);
await tap(p.getByRole("button", { name: "Көбөйтүү" }), "plus_1"); await wait(650);
await tap(p.getByRole("button", { name: "Көбөйтүү" }), "plus_2"); await wait(1100);
await glide(await p.evaluate(() => scrollY) + 170, 700, "to_note"); await wait(400);
await tap(p.locator("#rsvp-note"), "tap_note"); await wait(300);
c.mark("type_start"); await p.keyboard.type(fx.reply.note, { delay: 85 }); c.mark("type_end"); await wait(700);
await tap(p.getByRole("button", { name: "Жөнөтүү" }), "tap_submit"); await wait(300);
await p.getByRole("status").filter({ hasText: "Рахмат" }).waitFor(); c.mark("confirmed"); await wait(3500);
await c.stop(); await b.close();
const reply = log.find((e) => e.event === "reply");
fs.writeFileSync(`${dir}/network.json`, JSON.stringify(log, null, 1));
console.log("reply sent to local stub only:", JSON.stringify(reply));
if (!reply || reply.people !== 3 || reply.attend !== "yes") process.exit(1);
