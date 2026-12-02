import { glob, readFile } from "node:fs/promises";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const palette = new URL("../design/tokens.css", import.meta.url);
const sources = "{packages,src}/**/*.{css,html,js,jsx,mjs,mts,ts,tsx}";
const testFile = /\.(?:spec|test)\.[cm]?[jt]sx?$/;

export function checkTokenUses(
  file: string,
  source: string,
  declared: ReadonlySet<string>,
) {
  const failures: string[] = [];

  function inspect(value: string, offset: number) {
    // Keep line offsets and skip CSS comments and quoted content.
    const css = value.replace(
      /\/\*[\s\S]*?\*\/|"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*'/g,
      (part) => " ".repeat(part.length),
    );
    for (const match of css.matchAll(
      /(?<![\w-])var\(\s*(--design-[\w-]+)(?=\s*[,)])/gi,
    )) {
      const name = match[1];
      if (!name.startsWith("--design-") || declared.has(name)) continue;
      const start = offset + match.index + match[0].indexOf(name);
      const line = source.slice(0, start).split("\n").length;
      failures.push(`${file}:${line}: undefined design token ${name}`);
    }
  }

  if (file.endsWith(".css")) {
    inspect(source, 0);
  } else if (file.endsWith(".html")) {
    const html = source.replace(/<!--[\s\S]*?-->/g, (part) =>
      " ".repeat(part.length),
    );
    for (const match of html.matchAll(
      /<style\b[^>]*>([\s\S]*?)<\/style\s*>/dgi,
    )) {
      inspect(match[1], match.indices![1]![0]);
    }
    for (const match of html.matchAll(
      /\sstyle\s*=\s*(?:"([^"]*)"|'([^']*)')/dgi,
    )) {
      const group = match[1] === undefined ? 2 : 1;
      inspect(match[group], match.indices![group]![0]);
    }
  } else {
    const tree = ts.createSourceFile(file, source, ts.ScriptTarget.Latest);
    function visit(node: ts.Node) {
      if (
        ts.isStringLiteralLike(node) ||
        ts.isTemplateMiddleOrTemplateTail(node) ||
        ts.isTemplateHead(node)
      ) {
        const start = node.getStart(tree) + 1;
        const end =
          node.end -
          (ts.isTemplateHead(node) || ts.isTemplateMiddle(node) ? 2 : 1);
        inspect(source.slice(start, end), start);
      }
      ts.forEachChild(node, visit);
    }
    visit(tree);
  }
  return failures;
}

// The shared palette uses opaque sRGB pairs so the same check covers both schemes.
const contrastRoles = [
  { foreground: "ink", backgrounds: ["canvas", "surface", "subtle"], min: 4.5 },
  {
    foreground: "muted",
    backgrounds: ["canvas", "surface", "subtle"],
    min: 4.5,
  },
  {
    foreground: "on-primary",
    backgrounds: ["primary", "primary-hover"],
    min: 4.5,
  },
  {
    foreground: "primary",
    backgrounds: ["canvas", "surface", "wash"],
    min: 4.5,
  },
  { foreground: "danger", backgrounds: ["surface", "danger-wash"], min: 4.5 },
  { foreground: "warning", backgrounds: ["surface", "warning-wash"], min: 4.5 },
  { foreground: "window-blue", backgrounds: ["surface"], min: 4.5 },
  { foreground: "window-violet", backgrounds: ["surface"], min: 4.5 },
  { foreground: "window-rose", backgrounds: ["surface"], min: 4.5 },
  { foreground: "control-border", backgrounds: ["canvas", "surface"], min: 3 },
] as const;

function luminance(hex: string) {
  const [r, g, b] = hex.match(/../g)!.map((part) => {
    const c = parseInt(part, 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function checkPaletteContrast(css: string) {
  const colors = new Map(
    Array.from(
      css.matchAll(
        /^\s*--design-color-([\w-]+):\s*light-dark\(#([\da-f]{6}),\s*#([\da-f]{6})\);/gim,
      ),
      ([, name, light, dark]) => [name, [luminance(light), luminance(dark)]],
    ),
  );
  const failures: string[] = [];
  for (const { foreground, backgrounds, min } of contrastRoles) {
    for (const background of backgrounds) {
      const ink = colors.get(foreground);
      const surface = colors.get(background);
      if (!ink || !surface) {
        failures.push(
          `Missing light/dark contrast colors for ${foreground} on ${background}`,
        );
        continue;
      }
      for (const [i, scheme] of ["light", "dark"].entries()) {
        const ratio =
          (Math.max(ink[i], surface[i]) + 0.05) /
          (Math.min(ink[i], surface[i]) + 0.05);
        if (ratio < min)
          failures.push(
            `${scheme}: ${foreground} on ${background} is ${ratio.toFixed(2)}:1 (needs ${min}:1)`,
          );
      }
    }
  }
  return failures;
}

if (import.meta.main) {
  const root = process.cwd();
  const css = await readFile(palette, "utf8");
  const declared = new Set(
    Array.from(css.matchAll(/^\s*(--design-[\w-]+)\s*:/gm), (m) => m[1]),
  );
  const palettePath = relative(root, fileURLToPath(palette));
  const failures = [
    ...checkPaletteContrast(css).map((failure) => `${palettePath}: ${failure}`),
    ...checkTokenUses(palettePath, css, declared),
  ];
  for await (const file of glob(sources, { cwd: root })) {
    if (testFile.test(file)) continue;
    const source = await readFile(join(root, file), "utf8");
    if (source.includes("--design-"))
      failures.push(...checkTokenUses(file, source, declared));
  }
  if (failures.length) {
    console.error(failures.sort().join("\n"));
    process.exitCode = 1;
  } else
    console.log("Verified design token references and light/dark contrast.");
}
