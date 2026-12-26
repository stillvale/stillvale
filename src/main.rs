#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
#[cfg(any(not(feature = "smoke-test"), test))]
mod desktop;
mod update;
use base64::{engine::general_purpose::STANDARD, Engine};
use image::{
    imageops::FilterType, DynamicImage, GenericImageView, ImageDecoder, ImageFormat, ImageReader,
};
use std::{
    fs,
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};
use tauri::{AppHandle, Manager};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_updater::UpdaterExt;
type Result<T> = std::result::Result<T, String>;
fn err(e: impl std::fmt::Display) -> String {
    e.to_string()
}
fn folder(app: &AppHandle) -> Result<PathBuf> {
    let p = app
        .path()
        .app_local_data_dir()
        .map_err(err)?
        .join("library");
    fs::create_dir_all(&p).map_err(err)?;
    Ok(p)
}
fn stamp() -> Result<u128> {
    Ok(SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(err)?
        .as_nanos())
}
fn valid(id: &str) -> bool {
    !id.is_empty() && id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
}
fn decode(data: &[u8]) -> Result<DynamicImage> {
    let reader = ImageReader::new(std::io::Cursor::new(data))
        .with_guessed_format()
        .map_err(err)?;
    if !matches!(reader.format(), Some(ImageFormat::Png | ImageFormat::Jpeg)) {
        return Err("Choose a valid PNG or JPEG image.".into());
    }
    let mut decoder = reader.into_decoder().map_err(err)?;
    let (w, h) = decoder.dimensions();
    if w == 0
        || h == 0
        || w > 16384
        || h > 16384
        || u64::from(w) * u64::from(h) > 40_000_000
        || decoder.total_bytes() > 200_000_000
    {
        return Err("Image exceeds the 40 MP or 16,384 px limit.".into());
    }
    let orientation = decoder.orientation().map_err(err)?;
    let mut img = DynamicImage::from_decoder(decoder).map_err(err)?;
    img.apply_orientation(orientation);
    if img.color().has_alpha() {
        let mut bg = img.to_rgb8();
        for (p, a) in bg.pixels_mut().zip(img.to_rgba8().pixels()) {
            for c in &mut p.0 {
                *c = ((*c as u16 * a[3] as u16) / 255) as u8;
            }
        }
        return Ok(bg.into());
    }
    Ok(img)
}
fn jpeg(img: &DynamicImage) -> Result<Vec<u8>> {
    let mut bytes = vec![];
    image::codecs::jpeg::JpegEncoder::new_with_quality(&mut bytes, 96)
        .encode_image(&img.to_rgb8())
        .map_err(err)?;
    Ok(bytes)
}
fn asset_path(id: &str) -> String {
    format!("art/{id}.jpg")
}
fn read(app: &AppHandle, id: &str) -> Result<DynamicImage> {
    if !valid(id) {
        return Err("Invalid wallpaper identifier.".into());
    }
    if id.starts_with("user-") {
        let dir = folder(app)?;
        let png = dir.join(format!("{id}.png"));
        let path = if png.try_exists().map_err(err)? {
            png
        } else {
            dir.join(format!("{id}.jpg"))
        };
        return decode(&fs::read(path).map_err(err)?);
    }
    let asset = app
        .asset_resolver()
        .get(asset_path(id))
        .ok_or("Artwork missing. Reinstall Stillvale.")?;
    decode(asset.bytes())
}
async fn worker<T: Send + 'static>(f: impl FnOnce() -> Result<T> + Send + 'static) -> Result<T> {
    tauri::async_runtime::spawn_blocking(f).await.map_err(err)?
}
#[derive(serde::Serialize, serde::Deserialize)]
struct Entry {
    id: String,
    title: String,
    width: u32,
    height: u32,
}
fn save_import(dir: &Path, file: &Path) -> Result<Entry> {
    if fs::metadata(file).map_err(err)?.len() > 64 * 1024 * 1024 {
        return Err("Choose a file smaller than 64 MiB.".into());
    }
    let bytes = fs::read(file).map_err(err)?;
    let img = decode(&bytes)?;
    let extension = if bytes.starts_with(b"\x89PNG") {
        "png"
    } else {
        "jpg"
    };
    let id = format!("user-{}", stamp()?);
    let entry = Entry {
        id: id.clone(),
        title: file
            .file_stem()
            .unwrap_or_default()
            .to_string_lossy()
            .into_owned(),
        width: img.width(),
        height: img.height(),
    };
    let original = dir.join(format!("{id}.{extension}"));
    fs::write(&original, bytes).map_err(err)?;
    if let Err(error) = fs::write(
        dir.join(format!("{id}.json")),
        serde_json::to_vec(&entry).map_err(err)?,
    ) {
        let _ = fs::remove_file(original);
        return Err(err(error));
    }
    Ok(entry)
}
#[tauri::command]
async fn import_image(app: AppHandle) -> Result<Option<Entry>> {
    worker(move || {
        let Some(file) = app
            .dialog()
            .file()
            .add_filter("Wallpaper", &["jpg", "jpeg", "png"])
            .blocking_pick_file()
        else {
            return Ok(None);
        };
        save_import(&folder(&app)?, &file.into_path().map_err(err)?).map(Some)
    })
    .await
}
#[tauri::command]
async fn library(app: AppHandle) -> Result<Vec<Entry>> {
    worker(move || {
        let mut entries: Vec<Entry> = vec![];
        for file in fs::read_dir(folder(&app)?).map_err(err)? {
            let path = file.map_err(err)?.path();
            if path.extension().is_some_and(|s| s == "json") {
                entries.push(
                    serde_json::from_slice(&fs::read(&path).map_err(err)?)
                        .map_err(|_| format!("Damaged library record: {}", path.display()))?,
                );
            }
        }
        entries.sort_by(|a, b| b.id.cmp(&a.id));
        Ok(entries)
    })
    .await
}
#[tauri::command]
async fn preview(app: AppHandle, id: String, small: bool) -> Result<String> {
    worker(move || {
        let img = read(&app, &id)?;
        let (w, h) = if small { (480, 300) } else { (5120, 3200) };
        let pic = if img.width() > w || img.height() > h {
            img.resize(w, h, FilterType::Lanczos3)
        } else {
            img
        };
        Ok(format!(
            "data:image/jpeg;base64,{}",
            STANDARD.encode(jpeg(&pic)?)
        ))
    })
    .await
}
fn render(img: DynamicImage, w: u32, h: u32, fit: bool, focus: u32) -> Result<DynamicImage> {
    if w == 0 || h == 0 || w > 8192 || h > 8192 || u64::from(w) * u64::from(h) > 36_000_000 {
        return Err("Unsupported display size. Choose a resolution up to 8K.".into());
    }
    if img.dimensions() == (w, h) {
        return Ok(img);
    }
    if !fit {
        let (a, b) = img.dimensions();
        let scale = (a as f64 / w as f64).min(b as f64 / h as f64);
        let (x, y) = (
            ((scale * w as f64).round() as u32).clamp(1, a),
            ((scale * h as f64).round() as u32).clamp(1, b),
        );
        let crop = img.crop_imm(
            (a - x) * focus.min(100) / 100,
            (b - y) * focus.min(100) / 100,
            x,
            y,
        );
        return Ok(if (x, y) == (w, h) {
            crop
        } else {
            crop.resize_exact(w, h, FilterType::Lanczos3)
        });
    }
    let scaled = img.resize(w, h, FilterType::Lanczos3);
    if scaled.dimensions() == (w, h) {
        return Ok(scaled);
    }
    let mut canvas = image::RgbImage::new(w, h);
    image::imageops::overlay(
        &mut canvas,
        &scaled.to_rgb8(),
        ((w - scaled.width()) / 2).into(),
        ((h - scaled.height()) / 2).into(),
    );
    Ok(canvas.into())
}
fn write_wallpaper(img: &DynamicImage, path: &Path) -> Result<()> {
    let tmp = path.with_extension(format!("{}.tmp", stamp()?));
    let result = img
        .save_with_format(&tmp, ImageFormat::Png)
        .map_err(err)
        .and_then(|_| fs::rename(&tmp, path).map_err(err));
    if result.is_err() {
        let _ = fs::remove_file(tmp);
    }
    result
}
#[tauri::command]
fn display_size(window: tauri::WebviewWindow) -> Result<Option<(u32, u32)>> {
    Ok(window.current_monitor().map_err(err)?.map(|monitor| {
        let size = monitor.size();
        (size.width, size.height)
    }))
}
#[tauri::command]
async fn apply(
    app: AppHandle,
    id: String,
    width: u32,
    height: u32,
    fit: bool,
    focus: u32,
) -> Result<()> {
    worker(move || {
        let focus = if fit { 50 } else { focus.min(100) };
        if !valid(&id) {
            return Err("Invalid wallpaper identifier.".into());
        }
        let dir = folder(&app)?.join("desktop");
        fs::create_dir_all(&dir).map_err(err)?;
        // Keep OS references valid across restarts without accumulating a copy per click.
        let path = dir.join(format!(
            "4k-{}-{id}-{width}x{height}-{fit}-{focus}.png",
            env!("CARGO_PKG_VERSION")
        ));
        if !path.is_file() {
            let img = render(read(&app, &id)?, width, height, fit, focus)?;
            write_wallpaper(&img, &path)?;
        }
        #[cfg(feature = "smoke-test")]
        {
            let output = decode(&fs::read(&path).map_err(err)?)?;
            assert_eq!(output.dimensions(), (width, height));
            println!("Verified native gallery and rendered {id} at {width}x{height}");
            app.exit(0);
            Ok(())
        }
        #[cfg(not(feature = "smoke-test"))]
        desktop::set(&path)
    })
    .await
}
#[tauri::command]
fn version(app: AppHandle) -> String {
    app.package_info().version.to_string()
}
#[tauri::command]
async fn check_update(app: AppHandle) -> Result<Option<String>> {
    if update::started(app.config()) {
        return Ok(None);
    }
    let update = app.updater().map_err(err)?.check().await.map_err(err)?;
    Ok(update
        .map(|update| update.version)
        .filter(|version| !update::rejected(app.config(), version)))
}
#[tauri::command]
async fn install_update(app: AppHandle) -> Result<()> {
    let update = app.updater().map_err(err)?.check().await.map_err(err)?;
    if let Some(update) = update {
        update
            .download_and_install(|_, _| {}, || {})
            .await
            .map_err(err)?;
        // Windows never gets here, its installer closes and reopens the app.
        app.restart();
    }
    Ok(())
}
fn main() {
    let context = tauri::generate_context!();
    match std::env::args().nth(1).as_deref() {
        Some("--version") => return println!("{}", context.package_info().version),
        Some("--update") => {
            if let Err(e) = update::download(context.config()) {
                eprintln!("{e}");
                std::process::exit(1);
            }
            return;
        }
        _ => update::launch(context.config()),
    }
    let builder = tauri::Builder::default();
    #[cfg(feature = "smoke-test")]
    let builder = builder
        .on_page_load(|window, payload| {
            if matches!(payload.event(), tauri::webview::PageLoadEvent::Finished) {
                window.eval(include_str!("../tests/smoke.js")).unwrap();
            }
        })
        .setup(|app| {
            let handle = app.handle().clone();
            std::thread::spawn(move || {
                std::thread::sleep(std::time::Duration::from_secs(25));
                eprintln!("Timed out waiting for the gallery to render");
                handle.exit(1);
            });
            Ok(())
        });
    builder
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .invoke_handler(tauri::generate_handler![
            library,
            preview,
            import_image,
            display_size,
            apply,
            version,
            check_update,
            install_update
        ])
        .run(context)
        .expect("Unable to launch Stillvale");
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn catalog_decodes() {
        let entries: Vec<serde_json::Value> =
            serde_json::from_str(include_str!("../ui/catalog.json")).unwrap();
        let mut ids = std::collections::HashSet::new();
        assert!(entries.len() >= 4);
        for item in &entries {
            let id = item["id"].as_str().unwrap();
            assert!(valid(id) && !id.starts_with("user-") && ids.insert(id));
            assert!(!item["tags"].as_array().unwrap().is_empty());
            for key in ["game", "title"] {
                assert!(!item[key].as_str().unwrap().is_empty())
            }
            let file = asset_path(id);
            let img = decode(&fs::read(format!("ui/{file}")).unwrap()).unwrap();
            assert_eq!(id.starts_with("photo-"), item["photo"].is_object());
            if id.starts_with("photo-") {
                for field in ["author", "original", "license", "source", "location"] {
                    assert!(!item["photo"][field].as_str().unwrap().is_empty());
                }
            }
            assert!(img.width() >= 3840 && img.height() >= 2160, "{file}");
            let thumb = decode(&fs::read(format!("ui/thumbs/{id}.jpg")).unwrap()).unwrap();
            assert_eq!(thumb.width(), 640);
            assert!(
                (thumb.height() as f64 - 640.0 * img.height() as f64 / img.width() as f64).abs()
                    <= 0.5
            );
            assert!(include_str!("../ARTWORK.md").contains(&file));
        }
    }
    #[test]
    fn rejects_bad_input() {
        assert!(!valid("../escape"));
        assert!(!valid(""));
        assert!(decode(b"fake.jpg").is_err());
        assert!(render(DynamicImage::new_rgb8(1, 1), 0, 12, false, 50).is_err());
        assert!(render(DynamicImage::new_rgb8(1, 1), 8192, 8192, false, 50).is_err());
    }
    #[test]
    fn photo_crop() {
        let gradient = DynamicImage::ImageRgb8(image::RgbImage::from_fn(10, 10, |_, y| {
            image::Rgb([y as u8, 0, 0])
        }));
        let horizontal = DynamicImage::ImageRgb8(image::RgbImage::from_fn(10, 10, |x, _| {
            image::Rgb([x as u8, 0, 0])
        }));
        for (focus, expected) in [(0, 0), (50, 4), (100, 8)] {
            let wallpaper = render(gradient.clone(), 10, 2, false, focus).unwrap();
            assert_eq!(wallpaper.get_pixel(0, 0)[0], expected);
            let portrait = render(horizontal.clone(), 2, 10, false, focus).unwrap();
            assert_eq!(portrait.get_pixel(0, 0)[0], expected);
        }
    }
    #[test]
    fn crop_and_fit() {
        let img =
            DynamicImage::ImageRgb8(image::RgbImage::from_pixel(8, 4, image::Rgb([255, 0, 0])));
        let fill = render(img.clone(), 4, 8, false, 50).unwrap();
        assert_eq!(fill.dimensions(), (4, 8));
        assert_eq!(fill.get_pixel(0, 0)[0], 255);
        let fit = render(img.clone(), 4, 8, true, 50).unwrap();
        assert_eq!(fit.get_pixel(0, 0)[0], 0);
        assert_eq!(fit.get_pixel(2, 4)[0], 255);
        assert_eq!(
            render(img, 3440, 1440, false, 50).unwrap().dimensions(),
            (3440, 1440)
        );
    }
    #[test]
    fn four_k_export_preserves_pixels() {
        let source = decode(&fs::read("ui/art/cast-crossing.jpg").unwrap()).unwrap();
        let expected = source.crop_imm(
            (source.width() - 3840) / 2,
            (source.height() - 2160) / 2,
            3840,
            2160,
        );
        let output = render(source, 3840, 2160, false, 50).unwrap();
        let path = std::env::temp_dir().join(format!("stillvale-{}.png", stamp().unwrap()));
        write_wallpaper(&output, &path).unwrap();
        let bytes = fs::read(&path).unwrap();
        fs::remove_file(path).unwrap();
        assert_eq!(image::guess_format(&bytes).unwrap(), ImageFormat::Png);
        let decoded = decode(&bytes).unwrap();
        assert_eq!(decoded.dimensions(), (3840, 2160));
        assert!(decoded.as_bytes() == expected.as_bytes());
    }
    #[test]
    fn imports_png_and_jpeg() {
        let dir = std::env::temp_dir().join(format!("stillvale-{}", stamp().unwrap()));
        fs::create_dir(&dir).unwrap();
        for ext in ["png", "jpg"] {
            let path = dir.join(format!("a & b.{ext}"));
            DynamicImage::new_rgb8(87, 41).save(&path).unwrap();
            let record = save_import(&dir, &path).unwrap();
            assert_eq!(record.title, "a & b");
            let bytes = fs::read(dir.join(format!("{}.{ext}", record.id))).unwrap();
            assert_eq!(decode(&bytes).unwrap().dimensions(), (87, 41));
            assert_eq!(bytes, fs::read(&path).unwrap());
        }
        fs::remove_dir_all(dir).unwrap();
    }
}
