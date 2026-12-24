// Use the finished page the way people do: by keyboard only, and on a phone. Run: node src/test_use.mjs [folder for screenshots] [address of a published copy]
import { spawn } from "node:child_process"; import { mkdtempSync, writeFileSync } from "node:fs"; import { tmpdir } from "node:os"; import { join, resolve } from "node:path"; import { pathToFileURL } from "node:url";
const exe = "C:/Program Files/Google/Chrome/Application/chrome.exe", port = 9377, shots = process.argv[2];
const ch = spawn(exe, ["--headless=new", "--disable-gpu", `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "cf-"))}`, "about:blank"], { stdio: "ignore" });
const wait = (ms) => new Promise((r) => setTimeout(r, ms)); let tab;
for (let i = 0; i < 60 && !tab; i++) { await wait(200); tab = await fetch(`http://127.0.0.1:${port}/json`).then((r) => r.json()).then((l) => l.find((t) => t.type === "page")).catch(() => null); }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r)); let id = 0; const pend = {}, errs = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) pend[d.id](d.result ?? d); else if (d.method === "Runtime.exceptionThrown") errs.push(d.params.exceptionDetails.exception?.description); };
const send = (method, params = {}) => new Promise((r) => { pend[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
const js = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true }); if (r.exceptionDetails) throw Error(e + " " + r.exceptionDetails.exception?.description); return r.result.value; };
const KEYS = { Tab: 9, Enter: 13, " ": 32, ArrowDown: 40 };
const key = async (k) => { const p = { key: k, code: k === " " ? "Space" : k, windowsVirtualKeyCode: KEYS[k] }; await send("Input.dispatchKeyEvent", { type: "keyDown", ...p, ...(k === "Enter" ? { text: "\r" } : k === " " ? { text: " " } : {}) }); await send("Input.dispatchKeyEvent", { type: "keyUp", ...p }); };
const at = () => js("(()=>{const e=document.activeElement;return (e.id||'')+'|'+(e.closest('#list,#close,#found,#saved,#prof,#tray')?.id||'')+'|'+(e.getAttribute('aria-label')||e.textContent).trim().slice(0,60)})()");
let bad = 0; const ok = (t, c, x = "") => { console.log(c ? "ok" : "FAIL", t, c ? "" : x); if (!c) bad++; };
const shot = async (n) => { if (shots) writeFileSync(join(shots, n), Buffer.from((await send("Page.captureScreenshot")).data, "base64")); };
const size = (w, h, m) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: m });
const tabTo = async (t, max = 60) => { for (let i = 0; i < max; i++) { await key("Tab"); if ((await at()).includes(t)) return true; } return false; };
try {
  await send("Runtime.enable"); await send("Page.enable"); await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] }); await size(1280, 900, false);
  const url = process.argv[3] ?? pathToFileURL(resolve(import.meta.dirname, "../index.html")).href; await send("Page.navigate", { url }); let ms = 0; const t0 = Date.now(); while (Date.now() - t0 < 6000 && !(await js("document.querySelectorAll('#list [data-open]').length").catch(() => 0))) await wait(50); ms = Date.now() - t0;
  ok(`ready in ${ms} ms`, ms < 1500, ms);
  ok("reach the first question", await tabTo("st|")); await key("ArrowDown"); await wait(100); ok("arrow keys change the answer", (await js("st.value")) !== "OH", await js("st.value"));
  await js("st.value='NC';say.dispatchEvent(new Event('change'))");
  ok("reach the name box", await tabTo("pname")); await send("Input.insertText", { text: "Test" }); await key("Enter"); await wait(100);
  ok("Enter saves a profile, focus stays there", (await js("document.querySelectorAll('[data-p=open]').length")) === 1 && (await at()).includes("prof"), await at());
  ok("reach a details button", await tabTo("list|Details")); await key("Enter"); await wait(100); ok("details open, focus stays on it", (await at()).includes("list|Close"), await at());
  ok("focus ring shows", await js("parseFloat(getComputedStyle(document.activeElement).outlineWidth)>=2"));
  ok("reach add to list", await tabTo("list|Add")); const was = await at(); await key(" "); await wait(100); ok("added, focus stays on it", (await at()) === was && (await js("!tray.hidden")), await at());
  ok("reach add in the next row", await tabTo("list|Add")); await key("Enter"); await wait(100);
  let hidden = 0; for (let i = 0; i < 40; i++) { await key("Tab"); await wait(15); if (await js("(()=>{const e=document.activeElement,r=e.getBoundingClientRect(),t=tray.getBoundingClientRect();return !e.closest('#tray')&&e!==document.body&&(r.bottom>t.top+1||r.top<0)&&r.height<200})()")) hidden++; }
  ok("nothing focused hides behind the bottom bar", hidden === 0, hidden);
  await js("document.querySelector('#saved [data-save]').focus()"); await key("Enter"); await wait(100); ok("remove, focus stays in my list", (await at()).startsWith("saved|"), await at());
  await js("document.querySelector('[data-p=drop]').focus()"); await key("Enter"); await wait(100); ok("delete profile, focus stays there", (await at()).includes("prof"), await at());
  ok("every control has a name", (await js("[...document.querySelectorAll('button,a,select,input,summary')].filter(e=>!(e.getAttribute('aria-label')||e.textContent.trim()||e.labels?.length)).length")) === 0);
  for (const w of [320, 375, 768]) {
    await size(w, 800, w < 700); await wait(250); await js("near.value='Durham';say.dispatchEvent(new Event('change'))"); await js("if(!document.querySelector('#list [aria-expanded=true]'))document.querySelector('#list [data-open]').click()"); await wait(100);
    ok(`no sideways scrolling at ${w}`, (await js("document.documentElement.scrollWidth")) <= w, await js("document.documentElement.scrollWidth+' '+[...document.querySelectorAll('.cf *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1&&!e.closest('.cf-cmp')).slice(0,4).map(e=>e.tagName+'.'+e.className+'#'+e.id)"));
    ok(`buttons big enough to tap at ${w}`, (await js("Math.min(...[...document.querySelectorAll('.cf button,.cf select,.cf-btn')].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect().height))")) >= 32, await js("[...document.querySelectorAll('.cf button,.cf select,.cf-btn')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<32).map(e=>(e.id||e.textContent)+e.getBoundingClientRect().height).join()"));
  }
  await size(375, 800, true); await wait(200); await js("scrollTo(0,0)"); await shot("u1.png"); await js("scrollTo(0,document.querySelector('#list').getBoundingClientRect().top+scrollY-20)"); await wait(100); await shot("u2.png"); await js("scrollTo(0,saved.getBoundingClientRect().top+scrollY)"); await wait(100); await shot("u3.png"); await js("scrollTo(0,mail.getBoundingClientRect().top+scrollY-500)"); await wait(100); await shot("u4.png");
  ok("no script errors", errs.length === 0, errs.join("; "));
} finally { await send("Browser.close").catch(() => {}); ch.kill(); }
process.exit(bad ? 1 : 0);
