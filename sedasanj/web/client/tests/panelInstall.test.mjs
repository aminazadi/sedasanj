import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";

const read = path => readFileSync(new URL(path, import.meta.url));
const js = ts.transpile(read("../src/lib/panelInstall.ts").toString(), {
  module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022,
});
const { createPanelInstall, isAppleMobile } = await import("data:text/javascript," + encodeURIComponent(js));

function setup() {
  const display = new EventTarget();
  const browser = Object.assign(new EventTarget(), { navigator: {}, matchMedia: () => display });
  return { display, browser, panel: createPanelInstall(browser) };
}

test("installation is user initiated, single-use and hidden after installation", async () => {
  const { browser, panel } = setup();
  let calls = 0;
  const event = Object.assign(new Event("beforeinstallprompt", { cancelable: true }), {
    prompt: async () => calls++, userChoice: Promise.resolve({ outcome: "dismissed" }),
  });
  browser.dispatchEvent(event);
  assert.ok(event.defaultPrevented);
  assert.equal(panel.snapshot(), "ready");
  assert.equal(calls, 0);
  assert.equal(await panel.install(), "dismissed");
  assert.equal(await panel.install(), "manual");
  assert.equal(calls, 1);
  browser.dispatchEvent(new Event("appinstalled"));
  assert.equal(panel.snapshot(), "hidden");
});

test("rejected prompt falls back to manual help", async () => {
  const { browser, panel } = setup();
  browser.dispatchEvent(Object.assign(new Event("beforeinstallprompt"), {
    prompt: async () => { throw new Error(); },
  }));
  assert.equal(await panel.install(), "panel_install_failed");
  assert.equal(panel.snapshot(), "manual");
});

test("standalone and iPad desktop browsing", () => {
  const { display, browser, panel } = setup();
  display.matches = true;
  assert.equal(panel.snapshot(), "hidden");
  display.matches = false;
  browser.navigator.standalone = true;
  assert.equal(panel.snapshot(), "hidden");
  assert.ok(isAppleMobile({ platform: "MacIntel", maxTouchPoints: 5 }));
  assert.ok(isAppleMobile({ userAgent: "iPhone" }));
  assert.equal(isAppleMobile({ platform: "MacIntel", maxTouchPoints: 0 }), false);
});

test("manifest launches login with standalone display and correctly sized icons", () => {
  const manifest = JSON.parse(read("../public/panel.webmanifest"));
  assert.equal(manifest.start_url, "/login");
  assert.equal(manifest.display, "standalone");
  for (const size of [180, 192, 512]) {
    const icon = read(`../public/panel-${size}.png`);
    assert.equal(icon.readUInt32BE(16), size);
    assert.equal(icon.readUInt32BE(20), size);
    if (size !== 180) assert.ok(manifest.icons.some(i => i.src === `/panel-${size}.png` && i.sizes === `${size}x${size}`));
  }
});
