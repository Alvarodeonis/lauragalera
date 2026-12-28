// Genera las portadas 1200x630 de las noticias (JPEG) con el dato clave de cada una.
// Recibe por stdin una lista JSON de {out, tag, figure, label, scope, section}.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const page = it => `<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  *{margin:0;padding:0;box-sizing:border-box}
  body{width:1200px;height:630px;overflow:hidden;background:#0b1a2b;color:#fff;font-family:Inter,system-ui,sans-serif;position:relative}
  .grid{position:absolute;inset:0;background-image:linear-gradient(rgba(201,164,92,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(201,164,92,.07) 1px,transparent 1px);background-size:60px 60px}
  .glow{position:absolute;right:-180px;top:-180px;width:640px;height:640px;border-radius:50%;background:radial-gradient(circle,rgba(201,164,92,.28),rgba(201,164,92,0) 65%)}
  .arc{position:absolute;right:70px;bottom:-260px;width:620px;height:620px;border:1px solid rgba(201,164,92,.35);border-radius:50%}
  .arc.b{right:150px;bottom:-200px;width:460px;height:460px;border-color:rgba(201,164,92,.2)}
  .in{position:absolute;inset:64px 72px;display:flex;flex-direction:column}
  .tag{font-size:17px;font-weight:600;letter-spacing:.22em;text-transform:uppercase;color:#c9a45c;display:flex;align-items:center;gap:16px}
  .tag:before{content:"";width:40px;height:1px;background:currentColor}
  .fig{font-family:"Cormorant Garamond",Georgia,serif;font-weight:500;font-size:190px;line-height:1;margin-top:auto;letter-spacing:-.01em}
  .lab{font-size:30px;line-height:1.35;color:rgba(255,255,255,.82);max-width:900px;margin-top:22px}
  .foot{margin-top:auto;padding-top:34px;display:flex;justify-content:space-between;font-size:16px;letter-spacing:.14em;text-transform:uppercase;color:rgba(255,255,255,.55)}
  .foot b{font-family:"Cormorant Garamond",Georgia,serif;font-size:26px;letter-spacing:0;text-transform:none;color:#fff;font-weight:600}
</style></head><body>
<div class="grid"></div><div class="glow"></div><div class="arc"></div><div class="arc b"></div>
<div class="in">
  <div class="tag">${esc(it.tag)} · ${esc(it.scope)}</div>
  <div class="fig">${esc(it.figure)}</div>
  <div class="lab">${esc(it.label)}</div>
  <div class="foot"><b>Laura Galera San Miguel</b><span>${esc(it.section)}</span></div>
</div></body></html>`;

(async () => {
  const items = JSON.parse(fs.readFileSync(0, "utf8"));
  const browser = await chromium.launch();
  const p = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  for (const it of items) {
    await p.setContent(page(it), { waitUntil: "networkidle" }).catch(() => {});
    await p.evaluate(() => document.fonts.ready);
    fs.mkdirSync(path.dirname(it.out), { recursive: true });
    await p.screenshot({ path: it.out, type: "jpeg", quality: 82 });
    console.log("portada:", it.out);
  }
  await browser.close();
})();
