// CDP-скринкаст с реальными таймштампами: кадры сохраняются как JPEG q=100, затем пересэмплируются в 24 fps.
import fs from "node:fs";
export async function startCast(page, dir, { maxWidth = 1170, maxHeight = 2532 } = {}) {
  fs.mkdirSync(dir, { recursive: true });
  const cdp = await page.context().newCDPSession(page);
  const frames = []; let n = 0; const marks = [];
  cdp.on("Page.screencastFrame", async (f) => {
    const name = `${String(n++).padStart(5, "0")}.jpg`;
    fs.writeFileSync(`${dir}/${name}`, Buffer.from(f.data, "base64"));
    frames.push({ name, t: f.metadata.timestamp });
    cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 100, maxWidth, maxHeight, everyNthFrame: 1 });
  return {
    mark: (label, data = {}) => marks.push({ label, t: Date.now() / 1000, ...data }),
    async stop() { marks.push({ label: "stop", t: Date.now() / 1000 }); await cdp.send("Page.stopScreencast"); await new Promise((r) => setTimeout(r, 300));
      fs.writeFileSync(`${dir}/frames.json`, JSON.stringify({ frames, marks }, null, 1)); return frames; },
  };
}
