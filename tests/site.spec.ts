import { test, expect } from "@playwright/test";

declare global {
  interface Window {
    fontLayoutShiftScore: number;
  }
}

const paths = [
  "/", "/services", "/how-we-work", "/about", "/contact", "/owner-bottlenecks", "/business-check",
  "/resources", "/privacy", "/success", "/404",
  ...["grow-without-hiring", "why-people-avoid-software", "bring-in-an-acquired-company", "business-problem-roadmap", "when-to-add-engineering", "outsourced-engineering", "outsourcing-renamed", "capture-business-knowledge",
    "ai-automation-readiness", "trustworthy-ai-assistant"].map((guide) => `/resources/${guide}`),
];

const unlisted = ["/success", "/404"];

for (const path of paths) {
  for (const width of [375, 390, 412, 480, 481, 899, 900, 901, 1099, 1100, 1440]) {
    test(`${path} shows its typeface from the first paint at ${width}px`, async ({ page }) => {
      const fontRequests: string[] = [];
      await page.route("**/fonts/**", async (route) => {
        fontRequests.push(route.request().url());
        await route.abort();
      });
      await page.addInitScript(() => {
        window.fontLayoutShiftScore = 0;
        new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            if ("value" in entry && typeof entry.value === "number"
              && "hadRecentInput" in entry && !entry.hadRecentInput) {
              window.fontLayoutShiftScore += entry.value;
            }
          }
        }).observe({ type: "layout-shift", buffered: true });
      });
      await page.setViewportSize({ width, height: 900 });
      await page.goto(path, { waitUntil: "domcontentloaded" });
      await expect.poll(() => page.evaluate(() =>
        performance.getEntriesByName("first-contentful-paint").length,
      )).toBe(1);
      const geometry = () => page.locator("header, main, main h1, main section").evaluateAll(
        (elements) => elements.map((element) => {
          const { x, y, width, height } = element.getBoundingClientRect();
          return { x, y, width, height };
        }),
      );
      const before = await geometry();
      await page.waitForLoadState("load");
      await page.evaluate(() => document.fonts.ready);
      await page.evaluate(() => new Promise<void>((resolve) => {
        requestAnimationFrame(() => requestAnimationFrame(() => resolve()));
      }));
      expect(await geometry()).toEqual(before);
      expect(await page.evaluate(() => window.fontLayoutShiftScore)).toBe(0);
      // With `font-display: optional`, a font that misses the first paint is not used for the whole visit.
      const [ours, fallback] = await page.evaluate(() => ["Archivo, monospace", "monospace"].map((family) => {
        const sample = document.createElement("span");
        sample.style.cssText = `position: absolute; white-space: nowrap; font: 540 40px ${family}`;
        sample.textContent = "Where do you want to take your business?";
        document.body.append(sample);
        const { width } = sample.getBoundingClientRect();
        sample.remove();
        return width;
      }));
      expect(ours).not.toBe(fallback);
      // Every character on the page is in the built-in font, so the full file is never fetched.
      expect(fontRequests).toEqual([]);
    });
  }
}

for (const path of paths) {
  for (const width of [360, 375, 459, 460, 489, 490, 599, 600, 639, 640, 699, 700, 799, 800, 899, 900, 901, 999, 1000, 1099, 1100, 1440, 1920, 2560, 3840, 5120, 7680]) {
    test(`${path} renders without overflow or external assets at ${width}px`, async ({ page }) => {
      const errors: string[] = [];
      const external: string[] = [];
      page.on("pageerror", (error) => errors.push(error.message));
      page.on("request", (request) => {
        if (new URL(request.url()).origin !== "http://127.0.0.1:8081") external.push(request.url());
      });
      page.on("response", (response) => {
        // The missing page itself answers 404, as it should; nothing it loads may.
        const expected = path === "/404" && response.request().isNavigationRequest() ? 404 : 200;
        if (response.status() !== expected && response.status() !== 304) errors.push(`${response.status()} ${response.url()}`);
      });
      await page.setViewportSize({ width, height: 900 });
      await page.goto(path);
      await page.evaluate(() => document.fonts.ready);
      await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
      await expect(page.getByTestId("main-content")).toBeVisible();
      await page.getByTestId("site-footer").scrollIntoViewIfNeeded();
      await expect(page.getByTestId("site-footer-bascik")).toHaveAttribute("href", "https://bascik.dev");
      await expect(page.getByTestId("site-footer-social").getByRole("link", { name: "YouTube" }))
        .toHaveAttribute("href", "https://www.youtube.com/@bascikdev");
      // Lazy images load as a visitor scrolls; jumping to the footer can skip past them.
      for (const image of await page.locator('img[loading="lazy"]').all()) await image.scrollIntoViewIfNeeded();
      await expect.poll(() => page.locator("img").evaluateAll(
        (images) => images.every(
          (image) => image instanceof HTMLImageElement && image.complete && image.naturalWidth > 0,
        ),
      )).toBe(true);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      expect(await page.locator('link[rel="stylesheet"]').count()).toBe(0);
      expect(await page.locator("img").evaluateAll(
        (images) => images.every((image) => image.hasAttribute("width") && image.hasAttribute("height")),
      )).toBe(true);
      expect(external).toEqual([]);
      expect(errors).toEqual([]);
    });
  }
}

