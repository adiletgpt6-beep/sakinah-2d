// Запись настоящей клиентской панели (локальная сборка adiletgpt6-beep/priglasitelnuiadmin, режим /preview).
// Состояние A → B: в localStorage кладётся та же запись с ответом Айгүл эже, затем — настоящая кнопка «Жаңыртуу».
import { chromium } from "playwright";
import fs from "node:fs";
import { panelContext, PANEL, KEY, state } from "./panel-net.mjs";
import { startCast } from "./cast.mjs";
const DPR = 2, W = 390, H = 844;
const dir = process.argv[2] || "build/capture/panel";
fs.rmSync(dir, { recursive: true, force: true });
const b = await chromium.launch({ args: [`--force-device-scale-factor=${DPR}`, "--hide-scrollbars"] });
const ctx = await panelContext(b, { dpr: DPR, w: W, h: H }); const p = await ctx.newPage();
await p.clock.setFixedTime(new Date("2026-11-28T19:44:00+06:00"));
await p.addInitScript(([k, v]) => { if (!sessionStorage.getItem("seeded")) { localStorage.setItem(k, v); sessionStorage.setItem("seeded", "1"); } }, [KEY, state("A")]);
await p.goto(`${PANEL}/preview?site=s1`, { waitUntil: "networkidle" }); await p.evaluate(() => document.fonts.ready);
await p.getByRole("tab", { name: /Жооптор/ }).click(); await p.waitForTimeout(1200);
const c = await startCast(p, dir, { maxWidth: W * DPR, maxHeight: H * DPR });
const wait = (ms) => p.waitForTimeout(ms);
async function tap(locator, label) { const bb = await locator.boundingBox(); const x = bb.x + bb.width / 2, y = bb.y + bb.height / 2;
  c.mark(label, { x, y, w: bb.width, h: bb.height }); await p.touchscreen.tap(x, y); }
await wait(2500); c.mark("state_A");
await p.evaluate(([k, v]) => localStorage.setItem(k, v), [KEY, state("B")]);
await tap(p.getByRole("button", { name: "Жаңыртуу" }), "tap_refresh"); await wait(300); c.mark("state_B"); await wait(4200);
await tap(p.getByRole("searchbox"), "tap_search"); await wait(400);
c.mark("type_search"); await p.keyboard.type("Бакыт", { delay: 110 }); await wait(400); c.mark("search_done"); await wait(3600);
await p.evaluate(() => document.activeElement.blur()); await wait(300);
await tap(p.getByRole("tab", { name: /Чакыруулар/ }), "tap_inv_tab"); await wait(1300); c.mark("inv_tab");
await tap(p.getByPlaceholder("Коноктун же үй-бүлөнүн аты"), "tap_name"); await wait(300);
c.mark("type_name"); await p.keyboard.type("Нургүл эже", { delay: 110 }); await wait(500);
await p.evaluate(() => document.activeElement.blur());
await tap(p.getByRole("button", { name: "Чакыруу түзүү" }), "tap_create"); await wait(400); c.mark("created"); await wait(1600);
const listY = await p.locator("ul.card-list").evaluate((el) => Math.round(el.getBoundingClientRect().top + scrollY - 150));
c.mark("to_list:start", { slow: 1 });
await p.evaluate((to) => new Promise((done) => { const from = scrollY, t0 = performance.now(), ms = 1100; const e = (u) => u < .5 ? 4*u*u*u : 1 - Math.pow(-2*u+2, 3)/2;
  (function s(n) { const u = Math.min(1, (n - t0) / ms); scrollTo(0, from + (to - from) * e(u)); u < 1 ? requestAnimationFrame(s) : done(); })(t0); }), listY);
c.mark("to_list:end"); await wait(3200);
await c.stop(); await b.close();
