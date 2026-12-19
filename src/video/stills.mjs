// QA: по кадру из середины каждой сцены (+ доп. кадры) -> build/stills/
// node stills.mjs [frame ...]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";
const browserExecutable = fs.readFileSync("package.json", "utf8").match(/--browser-executable=(\S+)"/)[1];
const frames = process.argv.slice(2).map(Number);
const list = frames.length ? frames : [30, 105, 195, 270, 330, 442, 500, 565];
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public") });
const composition = await selectComposition({ serveUrl, id: "SakinahAd", browserExecutable });
fs.mkdirSync("../../build/stills", { recursive: true });
for (const frame of list) {
  const output = `../../build/stills/f${String(frame).padStart(3, "0")}.png`;
  await renderStill({ serveUrl, composition, frame, output, browserExecutable });
  console.log(output);
}
