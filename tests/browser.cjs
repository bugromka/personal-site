// Optional Playwright smoke test. Start a static server first; see README.md.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const base = (process.env.SITE_URL || "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);
const pages = ["index", "about", "activity", "education", "games", "movies"];

(async () => {
  const browser = await chromium.launch({
    ...(process.env.CHROMIUM_PATH
      ? { executablePath: process.env.CHROMIUM_PATH }
      : {}),
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
    headless: true,
  });
  try {
    const context = await browser.newContext();
    const p = await context.newPage();
    const errors = [];
    p.on("pageerror", (error) => errors.push(error.message));
    for (const theme of ["light", "dark"]) {
      await p.goto(`${base}/index.html`);
      await p.evaluate((value) => {
        localStorage.setItem("theme", value);
      }, theme);
      for (const width of [320, 375, 768, 1280]) {
        await p.setViewportSize({ width, height: 900 });
        for (const page of pages) {
          const response = await p.goto(`${base}/${page}.html`);
          assert.equal(response.status(), 200);
          await p.evaluate(() => {
            document.querySelectorAll("img").forEach((image) => {
              image.loading = "eager";
            });
          });
          await p.waitForFunction(() =>
            [...document.images].every((image) => image.complete),
          );
          const state = await p.evaluate(() => ({
            width: innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            broken: [...document.images]
              .filter((image) => !image.naturalWidth)
              .map((image) => image.src),
            theme: document.documentElement.dataset.theme || "light",
          }));
          assert(
            state.scrollWidth <= state.width,
            `${page}: overflow at ${width}px`,
          );
          assert.equal(
            state.broken.length,
            0,
            `${page}: broken images ${state.broken}`,
          );
          assert.equal(state.theme, theme);
          assert.equal(
            await p.locator('nav a[aria-current="page"]').count(),
            1,
          );
        }
      }
    }
    // Separate context: no init-script writes, so persistence is tested independently.
    const persistent = await browser.newContext();
    const q = await persistent.newPage();
    await q.goto(`${base}/index.html`);
    assert.equal(
      await q.evaluate(() => document.documentElement.dataset.theme || "light"),
      "light",
    );
    await q.getByRole("button", { name: "Включить тёмную тему" }).click();
    assert.equal(
      await q.locator(".theme-toggle").getAttribute("aria-pressed"),
      "true",
    );
    await q.getByRole("link", { name: "Обо мне", exact: true }).click();
    assert.equal(
      await q.evaluate(() => document.documentElement.dataset.theme),
      "dark",
    );
    await q.reload();
    assert.equal(
      await q.evaluate(() => document.documentElement.dataset.theme),
      "dark",
    );
    await q.getByRole("button", { name: "Включить светлую тему" }).click();
    await q.goto(`${base}/index.html`);
    assert.equal(
      await q.evaluate(() => document.documentElement.dataset.theme || "light"),
      "light",
    );
    const [download] = await Promise.all([
      q.waitForEvent("download"),
      q.getByRole("link", { name: "Скачать резюме (PDF)" }).click(),
    ]);
    assert.equal(download.suggestedFilename(), "roman-bugaenko-resume.pdf");
    assert.equal(await download.failure(), null);
    const pdf = await persistent.request.get(
      `${base}/assets/documents/roman-bugaenko-resume.pdf`,
    );
    assert.equal(pdf.status(), 200);
    assert.equal((await pdf.body()).toString("ascii", 0, 5), "%PDF-");

    const nojs = await browser.newContext({
      javaScriptEnabled: false,
      viewport: { width: 320, height: 900 },
    });
    const r = await nojs.newPage();
    await r.goto(`${base}/index.html`);
    assert.equal(await r.locator(".theme-toggle").isVisible(), false);
    assert.equal(await r.locator("nav a").count(), 6);

    const blocked = await browser.newContext();
    await blocked.addInitScript(() => {
      Object.defineProperty(window, "localStorage", {
        get() {
          throw new Error("Storage blocked");
        },
      });
    });
    const s = await blocked.newPage();
    s.on("pageerror", (error) => errors.push(error.message));
    await s.goto(`${base}/index.html`);
    await s.getByRole("button", { name: "Включить тёмную тему" }).click();
    assert.equal(
      await s.evaluate(() => document.documentElement.dataset.theme),
      "dark",
    );
    assert.equal(errors.length, 0, errors.join("\n"));
    console.log(
      "PASS: 6 pages × 4 widths × 2 themes, images, navigation, persistence, PDF download, no JS, blocked storage.",
    );
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