test("discovery navigation and native form validation work", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("home-hero-consultation").click();
  await expect(page).toHaveURL(/\/contact$/);
  const form = page.getByTestId("contact-form");
  await expect(form).toHaveAttribute("action", "/success");
  await expect(form).toHaveAttribute("method", "POST");
  await expect(form).toHaveAttribute("data-netlify", "true");
  expect(await form.evaluate((element) => (element as HTMLFormElement).checkValidity())).toBe(false);
  await page.getByTestId("contact-section-name").fill("Site test");
  await expect(page.getByTestId("contact-section-company")).toHaveAttribute("required", "");
  await page.getByTestId("contact-section-focus").selectOption("fractional-cto");
  await page.getByTestId("contact-section-email").fill("test@example.com");
  await page.getByTestId("contact-section-message").fill("Testing native validation without submitting.");
  expect(await form.evaluate((element) => (element as HTMLFormElement).checkValidity())).toBe(false);
  expect(await page.getByTestId("contact-section-company").evaluate(
    (element) => (element as HTMLInputElement).validity.valueMissing,
  )).toBe(true);
  await page.getByTestId("contact-section-company").fill("Test company");
  expect(await form.evaluate((element) => (element as HTMLFormElement).checkValidity())).toBe(true);
  const fields = await form.evaluate((element) => Object.fromEntries(new FormData(element as HTMLFormElement)));
  expect(fields).toEqual({
    "form-name": "contact",
    "entry-point": "general",
    name: "Site test",
    company: "Test company",
    focus: "fractional-cto",
    email: "test@example.com",
    message: "Testing native validation without submitting.",
  });
  await expect(page.getByTestId("contact-section-direct-email")).toHaveAttribute("href", "mailto:info@rinsesoft.com");
  await expect(page.getByTestId("contact-section-schedule")).toHaveAttribute(
    "href",
    "https://scheduler.zoom.us/collin-thomas/30-minute-meeting-with-collin-from-rinsesoft",
  );
  await expect(page.getByTestId("contact-section-schedule")).toHaveAttribute("target", "_blank");
});

