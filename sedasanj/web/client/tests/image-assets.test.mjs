import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import test from "node:test";

const repository = new URL("../../../../", import.meta.url);
const manifest = JSON.parse(await readFile(new URL("../../image-assets.json", import.meta.url), "utf8"));
const registeredSvgUrls = new Set(manifest.filter(({ path }) => path.endsWith(".svg")).map(({ path }) => new URL(path, repository).href));

const installIcons = new Set([180, 192, 512].map(size => new URL(`../public/panel-${size}.png`, import.meta.url).href));

function webpDimensions(buffer) {
  assert.equal(buffer.toString("ascii", 0, 4), "RIFF");
  assert.equal(buffer.toString("ascii", 8, 12), "WEBP");
  const chunk = buffer.toString("ascii", 12, 16);
  if (chunk === "VP8X") return [buffer.readUIntLE(24, 3) + 1, buffer.readUIntLE(27, 3) + 1];
  if (chunk === "VP8 ") return [buffer.readUInt16LE(26) & 0x3fff, buffer.readUInt16LE(28) & 0x3fff];
  assert.equal(chunk, "VP8L");
  const bits = buffer.readUInt32LE(21);
  return [(bits & 0x3fff) + 1, ((bits >>> 14) & 0x3fff) + 1];
}

async function files(directory) {
  const result = [];
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const url = new URL(entry.name + (entry.isDirectory() ? "/" : ""), directory);
    if (entry.isDirectory()) result.push(...await files(url));
    else result.push(url);
  }
  return result;
}

test("image inventory validates SVG artwork and responsive WebP dimensions", async () => {
  assert.ok(manifest.length > 40, "inventory must cover both panels and public images");
  for (const asset of manifest) {
    const buffer = await readFile(new URL(asset.path, repository));
    if (installIcons.has(new URL(asset.path, repository).href)) {
      assert.equal(buffer.subarray(0, 8).toString("hex"), "89504e470d0a1a0a");
      assert.deepEqual([buffer.readUInt32BE(16), buffer.readUInt32BE(20)], [asset.width, asset.height]);
      assert.equal(buffer.length, asset.bytes, asset.path);
      continue;
    }
    if (asset.path.endsWith(".svg")) {
      const svg = buffer.toString("utf8");
      assert.match(svg, /^<svg\b/, asset.path);
      assert.doesNotMatch(svg, /<image\b|data:image\//i, asset.path);
      const viewBox = svg.match(/viewBox="([^"]+)"/)?.[1].split(/\s+/).map(Number);
      assert.deepEqual(viewBox?.slice(2), [asset.width, asset.height], asset.path);
      assert.equal(buffer.length, asset.bytes, asset.path);
      assert.deepEqual(asset.variants, [], "SVG artwork does not require size variants");
      continue;
    }
    assert.deepEqual(webpDimensions(buffer), [asset.width, asset.height], asset.path);
    assert.equal(buffer.length, asset.bytes, asset.path);
    if (asset.path.includes("/src/assets/")) assert.ok(buffer.length <= 512 * 1024, `${asset.path} exceeds 512 KiB`);
    for (const variant of asset.variants) {
      const small = await readFile(new URL(variant.path, repository));
      const [width, height] = webpDimensions(small);
      assert.equal(width, variant.width, variant.path);
      assert.ok(Math.abs(height / width - asset.height / asset.width) <= 1 / width, variant.path);
      assert.equal(small.length, variant.bytes, variant.path);
      assert.ok(small.length < buffer.length, `${variant.path} must save transfer bytes`);
      assert.ok(small.length <= 250 * 1024, `${variant.path} exceeds 250 KiB`);
    }
  }
});

test("served images are WebP, registered SVG artwork or installation icons", async () => {
  for (const relative of ["../src/assets/", "../../admin/src/assets/", "../../shared/assets/", "../public/"]) {
    for (const url of await files(new URL(relative, import.meta.url))) {
      // Vector geometry is source code for the animated logo, never an image URL.
      if (url.pathname.endsWith("/sedasanj-refined-master.svg")) continue;
      if (installIcons.has(url.href)) {
        assert.ok(manifest.some(asset => new URL(asset.path, repository).href === url.href));
        continue;
      }
      if (url.pathname.endsWith(".svg")) {
        assert.ok(registeredSvgUrls.has(url.href), `${url.pathname} is missing from the image inventory`);
        continue;
      }
      assert.ok(!/\.(?:png|jpe?g|gif|avif)$/i.test(url.pathname), `${url.pathname} is not WebP`);
    }
  }
});

