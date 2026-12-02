import { strict as assert } from "node:assert";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  checkPaletteContrast,
  checkTokenUses,
} from "../scripts/check-design.ts";

test("finds missing token names in CSS, inline HTML and script strings", () => {
  const declared = new Set(["--design-color-ink"]);
  const tsx = [
    "// var(--design-comment)",
    "const known = 'var(--design-color-ink)';",
    "const style = `border: ${width}px solid var(--design-color-Line)`;",
  ].join("\n");
  const css = [
    'p::before { content: "var(--design-example)"; }',
    "p { color: var(--local, var(--design-color-ink)); }",
    "p { background: var( /* fallback */",
    "  --design-missing, white); }",
  ].join("\n");
  const html = [
    '<!-- <div style="color: var(--design-comment)"></div> -->',
    "<style>p { color: var(--design-in-style); }</style>",
    '<p style="color: var(--design-attr);">Test</p>',
  ].join("\n");
  assert.deepEqual(checkTokenUses("view.tsx", tsx, declared), [
    "view.tsx:3: undefined design token --design-color-Line",
  ]);
  assert.deepEqual(checkTokenUses("view.css", css, declared), [
    "view.css:4: undefined design token --design-missing",
  ]);
  assert.deepEqual(checkTokenUses("view.html", html, declared), [
    "view.html:2: undefined design token --design-in-style",
    "view.html:3: undefined design token --design-attr",
  ]);
});

test("checks declared palette pairs and catches a dark-only contrast regression", async () => {
  const css = await readFile(
    new URL("../design/tokens.css", import.meta.url),
    "utf8",
  );
  assert.deepEqual(checkPaletteContrast(css), []);
  const broken = css.replace(
    /(--design-color-on-primary: light-dark\([^,]+, )#[\da-f]{6}/,
    "$1#6ec2a1",
  );
  assert.ok(
    checkPaletteContrast(broken).includes(
      "dark: on-primary on primary is 1.00:1 (needs 4.5:1)",
    ),
  );
});