test("owner bottleneck funnel preserves context in a valid native inquiry", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("recognition-list-owner-bottlenecks").click();
  await expect(page).toHaveURL(/\/owner-bottlenecks$/);
  await expect(page.getByRole("heading", { level: 1 }))
    .toHaveText("Why does everything still come back to you?");
  await expect(page.getByTestId("bottleneck-checklist").getByRole("listitem")).toHaveCount(4);
  await page.getByTestId("owner-bottlenecks-talk").click();
  await expect(page).toHaveURL(/\/owner-bottlenecks#talk$/);
  await expect(page.getByTestId("contact-section")).toBeInViewport();
  await expect(page.getByTestId("contact-section").getByRole("heading", { level: 2 }))
    .toHaveText("Let’s talk through what keeps coming back to you.");
  await expect(page.getByTestId("contact-section-submit")).toHaveText("Request a conversation");
  const form = page.getByTestId("contact-form");
  await expect(form).toHaveAttribute("action", "/success");
  await expect(form).toHaveAttribute("method", "POST");
  await expect(form).toHaveAttribute("data-netlify", "true");
  expect(await form.evaluate((element) => (element as HTMLFormElement).checkValidity())).toBe(false);
  await page.getByTestId("contact-section-name").fill("Site test");
  await page.getByTestId("contact-section-company").fill("Test company");
  await page.getByTestId("contact-section-email").fill("test@example.com");
  await page.getByTestId("contact-section-message").fill("Every customer update needs me to reconcile three tools.");
  expect(await form.evaluate((element) => (element as HTMLFormElement).checkValidity())).toBe(true);
  const fields = await form.evaluate((element) => Object.fromEntries(new FormData(element as HTMLFormElement)));
  expect(fields).toMatchObject({
    "form-name": "contact",
    "entry-point": "owner-bottlenecks",
    focus: "discovery",
    message: "Every customer update needs me to reconcile three tools.",
  });
  await expect(page.getByTestId("contact-section-schedule")).toHaveAttribute("href", /^https:\/\/scheduler\.zoom\.us\//);
});

test("skip link moves keyboard focus and reduced motion is respected", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByTestId("skip-link")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByTestId("main-content")).toBeFocused();
  expect(await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior)).toBe("auto");
});

test("crawler metadata and company profiles are consistent", async ({ page, request }) => {
  await page.goto("/");
  const canonical = await page.locator('link[rel="canonical"]').getAttribute("href");
  expect(canonical).toBeTruthy();
  const schemas = (await page.locator('script[type="application/ld+json"]').allTextContents())
    .map((content) => JSON.parse(content));
  const schema = schemas.find((item) => item["@type"] === "ProfessionalService");
  const profiles = [
    "https://github.com/rinsesoft",
    "https://www.linkedin.com/company/143500064/",
    "https://www.youtube.com/@bascikdev",
  ];
  expect(schema.sameAs).toEqual(profiles);
  for (const profile of profiles) {
    const link = page.getByTestId("site-footer-social").locator(`a[href="${profile}"]`);
    await expect(link).toBeVisible();
    await expect(link).toHaveAttribute("aria-label", /GitHub|LinkedIn|YouTube/);
    await expect(link.locator("svg")).toHaveAttribute("aria-hidden", "true");
    await expect(link).toHaveText("");
    await expect(link).toHaveCSS("color", "rgb(201, 196, 189)");
  }
  const youtubeLink = page.getByTestId("site-footer-social").getByRole("link", { name: "YouTube" });
  await youtubeLink.hover();
  await expect(youtubeLink.locator("svg")).toHaveCSS("fill", "rgb(23, 21, 19)");
  await expect(youtubeLink).toHaveCSS("background-color", "rgb(255, 255, 255)");
  const sitemap = await request.get("/sitemap.xml");
  expect(sitemap.ok()).toBe(true);
  expect(await sitemap.text()).toContain(canonical!);
  expect(await sitemap.text()).not.toMatch(/\/(success|404)\b/);
  for (const path of ["/services", "/how-we-work", "/about", "/contact", "/owner-bottlenecks", "/business-check", "/privacy"]) {
    expect(await sitemap.text()).toContain(`https://rinsesoft.com${path}`);
  }
  const index = await request.get("/llms.txt");
  expect(index.ok()).toBe(true);
  const text = await index.text();
  expect(text).toContain("# Rinsesoft");
  expect(text).toContain(canonical!);
  expect(text).not.toMatch(/\/(success|404)\b/);
  for (const path of ["/services", "/how-we-work", "/about", "/contact", "/owner-bottlenecks", "/business-check", "/privacy"]) {
    expect(text).toContain(`https://rinsesoft.com${path}`);
  }
  for (const asset of ["/fonts/archivo-latin-variable.woff2", "/img/rinsesoft-logo-green.svg", "/img/scenes/road-tall-480.webp"]) {
    const response = await request.get(asset);
    expect(response.ok()).toBe(true);
    expect(response.headers()["cache-control"]).toBe("public, max-age=2592000");
  }
  await page.goto("/success");
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", "noindex,follow");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Thank you.");
});

