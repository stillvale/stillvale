// Keeps the installed app up to date without asking.
//
// On macOS and Windows the app starts itself with --update in the background to
// download and check the next version, and the following launch swaps it in.
// On Debian and Ubuntu a systemd timer runs --update as root and apt installs it.
// `stillvale update` does the same steps right away.
use super::{err, Result};
use base64::{engine::general_purpose::STANDARD, Engine};
use minisign_verify::{PublicKey, Signature};
use semver::Version;
use std::{
    collections::HashMap,
    fs::{self, File},
    io::{Read, Write},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    time::{Duration, Instant},
};
use tauri::Config;

#[cfg(target_os = "macos")]
const PACKAGE: &str = "darwin-aarch64";
#[cfg(target_os = "linux")]
const PACKAGE: &str = "linux-x86_64";
// The bare executable. "windows-x86_64" is the installer that 0.9.0 looks for.
#[cfg(windows)]
const PACKAGE: &str = "windows-x86_64-app";

#[cfg(target_os = "macos")]
const NAME: &str = "Stillvale.app";
#[cfg(windows)]
const NAME: &str = "stillvale.exe";

#[derive(serde::Deserialize)]
#[serde(rename_all = "camelCase")]
struct Settings {
    pubkey: String,
    endpoints: Vec<String>,
    #[serde(default)]
    dangerous_insecure_transport_protocol: bool,
}
#[derive(serde::Deserialize)]
struct Release {
    version: Version,
    platforms: HashMap<String, Package>,
}
#[derive(serde::Deserialize)]
struct Package {
    url: String,
    signature: String,
}

/// The installed app, or nothing for a development build.
fn installed() -> Option<PathBuf> {
    let exe = std::env::current_exe().ok()?;
    #[cfg(target_os = "macos")]
    return exe
        .ancestors()
        .find(|p| p.ends_with(NAME))
        .map(Path::to_path_buf);
    #[cfg(windows)]
    return exe.with_file_name("uninstall.exe").exists().then_some(exe);
    #[cfg(target_os = "linux")]
    return (exe == Path::new("/usr/bin/stillvale")).then_some(exe);
}
fn folder(config: &Config) -> Option<PathBuf> {
    if cfg!(target_os = "linux") {
        return Some("/var/lib/stillvale".into());
    }
    Some(
        dirs::data_local_dir()?
            .join(&config.identifier)
            .join("update"),
    )
}
fn current(config: &Config) -> Result<Version> {
    Version::parse(config.version.as_deref().unwrap_or_default()).map_err(err)
}
fn noted(note: &Path, version: &str) -> bool {
    fs::read_to_string(note).is_ok_and(|v| v == version)
}
/// A failed version is tried again after a day.
fn failed_today(dir: &Path) -> Option<String> {
    let note = dir.join("failed");
    let age = fs::metadata(&note).ok()?.modified().ok()?.elapsed().ok()?;
    (age < Duration::from_secs(24 * 60 * 60))
        .then(|| fs::read_to_string(note).ok())
        .flatten()
}
/// A version that could not run on this computer is never offered again.
pub fn rejected(config: &Config, version: &str) -> bool {
    folder(config).is_some_and(|dir| noted(&dir.join("rejected"), version))
}

