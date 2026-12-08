import assert from "node:assert/strict";
import { createServer } from "node:http";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const { chromium } = await import(process.env.SIDEBAR_PLAYWRIGHT_MODULE ?? "playwright-core");
const client = fileURLToPath(new URL("..", import.meta.url));
const { outputFiles } = await build({
  stdin: {
    contents: `import { createRoot } from "react-dom/client";
      import { BrowserRouter } from "react-router-dom";
      import { ToastProvider } from "@cbi/web-shared/components/Toast";
      import Account from "./src/pages/Account";
      createRoot(document.getElementById("root")).render(
        <BrowserRouter><ToastProvider><Account /></ToastProvider></BrowserRouter>
      );`,
    resolveDir: client,
    loader: "tsx",
  },
  bundle: true,
  write: false,
  jsx: "automatic",
  nodePaths: [join(client, "node_modules")],
  loader: { ".webp": "empty", ".svg": "empty", ".png": "empty", ".css": "empty" },
  plugins: [{ name: "storage-checkout-auth", setup(builder) {
    builder.onResolve({ filter: /^\.\.\/auth$/ }, () => ({ path: "auth", namespace: "fixture" }));
    builder.onLoad({ filter: /.*/, namespace: "fixture" }, () => ({ contents: `
      export const useAuth = () => ({
        session: { role: new URLSearchParams(location.search).get("role") ?? "org_admin" },
      });
      export const ROLE_LABELS = {};
    ` }));
  } }],
});

const server = createServer((request, response) => {
  if (request.url === "/fixture.js") {
    return response.writeHead(200, { "Content-Type": "text/javascript" }).end(outputFiles[0].contents);
  }
  if (request.url === "/test-gateway") return response.end("Test gateway");
  if (request.url.startsWith("/v1/")) return response.writeHead(404).end();
  response.writeHead(200, { "Content-Type": "text/html; charset=utf-8" })
    .end('<!doctype html><html dir="rtl"><meta name="viewport" content="width=device-width, initial-scale=1"><div id="root"></div><script src="/fixture.js"></script>');
});

await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
let browser;
try {
  browser = await chromium.launch({ executablePath: process.env.CHROME_BIN ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" });
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  const origin = `http://127.0.0.1:${server.address().port}`;
  let catalogRequests = 0;
  let balanceUnavailable = true;
  await page.route("**/v1/billing/balance", route => balanceUnavailable
    ? route.fulfill({ status: 503, json: { error: { code: "internal", message: "موجودی در دسترس نیست" } } })
    : route.fulfill({ json: { toman: 0, minutes: 0, purchased_seconds: 0, expiring_seconds: 0, price_per_minute_toman: 10 } }));
  await page.route("**/v1/billing/packages", route => route.fulfill({ json: [] }));
  await page.route("**/v1/billing/storage/plans", route => {
    catalogRequests += 1;
    if (catalogRequests === 1) {
      return route.fulfill({ status: 503, json: { error: { code: "internal", message: "فهرست در دسترس نیست" } } });
    }
    return route.fulfill({ json: catalogRequests === 2 ? [{
      id: "storage-version", name: "فضای آزمایشی", capacity_gib: 20, term_days: 30,
      price_toman: 10000, retention_days: null,
    }] : [] });
  });
  await page.route("**/v1/billing/storage/orders", route => {
    const request = route.request();
    assert.equal(request.method(), "POST");
    assert.deepEqual(request.postDataJSON(), { version_id: "storage-version" });
    assert.ok(request.headers()["idempotency-key"]);
    return route.fulfill({ status: 201, json: { id: "storage-order", amount_toman: 10000 } });
  });
  await page.route("**/v1/billing/payment-methods?amount_toman=10000", route =>
    route.fulfill({ json: [{ code: "zarinpal", name: "زرین‌پال", available: true }] }));
  await page.route("**/v1/orders/storage-order/pay", route => {
    assert.deepEqual(route.request().postDataJSON(), { gateway: "zarinpal" });
    return route.fulfill({ json: { redirect: { method: "GET", url: `${origin}/test-gateway`, fields: {} } } });
  });

  await page.goto(`${origin}/account`);
  const section = page.getByRole("region", { name: "خرید فضای ذخیره‌سازی" });
  await page.getByRole("heading", { name: "اعتبار و اشتراک" }).waitFor();
  await section.getByRole("button", { name: "دریافت دوبارهٔ پلن‌ها" }).click();
  await section.getByText("فضای آزمایشی").waitFor();
  await section.getByRole("button", { name: "ساخت سفارش" }).click();
  await section.getByLabel("روش پرداخت").selectOption("zarinpal");
  await section.getByRole("button", { name: "پرداخت سفارش" }).click();
  await page.waitForURL("**/test-gateway");

  await page.goto(`${origin}/account`);
  await section.getByText("در حال حاضر پلنی برای این حساب عرضه نشده است.").waitFor();
  balanceUnavailable = false;
  await page.goto(`${origin}/account?role=viewer`);
  await page.getByRole("heading", { name: "اعتبار", exact: true }).waitFor();
  assert.equal(await section.count(), 0);
  assert.equal(catalogRequests, 3);
  console.log("PASS: storage checkout, catalog retry, payment redirect, empty catalog, and viewer access");
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