test("the page's icons and the logo given to search engines all exist", async ({ page, request }) => {
  await page.goto("/");
  const icons = await page.locator('link[rel~="icon"], link[rel="apple-touch-icon"]').evaluateAll(
    (links) => links.map((link) => link.getAttribute("href")!));
  const data = (await page.locator('script[type="application/ld+json"]').allTextContents()).map((text) => JSON.parse(text));
  const logos = data.filter((entry) => entry.logo).map((entry) => new URL(entry.logo).pathname);
  expect(icons).toHaveLength(3);
  expect(logos).toHaveLength(1);
  for (const asset of [...icons, ...logos]) expect((await request.get(asset)).status(), asset).toBe(200);
});

test("privacy page explains contact-form and third-party data handling", async ({ page }) => {
  await page.goto("/privacy");
  await expect(page).toHaveTitle("Privacy | Rinsesoft");
  await expect(page.getByTestId("privacy-policy")).toContainText("WDZ, LLC, doing business as Rinsesoft");
  await expect(page.getByTestId("privacy-policy")).toContainText("Netlify");
  await expect(page.getByTestId("privacy-policy")).toContainText("Zoom");
  await expect(page.getByTestId("site-footer-nav").getByRole("link", { name: "Privacy" }))
    .toHaveAttribute("href", "/privacy");
  await expect(page.getByTestId("site-footer")).toContainText("WDZ, LLC, doing business as Rinsesoft");
  await expect(page.getByTestId("site-footer-wdz")).toHaveAttribute("href", "https://wdz.dev");
});

test("the site works without JavaScript", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("http://127.0.0.1:8081/");
  await expect(page.getByTestId("home-hero")).toBeVisible();
  await page.getByTestId("recognition-list-owner-bottlenecks").click();
  await expect(page.getByTestId("bottleneck-checklist").getByRole("listitem")).toHaveCount(4);
  await page.getByTestId("owner-bottlenecks-talk").click();
  await expect(page.getByTestId("contact-section")).toBeInViewport();
  await expect(page.getByTestId("contact-form")).toBeVisible();
  await expect(page.getByTestId("contact-form").locator('input[name="entry-point"]'))
    .toHaveValue("owner-bottlenecks");
  await page.goto("http://127.0.0.1:8081/");
  await page.getByTestId("home-hero-consultation").click();
  await expect(page).toHaveURL(/\/contact$/);
  await expect(page.getByTestId("contact-form")).toBeVisible();
  await page.getByTestId("site-header-services").click();
  await expect(page.getByTestId("engagement-step")).toHaveCount(3);
  await page.getByTestId("site-header-about").click();
  await expect(page.getByTestId("founder-profile")).toBeVisible();
  await page.goto("http://127.0.0.1:8081/success");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Thank you.");
  await context.close();
});

test("company pages have unique metadata and navigable primary links", async ({ page }) => {
  const titles = new Set<string>();
  const descriptions = new Set<string>();
  for (const path of paths.filter((path) => !unlisted.includes(path))) {
    await page.goto(path);
    titles.add(await page.title());
    descriptions.add(await page.locator('meta[name="description"]').getAttribute("content") ?? "");
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", `https://rinsesoft.com${path}`);
    for (const destination of ["services", "how-we-work", "about", "contact"]) {
      const link = page.getByTestId(`site-header-${destination}`);
      await expect(link).toHaveAttribute("href", `/${destination}`);
      if (path === `/${destination}`) await expect(link).toHaveAttribute("aria-current", "page");
    }
  }
  expect(titles.size).toBe(paths.length - unlisted.length);
  expect(descriptions.size).toBe(paths.length - unlisted.length);
  await page.getByTestId("site-header-services").click();
  await expect(page.getByTestId("engagement-step")).toHaveCount(3);
  await page.getByTestId("site-header-about").click();
  await expect(page.getByRole("heading", { name: /You work directly with our principal/ })).toBeVisible();
  await expect(page.getByTestId("founder-profile").getByRole("img")).toHaveAttribute("src", "/img/collin-thomas-2026.webp");
  await page.getByTestId("discovery-cta-contact").click();
  await expect(page.getByTestId("contact-form")).toBeVisible();
});

