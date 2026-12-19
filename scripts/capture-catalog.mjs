// Каталог Sakinah.day: файлы продакшн-деплоя sakinah-day.vercel.app (скачаны только для чтения в build/catalog_live)
// раздаются локально. 1) Проверка языка в чистом браузере для разных локалей. 2) Дубль ?lang=ky: шапка, карточки S1 и S2,
// касание «Буйрутма берүү» у S1. Переход в WhatsApp перехватывается (сеть к wa.me закрыта), href разбирается через searchParams.
import { chromium } from "playwright";
import fs from "node:fs";
import { spawn } from "node:child_process";
import { startCast } from "./cast.mjs";
const DPR = 2, W = 390, H = 844, PORT = 8093;
const dir = process.argv[2] || "build/capture/catalog";
fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
const srv = spawn("python3", ["-m", "http.server", String(PORT), "-d", "build/catalog_live"], { stdio: "ignore" });
await new Promise((r) => setTimeout(r, 900));
const ORIGIN = `http://localhost:${PORT}`;
const b = await chromium.launch({ args: [`--force-device-scale-factor=${DPR}`, "--hide-scrollbars"] });
const blocked = [];
async function isolate(ctx) {
  await ctx.route("**/*", (route) => {
    const u = new URL(route.request().url());
    if (u.origin === ORIGIN || u.host === "fonts.googleapis.com" || u.host === "fonts.gstatic.com") return route.continue();
    blocked.push(u.href); return route.abort();
  });
}
// 1) язык по умолчанию в чистом профиле
const langs = {};
for (const loc of ["ky-KG", "ru-RU", "en-US", "tr-TR"]) {
  const ctx = await b.newContext({ viewport: { width: W, height: H }, locale: loc, isMobile: true, hasTouch: true });
  await isolate(ctx); const p = await ctx.newPage(); await p.goto(ORIGIN + "/", { waitUntil: "load" });
  langs[loc] = await p.evaluate(() => document.documentElement.lang); await ctx.close();
}
// 2) основной дубль
const ctx = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR, isMobile: true, hasTouch: true, locale: "ky-KG", timezoneId: "Asia/Bishkek" });
await isolate(ctx);
const p = await ctx.newPage();
// Цена на карточке скрыта (реклама не называет цену — правило основного задания); остальной интерфейс без изменений.
await p.addInitScript(() => addEventListener("DOMContentLoaded", () => { const s = document.createElement("style"); s.textContent = ".card__price{visibility:hidden!important}"; document.head.append(s); }));
const popups = []; ctx.on("page", (pg) => { popups.push(pg.url()); pg.close().catch(() => {}); });
await p.goto(ORIGIN + "/?lang=ky", { waitUntil: "load" });
await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(2500);
const cards = await p.evaluate(() => [...document.querySelectorAll(".card")].map((c) => {
  const o = c.querySelector(".js-order"), v = c.querySelector(".js-view"); const u = new URL(o.href);
  return { title: c.querySelector(".card__title")?.textContent, names: c.querySelector(".card__names")?.textContent,
    order_label: o.textContent.trim(), view_label: v.textContent.trim(), view_href: v.href, href: o.href,
    host: u.host, path: u.pathname, text: u.searchParams.get("text") };
}));
const c = await startCast(p, dir, { maxWidth: W * DPR, maxHeight: H * DPR });
const wait = (ms) => p.waitForTimeout(ms);
const SLOW = 2;
async function glide(to, ms, label) {
  c.mark(label + ":start", { y: await p.evaluate(() => scrollY), slow: SLOW });
  await p.evaluate(([to, ms]) => new Promise((done) => { const from = scrollY, t0 = performance.now();
    const ease = (u) => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    (function step(now) { const u = Math.min(1, (now - t0) / ms); scrollTo(0, from + (to - from) * ease(u)); u < 1 ? requestAnimationFrame(step) : done(); })(t0); }), [to, ms * SLOW]);
  c.mark(label + ":end", { y: to });
}
const topOf = (sel, k = 0, off = 0) => p.evaluate(([sel, k, off]) => Math.round(document.querySelectorAll(sel)[k].getBoundingClientRect().top + scrollY - off), [sel, k, off]);
await wait(1800); c.mark("header");
await glide(await topOf(".card", 0, 70), 900, "to_s1"); await wait(1400); c.mark("s1_photo");
await glide(await topOf(".card", 1, 70), 1000, "to_s2"); await wait(1400); c.mark("s2_photo");
// назад к S1, к кнопкам
const btnY = await p.evaluate(() => { const r = document.querySelectorAll(".card")[0].querySelector(".js-order").getBoundingClientRect(); return Math.round(r.top + scrollY - innerHeight * 0.62); });
await glide(btnY, 1100, "to_s1_btn"); await wait(1500);
const ob = await p.locator(".card").first().locator(".js-order").boundingBox();
c.mark("tap_order", { x: ob.x + ob.width / 2, y: ob.y + ob.height / 2, w: ob.width, h: ob.height });
const vb = await p.locator(".card").first().locator(".js-view").boundingBox();
c.mark("view_btn", { x: vb.x + vb.width / 2, y: vb.y + vb.height / 2, w: vb.width, h: vb.height });
await p.touchscreen.tap(ob.x + ob.width / 2, ob.y + ob.height / 2);
await wait(1200);
await c.stop(); await b.close(); srv.kill();
const res = { source: "sakinah-day.vercel.app production deployment dpl_FiS6AdGxYqcjnSA7ujmd7cs7icVN (files via Vercel API, read-only)",
  default_lang_by_locale: langs, cards, popups_opened: popups, blocked_external: [...new Set(blocked)] };
fs.writeFileSync(`${dir}/catalog.json`, JSON.stringify(res, null, 1));
console.log(JSON.stringify({ langs, cards: cards.map((x) => ({ title: x.title, text: x.text, host: x.host, path: x.path, order: x.order_label, view: x.view_label })), popups }, null, 1));
