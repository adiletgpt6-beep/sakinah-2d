// Сетевой изолятор для S1: все обращения к рабочей админке перехватываются в браузере.
// Формат ответов совпадает с src/lib/invitation-replies.ts (GET приглашения, POST ответа → 204).
import fs from "node:fs";
export const fx = JSON.parse(fs.readFileSync(new URL("../fixtures/s1-guest.json", import.meta.url)));
export async function isolate(context, log = []) {
  const state = { reply: null };
  await context.route("**/*", async (route) => {
    const req = route.request(); const url = new URL(req.url());
    if (url.hostname === "localhost" || url.hostname === "127.0.0.1") return route.continue();
    if (url.hostname === "priglasitelnuiadmin.vercel.app" && url.pathname === "/api/invitation") {
      if (req.method() === "POST") {
        const body = JSON.parse(req.postData() || "{}"); log.push(body);
        if (body.event === "reply") state.reply = { attend: body.attend, people: body.people ?? 1, note: body.note };
        return route.fulfill({ status: 204, body: "" });
      }
      if (url.searchParams.get("invitation")) {
        return route.fulfill({ status: 200, contentType: "application/json",
          body: JSON.stringify({ name: fx.guestName, reply: state.reply }) });
      }
      return route.fulfill({ status: 200, contentType: "application/json",
        body: JSON.stringify({ languages: ["ky", "ru", "kk", "uz", "tr", "en"], invitationText: {} }) });
    }
    log.push({ blocked: url.origin });
    return route.abort();
  });
  return state;
}
export function personalUrl(base) {
  const u = new URL(base);
  u.searchParams.set("guest", fx.guestName); u.searchParams.set("invitation", fx.invitationId); u.searchParams.set("lang", fx.lang);
  return u.href;
}
