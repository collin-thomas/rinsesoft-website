import { mkdir, readFile, readdir } from "node:fs/promises";
import { dirname, join, relative, sep } from "node:path";
import { html } from "@bascik/bascik/html";
import { chromium } from "@playwright/test";
import { socialImagePath } from "../src/lib/social-image.ts";
import { homePicture, ogContent } from "./og-content.ts";

const outDir = process.env.BASCIK_OUT_DIR;
if (!outDir) throw new Error("BASCIK_OUT_DIR is required to generate OG images.");

async function pageFiles(directory: string): Promise<string[]> {
  const files: string[] = [];
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) files.push(...await pageFiles(path));
    else if (entry.name.endsWith(".html")) files.push(path);
  }
  return files.sort();
}

const assets = new Map([
  ["/font.woff2", { path: join(outDir, "fonts/archivo-latin-variable.woff2"), contentType: "font/woff2" }],
  ["/logo.svg", { path: join(outDir, "img/rinsesoft-logo-green.svg"), contentType: "image/svg+xml" }],
]);
const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL });
let count = 0;
try {
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  await page.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    const scene = url.pathname.startsWith("/img/scenes/") && { path: join(outDir, url.pathname), contentType: "image/webp" };
    const asset = url.origin === "https://og-assets.invalid" && (assets.get(url.pathname) ?? scene);
    if (!asset) throw new Error(`Unexpected network request while rendering OG card: ${url}`);
    await route.fulfill({ contentType: asset.contentType, body: await readFile(asset.path) });
  });

  for (const file of await pageFiles(outDir)) {
    const path = relative(outDir, file).split(sep).join("/").replace(/\.html$/, "");
    const pagePath = path === "index" ? "/" : `/${path.replace(/\/index$/, "/")}`;
    const { headline, picture } = ogContent(await readFile(file, "utf8"), file);
    await page.setContent(String(html`<!DOCTYPE html>
      <html lang="en"><head><meta charset="utf-8"><style>
        @font-face {
          font-family: Archivo;
          src: url("https://og-assets.invalid/font.woff2") format("woff2");
          font-weight: 100 900;
          font-stretch: 62% 125%;
        }
        * { box-sizing: border-box; margin: 0; }
        body {
          position: relative; width: 1200px; height: 630px; padding: 60px 64px; overflow: hidden;
          color: #fff; background: #12100f; font-family: Archivo, sans-serif;
          display: flex; flex-direction: column; justify-content: space-between;
        }
        .scene { position: absolute; top: 0; right: 0; height: 630px; width: 900px; object-fit: cover; }
        .scene.wide { width: 1200px; }
        .shade { position: absolute; inset: 0; background: linear-gradient(in oklab to right, #12100f 26%, rgb(18 16 15 / 0.82) 46%, transparent 70%); }
        .logo { position: relative; width: 300px; height: auto; }
        h1 {
          position: relative; max-width: 620px; font-size: 52px; line-height: 1.1; font-weight: 560;
          font-stretch: 116%; letter-spacing: -1px; text-wrap: balance; white-space: pre-line; text-shadow: 0 0 24px #12100f;
        }
      </style></head><body>
        <img class="${picture === homePicture ? "scene wide" : "scene"}" src="https://og-assets.invalid${picture}" alt=""><div class="shade"></div>
        <img class="logo" src="https://og-assets.invalid/logo.svg" alt="Rinsesoft">
        <h1>${headline.replaceAll(". ", ".\n")}</h1>
      </body></html>`));
    await page.evaluate(async () => {
      await document.fonts.load("560 52px Archivo");
      await document.fonts.ready;
      if (!document.fonts.check("560 52px Archivo")) {
        throw new Error("The self-hosted Archivo font failed to load for the OG card.");
      }
      await Promise.all([...document.images].map((image) => image.decode()));
    });
    const fits = await page.evaluate(() => {
      const heading = document.querySelector("h1")!.getBoundingClientRect();
      const logo = document.querySelector(".logo")!.getBoundingClientRect();
      return heading.top >= logo.bottom + 20 && heading.bottom <= 630 - 40;
    });
    if (!fits) throw new Error(`OG card text does not fit the 1200x630 canvas: ${file}`);
    const output = join(outDir, socialImagePath(pagePath).slice(1));
    await mkdir(dirname(output), { recursive: true });
    await page.screenshot({ path: output, type: "jpeg", quality: 85 });
    count++;
  }
} finally {
  await browser.close();
}
console.log(`[og-images] Generated ${count} page-specific 1200x630 JPEG cards.`);
