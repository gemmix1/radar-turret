// Rendert eine HTML-Datei mit SVG-Seiten (A4 quer) zu PDF und PNG je Seite.
// Aufruf: node render.js out/name.html   →  out/name.pdf, out/name-1.png …
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const datei = path.resolve(process.argv[2]);
  const basis = datei.replace(/\.html$/, "");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1123, height: 794 }, deviceScaleFactor: 1 });
  await p.goto("file://" + datei);
  await p.pdf({ path: basis + ".pdf", width: "297mm", height: "210mm", printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  const n = await p.locator("body > svg").count();
  for (let i = 0; i < n; i++) await p.locator("body > svg").nth(i).screenshot({ path: `${basis}-${i + 1}.png` });
  console.log("ok", path.relative(process.cwd(), datei), n, "Seiten");
  await b.close();
})();
