import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";

const source = await readFile(new URL("../../shared/lib/siteFooter.ts", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ES2022 },
}).outputText;
const { defaultFooter, isSafeFooterUrl, trustHtmlAllowedAttributes, trustHtmlAllowedTags, trustHtmlAllowedUri } = await import(`data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`);

test("footer permits internal paths, anchors, query strings and web URLs", () => {
  for (const url of ["/about", "/#features", "/help?q=test", "https://example.com/path", "http://example.com"]) {
    assert.equal(isSafeFooterUrl(url), true, url);
  }
  for (const link of [...defaultFooter.links, ...defaultFooter.legal_links]) {
    assert.equal(isSafeFooterUrl(link.url), true, link.url);
  }
});

test("footer rejects script, data, protocol-relative, credential and malformed destinations", () => {
  for (const url of ["javascript:alert(1)", "data:text/html,test", "//evil.example", "/\\evil.example", "/\nevil.example", "https://user:pass@example.com", "https://example.com/a b", "https:example.com", "about", ""]) {
    assert.equal(isSafeFooterUrl(url), false, url);
  }
});

test("trust seal allowlist keeps only links and images", () => {
  for (const tag of ["script", "iframe", "object", "embed", "style", "form", "input"]) {
    assert.equal(trustHtmlAllowedTags.includes(tag), false, tag);
  }
  for (const attribute of ["srcdoc", "sandbox", "style", "onerror", "onclick", "onload"]) {
    assert.equal(trustHtmlAllowedAttributes.includes(attribute), false, attribute);
  }
  for (const url of ["javascript:alert(1)", "data:text/html,test", "//evil.example"]) {
    assert.equal(trustHtmlAllowedUri.test(url), false, url);
  }
  for (const url of ["https://trustseal.enamad.ir/logo.aspx?id=1", "/media/seal.png", "#seal"]) {
    assert.equal(trustHtmlAllowedUri.test(url), true, url);
  }
});

test("the public footer renders trust seals inline instead of a sandboxed frame", async () => {
  const footer = await readFile(new URL("../src/components/SiteFooter.tsx", import.meta.url), "utf8");
  assert.equal(footer.includes("<iframe"), false);
  assert.equal(footer.includes("srcDoc"), false);
  assert.ok(footer.includes("DOMPurify.sanitize"));
  assert.ok(footer.includes("dangerouslySetInnerHTML"));
});
