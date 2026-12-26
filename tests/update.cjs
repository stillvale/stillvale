// Takes the installed app through its whole update lifecycle.
// Run tests/update-builds.sh first. Usage: node tests/update.cjs [folder for the macOS app]
const assert = require("node:assert/strict");
const { execFile, execFileSync, spawn } = require("node:child_process");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");
const { setTimeout: sleep } = require("node:timers/promises");

const mac = process.platform === "darwin";
const windows = process.platform === "win32";
const linux = process.platform === "linux";
const builds = path.resolve("update-test");
const old = "0.9.0";
const [current, next, broken] = fs
  .readdirSync(builds)
  .filter((name) => /^\d+\.\d+\.\d+$/.test(name) && name !== old)
  .sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));

const run = (tool, ...args) =>
  execFileSync(tool, args, { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
const powershell = (code) => run("powershell", "-NoProfile", "-Command", code);
const local = mac
  ? path.join(os.homedir(), "Library/Application Support")
  : windows
    ? process.env.LOCALAPPDATA
    : path.join(os.homedir(), ".local/share");
const data = path.join(local, "studio.stillvale.test");
const state = linux ? "/var/lib/stillvale" : path.join(data, "update");
const bundle = path.join(mac ? fs.realpathSync(process.argv[2] || "/Applications") : "", "Stillvale.app");
const exe = mac
  ? path.join(bundle, "Contents/MacOS/stillvale")
  : windows
    ? path.join(local, "Stillvale/stillvale.exe")
    : "/usr/bin/stillvale";
const installed = () => run(exe, "--version").trim();
const note = (name) => {
  const file = path.join(state, name);
  return fs.existsSync(file) ? fs.readFileSync(file, "utf8") : null;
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
    await sleep(200);
  }
  throw new Error(`Timed out waiting for ${what}`, { cause });
}

// Serves the release, and passes code to the page and its answer back.
let release, spoil, question, seen, answered;
const requests = [];
const server = http.createServer((request, response) => {
  const url = new URL(request.url, "http://localhost");
  response.setHeader("Access-Control-Allow-Origin", "*");
  if (url.pathname === "/ask") {
    seen = url.searchParams.get("build");
    if (question?.build === seen) {
      response.end(question.code);
      question = null;
    } else response.end();
    return;
  }
  if (url.pathname === "/answer") {
    let body = "";
    request.on("data", (part) => (body += part));
    request.on("end", () => {
      response.end();
      answered?.(JSON.parse(body || "null"));
    });
    return;
  }
  requests.push(url.pathname);
  if (url.pathname === "/latest.json" && release) {
    response.end(JSON.stringify(release));
    return;
  }
  const file = path.join(builds, url.pathname.replace("/files/", ""));
  if (!url.pathname.startsWith("/files/") || !fs.existsSync(file)) {
    response.statusCode = 404;
    response.end();
    return;
  }
  const bytes = fs.readFileSync(file);
  if (spoil === "damage") bytes[bytes.length >> 1] ^= 1;
  response.setHeader("Content-Length", bytes.length);
  if (spoil === "cut") {
    response.write(bytes.subarray(0, bytes.length >> 1), () => response.destroy());
  } else if (spoil === "slow") {
    response.write(bytes.subarray(0, bytes.length >> 1));
    setTimeout(() => response.end(bytes.subarray(bytes.length >> 1)), 8000);
  } else response.end(bytes);
});
const publish = (folder) =>
  (release = JSON.parse(fs.readFileSync(path.join(builds, folder, "latest.json"))));
const downloads = () => requests.filter((url) => url.startsWith("/files/")).length;

/** Runs code in the page of the given version. */
async function page(build, code, seconds = 60) {
  const result = new Promise((done) => (answered = done));
  question = { build, code };
  const value = await Promise.race([result, sleep(seconds * 1000, "timeout", { ref: false })]);
  assert.notEqual(value, "timeout", `No answer from ${build}, last heard from ${seen}`);
  if (value?.error) throw new Error(value.error);
  return value;
}

/** Process ids of the app, without its background downloads. */
function running() {
  if (windows)
    return powershell(
      `Get-CimInstance Win32_Process -Filter "Name='stillvale.exe'" |
       Where-Object { $_.CommandLine -notmatch '--' } | ForEach-Object ProcessId`,
    ).match(/\d+/g) ?? [];
  try {
    return run("pgrep", "-xf", linux ? "(/usr/bin/)?stillvale" : exe).match(/\d+/g);
  } catch {
    return [];
  }
}
let log;
function open() {
  if (mac)
    // macOS takes a moment to notice that the app was closed.
    run("sh", "-c", 'for i in 1 2 3 4 5; do open "$0" 2>/dev/null && exit; sleep 1; done; exit 1', bundle);
  else
    spawn(exe, { detached: true, stdio: ["ignore", log, log] }).on("error", (e) => {
      throw e;
    }).unref();
}
async function close() {
  // Gives the page time to store its settings.
  await sleep(1500);
  for (const pid of running())
    if (windows) run("taskkill", "/PID", pid);
    else process.kill(pid);
  await until("the app to close", () => !running().length, 20);
  // Its last request can still be waiting here, and must not take the next question.
  await sleep(500);
}

const favorite = "cove";
const picture = "user-1700000000000000000";
async function checkData(build) {
  const found = await page(
    build,
    `const entries = await window.__TAURI__.core.invoke("library");
     const preview = await window.__TAURI__.core.invoke("preview", { id: "${picture}", small: true });
     return {
       favorites: JSON.parse(localStorage.getItem("favorites")),
       frame: localStorage.getItem("frame:sunset:cove:1x1"),
       imported: entries.map((e) => e.title),
       preview: preview.length > 1000,
       cards: document.querySelectorAll(".card").length,
       button: !document.getElementById("update").hidden,
     };`,
  );
  const { button, ...rest } = found;
  assert.deepEqual(rest, {
    favorites: [favorite],
    frame: "33",
    imported: ["My photo"],
    preview: true,
    // With the imported one. Version 0.9.0 came with 26.
    cards: 1 + (build === old ? 26 : require("../ui/catalog.json").length),
  });
  return button;
}
const passed = (message) => console.log(`PASS ${message}`);

/** Waits until the update service or the background download has finished a check. */
async function checked(before) {
  await until("a check for updates", () =>
    requests.slice(before).includes("/latest.json"),
  );
  await idle();
}
async function idle() {
  await until("the check to finish", () => {
    if (linux)
      return !/activating/.test(run("systemctl", "show", "-p", "ActiveState", "stillvale-update.service"));
    const pids = windows
      ? powershell(`Get-CimInstance Win32_Process -Filter "Name='stillvale.exe'" |
          Where-Object { $_.CommandLine -match '--update' } | ForEach-Object ProcessId`).trim()
      : (() => {
          try {
            return run("pgrep", "-f", `${exe} --update`).trim();
          } catch {
            return "";
          }
        })();
    return !pids;
  }, 120);
}
/** Opens the app, which looks for updates. On Linux the timer does. */
async function openAndCheck() {
  const before = requests.length;
  if (!running().length) open();
  await checked(before);
}
const timer = (every) => {
  const folder = "/etc/systemd/system/stillvale-update.timer.d";
  fs.mkdirSync(folder, { recursive: true });
  fs.writeFileSync(
    folder + "/test.conf",
    `[Timer]\nOnBootSec=\nOnUnitActiveSec=\nOnCalendar=${every}\nAccuracySec=1s\nRandomizedDelaySec=0\n`,
  );
  run("systemctl", "daemon-reload");
  run("systemctl", "restart", "stillvale-update.timer");
};

function install(version) {
  const folder = path.join(builds, version);
  if (mac) {
    fs.rmSync(bundle, { recursive: true, force: true });
    run("tar", "-xzf", path.join(folder, "Stillvale-macOS-arm64.app.tar.gz"), "-C", path.dirname(bundle));
  } else if (windows) run(path.join(folder, "Stillvale-Windows-x64.exe"), "/S");
  else run("apt-get", "install", "-y", "--allow-downgrades", path.join(folder, "Stillvale-Linux-x64.deb"));
}

// Not blocking, because the command needs an answer from this process.
const bin = windows && path.join(local, "Stillvale/bin").replaceAll("/", "\\");
function command(...args) {
  const [file, ...rest] = windows
    ? [process.env.ComSpec, "/d", "/c", path.join(bin, "stillvale.cmd"), ...args]
    : linux
      ? ["su", "tester", "-c", ["stillvale", ...args].join(" ")]
      : [exe, ...args];
  return new Promise((done) =>
    execFile(file, rest, { encoding: "utf8" }, (error, stdout, stderr) =>
      done({ code: error ? error.code : 0, text: (stdout + stderr).replaceAll("\r", "").trim() }),
    ),
  );
}
async function expect(args, code, text) {
  const result = await command(...args);
  assert.equal(result.code, code, `stillvale ${args.join(" ")}: ${result.text}`);
  assert.match(result.text, text);
}
const userPath = () =>
  powershell(
    `$key = Get-Item HKCU:/Environment
     if ($key.GetValueNames() -contains 'Path') {
       "$($key.GetValueKind('Path')) " + $key.GetValue('Path', '', 'DoNotExpandEnvironmentNames') }`,
  ).trim();

async function commands() {
  const reset = () => {
    fs.rmSync(state, { recursive: true, force: true });
    install(current);
    assert.equal(installed(), current);
  };
  reset();
  await expect(["version"], 0, new RegExp(`^${current}$`));
  await expect(["--help"], 0, /stillvale update  .*\n.*update --latest.*\n.*update --check.*\n.*version.*\n.*--help/);
  await expect(["upgrade"], 2, /^Unknown command: upgrade\n\nUsage:/);
  await expect(["update", "--soon"], 2, /^Unknown command: update --soon\n/);
  passed("stillvale version and --help");

  release = null;
  open();
  assert.equal(await checkData(current), false);
  await idle();
  await expect(["update", "--check"], 1, /404/);
  publish(next);
  let before = downloads();
  await expect(["update", "--check"], 0, new RegExp(`^Stillvale ${next} is available. You have ${current}.\n`));
  assert.equal(downloads(), before);
  assert.equal(installed(), current);
  passed("stillvale update --check finds a new version and installs nothing");

  publish("bad-key");
  await expect(["update"], 1, /different key/);
  assert.equal(installed(), current);
  publish(next);
  spoil = "damage";
  await expect(["update"], 1, /verification failed/);
  spoil = null;
  assert.equal(installed(), current);
  passed("stillvale update refuses a wrong signature and a damaged download");

  const pids = running();
  await expect(["update"], 0, new RegExp(`^Downloading Stillvale ${next}\nStillvale ${next} is installed.`));
  assert.equal(installed(), next);
  assert.deepEqual(running(), pids);
  assert.equal(await checkData(current), false);
  before = downloads();
  await expect(["version"], 0, new RegExp(`^${next}$`));
  await expect(["update"], 0, new RegExp(`^Stillvale ${next} is the latest version.$`));
  await expect(["update", "--check"], 0, new RegExp(`^Stillvale ${next} is the latest version.$`));
  assert.equal(downloads(), before);
  await close();
  open();
  await until(`${next} to open`, () => seen === next);
  assert.equal(await checkData(next), false);
  passed("stillvale update works while the app is open and keeps the user's data");

  await close();
  reset();
  await expect(["update", "--latest"], 0, new RegExp(`Stillvale ${next} is installed.`));
  assert.equal(installed(), next);
  open();
  await until(`${next} to open`, () => seen === next);
  assert.equal(await checkData(next), false);
  await close();
  passed("stillvale update --latest works while the app is closed");
}

async function main() {
  const oldPath = windows && userPath();
  log = fs.openSync(path.join(os.tmpdir(), "stillvale-update-test.log"), "a");
  assert.ok(broken, "Run tests/update-builds.sh first");
  await new Promise((done) => server.listen(8321, "127.0.0.1", done));

  install(old);
  open();
  await page(old, `return true`);
  passed(`${old} opens without a connection to the release`);
  const library = path.join(data, "library");
  fs.mkdirSync(library, { recursive: true });
  fs.copyFileSync("ui/thumbs/cove.jpg", path.join(library, picture + ".jpg"));
  fs.writeFileSync(
    path.join(library, picture + ".json"),
    JSON.stringify({ id: picture, title: "My photo", width: 640, height: 360 }),
  );
  await page(
    old,
    `select(items.find((i) => i.id === "${favorite}"));
     document.getElementById("like").click();
     localStorage.setItem("frame:sunset:cove:1x1", "33");
     return true;`,
  );
  await close();

  publish(current);
  open();
  await until("the Update button", () =>
    page(old, `return !document.getElementById("update").hidden;`),
  );
  assert.equal(await checkData(old), true);
  await sleep(1500);
  await page(old, `document.getElementById("update").click(); return true;`);
  await until(`${current} to open`, () => seen === current, 180);
  assert.equal(installed(), current);
  assert.equal(await checkData(current), false);
  passed(`${old} updates to ${current} with its button and keeps the user's data`);

  if (windows) {
    const hash = (file) => createHash("sha256").update(fs.readFileSync(file)).digest("hex");
    assert.equal(hash(exe), hash(path.join(builds, current, "Stillvale-Windows-x64.update")));
    passed("The installer and the background update contain the same program");
  }
  if (linux) {
    assert.equal(run("systemctl", "is-enabled", "stillvale-update.timer").trim(), "enabled");
    assert.equal(run("systemctl", "is-active", "stillvale-update.timer").trim(), "active");
    passed("The package turns on the update timer");
    timer("*:*:0/5");
  }

  const refused = async (what, prepare, noted = true) => {
    await close();
    fs.rmSync(path.join(state, "failed"), { force: true });
    const before = downloads();
    prepare();
    await openAndCheck();
    await until("the download", () => downloads() > before);
    await idle();
    spoil = null;
    assert.equal(installed(), current);
    assert.equal(note("ready/version"), null);
    if (noted) assert.equal(note("failed"), next);
    release = null;
    await close();
    open();
    const button = await checkData(current);
    assert.equal(button, false);
    assert.equal(installed(), current);
    passed(`${what} is refused and the app still works`);
  };
  await refused("An update signed with another key", () => publish("bad-key"));
  await refused("A damaged download", () => {
    publish(next);
    spoil = "damage";
  });
  await refused("An old package offered as a new version", () => {
    publish(current);
    release.version = next;
  });
  await refused(
    "A download that stops halfway",
    () => {
      publish(next);
      spoil = "cut";
    },
    false,
  );

  // Someone whose automatic update failed today can still use the button.
  await close();
  fs.writeFileSync(path.join(state, "failed"), next);
  publish(next);
  open();
  await until("the Update button", () =>
    page(current, `return !document.getElementById("update").hidden;`),
  );
  passed("The Update button appears when automatic updates fail");
  await close();
  fs.rmSync(path.join(state, "failed"), { force: true });

  publish(next);
  spoil = "slow";
  let before = downloads();
  open();
  await until("the download to start", () => downloads() > before);
  if (linux) {
    const pids = running();
    await until(`${next} to be installed`, () => installed() === next, 180);
    await idle();
    assert.deepEqual(running(), pids);
    assert.equal(seen, current);
    assert.equal(await checkData(current), false);
    assert.equal(run("dpkg-query", "-W", "-f", "${Version} ${db:Status-Abbrev}", "stillvale"), `${next} ii `);
    passed("The timer installs the update while the app stays open");
  } else {
    assert.equal(await checkData(current), false);
    await close();
    await until("the update to be ready", () => note("ready/version") === next, 120);
    assert.equal(installed(), current);
    passed("The download finishes after the app is closed");
  }
  spoil = null;
  if (running().length) await close();
  const start = Date.now();
  open();
  await until(`${next} to open`, () => seen === next, 90);
  console.log(`     ${next} was showing after ${Date.now() - start} ms`);
  assert.equal(await checkData(next), false);
  assert.deepEqual(
    await page(next, `return ["version", "notice"].map((id) => document.getElementById(id).textContent);`),
    ["v" + next, "Stillvale was updated to version " + next],
  );
  assert.equal(installed(), next);
  assert.equal(running().length, 1);
  await until("the previous version to be removed", () => note("ready/version") === null &&
    !fs.existsSync(path.join(state, "previous")));
  passed(`${current} updates itself to ${next} and keeps the user's data`);
  if (windows) {
    const key = "HKCU:/Software/Microsoft/Windows/CurrentVersion/Uninstall/Stillvale";
    assert.equal(powershell(`(Get-ItemProperty ${key}).DisplayVersion`).trim(), next);
    passed("Settings > Apps shows the new version");
  }

  before = downloads();
  await close();
  await openAndCheck();
  assert.equal(downloads(), before);
  passed("An up-to-date app downloads nothing");

  await close();
  publish(broken);
  if (linux) {
    await until("the broken version to be refused", () => note("rejected") === broken, 180);
    await checked(requests.length);
  } else {
    await openAndCheck();
    await until("the broken version to be ready", () => note("ready/version") === broken, 120);
    await close();
    for (const attempt of [1, 2]) {
      open();
      await until("the broken version to start", () => running().length);
      await sleep(4000);
      assert.equal(installed(), broken, `attempt ${attempt}`);
      await close();
    }
    seen = null;
    open();
    await until(`${next} to come back`, () => seen === next);
    assert.equal(note("rejected"), broken);
  }
  assert.equal(installed(), next);
  if (!running().length) open();
  assert.equal(await checkData(next), false);
  before = downloads();
  if (!linux) await close();
  await openAndCheck();
  assert.equal(downloads(), before);
  passed("A broken release is undone and not offered again");

  if (linux) {
    await close();
    release = null;
    fs.rmSync(path.join(state, "rejected"));
    run("systemctl", "stop", "stillvale-update.timer");
    run("dpkg", "--unpack", path.join(builds, next, "Stillvale-Linux-x64.deb"));
    assert.equal(run("dpkg-query", "-W", "-f", "${db:Status-Abbrev}", "stillvale"), "iU ");
    run("systemctl", "reset-failed", "stillvale-update.service");
    publish(next);
    // Not waiting here, because the service needs an answer from this process.
    run("systemctl", "start", "--no-block", "stillvale-update.service");
    await until("the installation to finish", () =>
      run("dpkg-query", "-W", "-f", "${db:Status-Abbrev}", "stillvale") === "ii ",
    );
    await idle();
    passed("An interrupted installation is finished");
    run("systemctl", "disable", "--now", "stillvale-update.timer");
    run("apt-get", "install", "-y", "--reinstall", path.join(builds, next, "Stillvale-Linux-x64.deb"));
    assert.throws(() => run("systemctl", "is-enabled", "stillvale-update.timer"));
    passed("A timer that was turned off stays off");
  }

  await close();
  await new Promise((done) => {
    server.close(done);
    server.closeAllConnections();
  });
  open();
  await until("the app to open offline", () => running().length);
  await sleep(5000);
  assert.equal(running().length, 1);
  await new Promise((done) => server.listen(8321, "127.0.0.1", done));
  release = null;
  assert.equal(await checkData(next), false);
  passed("The app works offline");
  await close();
  await commands();
  await new Promise((done) => {
    server.close(done);
    server.closeAllConnections();
  });
  await expect(["update", "--check"], 1, /Check your internet connection/);
  await expect(["update"], 1, /Check your internet connection/);
  await expect(["version"], 0, new RegExp(`^${next}$`));
  passed("The commands work offline");
  if (windows) {
    const [kind, ...before] = (oldPath || "ExpandString").split(" ");
    const entries = before.join(" ");
    const separator = entries && !entries.endsWith(";") ? ";" : "";
    assert.equal(userPath(), `${kind} ${entries}${separator}${bin}`);
    run(path.join(local, "Stillvale/uninstall.exe"), "/S");
    await until("the app to be removed", () => !fs.existsSync(exe) && !fs.existsSync(bin));
    assert.equal(userPath(), `${kind} ${entries.replace(/;$/, "")}`.trim());
    passed("The installer adds the command to PATH once, and uninstalling removes it");
  }
  console.log("Update lifecycle passed");
}

main()
  .then(() => process.exit())
  .catch((e) => {
    console.error(e);
    console.error("Requests:", requests.slice(-12));
    if (fs.existsSync(state)) console.error("State:", fs.readdirSync(state, { recursive: true }).slice(0, 20));
    process.exit(1);
  });
