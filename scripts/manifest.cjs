// Signs the packages and writes the latest.json file that the app reads to find updates.
// Usage: node scripts/manifest.cjs <folder> <version> <download address>
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const [folder, tag, address] = process.argv.slice(2);
const version = tag.replace(/^v/, "");
const platforms = {};
for (const [platform, file] of Object.entries({
  "darwin-aarch64": "Stillvale-macOS-arm64.app.tar.gz",
  "linux-x86_64": "Stillvale-Linux-x64.deb",
  "windows-x86_64": "Stillvale-Windows-x64.exe",
  "windows-x86_64-app": "Stillvale-Windows-x64.update",
})) {
  const target = path.resolve(folder, file);
  execFileSync("npx", ["--yes", "@tauri-apps/cli@2", "signer", "sign", "--app-version", version, target], {
    stdio: ["ignore", "ignore", "inherit"],
    shell: process.platform === "win32",
  });
  const signature = fs.readFileSync(target + ".sig", "utf8");
  fs.rmSync(target + ".sig");
  platforms[platform] = { signature, url: `${address}/${file}` };
}
fs.writeFileSync(
  path.join(folder, "latest.json"),
  JSON.stringify({ version, platforms }, null, 2),
);
