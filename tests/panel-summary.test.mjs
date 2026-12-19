// Проверка арифметики демонстрации на НАСТОЯЩЕЙ функции summarizeGuests из priglasitelnuiadmin/lib/guests.ts.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import ts from "typescript";
const repo = process.env.PANEL_REPO || path.resolve(import.meta.dirname, "../../priglasitelnuiadmin");
async function load() {
  const out = fs.mkdtempSync("/tmp/panel-lib-");
  for (const f of ["guests", "languages"]) {
    const src = fs.readFileSync(path.join(repo, "lib", f + ".ts"), "utf8");
    let js = ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText;
    js = js.replace(/from "\.\/(languages)"/g, 'from "./$1.mjs"').replace(/import .* from "\.\/(admin-i18n|guest-greetings)";?/g, "");
    fs.writeFileSync(path.join(out, f + ".mjs"), js);
  }
  return import(path.join(out, "guests.mjs"));
}
const read = (s) => JSON.parse(fs.readFileSync(new URL(`../fixtures/panel-state-${s}.json`, import.meta.url)));
test("state A: 45 yes, 7 no, 52 replies, 117 people; Aigul pending", async () => {
  const { summarizeGuests } = await load(); const A = read("A"); const s = summarizeGuests(A);
  assert.deepEqual({ yes: s.yes, no: s.no, replies: s.replies, people: s.people }, { yes: 45, no: 7, replies: 52, people: 117 });
  const aigul = A.filter((g) => g.name === "Айгүл эже"); assert.equal(aigul.length, 1); assert.equal(aigul[0].status, null);
});
test("state B: +1 reply, +3 people, invitations unchanged", async () => {
  const { summarizeGuests } = await load(); const a = summarizeGuests(read("A")); const b = summarizeGuests(read("B"));
  assert.deepEqual({ yes: b.yes, no: b.no, replies: b.replies, people: b.people }, { yes: 46, no: 7, replies: 53, people: 120 });
  assert.equal(b.total, a.total); assert.equal(b.replies - a.replies, 1); assert.equal(b.people - a.people, 3);
  const diff = read("B").filter((g, i) => JSON.stringify(g) !== JSON.stringify(read("A")[i])); assert.deepEqual(diff.map((g) => g.name), ["Айгүл эже"]);
});
test("pending personal links stay unanswered (silence is not a refusal)", async () => {
  const B = read("B"); assert.equal(B.filter((g) => g.status === null).length, 5);
});
