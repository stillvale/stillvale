use super::Result;
use std::path::Path;
#[cfg(any(not(target_os = "windows"), test))]
fn run(tool: &str, args: &[&str]) -> Result<String> {
    let out = std::process::Command::new(tool)
        .args(args)
        .output()
        .map_err(|e| format!("Cannot run {tool}: {e}"))?;
    if !out.status.success() {
        return Err(format!(
            "{tool} failed ({}). {}",
            out.status,
            // Plasma reports its errors on stdout.
            String::from_utf8_lossy(&[out.stdout, out.stderr].concat()).trim()
        ));
    }
    Ok(String::from_utf8_lossy(&out.stdout).into_owned())
}
#[cfg(target_os = "macos")]
const SCRIPT: &str = r#"ObjC.import('AppKit')
function run(args) {
 const workspace = $.NSWorkspace.sharedWorkspace;
 const display = $.NSScreen.mainScreen;
 const url = $.NSURL.fileURLWithPath(args[0]);
 if (args.length === 2) return display.frame.size.width;
 const error = Ref();
 if (!workspace.setDesktopImageURLForScreenOptionsError(url,display,$.NSDictionary.dictionary,error))
   throw Error(error[0].localizedDescription.js);
}"#;
#[cfg(target_os = "macos")]
pub fn set(path: &Path) -> Result<()> {
    run(
        "/usr/bin/osascript",
        &[
            "-l",
            "JavaScript",
            "-e",
            SCRIPT,
            "--",
            path.to_str().ok_or("Invalid desktop path")?,
        ],
    )
    .map(drop)
}
#[cfg(target_os = "windows")]
pub fn set(path: &Path) -> Result<()> {
    use std::os::windows::ffi::OsStrExt;
    #[link(name = "user32")]
    extern "system" {
        fn SystemParametersInfoW(action: u32, param: u32, value: *mut u16, flags: u32) -> i32;
    }
    let mut wide: Vec<u16> = path.as_os_str().encode_wide().chain(Some(0)).collect();
    // SPI_SETDESKWALLPAPER, persist setting and broadcast the change.
    if unsafe { SystemParametersInfoW(20, 0, wide.as_mut_ptr(), 3) } == 0 {
        return Err(format!(
            "Windows could not set the wallpaper: {}",
            std::io::Error::last_os_error()
        ));
    }
    Ok(())
}
#[cfg(any(target_os = "linux", test))]
fn environment(name: &str) -> &'static str {
    let s = name.to_lowercase();
    if s.contains("cinnamon") {
        "cinnamon"
    } else if s.contains("gnome")
        || s.contains("unity")
        || s.contains("ubuntu")
        || s.contains("pop:")
    {
        "gnome"
    } else if s.contains("kde") || s.contains("plasma") {
        "plasma"
    } else if s.contains("xfce") {
        "xfce"
    } else if s.contains("mate") {
        "mate"
    } else {
        "unknown"
    }
}
#[cfg(any(target_os = "linux", test))]
#[allow(dead_code)]
fn linux(path: &Path, session: &str) -> Result<()> {
    let file = path.to_str().ok_or("Invalid desktop path")?;
    let uri = url::Url::from_file_path(path).map_err(|_| "Invalid desktop path")?;
    match environment(session) {
        "gnome" | "cinnamon" => {
            let schema = if environment(session) == "gnome" {
                "org.gnome.desktop.background"
            } else {
                "org.cinnamon.desktop.background"
            };
            let keys = run("gsettings", &["list-keys", schema])?;
            for key in ["picture-uri", "picture-uri-dark"] {
                if key == "picture-uri" || keys.lines().any(|k| k == key) {
                    run("gsettings", &["set", schema, key, uri.as_str()])?;
                }
            }
        }
        "mate" => {
            run(
                "gsettings",
                &["set", "org.mate.background", "picture-filename", file],
            )?;
        }
        "plasma" => {
            run("plasma-apply-wallpaperimage", &[file])?;
        }
        "xfce" => {
            let keys = run("xfconf-query", &["-c", "xfce4-desktop", "-l"])?;
            let mut found = false;
            for key in keys
                .lines()
                .filter(|s| s.starts_with("/backdrop/") && s.ends_with("/last-image"))
            {
                run(
                    "xfconf-query",
                    &["-c", "xfce4-desktop", "-p", key, "-s", file],
                )?;
                found = true;
            }
            if !found {
                return Err(
                    "Open Xfce Desktop Settings and select a background once, then retry.".into(),
                );
            }
        }
        _ => {
            return Err(format!(
                "Unsupported session ({session}). Select this image in desktop settings: {file}"
            ))
        }
    }
    Ok(())
}
#[cfg(target_os = "linux")]
pub fn set(path: &Path) -> Result<()> {
    let session = std::env::var("XDG_CURRENT_DESKTOP")
        .or_else(|_| std::env::var("DESKTOP_SESSION"))
        .unwrap_or_default();
    linux(path, &session)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn desktops() {
        for (s, k) in [
            ("ubuntu:GNOME", "gnome"),
            ("KDE", "plasma"),
            ("XFCE", "xfce"),
            ("X-Cinnamon", "cinnamon"),
            ("MATE", "mate"),
            ("sway", "unknown"),
        ] {
            assert_eq!(environment(s), k);
        }
    }
    #[cfg(target_os = "macos")]
    #[test]
    #[ignore = "requires logged-in desktop"]
    fn appkit_probe() {
        assert!(
            run(
                "/usr/bin/osascript",
                &[
                    "-l",
                    "JavaScript",
                    "-e",
                    SCRIPT,
                    "--",
                    "/tmp/sample.jpg",
                    "probe"
                ]
            )
            .unwrap()
            .trim()
            .parse::<f64>()
            .unwrap()
                > 0.0
        )
    }
}
