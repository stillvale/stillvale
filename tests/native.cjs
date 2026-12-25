// Drives the installed app and checks the real desktop setting.
// Usage: node tests/native.cjs <path to the Stillvale executable>
const assert = require("node:assert/strict");
const { execFileSync, spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { setTimeout: sleep } = require("node:timers/promises");

const windows = process.platform === "win32";
const app = path.resolve(process.argv[2]);
const read = (tool, ...args) => execFileSync(tool, args, { encoding: "utf8" });

const linuxSettings = {
  GNOME: ["gsettings", "get", "org.gnome.desktop.background", "picture-uri"],
  "X-Cinnamon": [
    "gsettings",
    "get",
    "org.cinnamon.desktop.background",
    "picture-uri",
  ],
  MATE: ["gsettings", "get", "org.mate.background", "picture-filename"],
  XFCE: [
    "xfconf-query",
    "-c",
    "xfce4-desktop",
    "-p",
    "/backdrop/screen0/monitorscreen/workspace0/last-image",
  ],
  KDE: [
    "gdbus",
    "call",
    "--session",
    "--dest=org.kde.plasmashell",
    "--object-path=/PlasmaShell",
    "--method=org.kde.PlasmaShell.evaluateScript",
    `const d = desktops()[0];
     d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
     print(d.readConfig("Image"));`,
  ],
};

async function until(what, check, seconds = 60) {
  const end = Date.now() + seconds * 1000;
  let cause;
  while (Date.now() < end) {
    try {
      const value = await check();
      if (value) return value;
    } catch (e) {
      cause = e;
    }
    await sleep(250);
  }
  throw new Error(`Timed out waiting for ${what}`, { cause });
}

async function webview2() {
  const { chromium } = require("playwright");
  const child = spawn(app);
  const page = await until("the app window", async () => {
    assert.equal(child.exitCode, null, "Stillvale exited early");
    const browser = await chromium.connectOverCDP("http://127.0.0.1:9222");
    return browser.contexts()[0].pages()[0];
  });
  return {
    run: (code) => page.evaluate(`(() => { ${code} })()`),
    close: () => child.kill(),
  };
}

async function webkit() {
  const driver = spawn("WebKitWebDriver", ["--port=4444"], {
    env: { ...process.env, TAURI_WEBVIEW_AUTOMATION: "true" },
    stdio: "inherit",
  });
  const call = async (method, url, body) => {
    const response = await fetch("http://127.0.0.1:4444" + url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
    });
    const { value } = await response.json();
    if (!response.ok) throw new Error(value.message);
    return value;
  };
  await until("WebKitWebDriver", () => call("GET", "/status"));
  const { sessionId } = await call("POST", "/session", {
    capabilities: {
      alwaysMatch: { "webkitgtk:browserOptions": { binary: app, args: [] } },
    },
  }).catch((e) => {
    driver.kill();
    throw e;
  });
  return {
    run: (script) =>
      call("POST", `/session/${sessionId}/execute/sync`, { script, args: [] }),
    close: async () => {
      await call("DELETE", `/session/${sessionId}`).catch(() => {});
      driver.kill();
    },
  };
}

function wallpaper() {
  if (windows)
    return read("reg", "query", "HKCU\\Control Panel\\Desktop", "/v", "WallPaper")
      .match(/REG_SZ\s+(.*)/)[1]
      .trim();
  const [tool, ...args] = linuxSettings[process.env.XDG_CURRENT_DESKTOP];
  return decodeURI(
    read(tool, ...args).match(/(?:file:\/\/)?(\/[^'\\\n]+)/)?.[1] ?? "",
  );
}

async function pickFile(file) {
  if (windows) {
    const script = path.join(__dirname, "pick-file.ps1");
    execFileSync(
      "powershell",
      ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, file],
      { stdio: "inherit" },
    );
    return;
  }
  await until(
    "the file dialog",
    () => read("xdotool", "getactivewindow", "getwindowname") !== "Stillvale\n",
  );
  await sleep(1000);
  read("xdotool", "type", "--delay", "40", file);
  await sleep(500);
  read("xdotool", "key", "Return");
}

(async () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "stillvale-"));
  const ui = await (windows ? webview2() : webkit());
  const ready = (title = "") =>
    until("the preview " + title, () =>
      ui.run(`const shown = document.getElementById("title").textContent;
        return !document.getElementById("apply").disabled &&
          (!${JSON.stringify(title)} || shown === ${JSON.stringify(title)}) && shown;`),
    );
  const apply = async (title) => {
    const before = wallpaper();
    await ui.run(`document.getElementById("apply").click();`);
    const result = await until("the result", () =>
      ui.run(`const notice = document.getElementById("notice");
        return !notice.hidden && !notice.textContent.startsWith("Preparing") &&
          notice.textContent;`),
    );
    assert.equal(result, "Wallpaper set to " + title);
    const file = await until(
      "the desktop setting to change",
      () => wallpaper() !== before && wallpaper(),
      15,
    );
    const size = await ui.run(
      `return [screen.width, screen.height]
        .map((n) => Math.round(n * devicePixelRatio)).join("x");`,
    );
    assert.ok(path.basename(file).includes(size), `${file} is not ${size}`);
    const png = fs.readFileSync(file);
    assert.equal(png.subarray(0, 8).toString("hex"), "89504e470d0a1a0a");
    assert.equal([png.readUInt32BE(16), png.readUInt32BE(20)].join("x"), size);
    console.log(`Applied ${title}: ${file}`);
    return file;
  };
  try {
    const exported = await apply(await ready());

    const title = "my photo & test";
    const image = path.join(temp, title + ".png");
    fs.copyFileSync(exported, image);
    await ui.run(`document.getElementById("add").click();`);
    await pickFile(image);
    await apply(await ready(title));
    console.log("Native checks passed");
  } finally {
    await ui.close();
    fs.rmSync(temp, { recursive: true, force: true });
  }
  process.exit();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
