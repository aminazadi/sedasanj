import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdtemp, readFile, readdir, rm } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

let scorePending = true;
const client = fileURLToPath(new URL("..", import.meta.url));
const { outputFiles } = await build({
  stdin: {
    contents: `import { createRoot } from "react-dom/client";
      import { BrowserRouter, useLocation } from "react-router-dom";
      import { ToastProvider } from "@cbi/web-shared/components/Toast";
      import Calls from "./src/pages/Calls";
      import { tokens } from "./src/api";
      tokens.save({ access_token: "fixture" });
      function App() {
        const { pathname } = useLocation();
        return <main className="px-8 py-8" dir="rtl"><Calls voicemailOnly={pathname === "/voicemails"} /></main>;
      }
      createRoot(document.getElementById("root")).render(<BrowserRouter><ToastProvider><App /></ToastProvider></BrowserRouter>);`,
    resolveDir: client, loader: "tsx",
  },
  bundle: true, write: false, jsx: "automatic", nodePaths: [join(client, "node_modules")],
  loader: { ".webp": "empty", ".svg": "text", ".css": "empty" },
  plugins: [{ name: "playlist-auth", setup(builder) {
    builder.onResolve({ filter: /^\.\.\/auth$/ }, () => ({ path: "auth", namespace: "fixture" }));
    builder.onLoad({ filter: /.*/, namespace: "fixture" }, () => ({ contents: `
      export const useAuth = () => ({ session: { role: "org_admin" } });
      export const isOrgAdmin = () => true;
      export const isOperator = () => false;
      export const ROLE_LABELS = { org_admin: "Admin" };
      export const CAN_HEAR_AUDIO = ["org_admin"];
      export const CAN_UPLOAD_CALLS = [];
    ` }));
  } }],
});
const assets = join(client, "dist/assets");
const css = await readFile(join(assets, (await readdir(assets)).find(name => /^index-.*\.css$/.test(name))));
const item = {
  id: "1", call_type: "answered", caller_name: "تماس آزمایشی", caller_number: "100",
  dialed_number: "200", started_at: "2026-12-06T12:00:00Z", updated_at: "2026-12-06T12:00:00Z",
  duration_ms: 1000, direction: "inbound", status: "analyzed", processing: false,
};
const voicemail = { ...item, id: "removed", call_type: "voicemail", caller_name: "پیام آزمایشی" };
const initial = Array.from({ length: 25 }, (_, index) => ({ ...item, id: String(index + 1) }));
initial[1] = { ...initial[1], status: "complete", sentiment: "neutral" };
initial[24].started_at = "2026-12-05T20:29:00Z";
const deleted = new Set();
const audio = Buffer.alloc(8044, 128);
audio.write("RIFF", 0);
audio.writeUInt32LE(audio.length - 8, 4);
audio.write("WAVEfmt ", 8);
audio.writeUInt32LE(16, 16);
audio.writeUInt16LE(1, 20);
audio.writeUInt16LE(1, 22);
audio.writeUInt32LE(8000, 24);
audio.writeUInt32LE(8000, 28);
audio.writeUInt16LE(1, 32);
audio.writeUInt16LE(8, 34);
audio.write("data", 36);
audio.writeUInt32LE(audio.length - 44, 40);

const server = createServer(async (req, res) => {
  const { pathname, searchParams } = new URL(req.url, "http://localhost");
  const send = (type, body) => res.writeHead(200, { "Content-Type": type }).end(body);
  const json = (body) => send("application/json", JSON.stringify(body));
  if (pathname === "/fixture.js") return send("text/javascript", outputFiles[0].contents);
  if (pathname === "/fixture.css") return send("text/css", css);
  if (pathname === "/v1/calls") {
    await delay(800);
    if (searchParams.has("cursor")) return json({ items: deleted.has(voicemail.id) ? [] : [voicemail], next_cursor: null });
    if (searchParams.get("status") === "voicemail") return json({ items: deleted.has(voicemail.id) ? [] : [voicemail], next_cursor: null });
    return json({ items: initial.filter(call => !deleted.has(call.id)), next_cursor: "more" });
  }
  if (req.method === "DELETE" && pathname.startsWith("/v1/calls/")) {
    deleted.add(pathname.split("/").at(-1));
    return res.writeHead(204).end();
  }
  if (pathname.endsWith("/operator-score")) {
    if (scorePending) {
      scorePending = false;
      await delay(1300);
      return json({ status: "running", total_score: null });
    }
    await delay(1300);
    return json({ status: "succeeded", total_score: 81, operator_label: "امتیاز آزمایشی" });
  }
  if (pathname.endsWith("/operator-coach")) {
    await delay(1300);
    return json(null);
  }
  if (pathname === "/v1/calls/removed/audio/session") {
    await delay(500);
    return res.writeHead(404, { "Content-Type": "application/json" })
      .end(JSON.stringify({ error: { code: "not_found", message: "audio file is missing" } }));
  }
  if (pathname.endsWith("/audio/session")) return res.writeHead(204).end();
  if (pathname.endsWith("/audio/content")) {
    await delay(900);
    return send("audio/wav", audio);
  }
  if (pathname.startsWith("/v1/calls/")) {
    await delay(600);
    const call = pathname.endsWith("/removed") ? voicemail : item;
    return json({ ...call, audio_available: true, insights: { summary: "خلاصهٔ آزمایشی" } });
  }
  return send("text/html; charset=utf-8", '<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1"><html dir="rtl"><link rel="stylesheet" href="/fixture.css"><div id="root"></div><script src="/fixture.js"></script>');
});