test("the homepage asks one question and answers it with four goals", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Where do you want to take your business?");
  await expect(page.getByTestId("goal-list-item")).toHaveCount(4);
  await expect(page.getByTestId("ai-blend-item")).toHaveCount(3);
  await page.getByTestId("ai-blend-guide").click();
  await expect(page).toHaveURL(/\/resources\/trustworthy-ai-assistant$/);
});

test("no sentence ends in a preposition and no heading is two short sentences", async ({ browser }) => {
  // Without JavaScript, the business check shows all of its results at once.
  const page = await (await browser.newContext({ javaScriptEnabled: false, baseURL: "http://127.0.0.1:8081" })).newPage();
  for (const path of paths) {
    await page.goto(path);
    const text = await page.getByTestId("main-content").innerText();
    const endings = text.match(/[^.?!\n]*\b(up|on|in|at|to|for|with|from|of|by|about|into|over|out|off|through|around|like|against)[.?!](?=\s|$)/gi) ?? [];
    expect(endings, path).toEqual([]);
    for (const heading of await page.getByRole("heading").allInnerTexts()) {
      expect(heading.replace(/^\d\. /, "").match(/[.?!](?=\s|$)/g)?.length ?? 0, `${path}: ${heading}`).toBeLessThanOrEqual(1);
    }
  }
});

for (const width of [360, 799, 800, 1440]) {
  test(`the header keeps one row, with a menu on phones, at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    const button = page.getByTestId("site-header-menu-button");
    const about = page.getByTestId("site-header-about");
    const header = await page.getByTestId("site-header").boundingBox();
    expect(header!.height).toBeLessThanOrEqual(90);
    if (width >= 800) {
      await expect(button).toBeHidden();
      await expect(about).toBeVisible();
      return;
    }
    await expect(about).toBeHidden();
    await button.click();
    await expect(about).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(about).toBeHidden();
    await button.click();
    await about.click();
    await expect(page).toHaveURL(/\/about$/);
  });
}

test("an unknown address answers with the 404 page", async ({ page }) => {
  const response = await page.goto("/no-such-page");
  expect(response!.status()).toBe(404);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("This page is missing.");
  await page.getByTestId("not-found-home").click();
  await expect(page.getByTestId("home-hero")).toBeVisible();
});

test("every guide on the resources page has its own picture", async ({ page }) => {
  await page.goto("/resources");
  const cards = page.getByTestId("resource-card");
  const pictures = await cards.locator("img").evaluateAll((images) => images.map((image) => (image as HTMLImageElement).src));
  expect(pictures.length).toBeGreaterThan(0);
  expect(pictures).toHaveLength(await cards.count());
  expect(new Set(pictures).size).toBe(pictures.length);
});

test("how we work shows four stages and the terms", async ({ page }) => {
  await page.goto("/how-we-work");
  await expect(page.getByTestId("work-stage")).toHaveCount(4);
  await expect(page.getByTestId("engagement-terms").getByRole("listitem")).toHaveCount(6);
  await expect(page.getByTestId("engagement-terms")).toContainText("You own what we build.");
});

test("the homepage loads only its hero picture eagerly", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("main img:not([loading=lazy])")).toHaveCount(1);
  await expect(page.getByTestId("founder-preview-about")).toHaveAttribute("href", "/about");
});

test("the main button on a dark band is white, and no green is left on the page", async ({ page }) => {
  await page.goto("/");
  for (const button of ["home-hero-consultation", "discovery-cta-contact"]) {
    await expect(page.getByTestId(button)).toHaveCSS("background-color", "rgb(255, 255, 255)");
  }
  const green = await page.evaluate(() => [...document.querySelectorAll("*")].filter((element) => {
    const { color, backgroundColor, borderTopColor } = getComputedStyle(element);
    return [color, backgroundColor, borderTopColor].some((value) => /rgb\((204|212|224), 255, /.test(value));
  }).length);
  expect(green).toBe(0);
});

for (const width of [390, 970, 1440]) {
  test(`services read as a short document with shared terms at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/services");
    const services = page.getByTestId("engagement-step");
    await expect(services).toHaveCount(3);
    for (const service of await services.all()) {
      await expect(service).not.toContainText(/months|multi-year|focused sprint|leave with|handover/i);
      await expect(service).toContainText("Typical work");
      const heading = await service.getByRole("heading", { level: 3 }).boundingBox();
      const copy = await service.locator("p").first().boundingBox();
      expect(heading).not.toBeNull();
      expect(copy).not.toBeNull();
      if (width >= 900) expect(heading!.x + heading!.width).toBeLessThanOrEqual(copy!.x);
      else expect(copy!.y).toBeGreaterThan(heading!.y + heading!.height);
    }
    await expect(page.getByTestId("services-ai-guide")).toHaveAttribute("href", "/resources/ai-automation-readiness");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  });
}

