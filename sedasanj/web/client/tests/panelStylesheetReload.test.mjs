import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { fileURLToPath } from "node:url";
import postcss from "postcss";
import tailwind from "tailwindcss";
import { tailwindColors } from "../../shared/theme.js";

const { "primary-solid": _newColor, ...cachedColors } = tailwindColors;

for (const panel of ["client", "admin"]) {
  test(`${panel} stylesheet loads with the previous Tailwind palette`, async () => {
    const from = fileURLToPath(new URL(`../../${panel}/src/index.css`, import.meta.url));
    const sheet = await readFile(from, "utf8");
    const { css } = await postcss([
      tailwind({
        content: [{ raw: '<button class="btn px-4">Test</button>' }],
        theme: { extend: { colors: cachedColors } },
      }),
    ]).process(sheet, { from });

    assert.match(css, /\.btn\s*\{[^}]*background-color: var\(--color-primary-solid, var\(--color-primary\)\)/);
  });
}
