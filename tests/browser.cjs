// Optional Playwright smoke test. Start a static server first; see README.md.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const base = (process.env.SITE_URL || "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);
const pages = ["index", "about", "activity", "education", "games", "movies", "portfolio"];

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
    // The biography contents use native disclosure and real in-page anchors.
    await p.goto(`${base}/about.html`);
    const toc = p.locator(".biography-toc");
    await toc.locator("summary").focus();
    await p.keyboard.press("Enter");
    assert.equal(await toc.getAttribute("open"), null);
    await p.keyboard.press("Enter");
    assert.notEqual(await toc.getAttribute("open"), null);
    await p.locator('.biography-toc a[href="#projects"]').click();
    await p.waitForFunction(() => location.hash === "#projects");
    await p.waitForFunction(() => {
      const heading = document.getElementById("projects").getBoundingClientRect();
      return heading.top >= document.querySelector(".site-header").getBoundingClientRect().bottom && heading.top < innerHeight;
    });
    assert.equal(await p.locator(".biography-infobox img").getAttribute("src"), "assets/images/avatar.jpg");
    await p.locator("#ref-tsu").click();
    await p.waitForFunction(() => location.hash === "#note-tsu");
    assert.equal(await p.locator("#note-tsu a[href='#ref-tsu']").count(), 1);
    await p.locator("#note-tsu a[href='#ref-tsu']").click();
    await p.waitForFunction(() => location.hash === "#ref-tsu");

    // Category filters work with mouse and keyboard in both themes.
    await p.goto(`${base}/portfolio.html`);
    assert.equal(await p.locator(".portfolio-card:visible").count(), 110);
    for (const theme of ["light", "dark"]) {
      await p.evaluate((value) => { document.documentElement.dataset.theme = value; }, theme);
      for (const category of ["media", "urban-volunteering", "it", "olympiads", "learning", "all"]) {
        const button = p.locator(`[data-filter="${category}"]`);
        await button.focus();
        await p.keyboard.press("Enter");
        const expected = category === "all" ? 110 : await p.locator(`.portfolio-card[data-category="${category}"]`).count();
        assert.equal(await p.locator(".portfolio-card:visible").count(), expected);
        const expectedGroups = category === "all" ? await p.locator(".portfolio-group").count() : await p.locator(`.portfolio-group[data-category="${category}"]`).count();
        assert.equal(await p.locator(".portfolio-group:visible").count(), expectedGroups);
        assert.equal(await button.getAttribute("aria-pressed"), "true");
        assert.equal(await p.locator('.portfolio-filters [aria-pressed="true"]').count(), 1);
        assert((await p.locator(".portfolio-count").textContent()).startsWith(`Карточек: ${expected} ·`));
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
    assert.equal(await r.locator("nav a").count(), 7);

    await r.goto(`${base}/about.html`);
    await r.locator('.biography-toc a[href="#education"]').click();
    assert(r.url().endsWith("#education"));
    await r.locator(".biography-toc summary").click();
    assert.equal(await r.locator(".biography-toc").getAttribute("open"), null);
    await r.goto(`${base}/portfolio.html`);
    assert.equal(await r.locator(".portfolio-card:visible").count(), 110);
    assert.equal(await r.locator(".portfolio-group:visible").count(), 45);
    assert.equal(await r.locator(".portfolio-filters").isVisible(), false);
    assert.equal(await r.locator(".portfolio-card__documents a").count(), 123);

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
      "PASS: 7 pages × 4 widths × 2 themes, images, navigation, persistence, PDF download, portfolio filters, biography contents, no JS, blocked storage.",
    );
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
