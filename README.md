# Stillvale

Stillvale is an offline wallpaper app for macOS, Windows, and Linux. Browse wallpapers inspired by video games, preview them on your screen, and set one as your desktop background. You can also import your own JPG and PNG files.

Stillvale uses Rust and Tauri for the desktop app, with HTML, CSS, and JavaScript for the interface.

![Stillvale desktop app showing the wallpaper gallery and Set wallpaper button](docs/library.png)

| Browse by game | Preview the crop |
| --- | --- |
| [![Game collections](docs/games.png)](docs/games.png) | [![Desktop preview and framing controls](docs/framing.png)](docs/framing.png) |

## Install

Open a terminal, paste the command for your system, and press Enter. It downloads the latest version of Stillvale, checks that the download is intact, and installs it. You don't need any developer tools.

**macOS (Apple Silicon), Debian, and Ubuntu**

```sh
curl -fsSL https://stillvale.github.io/install.sh | sh
```

**Windows 10 and 11** (in PowerShell)

```powershell
irm https://stillvale.github.io/install.ps1 | iex
```

Then open Stillvale from your applications or Start menu.

You only need the command once. When a new version is out, an **Update** button appears at the top of the app. Click it, and Stillvale installs the new version and reopens. Your imported wallpapers are kept. Version 0.8.1 doesn't have the button, so run the command one more time to move on from it.

On Debian and Ubuntu, installing and updating ask for your password.

Stillvale asks GitHub for the latest version each time it opens. Everything else works offline, and your wallpapers never leave your computer.

To uninstall, use **Settings > Apps** on Windows, move Stillvale from Applications to the Trash on macOS, or run `sudo apt remove stillvale` on Debian and Ubuntu.

## Run it from source

Install [Rust and Cargo](https://rustup.rs/) and the [Tauri prerequisites for your operating system](https://v2.tauri.app/start/prerequisites/).

Open a terminal in the project folder, where `Cargo.toml` is located, and run the following command.

```sh
cargo run --locked
```

The first run downloads dependencies and compiles the app. After that, you can use Stillvale offline.

On Linux, automatic wallpaper changes work with GNOME, KDE Plasma, Cinnamon, MATE, and Xfce. On other desktops, select the image in your system settings.

On Windows, the app needs Microsoft's WebView2 runtime, which Windows 11 and most Windows 10 PCs already have. The installer works offline when WebView2 is present and downloads it when it is missing. To set up a PC that has neither WebView2 nor internet access, copy over the free [Evergreen Standalone Installer](https://developer.microsoft.com/microsoft-edge/webview2/#download-section) and run it first.

The Linux package supports Debian 12, Ubuntu 22.04, and newer releases.

## Build an installer

```sh
cargo install tauri-cli --version "^2" --locked
cargo tauri build
```

The build files are in `target/release/bundle/`.

GitHub Actions installs each package on Windows, Debian, and Ubuntu, then imports an image and sets it as the wallpaper. To run the same check on an installed copy, use `node tests/native.cjs <path to the app>`. The [workflow](.github/workflows/build.yml) lists the tools it needs. Your wallpaper will change.

[MIT license](LICENSE) · [Artwork credits](ARTWORK.md)
