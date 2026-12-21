import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");
const [seoSource, appSource, frameSource, pageSource, landingSource, demoSource, navSource] = await Promise.all([
  read("../src/seo/siteSeo.ts"),
  read("../src/App.tsx"),
  read("../src/components/PublicPageFrame.tsx"),
  read("../src/pages/JalaseNegar.tsx"),
  read("../src/pages/Landing.tsx"),
  read("../src/components/JalasePhoneDemo.tsx"),
  read("../src/components/PublicNavLinks.tsx"),
]);
const compiled = ts.transpileModule(seoSource, { compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 } }).outputText;
const seo = await import(`data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`);

test("the Jalase-Negar landing is a public route in both shells", () => {
  const matches = appSource.match(/path="\/jalase-negar"/g) ?? [];
  assert.equal(matches.length, 2);
  assert.match(appSource, /import JalaseNegar from "\.\/pages\/JalaseNegar"/);
});

test("the page is indexable and declares the app as a SoftwareApplication", () => {
  const route = seo.SEO_ROUTES.find((entry) => entry.path === "/jalase-negar");
  assert.ok(route, "route missing from SEO_ROUTES");
  assert.equal(route.index, true);
  assert.equal(route.kind, "app");
  const graph = seo.routeSeo(route, "https://example.test").jsonLd[0]["@graph"];
  const app = graph.find((node) => node["@type"] === "SoftwareApplication");
  assert.ok(app, "SoftwareApplication node missing");
  assert.equal(app.operatingSystem, "Android, Windows, macOS");
  assert.ok(graph.some((node) => node["@type"] === "BreadcrumbList"));
});

test("both public headers render the shared navigation with the page link", () => {
  assert.match(frameSource, /<PublicNavLinks/);
  assert.match(landingSource, /<PublicNavLinks/);
  assert.match(navSource, /to: "\/jalase-negar"/);
});

test("signed-in section links reach landing before dashboard access checks", () => {
  const route = appSource.indexOf('["#features", "#pricing"].includes(location.hash)) return <Landing />');
  assert.ok(route >= 0 && route < appSource.indexOf("if (!canVisitPanel("));
  assert.match(pageSource, /!session \? "\/signup\?plan=demo" : showMeetings \? "\/meetings" : panelHome\(session\)/);
  assert.match(landingSource, /session \? "\/checkout" : "\/signup"/);
});

test("malformed fragments are ignored, valid encoded fragments still scroll", () => {
  const hook = navSource.slice(navSource.indexOf("export function usePublicHashScroll"), navSource.indexOf("export default function"));
  const js = ts.transpileModule(hook, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
  const calls = [];
  const run = new Function("exports", "useLocation", "useEffect", "window", "requestAnimationFrame", "document", `${js}\nusePublicHashScroll();`);
  for (const hash of ["#%", "#%E0%A4", "#%66eatures"]) {
    run({}, () => ({ pathname: "/", hash }), effect => effect(), { matchMedia: () => ({ matches: true }) }, frame => frame(),
      { getElementById: id => ({ scrollIntoView: () => calls.push(id) }) });
  }
  assert.deepEqual(calls, ["features"]);
});

test("downloads come from the public endpoint and nothing is hardcoded", () => {
  assert.match(pageSource, /\/v1\/jalase-negar\/downloads/);
  assert.doesNotMatch(pageSource, /JalaseNegar-(direct|bazaar|myket)-v/);
  assert.match(pageSource, /\/help\/jalase-negar-android-install/);
});

test("the hero reuses the landing page's interactive handset demo", () => {
  assert.match(pageSource, /from "\.\.\/components\/JalasePhoneDemo"/);
  assert.match(pageSource, /<PhDeck/);
  assert.match(landingSource, /from "\.\.\/components\/JalasePhoneDemo"/);
});

test("the shared demo keeps the app's shell tabs and meetings search", () => {
  assert.match(demoSource, /\["badges", "نشان‌ها"\], \["documents", "اسناد"\]/);
  assert.match(demoSource, /جست‌وجو در عنوان، تاریخ و متن جلسه/);
  assert.match(demoSource, /ph-filter-menu/);
  assert.match(demoSource, /aria-label="حساب من"/);
  assert.match(demoSource, /aria-label="تنظیمات"/);
});
