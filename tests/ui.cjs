const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
(async () => {
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({ viewport: { width: 1120, height: 790 } });
    p.setDefaultTimeout(5000);
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.route("**/*", (route) => {
      const u = new URL(route.request().url());
      if (u.hostname !== "stillvale.test") return route.abort();
      return route.fulfill({ path: path.join(__dirname, "../ui", u.pathname) });
    });
    await p.addInitScript(() => {
      window.__TAURI__ = {
        core: {
          invoke: async (name, args) => {
            if (name === "library") return [];
            if (name === "apply") {
              window.requested = args;
              return;
            }
            if (name === "import_image") throw "Invalid image";
          },
        },
      };
    });
    await p.goto("http://stillvale.test/index.html");
    await p.waitForFunction(
      () =>
        document.querySelectorAll(".card img").length === 4 &&
        [...document.images].slice(0, 5).every((i) => i.naturalWidth),
    );
    if (process.env.SCREENSHOT)
      await p.screenshot({ path: "docs/library.png", fullPage: true });
    await p.click(".card:nth-child(2)");
    await p.click("#like");
    await p.click("#favs");
    assert.equal(await p.locator(".card").count(), 1);
    await p.click("#all");
    await p.fill("#search", "gothic rain");
    assert.equal(await p.textContent("h1"), "Midnight Sentinel");
    await p.click("#zoom");
    await p.keyboard.press("Escape");
    await p.fill("#search", "unavailable");
    assert.ok(await p.isVisible("#empty"));
    await p.click("#reset");
    await p.selectOption("#games", "Uncharted");
    await p.selectOption("#tags", "Island");
    await p.selectOption("#fit", "fit");
    await p.click("#apply");
    assert.deepEqual(await p.evaluate(() => window.requested), {
      id: "cove",
      fit: true,
      width: 1120,
      height: 790,
    });
    await p.click("#add");
    await p.waitForSelector("text=Import failed. Invalid image");
    await p.reload();
    await p.waitForSelector(".card");
    await p.setViewportSize({ width: 810, height: 600 });
    await p.click("#favs");
    assert.equal(await p.textContent("h1"), "West of Sundown");
    assert.ok(await p.evaluate(() => document.body.scrollWidth <= 810));
    assert.deepEqual(errors, []);
    console.log("Gallery checks passed");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