test("panel illustrations use the plum palette in both color schemes", async () => {
  const clientArt = [
    "add-user", "assign-operator", "calls-export", "password-change", "phone-auth-dialog",
    "phone-auth-organization", "phone-auth-otp", "scheduled-report", "two-factor",
  ];
  const panelArt = [
    ...await files(new URL("../../shared/assets/empty-states/", import.meta.url)),
    ...clientArt.map((name) => new URL(`../src/assets/${name}.svg`, import.meta.url)),
  ];
  for (const url of panelArt) {
    const svg = await readFile(url, "utf8");
    assert.match(svg, /:root\s*\{[^}]*--ink:\s*#563d5c\b/, url.pathname);
    assert.match(svg, /@media \(prefers-color-scheme: dark\)\s*\{\s*:root\s*\{[^}]*--ink:\s*#caa8d0\b/, url.pathname);
    assert.match(svg, /stroke="var\(--ink\)"/, url.pathname);
  }
});

test("CSS and module artwork references resolve to existing files", async () => {
  for (const directory of ["../src/", "../../admin/src/"]) {
    for (const url of await files(new URL(directory, import.meta.url))) {
      if (!/\.(?:tsx?|css)$/.test(url.pathname)) continue;
      const source = await readFile(url, "utf8");
      const pattern = /["']((?:\.\.\/|\.\/)+(?:shared\/)?assets\/[^"']+\.(?:webp|svg|png|jpe?g)(?:\?raw)?)["']/g;
      for (const [, reference] of source.matchAll(pattern)) {
        const file = new URL(reference.replace(/\?raw$/, ""), url);
        await readFile(file);
        assert.ok(reference.endsWith(".webp") || reference.endsWith(".svg?raw") || registeredSvgUrls.has(file.href), `${url.pathname}: ${reference}`);
      }
    }
  }
});


test("operator awareness retains moving cards, scanning lens and rotating rings", async () => {
  const svg = await readFile(new URL("../src/assets/operator-awareness.svg", import.meta.url), "utf8");
  for (const name of ["scan", "scan-inner", "spin", ...Array.from({ length: 8 }, (_, index) => `move${index}`)]) {
    assert.ok(svg.includes(`@keyframes ${name} `), `missing animation ${name}`);
  }
  const landing = await readFile(new URL("../src/pages/Landing.tsx", import.meta.url), "utf8");
  assert.match(landing, /import awarenessArt from "[^"]+operator-awareness\.svg"/);
  const image = landing.match(/<img[^>]+src=\{awarenessArt\}[^>]*>/)?.[0];
  assert.ok(image, "landing must render the animated artwork");
  assert.ok(!image.includes("srcSet="), "static alternatives must never replace animated SVGs");
  assert.ok(!manifest.some((asset) => /operator-awareness.*\.webp$/.test(asset.path)));
});

test("content imagery opts out of the theme grayscale filter", async () => {
  const read = (path) => readFile(new URL(path, import.meta.url), "utf8");
  const [thumbnail, why, landing, signup, checkout, social] = await Promise.all([
    read("../src/components/ArticleThumbnail.tsx"),
    read("../src/components/WhyVideoButton.tsx"),
    read("../src/pages/Landing.tsx"),
    read("../src/pages/Signup.tsx"),
    read("../src/pages/Checkout.tsx"),
    read("../../shared/components/social-auth.css"),
  ]);
  assert.match(await read("../src/pages/Landing.css"), /\.site-footer-trust-badges img \{[^}]*filter: none/);
  assert.match(thumbnail, /article-thumbnail content-original/);
  assert.equal(why.match(/className="content-original"/g)?.length, 2, "both video avatars keep their colors");
  assert.match(landing, /<img className="content-original" src=\{awarenessArt\}/);
  assert.match(landing, /site-plan-art content-original/);
  assert.match(signup, /object-contain content-original/);
  assert.match(checkout, /plan-option__image content-original/);
  assert.match(social, /\.social-brand svg, \.social-brand img \{[^}]*filter: none/, "provider brand marks keep their colors");
});