const profile = await mkdtemp(join(tmpdir(), "playlist-chrome-"));
let chrome;
let socket;
try {
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  const host = `http://127.0.0.1:${server.address().port}`;
  chrome = spawn(process.env.CHROME_BIN ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", [
    "--headless", "--remote-debugging-port=0", "--no-first-run", "--autoplay-policy=no-user-gesture-required",
    `--user-data-dir=${profile}`, "about:blank",
  ], { stdio: "ignore" });
  let port;
  for (let attempt = 0; attempt < 50 && !port; attempt++) {
    await delay(100);
    port = await readFile(join(profile, "DevToolsActivePort"), "utf8").then(file => file.split("\n")[0], () => null);
  }
  assert.ok(port, "Chrome must start with a debugging port");
  const [target] = await fetch(`http://127.0.0.1:${port}/json/list`).then(response => response.json());
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.onopen = resolve;
    socket.onerror = reject;
  });
  const commands = new Map();
  const browserErrors = [];
  let nextCommand = 0;
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    if (message.method === "Runtime.exceptionThrown") {
      const { exception, text } = message.params.exceptionDetails;
      browserErrors.push(exception?.description ?? text);
    }
    commands.get(message.id)?.(message);
    commands.delete(message.id);
  };
  function cdp(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++nextCommand;
      commands.set(id, response => response.error ? reject(response.error) : resolve(response.result));
      socket.send(JSON.stringify({ id, method, params }));
    });
  }
  async function evaluate(expression) {
    const result = await cdp("Runtime.evaluate", { expression, returnByValue: true });
    assert.ok(!result.exceptionDetails, JSON.stringify(result.exceptionDetails));
    return result.result.value;
  }
  async function until(expression, attempts = 100) {
    for (let attempt = 0; attempt < attempts; attempt++) {
      if (await evaluate(`Boolean(${expression})`)) return;
      await delay(50);
    }
    assert.fail([expression, ...browserErrors, await evaluate("document.body.innerText.slice(-1500)")].join("\n"));
  }

  await cdp("Runtime.enable");
  await cdp("Emulation.setDeviceMetricsOverride", { width: 1600, height: 1000, deviceScaleFactor: 1, mobile: false });
  await cdp("Page.navigate", { url: host + "/calls" });
  await until("document.querySelector('aside li .skeleton') && document.querySelectorAll('.call-metric-card').length >= 5");
  await until("document.querySelectorAll('aside li.playlist-status-row').length === 25 && document.querySelector('.call-metric-card .skeleton')");
  await until("document.body.innerText.includes('خلاصهٔ آزمایشی') && document.querySelector('section > .call-metric-card:last-child .skeleton')");
  await until("document.querySelector('audio') && document.querySelector('aside audio + div .skeleton') && !document.querySelector('aside summary[aria-label]')");
  const layout = await evaluate(`(() => {
    const shape = element => {
      const style = getComputedStyle(element);
      return { top: element.offsetTop, height: element.clientHeight, display: style.display, overflow: style.overflowY };
    };
    const aside = document.querySelector("aside");
    const list = aside.querySelector("ul");
    return { height: document.documentElement.scrollHeight, viewport: innerHeight, main: shape(document.querySelector("main")), grid: shape(aside.parentElement), inline: aside.parentElement.style.height, aside: shape(aside), list: shape(list) };
  })()`);
  assert.equal(layout.height, layout.viewport, JSON.stringify(layout));
  assert.ok(await evaluate(`(() => {
    const days = document.querySelectorAll('aside ul > li.sticky');
    const row = document.querySelectorAll('aside li.playlist-status-row')[1];
    return days.length === 2 && getComputedStyle(days[0]).position === 'sticky'
      && row.offsetHeight <= 76 && row.querySelector('[title="کامل"]') && row.innerText.includes('خنثی');
  })()`));
  assert.equal(await evaluate("getComputedStyle(document.querySelector('aside ul')).overscrollBehaviorY"), "contain");
  await evaluate("void (document.querySelector('aside ul').scrollTop = 100000)");
  await until("document.querySelector('aside li [role=status].assistant-conversation-processing + span[aria-hidden=true]')");
  assert.ok(await evaluate(`(() => {
    const indicator = document.querySelector("aside li .assistant-conversation-processing");
    return indicator.getBoundingClientRect().left >= indicator.nextElementSibling.getBoundingClientRect().right;
  })()`));
  await cdp("Input.dispatchMouseEvent", { type: "mouseWheel", x: 1400, y: 850, deltaX: 0, deltaY: 800 });
  await until("document.querySelectorAll('aside li.playlist-status-row').length === 26");
  assert.equal(await evaluate("scrollY"), 0);
  assert.equal(await evaluate("document.documentElement.scrollHeight"), 1000);
  await until("document.body.innerText.includes('امتیاز آزمایشی') && document.querySelector('aside summary[aria-label]')", 200);
  assert.equal(await evaluate("document.querySelector('audio').paused"), true);
  assert.equal(await evaluate("document.querySelector('audio').currentTime"), 0);
  assert.equal(await evaluate(`(() => {
    const row = document.querySelector("aside li.playlist-status-row");
    const play = row.querySelector("button[aria-label^=پخش]");
    const style = getComputedStyle(play);
    const details = row.querySelector("button[aria-label^=مشاهده]").getBoundingClientRect();
    return play.getBoundingClientRect().right <= row.querySelector('button[aria-current]').getBoundingClientRect().left
      && play.getBoundingClientRect().left >= details.right
      && style.backgroundColor === 'rgba(0, 0, 0, 0)' && style.borderWidth === '0px';
  })()`), true);
  await evaluate("document.querySelector('aside li.playlist-status-row button[aria-label^=پخش]').click()");
  await until("document.querySelector('audio')?.currentTime > 0");
  assert.equal(await evaluate("document.querySelector('[role=switch]').getAttribute('aria-checked')"), "false");
  await evaluate("document.querySelector('[role=switch]').click()");
  await until("localStorage.getItem('sedasanj.callsPlaylist.autoNext') === '1'");
  await cdp("Page.reload");
  await until("document.querySelector('[role=switch]')?.getAttribute('aria-checked') === 'true'");
  await until("document.querySelector('audio') && document.querySelector('aside summary[aria-label]')");
  assert.equal(await evaluate("document.querySelector('audio').paused"), true);
  await cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await cdp("Page.navigate", { url: host + "/voicemails" });
  await until("document.querySelector('aside button[aria-haspopup=dialog]')");
  const mobileLayout = await evaluate(`(() => {
    const aside = document.querySelector("aside");
    return { height: document.documentElement.scrollHeight, viewport: innerHeight, grid: aside.parentElement.style.height, list: aside.querySelector("ul").clientHeight };
  })()`);
  assert.equal(mobileLayout.height, mobileLayout.viewport, JSON.stringify(mobileLayout));
  assert.ok(Number.parseInt(mobileLayout.grid, 10) > 0 && mobileLayout.list > 256, JSON.stringify(mobileLayout));
  await evaluate("document.querySelector('aside button[aria-haspopup=dialog]').click()");
  await until("document.querySelector('dialog[open] .call-metric-card .skeleton')");
  assert.equal(await evaluate("document.querySelectorAll('dialog[open] .call-metric-card:not(.call-identity-card)').length"), 2);
  await until("document.querySelector('dialog[open]')?.innerText.includes('فایل صوتی از سرور صداسنج حذف شده است')");
  assert.equal(await evaluate("document.querySelector('dialog[open] audio')"), null);
  await evaluate("document.querySelector('dialog[open] button').click()");
  await until("!document.querySelector('dialog[open]')");
  await evaluate("document.querySelector('aside button[aria-label^=حذف]').click()");
  await until("document.body.innerText.includes('این عملیات قابل بازگشت نیست')");
  await evaluate("[...document.querySelectorAll('button')].find(button => button.textContent.trim() === 'حذف تماس').click()");
  await until("document.body.innerText.includes('موردی در فهرست پخش نیست')");
  assert.equal(await evaluate("document.querySelector('aside ul').nextElementSibling === null"), true);
  assert.equal(await evaluate("new URLSearchParams(location.search).has('call')"), false);
  console.log("PASS: playlist skeletons, audio preparation, pagination, isolated scrolling, autoplay preference, mobile voicemail");
} finally {
  socket?.close();
  chrome?.kill();
  server.closeAllConnections();
  await new Promise(resolve => server.close(resolve));
  await delay(200);
  await rm(profile, { recursive: true, force: true });
}
