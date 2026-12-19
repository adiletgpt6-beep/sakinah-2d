// Вымышленный той Азамата и Айданы. Две версии одного состояния (A — до ответа Айгүл эже, B — после).
// Меняется только запись Айгүл эже. Все имена вымышленные.
import fs from "node:fs";
const fam3 = ["Асановдор үй-бүлөсү","Токтогул байке","Жылдыз эже","Мамытовдор","Нурлан байке","Гүлнара эже","Эркин агай","Самаровдор","Бектур байке","Чынара эже",
  "Эсеновдор","Таалай байке","Айнура эже","Кубатовдор","Медер байке","Зарина эже","Сапаровдор","Алмаз байке","Динара эже","Осмоновдор",
  "Канат байке","Бермет эже","Жумабековдор","Мирлан байке","Назгүл эже","Абдыраевдер","Улан байке"];               // 27 × 3 = 81
const fam2 = ["Айжан","Эмил","Каныкей","Тилек","Бегимай","Нурсултан","Аида","Эрлан","Жаркын","Саида",
  "Мээрим","Азиз","Элнура","Данияр","Асел","Тимур","Перизат","Адилет"];                                                 // 18 × 2 = 36
const declined = [["Бакыт байке", "Иш сапарда болом"], ["Венера эже", ""], ["Руслан", "Ошол күнү Ошто болом"], ["Камила", ""], ["Арстан", ""], ["Нуриза", ""], ["Самат", ""]]; // 7
const pending = ["Айгүл эже", "Кайрат байке", "Салтанат эже", "Бакытбек", "Айпери", "Эрмек агай"];
const pad = (n) => String(n).padStart(2, "0");
let k = 0;
const at = () => { const i = k++; const d = 18 + (i % 10); const h = 9 + (i * 7) % 12; const m = (i * 13) % 60; return `2026-11-${pad(d)}T${pad(h)}:${pad(m)}:00+06:00`; };
const guests = [];
let id = 1; const gid = () => `demo-${String(id++).padStart(3, "0")}`;
fam3.forEach((name, i) => guests.push({ id: gid(), name, status: "yes", people: 3, answeredAt: at(), ...(i % 5 === 4 ? { publicReply: true } : {}) }));
fam2.forEach((name, i) => guests.push({ id: gid(), name, status: "yes", people: 2, answeredAt: at(), ...(i % 6 === 5 ? { publicReply: true } : {}) }));
declined.forEach(([name, note]) => guests.push({ id: gid(), name, status: "no", ...(note ? { note } : {}), answeredAt: at() }));
pending.forEach((name) => guests.push({ id: gid(), name, status: null, lang: "ky" }));
const A = guests;
const B = guests.map((g) => g.name === "Айгүл эже" ? { ...g, status: "yes", people: 3, note: "Бактылуу болгула!", answeredAt: "2026-11-28T19:42:00+06:00" } : g);
fs.writeFileSync(new URL("./panel-state-A.json", import.meta.url), JSON.stringify(A, null, 1));
fs.writeFileSync(new URL("./panel-state-B.json", import.meta.url), JSON.stringify(B, null, 1));
console.log("written", A.length);