for (const width of [390, 1440, 1920]) {
  test(`the page background is flat and spans the viewport at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    for (const path of ["/about", "/", "/services", "/contact", "/resources"]) {
      await page.goto(path);
      const body = page.locator("body");
      await expect(body).toHaveCSS("background-image", "none");
      const bounds = await body.boundingBox();
      expect(bounds!.x).toBe(0);
      expect(bounds!.width).toBe(width);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      const heading = await page.getByRole("heading", { level: 1 }).boundingBox();
      expect(heading!.width).toBeLessThanOrEqual(1280);
    }
  });
}

test("the homepage shows six kinds of business, each with its own picture", async ({ page }) => {
  await page.goto("/");
  const cards = page.getByTestId("industry-card");
  await expect(cards).toHaveCount(6);
  await expect(cards.filter({ hasText: "Home and property services" })).toBeVisible();
  const pictures = new Set<string>();
  for (const picture of await cards.locator("img").all()) {
    await picture.scrollIntoViewIfNeeded();
    await expect.poll(() => picture.evaluate((image: HTMLImageElement) => image.complete && image.naturalWidth > 0)).toBe(true);
    pictures.add(await picture.evaluate((image: HTMLImageElement) => new URL(image.currentSrc).pathname.replace(/-\d+\.webp$/, "")));
  }
  expect(pictures.size).toBe(6);
});

for (const width of [1100, 1440, 1920, 2560, 5120]) {
  test(`the homepage words stay readable over the picture at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/");
    const hero = page.getByTestId("home-hero");
    await hero.locator("img").evaluate((image: HTMLImageElement) => image.decode());
    const words = await Promise.all([
      { text: hero.getByRole("heading"), least: 3 },
      { text: hero.locator("p"), least: 4.5 },
      { text: page.getByTestId("home-hero-consultation"), least: 4.5 },
      { text: page.getByTestId("home-hero-how"), least: 4.5 },
    ].map(async ({ text, least }) => ({
      least,
      ...await text.evaluate((element) => {
        const range = document.createRange();
        range.selectNodeContents(element);
        const { x, y, width, height } = range.getBoundingClientRect();
        return { clip: { x, y, width, height }, color: getComputedStyle(element).color };
      }),
    })));
    // Hides the words and keeps the picture and its shading, so each clip is the background alone.
    await page.addStyleTag({ content: "[data-testid=home-hero] * { color: transparent !important; text-decoration: none !important; text-shadow: none !important }" });
    await page.waitForTimeout(300); // the button's color transition
    for (const { least, clip, color } of words) {
      const shot = (await page.screenshot({ clip })).toString("base64");
      const contrast = await page.evaluate(async ({ shot, color }) => {
        const luminance = (rgb: ArrayLike<number>) => {
          const [r, g, b] = [rgb[0], rgb[1], rgb[2]].map((v) => (v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
          return 0.2126 * r + 0.7152 * g + 0.0722 * b;
        };
        const image = new Image();
        image.src = `data:image/png;base64,${shot}`;
        await image.decode();
        const canvas = Object.assign(document.createElement("canvas"), { width: image.width, height: image.height });
        const context = canvas.getContext("2d")!;
        context.drawImage(image, 0, 0);
        const pixels = context.getImageData(0, 0, image.width, image.height).data;
        const word = luminance(color.match(/[\d.]+/g)!.map(Number));
        let worst = 21;
        for (let i = 0; i < pixels.length; i += 4) {
          const behind = luminance(pixels.subarray(i, i + 3));
          worst = Math.min(worst, (Math.max(word, behind) + 0.05) / (Math.min(word, behind) + 0.05));
        }
        return worst;
      }, { shot, color });
      expect(contrast).toBeGreaterThanOrEqual(least);
    }
  });
}
