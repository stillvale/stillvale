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

You only need the command once. Stillvale keeps itself up to date after that:

- **macOS and Windows:** when you open Stillvale, it downloads new versions in the background. The update is in place the next time you open it.
- **Debian and Ubuntu:** a system service checks for new versions every six hours and installs them with `apt`. An open window keeps running, and you get the new version the next time you open Stillvale. To turn this off, run `sudo systemctl disable --now stillvale-update.timer`.

The version is next to the logo, and a message tells you when it changes.

Every update is checked against a signature before it is installed. If a new version doesn't start on your computer, Stillvale goes back to the one you had. Your imported wallpapers, favorites, and settings are kept.

An **Update** button appears if Stillvale can't update by itself, for example when an administrator installed it on a shared Mac. Version 0.9.0 always needs the button, and version 0.8.1 needs the install command one more time.

Installing on Debian and Ubuntu asks for your password.

Stillvale only goes online to get updates from GitHub. Everything else works offline, and your wallpapers never leave your computer.

To uninstall, use **Settings > Apps** on Windows, move Stillvale from Applications to the Trash on macOS, or run `sudo apt remove stillvale` on Debian and Ubuntu.

## Commands

You don't need these, because Stillvale updates itself. They work in any terminal after you install with one of the commands above.

| Command | What it does |
| --- | --- |
| `stillvale` | Open the app |
| `stillvale update` | Install the latest stable release now |
| `stillvale update --latest` | Same as `stillvale update` |
| `stillvale update --check` | Look for a new version without installing it |
| `stillvale version` | Show the installed version |
| `stillvale --help` | List the commands |

If the app is open during an update, close it and open it again to get the new version. On Debian and Ubuntu, `stillvale update` asks for your password.

The macOS command adds `~/.local/bin` to your `PATH` if it isn't there yet. If you got this version through an automatic update, run the install command once to add the `stillvale` command on macOS and Windows.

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
