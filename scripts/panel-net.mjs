// Панель организатора в режиме /preview: данные гостей — только из localStorage этого браузера (lib/guests.ts loadGuests).
// Внешние запросы блокируются. Ничего не уходит в рабочую БД.
import fs from "node:fs";
export const PANEL = "http://localhost:3102";
export const KEY = "wedding-studio.guests.preview.s1";
export const state = (s) => fs.readFileSync(new URL(`../fixtures/panel-state-${s}.json`, import.meta.url), "utf8");
export async function panelContext(browser, { dpr = 2, w = 390, h = 844 } = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dpr, isMobile: true, hasTouch: true, locale: "ky-KG", timezoneId: "Asia/Bishkek" });
  await ctx.addCookies([{ name: "admin_lang", value: "ky", url: PANEL }]);
  await ctx.route("**/*", (r) => { const u = new URL(r.request().url()); return u.hostname === "localhost" ? r.continue() : r.abort(); });
  return ctx;
}
