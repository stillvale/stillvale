# Stillvale

A small offline desktop gallery for photographs and game-inspired illustrations. Browse by game or subject, search across titles and tags, favorite a scene, or bring your own images. The Rust and Tauri 2 app uses the operating system's webview. The entire collection ships inside the app. No account, telemetry, backend or runtime network access is needed.

![Stillvale library featuring No Way Back](docs/library.png)

## Inside the collection

The library contains 30 wallpapers across 13 games. **Characters** filters to six original AI-assisted illustrations, each pairing a fictional character with an environment. Select a game to see its character art, photographs and landscape illustrations together. Search by character, title, subject or game.

| Character | Scene | Game inspiration |
| --- | --- | --- |
| Mara | No Way Back | The Last of Us |
| Ivo | The Ninth Stair | Hogwarts Legacy |
| Sora | Cut the Wire | Valorant |
| Veyra | Oath of Winter | League of Legends |
| Hale | Radio Silence | Call of Duty: Modern Warfare |
| Ren | Wind in the Reeds | Ghost of Tsushima |

Open **Photos** for the six photographs in their original JPEG resolutions. The info icon beside the location shows the photographer, source and terms offline. See [artwork credits](ARTWORK.md) for all images. The 18 earlier illustrations are available in Library. None of the images are official game assets.

![Stillvale game collections](docs/games.png)

Use the left and right arrow keys to move through the current results, including in expanded preview. Shuffle picks a different scene within the current filters. Try searching for `LoL`, `COD`, `RDR2` or `GoW`.

## Install

Open **Releases** on the GitHub repository and choose the matching asset when a release is available. Development builds are also available as artifacts from successful **Desktop builds** runs. If there is no published build yet, follow the source instructions below.

| System | File | Installation |
| --- | --- | --- |
| macOS, Apple Silicon | Stillvale-macOS-arm64.zip | Extract, drag Stillvale into Applications and launch. Intel users can build from source on an Intel Mac. |
| Windows 10/11 x64 | Stillvale-Windows-x64.exe | Run the installer. Microsoft Edge WebView2 Runtime must already be installed. |
| Ubuntu 24.04 x64 | Stillvale-Linux-x64.deb | Run `sudo apt install ./Stillvale-Linux-x64.deb` from the download directory. Other distributions may require a source build. |

The Mac build is ad hoc signed and unnotarized. Windows builds lack a publisher signature. Gatekeeper or SmartScreen may block a download. Check its SHA-256 against the release checksums or build from reviewed source. Installing missing operating system dependencies may require network access.

## Use the gallery

Choose a thumbnail to change the banner. The expand button opens an unobstructed preview of the whole image. Click or press Escape to close. Use the heart to save a favorite locally. Search terms combine across title, game and categories. Try `rain night` or `mountains autumn`.

**Set wallpaper** renders to the pixel dimensions reported by the screen containing the window, up to 8192 pixels per side and 36 MP. The sliders button opens **Desktop preview**. Fill screen crops to the display. Adjust the visible area with the slider, then choose Done to save the position for that image and screen size. Reset restores the suggested crop. Escape cancels changes. Fit image preserves the whole picture with black borders as needed. The banner is a wide crop. The 24 illustrated PNGs are 1672 × 941, so high-resolution output is resampled. Move the window onto the target screen before applying. The app does not offer independent monitor assignments or restore the previous wallpaper.

![Desktop framing controls](docs/framing.png)

**Import** accepts one JPEG or PNG at a time, up to 64 MiB, 40 MP and 16,384 pixels per side with a 200 MB decoded data limit. The original stays untouched. Stillvale honors orientation and stores a high-quality JPEG copy with transparency flattened onto black. Filter by **My imports** to find it again. The interface stores favorites in webview local storage.

Local copies and metadata live in the following folders. The desktop subfolder caches one rendered JPEG per selection, mode, resolution and app version. Keep the current wallpaper file in place. To remove an import, close the app and remove the matching user JSON and JPEG pair after checking the title in the JSON.

- macOS — `~/Library/Application Support/studio.stillvale.desktop/library`
- Windows — `%LOCALAPPDATA%\studio.stillvale.desktop\library`
- Linux — `$XDG_DATA_HOME/studio.stillvale.desktop/library`, normally `~/.local/share/studio.stillvale.desktop/library`

## Desktop integration

| Desktop | Behavior and requirements |
| --- | --- |
| macOS | AppKit via the system JavaScript for Automation interpreter sets the main screen in the current Space. Other Spaces may keep their backgrounds. |
| Windows | SystemParametersInfoW updates the desktop. Windows policy, multi-display layout and existing background placement settings can affect the result. |
| GNOME and Cinnamon | Needs gsettings, the desktop’s background schema and an active session bus. Updates the dark URI too when available. |
| KDE Plasma | Requires plasma-apply-wallpaperimage on PATH. Older versions may lack it. |
| Xfce | Requires xfconf-query and xfdesktop. Updates all existing backdrop last-image properties, including other workspaces and monitors. Set a background once in Desktop Settings if none exist. |
| MATE | Requires gsettings and the org.mate.background schema. |

Linux detection uses XDG_CURRENT_DESKTOP or DESKTOP_SESSION. Run as the logged-in graphical user. Desktop-specific tools may work on Wayland or X11. Standalone compositors such as Sway and Hyprland, headless sessions and sandboxed distributions are not directly supported. On unknown desktops the error gives the rendered file path for manual use. Desktop slideshow settings can replace a static wallpaper.

## Develop and build

Install stable Rust and Cargo, then the Tauri CLI. macOS needs Xcode Command Line Tools. Windows needs MSVC C++ Build Tools, a Windows SDK and WebView2. On Ubuntu 24.04 install the following packages.

```sh
sudo apt install build-essential curl pkg-config libssl-dev libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev libxdo-dev patchelf
```

Run in the project root. There is no frontend bundler or server to start.

```sh
cargo install tauri-cli --version "^2" --locked
cargo tauri dev
cargo test --release --locked
cargo tauri build
```

Find packages in `target/release/bundle`. To match CI, add `--bundles app` on macOS, `--bundles nsis` on Windows or `--bundles deb` on Linux. CI signs the Mac bundle locally before zipping it. See [.github/workflows/build.yml](.github/workflows/build.yml).

### Check the interface

With Node 22 or later, run these browser tests. Chromium uses a simulated native bridge. Set SCREENSHOT=1 to regenerate the README screenshot.

```sh
npm install --no-save --package-lock=false playwright@1.56.1
npx playwright install chromium
node tests/ui.cjs
```

On a logged-in desktop, `cargo run --release --locked --features smoke-test` opens the real gallery, renders the first image into the local cache, verifies the file and exits. This feature compiles out the desktop setter. Never distribute a smoke-test build. On macOS, `cargo test --release appkit_probe -- --ignored` performs a read-only display check.

For a manual end-to-end test, record the current background, import a JPEG and a transparent PNG, restart, apply both modes, check the actual desktop and restore the previous background in system settings. Run on each supported desktop before claiming verified support.

### Release and contribute

Pushes and pull requests run the Rust and browser tests and build all three packages. To publish, align Cargo.toml, Cargo.lock and tauri.conf.json versions, then push a matching tag such as `v0.4.0`. The workflow creates a GitHub Release with all packages and SHA-256 checksums after all builds succeed.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the catalog format and [ARTWORK.md](ARTWORK.md) for individual credits and rights. Code is [MIT licensed](LICENSE). This independent project is unaffiliated with game studios or publishers.
