# Stillvale

Stillvale is an offline wallpaper app for macOS, Windows, and Linux. Browse wallpapers inspired by video games, preview them on your screen, and set one as your desktop background. You can also import your own JPG and PNG files.

Stillvale uses Rust and Tauri for the desktop app, with HTML, CSS, and JavaScript for the interface.

![Stillvale desktop app showing the wallpaper gallery and Set wallpaper button](docs/library.png)

| Browse by game | Preview the crop |
| --- | --- |
| [![Game collections](docs/games.png)](docs/games.png) | [![Desktop preview and framing controls](docs/framing.png)](docs/framing.png) |

## Run it locally

Install [Rust and Cargo](https://rustup.rs/) and the [Tauri prerequisites for your operating system](https://v2.tauri.app/start/prerequisites/).

Open a terminal in the project folder, where `Cargo.toml` is located, and run the following command.

```sh
cargo run --locked
```

The first run downloads dependencies and compiles the app. After that, you can use Stillvale offline.

On Linux, automatic wallpaper changes work with GNOME, KDE Plasma, Cinnamon, MATE, and Xfce. On other desktops, select the image in your system settings.

## Build an installer

```sh
cargo install tauri-cli --version "^2" --locked
cargo tauri build
```

The build files are in `target/release/bundle/`.

[MIT license](LICENSE) · [Artwork credits](ARTWORK.md)
