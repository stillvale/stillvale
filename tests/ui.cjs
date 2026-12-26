const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.STILLVALE_CHROMIUM });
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
            if (name === "display_size") return window.monitorSize;
            if (name === "library") return [];
            if (name === "version") return window.localStorage.newVersion || "1.0.0";
            if (name === "apply") {
              window.requested = args;
              return;
            }
            if (name === "import_image") throw "Invalid image";
            if (name === "check_update") return window.localStorage.newVersion;
            if (name === "install_update") throw "No connection";
          },
        },
      };
    });
    await p.goto("http://stillvale.test/index.html");
    await p.waitForFunction(
      () =>
        document.querySelectorAll(".card img").length >= 4 &&
        [...document.images].slice(0, 5).every((i) => i.naturalWidth),
    );
    if (process.env.SCREENSHOT)
      await p.screenshot({ path: "docs/library.png", fullPage: false });
    assert.equal(await p.textContent("#version"), "v1.0.0");
    assert.ok(await p.isHidden("#notice"));
    assert.equal(await p.textContent("#heading"), "Wallpapers");
    assert.ok(await p.evaluate(() => document.querySelector("#art").naturalWidth >= 3840));
    assert.equal(await p.evaluate(() => document.querySelector(".card img").naturalWidth), 640);
    await p.evaluate(() => { window.monitorSize = [3840, 2160]; });
    await p.click("#frame");
    assert.match(await p.textContent("#frame-title"), /3840 × 2160/);
    await p.click("#saveFrame");
    await p.click("#apply");
    await p.waitForFunction(() => window.requested?.width === 3840 && window.requested.height === 2160);
    await p.evaluate(() => { window.monitorSize = null; });
    await p.click("#cast");
    const characters = require("../ui/catalog.json").filter((item) => item.character);
    assert.equal(await p.locator(".card").count(), characters.length);
    if (process.env.SCREENSHOT) {
      // Thumbnails load as they scroll into view.
      for (let i = 0; i < characters.length; i += 4)
        await p.locator(".card").nth(i).scrollIntoViewIfNeeded();
      await p.locator(".card").last().scrollIntoViewIfNeeded();
      await p.waitForFunction(() =>
        [...document.querySelectorAll(".card img")].every(
          (i) => i.naturalWidth > 0,
        ),
      );
      await p.evaluate(() => window.scrollTo(0, 0));
      await p.screenshot({ path: "docs/characters.png", fullPage: true });
    }
    await p.fill("#search", "Mara");
    assert.equal(await p.textContent("#game"), "The Last of Us");
    await p.click("#frame");
    await p.locator("#focus").fill("72");
    if (process.env.SCREENSHOT)
      await p.screenshot({ path: "docs/framing.png" });
    await p.click("#saveFrame");
    await p.click("#apply");
    assert.equal(await p.evaluate(() => window.requested.focus), 72);
    await p.reload();
    await p.waitForSelector(".card");
    await p.click("#frame");
    assert.equal(await p.inputValue("#focus"), "72");
    await p.click("#recenter");
    await p.click("#saveFrame");
    await p.click("#photos");
    assert.equal(await p.textContent("#heading"), "Photography");
    await p.click("#credit");
    assert.match(await p.textContent("#details"), /Arto Teräs/);
    await p.keyboard.press("Escape");
    await p.fill("#search", "tlou");
    assert.equal(await p.locator(".card").count(), 0);
    await p.click("#photos");
    await p.selectOption("#games", "Hogwarts Legacy");
    assert.equal(await p.locator(".card").count(), 2);
    await p.click("#all");
    const total = await p.locator(".card").count();
    for (let i = 0; i < total; i++) {
      await p.click("#next");
      await p.waitForFunction(
        () =>
          !document.getElementById("zoom").disabled &&
          document.getElementById("art").naturalWidth > 0,
      );
    }
    await p.click("#browse");
    assert.ok((await p.locator(".card").count()) >= 10);
    await p.waitForFunction(() =>
      [...document.querySelectorAll(".card img")]
        .slice(0, 6)
        .every((i) => i.naturalWidth),
    );
    if (process.env.SCREENSHOT) await p.screenshot({ path: "docs/games.png" });
    await p.locator(".card").filter({ hasText: "Valorant" }).click();
    assert.ok((await p.locator(".card").count()) >= 2);
    const first = await p.textContent("h1");
    await p.click("#next");
    assert.notEqual(await p.textContent("h1"), first);
    await p.click("#zoom");
    await p.keyboard.press("ArrowLeft");
    assert.equal(await p.textContent("h1"), first);
    await p.waitForFunction(
      () =>
        document.querySelector("#viewer img").alt ===
        document.querySelector("h1").textContent,
    );
    await p.keyboard.press("Escape");
    await p.click("#shuffle");
    assert.notEqual(await p.textContent("h1"), first);
    await p.click("#all");
    for (const [term, game] of [
      ["Dome of the Rock", "Assassin's Creed"],
      ["cod", "Call of Duty: Modern Warfare"],
      ["lol", "League of Legends"],
    ]) {
      await p.fill("#search", term);
      assert.equal(await p.textContent("#game"), game);
    }
    await p.fill("#search", "West of Sundown");
    await p.click(".card");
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
      focus: 50,
      width: 1120,
      height: 790,
    });
    await p.click("#add");
    await p.waitForSelector("text=Import failed. Invalid image");
    assert.ok(await p.isHidden("#update"));
    await p.evaluate(() => localStorage.setItem("newVersion", "9.0.0"));
    await p.reload();
    await p.waitForSelector(".card");
    await p.waitForSelector("text=Stillvale was updated to version 9.0.0");
    assert.equal(await p.textContent("#version"), "v9.0.0");
    await p.setViewportSize({ width: 810, height: 600 });
    if (process.env.HEADER) await p.screenshot({ path: process.env.HEADER + "-810.png" });
    await p.click("#update");
    await p.waitForSelector("text=Update failed. No connection");
    assert.ok(await p.isEnabled("#update"));
    await p.click("#photos");
    assert.equal(
      await p.locator("#photos").getAttribute("aria-pressed"),
      "true",
    );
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
