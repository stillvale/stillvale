#!/bin/bash
# Builds the versions that tests/update.cjs moves between, signed with a throwaway key.
set -euo pipefail
root=$PWD
out=$root/update-test
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-$root/target} TAURI_SIGNING_PRIVATE_KEY_PASSWORD=
version=$(node -p 'require("./tauri.conf.json").version')
next=${version%.*}.$((${version##*.} + 1))
broken=${version%.*}.$((${version##*.} + 2))
rm -rf "$out" && mkdir -p "$out"
for key in good bad; do npx tauri signer generate --ci -p "" -w "$out/$key.key" >/dev/null; done
git worktree add --force --detach "$out/0.9.0-source" v0.9.0

# Only the way these copies update matters, so they have small wallpapers and
# skip optimizing Stillvale's own code. The other jobs test the real packages.
build() {
  local source=$1 version=$2 dir=$out/$2
  local cargo=(--config profile.release.package.stillvale.opt-level=0)
  mkdir -p "$dir"
  rm -rf "$out/ui" && cp -R "$source/ui" "$out/ui"
  cp "$out"/ui/thumbs/*.jpg "$out/ui/art/"
  VERSION=$version SOURCE=$source KEY=$(cat "$out/good.key.pub") node -e '
    const signed = process.env.VERSION !== "0.9.0";
    require("fs").writeFileSync("update-test/test.json", JSON.stringify({
      version: process.env.VERSION,
      identifier: "studio.stillvale.test",
      build: { frontendDist: require("path").relative(process.env.SOURCE, "update-test/ui") },
      app: { security: { csp: null } },
      plugins: { updater: {
        pubkey: process.env.KEY.trim(),
        endpoints: ["http://127.0.0.1:8321/latest.json"],
        dangerousInsecureTransportProtocol: true,
        ...(signed && { requireSignedVersion: true }),
      } },
    }))'
  if [ "$version" = "$broken" ]; then
    echo 'throw new Error("This release is broken on purpose.");' >"$out/ui/app.js"
  else
    # Lets the test look at the page and click in it.
    cat >>"$out/ui/app.js" <<JS
(async () => {
  const server = "http://127.0.0.1:8321";
  for (;;) {
    const code = await fetch(server + "/ask?build=$version").then((r) => r.text()).catch(() => "");
    if (code) {
      const answer = await eval("(async () => {" + code + "})()").catch((e) => ({ error: String(e) }));
      await fetch(server + "/answer", { method: "POST", body: JSON.stringify(answer ?? null) }).catch(() => {});
    }
    await new Promise((done) => setTimeout(done, 200));
  }
})();
JS
  fi
  rm -rf "$CARGO_TARGET_DIR/release/bundle"
  case $(uname) in
    Darwin)
      (cd "$source" && npx tauri build --bundles app --config "$out/test.json" -- "${cargo[@]}")
      local app=$CARGO_TARGET_DIR/release/bundle/macos/Stillvale.app
      codesign --force --sign - "$app"
      COPYFILE_DISABLE=1 tar -czf "$dir/Stillvale-macOS-arm64.app.tar.gz" -C "$(dirname "$app")" Stillvale.app
      ;;
    Linux)
      (cd "$source" && npx tauri build --bundles deb --config "$out/test.json" -- "${cargo[@]}")
      cp "$CARGO_TARGET_DIR"/release/bundle/deb/*.deb "$dir/Stillvale-Linux-x64.deb"
      ;;
    *)
      (cd "$source" && npx tauri build --bundles nsis --config "$(cygpath -m "$out/test.json")" -- "${cargo[@]}")
      cp "$CARGO_TARGET_DIR"/release/bundle/nsis/*.exe "$dir/Stillvale-Windows-x64.exe"
      7z e -y -o"$dir" "$dir/Stillvale-Windows-x64.exe" stillvale.exe >/dev/null
      mv "$dir/stillvale.exe" "$dir/Stillvale-Windows-x64.update"
      ;;
  esac
}

build update-test/0.9.0-source 0.9.0
build . "$version"
build . "$next"
# dpkg cannot tell that a page fails to load, so Linux tests a program that fails to start.
if [ "$(uname)" = Linux ]; then
  dpkg-deb -R "$out/$next/Stillvale-Linux-x64.deb" "$out/broken"
  sed -i "s/^Version: .*/Version: $broken/" "$out/broken/DEBIAN/control"
  printf '#!/bin/sh\nexit 1\n' >"$out/broken/usr/bin/stillvale"
  mkdir "$out/$broken"
  dpkg-deb -b "$out/broken" "$out/$broken/Stillvale-Linux-x64.deb"
else
  build . "$broken"
fi

for dir in "$version" "$next" "$broken"; do
  for file in Stillvale-macOS-arm64.app.tar.gz Stillvale-Linux-x64.deb Stillvale-Windows-x64.exe Stillvale-Windows-x64.update; do
    [ -f "$out/$dir/$file" ] || echo "not built here" >"$out/$dir/$file"
  done
  TAURI_SIGNING_PRIVATE_KEY=$(cat "$out/good.key") node scripts/manifest.cjs "$out/$dir" "$dir" http://127.0.0.1:8321/files/$dir
done
mkdir "$out/bad-key" && cp "$out/$next"/Stillvale-* "$out/bad-key"
TAURI_SIGNING_PRIVATE_KEY=$(cat "$out/bad.key") node scripts/manifest.cjs "$out/bad-key" "$next" http://127.0.0.1:8321/files/bad-key