fn verify(bytes: &[u8], signature: &str, pubkey: &str, version: &Version) -> Result<()> {
    let text = |s: &str| String::from_utf8(STANDARD.decode(s).map_err(err)?).map_err(err);
    let signature = Signature::decode(&text(signature)?).map_err(err)?;
    PublicKey::decode(&text(pubkey)?)
        .map_err(err)?
        .verify(bytes, &signature, false)
        .map_err(err)?;
    // The release file itself is not signed, so an old package could be passed off as new.
    let signed = signature
        .trusted_comment()
        .split('\t')
        .find_map(|field| field.strip_prefix("version:"));
    if signed != Some(version.to_string().as_str()) {
        return Err(format!("Signed for {signed:?}, not {version}."));
    }
    Ok(())
}
/// Makes sure the new version runs on this computer.
fn probe(exe: &Path, version: &Version) -> Result<()> {
    // Antivirus software can hold on to a new program for a moment.
    for wait in [0, 5, 20] {
        std::thread::sleep(Duration::from_secs(wait));
        if ask_version(exe).is_ok_and(|v| v.trim() == version.to_string()) {
            return Ok(());
        }
    }
    Err(format!("Version {version} does not run here."))
}
fn ask_version(exe: &Path) -> std::io::Result<String> {
    let mut child = Command::new(exe)
        .arg("--version")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()?;
    let start = Instant::now();
    while child.try_wait()?.is_none() {
        if start.elapsed() > Duration::from_secs(60) {
            child.kill()?;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    let mut output = String::new();
    if let Some(mut stdout) = child.stdout.take() {
        stdout.read_to_string(&mut output)?;
    }
    Ok(output)
}
fn write(path: &Path, bytes: &[u8]) -> Result<()> {
    let mut file = File::create(path).map_err(err)?;
    file.write_all(bytes).map_err(err)?;
    // A power cut must not leave a half-written app that looks complete.
    file.sync_all().map_err(err)
}
#[cfg(not(windows))]
fn run(tool: &str, args: &[&str]) -> Result<String> {
    let out = Command::new(tool)
        .args(args)
        .env("DEBIAN_FRONTEND", "noninteractive")
        .env("NEEDRESTART_SUSPEND", "1")
        .output()
        .map_err(|e| format!("Cannot run {tool}: {e}"))?;
    if !out.status.success() {
        let message = String::from_utf8_lossy(&out.stderr).into_owned();
        return Err(format!(
            "{tool} failed ({}). {}",
            out.status,
            message.trim()
        ));
    }
    Ok(String::from_utf8_lossy(&out.stdout).into_owned())
}

const OFFLINE: &str = "Could not reach GitHub. Check your internet connection.";

fn place(config: &Config) -> Result<(PathBuf, PathBuf)> {
    installed()
        .zip(folder(config))
        .ok_or_else(|| "Only an installed copy can update itself.".into())
}
/// Makes sure that only one update runs at a time.
fn lock(dir: &Path, wait: bool) -> Result<Option<File>> {
    fs::create_dir_all(dir).map_err(err)?;
    let lock = File::create(dir.join("lock")).map_err(err)?;
    if lock.try_lock().is_err() {
        if !wait {
            return Ok(None);
        }
        println!("Waiting for another update to finish.");
        lock.lock().map_err(err)?;
    }
    let _ = fs::remove_dir_all(dir.join("discarded"));
    #[cfg(target_os = "linux")]
    if run(
        "dpkg-query",
        &["-W", "-f", "${db:Status-Abbrev}", "stillvale"],
    )? != "ii "
    {
        // Finish an installation that a shutdown interrupted.
        run("dpkg", &["--force-confold", "--configure", "-a"])?;
    }
    Ok(Some(lock))
}
/// Where releases come from.
struct Source {
    client: reqwest::blocking::Client,
    settings: Settings,
}
impl Source {
    fn new(config: &Config) -> Result<Self> {
        let settings = config.plugins.0.get("updater").cloned().unwrap_or_default();
        let settings: Settings = serde_json::from_value(settings).map_err(err)?;
        // The same provider that tauri-plugin-updater installs.
        #[allow(deprecated)]
        let _ = rustls::crypto::ring::default_provider().install_default();
        let client = reqwest::blocking::Client::builder()
            .https_only(!settings.dangerous_insecure_transport_protocol)
            .connect_timeout(Duration::from_secs(30))
            .timeout(Duration::from_secs(2 * 60 * 60))
            .build()
            .map_err(err)?;
        Ok(Self { client, settings })
    }
    /// The latest release, or nothing when offline.
    fn latest(&self) -> Result<Option<Release>> {
        let endpoint = self.settings.endpoints.first();
        let check = self.client.get(endpoint.ok_or("No update address.")?);
        let Ok(response) = check.timeout(Duration::from_secs(60)).send() else {
            return Ok(None);
        };
        response
            .error_for_status()
            .and_then(|r| r.json())
            .map(Some)
            .map_err(err)
    }
    fn fetch(&self, app: &Path, dir: &Path, release: &Release) -> Result<()> {
        let package = release
            .platforms
            .get(PACKAGE)
            .ok_or("The release has no package for this system.")?;
        let bytes = self
            .client
            .get(&package.url)
            .send()
            .and_then(|r| r.error_for_status())
            .and_then(|r| r.bytes())
            .map_err(err)?;
        verify(
            &bytes,
            &package.signature,
            &self.settings.pubkey,
            &release.version,
        )
        .and_then(|_| prepare(app, dir, &bytes, &release.version))
        .inspect_err(|_| {
            let _ = fs::write(dir.join("failed"), release.version.to_string());
        })
    }
}

/// Gets the next version in the background, without asking.
pub fn download(config: &Config) -> Result<()> {
    let (app, dir) = place(config)?;
    let Some(_lock) = lock(&dir, false)? else {
        return Ok(());
    };
    let source = Source::new(config)?;
    let Some(release) = source.latest()? else {
        return Ok(());
    };
    let version = release.version.to_string();
    if release.version <= current(config)?
        || rejected(config, &version)
        || failed_today(&dir).is_some_and(|v| v == version)
        || noted(&dir.join("ready/version"), &version)
    {
        return Ok(());
    }
    source.fetch(&app, &dir, &release)
}
/// stillvale update --check
pub fn check(config: &Config) -> Result<()> {
    let release = Source::new(config)?.latest()?.ok_or(OFFLINE)?;
    let version = current(config)?;
    if release.version > version {
        println!(
            "Stillvale {} is available. You have {version}.",
            release.version
        );
        println!("To install it, run: stillvale update");
    } else {
        println!("Stillvale {version} is the latest version.");
    }
    Ok(())
}
/// stillvale update
pub fn install(config: &Config) -> Result<()> {
    let (app, dir) = place(config)?;
    #[cfg(target_os = "linux")]
    if unsafe { libc::geteuid() } != 0 {
        use std::os::unix::process::CommandExt;
        let error = Command::new("sudo").arg(app).arg("update").exec();
        return Err(format!("Run this as root. Could not start sudo: {error}"));
    }
    #[cfg(not(target_os = "linux"))]
    if !writable(&app) {
        return Err(format!("You are not allowed to change {}.", app.display()));
    }
    let _lock = lock(&dir, true)?;
    let source = Source::new(config)?;
    let release = source.latest()?.ok_or(OFFLINE)?;
    let version = release.version.to_string();
    if release.version <= current(config)? {
        println!("Stillvale {} is the latest version.", current(config)?);
        return Ok(());
    }
    if rejected(config, &version) {
        return Err(format!(
            "Stillvale {version} did not start on this computer, so the version you had was kept."
        ));
    }
    if !noted(&dir.join("ready/version"), &version) {
        println!("Downloading Stillvale {version}");
        source.fetch(&app, &dir, &release)?;
    }
    let _ = fs::remove_file(dir.join("failed"));
    #[cfg(not(target_os = "linux"))]
    if apply(&app, &dir).is_err() {
        println!(
            "Stillvale {version} is ready. It will be installed the next time you open the app."
        );
        return Ok(());
    }
    println!("Stillvale {version} is installed. If the app is open, close it and open it again.");
    Ok(())
}
#[cfg(not(target_os = "linux"))]
fn prepare(_: &Path, dir: &Path, bytes: &[u8], version: &Version) -> Result<()> {
    let ready = dir.join("ready");
    // First, so that a half-deleted update never looks complete.
    let _ = fs::remove_file(ready.join("version"));
    let _ = fs::remove_dir_all(&ready);
    fs::create_dir_all(&ready).map_err(err)?;
    let app = ready.join(NAME);
    #[cfg(windows)]
    write(&app, bytes)?;
    #[cfg(target_os = "macos")]
    {
        let archive = ready.join("app.tar.gz");
        write(&archive, bytes)?;
        let path = |p: &Path| p.to_string_lossy().into_owned();
        run(
            "/usr/bin/tar",
            &["-xzf", &path(&archive), "-C", &path(&ready)],
        )?;
        fs::remove_file(archive).map_err(err)?;
        run("/bin/sync", &[])?;
    }
    probe(&executable(&app), version).inspect_err(|_| {
        let _ = fs::write(dir.join("rejected"), version.to_string());
        let _ = fs::remove_dir_all(&ready);
    })?;
    // `launch` ignores the folder until this is there.
    write(&ready.join("version"), version.to_string().as_bytes())
}
/// Installs the next version. A running app keeps the old one until it is reopened.
#[cfg(target_os = "linux")]
fn prepare(app: &Path, dir: &Path, bytes: &[u8], version: &Version) -> Result<()> {
    let (package, previous) = (dir.join("stillvale.deb"), dir.join("previous"));
    write(&package, bytes)?;
    let file = package.to_str().ok_or("Invalid package path")?;
    let fields = run("dpkg-deb", &["-f", file, "Package", "Version"])?;
    if fields.trim() != format!("Package: stillvale\nVersion: {version}") {
        return Err(format!("Unexpected package: {fields}"));
    }
    fs::copy(app, &previous).map_err(err)?;
    run(
        "apt-get",
        &["install", "-y", "-o", "DPkg::Lock::Timeout=600", file],
    )?;
    if let Err(e) = probe(app, version) {
        // dpkg still lists the new version, and the next release replaces both.
        let restored = app.with_extension("restored");
        fs::copy(&previous, &restored).map_err(err)?;
        fs::rename(restored, app).map_err(err)?;
        let _ = fs::write(dir.join("rejected"), version.to_string());
        return Err(e);
    }
    let _ = fs::remove_file(package);
    let _ = fs::remove_file(previous);
    Ok(())
}

#[cfg(target_os = "macos")]
fn executable(app: &Path) -> PathBuf {
    app.join("Contents/MacOS/stillvale")
}
#[cfg(windows)]
fn executable(app: &Path) -> PathBuf {
    app.to_path_buf()
}
/// Puts `next` in place of `app` and keeps the replaced copy in `old`.
#[cfg(target_os = "macos")]
fn swap(app: &Path, next: &Path, old: &Path) -> std::io::Result<()> {
    use std::{ffi::CString, os::unix::ffi::OsStrExt};
    let path = |p: &Path| CString::new(p.as_os_str().as_bytes());
    let (a, b) = (path(app)?, path(next)?);
    // A single step, so there is always an app in place.
    if unsafe { libc::renamex_np(a.as_ptr(), b.as_ptr(), libc::RENAME_SWAP) } != 0 {
        return Err(std::io::Error::last_os_error());
    }
    let _ = fs::rename(next, old);
    Ok(())
}
#[cfg(windows)]
fn swap(app: &Path, next: &Path, old: &Path) -> std::io::Result<()> {
    // Windows allows renaming a running program, but not replacing it.
    fs::rename(app, old)?;
    fs::rename(next, app).or_else(|e| fs::rename(old, app).and(Err(e)))
}
/// Puts the downloaded version in place and keeps the one it replaces.
#[cfg(not(target_os = "linux"))]
fn apply(app: &Path, dir: &Path) -> std::io::Result<()> {
    let ready = dir.join("ready");
    let _ = fs::remove_file(dir.join("launches"));
    let mut keep = dir.join("previous");
    if keep.join(NAME).exists() {
        // The app was not opened since the last update, so only that copy is known to work.
        keep = dir.join("discarded");
    }
    fs::create_dir_all(&keep)?;
    swap(app, &ready.join(NAME), &keep.join(NAME))?;
    let _ = fs::remove_dir_all(ready);
    Ok(())
}

/// Swaps in a downloaded version before the window opens, or goes back to the
/// previous one if the new version never got as far as showing the gallery.
#[cfg(not(target_os = "linux"))]
pub fn launch(config: &Config) {
    let (Some(app), Some(dir), Ok(version)) = (installed(), folder(config), current(config)) else {
        return;
    };
    let Ok(lock) = File::create(dir.join("lock")) else {
        return;
    };
    if lock.try_lock().is_err() {
        return;
    }
    let (ready, previous) = (dir.join("ready"), dir.join("previous"));
    let launches = dir.join("launches");
    let old = previous.join(NAME);
    if old.exists() {
        let count = fs::read(&launches).map_or(0, |marks| marks.len());
        if count < 2 {
            let _ = fs::write(launches, "x".repeat(count + 1));
            return;
        }
        let discarded = dir.join("discarded");
        let _ = fs::create_dir_all(&discarded);
        if swap(&app, &old, &discarded.join(NAME)).is_err() {
            return;
        }
        let _ = fs::write(dir.join("rejected"), version.to_string());
        let _ = fs::remove_dir_all(previous);
    } else {
        let next = fs::read_to_string(ready.join("version")).unwrap_or_default();
        if !Version::parse(&next).is_ok_and(|next| next > version) {
            return;
        }
        if apply(&app, &dir).is_err() {
            let _ = fs::write(dir.join("failed"), &next);
            let _ = fs::remove_dir_all(ready);
            return;
        }
    }
    let mut next = Command::new(executable(&app));
    next.args(std::env::args_os().skip(1));
    #[cfg(target_os = "macos")]
    {
        // Same process, so the Dock and `open` keep track of it.
        use std::os::unix::process::CommandExt;
        let _ = next.exec();
    }
    #[cfg(windows)]
    if next.spawn().is_ok() {
        std::process::exit(0);
    }
}
#[cfg(target_os = "linux")]
pub fn launch(_: &Config) {}

/// Called once the gallery is showing. Returns false if updates need the button.
#[cfg(not(target_os = "linux"))]
pub fn started(config: &Config) -> bool {
    let (Some(app), Some(dir)) = (installed(), folder(config)) else {
        return false;
    };
    // Only once, because `stillvale update` can replace the app while this one is open.
    static CONFIRM: std::sync::Once = std::sync::Once::new();
    CONFIRM.call_once(|| {
        let _ = fs::remove_file(dir.join("launches"));
        let _ = fs::remove_dir_all(dir.join("previous"));
        #[cfg(windows)]
        {
            // Settings > Apps shows this version.
            let key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Stillvale";
            let version = config.version.as_deref().unwrap_or_default();
            let mut reg = Command::new("reg");
            std::os::windows::process::CommandExt::creation_flags(&mut reg, NO_WINDOW);
            let _ = reg
                .args(["add", key, "/v", "DisplayVersion", "/d", version, "/f"])
                .status();
        }
    });
    if failed_today(&dir).is_some() || !writable(&app) {
        return false;
    }
    let Ok(exe) = std::env::current_exe() else {
        return false;
    };
    let mut update = Command::new(exe);
    update
        .arg("--update")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    // Keep downloading if the window closes.
    #[cfg(target_os = "macos")]
    std::os::unix::process::CommandExt::process_group(&mut update, 0);
    #[cfg(windows)]
    std::os::windows::process::CommandExt::creation_flags(&mut update, NO_WINDOW);
    update.spawn().is_ok()
}
#[cfg(target_os = "linux")]
pub fn started(config: &Config) -> bool {
    let failed = folder(config).and_then(|dir| failed_today(&dir));
    failed.is_none()
        && Command::new("systemctl")
            .args(["is-enabled", "--quiet", "stillvale-update.timer"])
            .status()
            .is_ok_and(|status| status.success())
}
#[cfg(windows)]
const NO_WINDOW: u32 = 0x0800_0000;
#[cfg(windows)]
fn writable(_: &Path) -> bool {
    // Installed per user.
    true
}
#[cfg(target_os = "macos")]
fn writable(app: &Path) -> bool {
    use std::{ffi::CString, os::unix::ffi::OsStrExt};
    [Some(app), app.parent()].into_iter().flatten().all(|p| {
        CString::new(p.as_os_str().as_bytes())
            .is_ok_and(|p| unsafe { libc::access(p.as_ptr(), libc::W_OK) } == 0)
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    // A throwaway key, and its signatures for the word "stillvale".
    const KEY: &str = "dW50cnVzdGVkIGNvbW1lbnQ6IG1pbmlzaWduIHB1YmxpYyBrZXk6IDRGQTY3NzhCOTJEMDc4M0UKUldRK2VOQ1NpM2VtVDdId0ltME4vb3JFaDFkM2tmdG1waTJtdlZkUHlLTVJMdmpOanJ0Q2hSZEQK";
    const SIGNED: &str = "dW50cnVzdGVkIGNvbW1lbnQ6IHNpZ25hdHVyZSBmcm9tIHRhdXJpIHNlY3JldCBrZXkKUlVRK2VOQ1NpM2VtVDdBN0ZmM3JEdURQVFdSR0FmTmxOZWt4OGNKUENHWCtOVEJWVTYxUnB0dVBRelBJUENYTUhXa0RQc0UwdnMwSGorQXJpdlpVNEswSzB3TVExVGN3SUFFPQp0cnVzdGVkIGNvbW1lbnQ6IHRpbWVzdGFtcDoxNzk4MjM1NjA0CWZpbGU6Zgl2ZXJzaW9uOjEuMi4zClppUmgzNTRhWDVqYnBla2tVQlZMK05oVlNISDRWOUVrREwzTjMxRURibUZ4RXkxSXQxV3RjbkpCT2hkd2l0ZzdkMUFZOVR5QUZQY21keUlsaTZuTkRRPT0K";
    const NO_VERSION: &str = "dW50cnVzdGVkIGNvbW1lbnQ6IHNpZ25hdHVyZSBmcm9tIHRhdXJpIHNlY3JldCBrZXkKUlVRK2VOQ1NpM2VtVDNua1BHdmxpaVRvblgycnBSOWEvaUxPR3pWbFk4UlUva2lsRi9QWlVIZXhDVVJhNEx3ZjJZZEZqUE1UZmpEYjV2MTFuV2FsVHl6VHhiME4rUU1PQ2c4PQp0cnVzdGVkIGNvbW1lbnQ6IHRpbWVzdGFtcDoxNzk4MjM1NjA0CWZpbGU6ZgpuZE85MVpjeDdDVFNYUFA0NFZ2UXM3UnNOY2g5a1RHN3dyd2VNZEVmTXZBN3FaMmFzN2V0QUlYVVJoYkF0RHBLclRLVXJjUzFyYldVcXFpR1lxL3pEZz09Cg==";
    #[test]
    fn checks_signatures() {
        let version = Version::new(1, 2, 3);
        assert!(verify(b"stillvale", SIGNED, KEY, &version).is_ok());
        assert!(verify(b"stillvalE", SIGNED, KEY, &version).is_err());
        assert!(verify(b"stillvale", SIGNED, KEY, &Version::new(1, 2, 4)).is_err());
        assert!(verify(b"stillvale", NO_VERSION, KEY, &version).is_err());
        let config: serde_json::Value =
            serde_json::from_str(include_str!("../tauri.conf.json")).unwrap();
        let release = config["plugins"]["updater"]["pubkey"].as_str().unwrap();
        assert!(verify(b"stillvale", SIGNED, release, &version).is_err());
    }
    #[cfg(not(target_os = "linux"))]
    #[test]
    fn swaps_and_goes_back() {
        let dir = std::env::temp_dir().join(format!("stillvale-swap-{}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let [app, next, old] = ["app", "next", "old"].map(|name| dir.join(name));
        fs::write(&app, "1").unwrap();
        fs::write(&next, "2").unwrap();
        swap(&app, &next, &old).unwrap();
        assert_eq!(fs::read(&app).unwrap(), b"2");
        assert_eq!(fs::read(&old).unwrap(), b"1");
        assert!(swap(&app, &next, &dir.join("missing")).is_err());
        assert_eq!(fs::read(&app).unwrap(), b"2");
        swap(&app, &old, &next).unwrap();
        assert_eq!(fs::read(&app).unwrap(), b"1");
        fs::remove_dir_all(dir).unwrap();
    }
}
