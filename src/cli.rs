// The stillvale command.
use super::{update, Result};
use tauri::Config;

const HELP: &str = "\
Usage: stillvale [command]

  stillvale                  Open the app
  stillvale update           Install the latest stable release
  stillvale update --latest  Same as stillvale update
  stillvale update --check   Look for a new version without installing it
  stillvale version          Show the installed version
  stillvale --help           Show this help";

/// Runs the command and returns its exit code, or nothing if the app should open.
pub fn run(config: &Config) -> Option<i32> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    if args.is_empty() {
        return None;
    }
    #[cfg(windows)]
    windows::use_console();
    let result: Result<()> = match args[..] {
        ["version" | "--version"] => {
            println!("{}", config.version.as_deref().unwrap_or_default());
            Ok(())
        }
        ["help" | "--help" | "-h"] => {
            println!("{HELP}");
            Ok(())
        }
        ["update"] | ["update", "--latest"] => update::install(config),
        ["update", "--check"] => update::check(config),
        // The app and the system service use this one.
        ["--update"] => update::download(config),
        #[cfg(windows)]
        ["--add-to-path"] => windows::add_to_path(),
        #[cfg(windows)]
        ["--remove-from-path"] => windows::remove_from_path(),
        _ => {
            eprintln!("Unknown command: {}\n\n{HELP}", args.join(" "));
            return Some(2);
        }
    };
    Some(match result {
        Ok(()) => 0,
        Err(e) => {
            eprintln!("{e}");
            1
        }
    })
}

#[cfg(windows)]
mod windows {
    use super::super::{err, Result};
    use std::{fs, path::PathBuf};
    use windows_registry::{Type, CURRENT_USER};

    // Terminals wait for a script, but not for a program with a window. It has
    // its own folder because Windows would pick stillvale.exe over it.
    const SCRIPT: &str = "@echo off\r\n\
        if \"%~1\"==\"\" (start \"\" \"%~dp0..\\stillvale.exe\") else \"%~dp0..\\stillvale.exe\" %*\r\n";

    /// Connects the output to the terminal, unless it already goes to a file or a pipe.
    pub fn use_console() {
        use std::{ffi::c_void, fs::File, os::windows::io::IntoRawHandle};
        #[link(name = "kernel32")]
        extern "system" {
            fn AttachConsole(process: u32) -> i32;
            fn GetFileType(handle: *mut c_void) -> u32;
            fn GetStdHandle(which: u32) -> *mut c_void;
            fn SetStdHandle(which: u32, handle: *mut c_void) -> i32;
        }
        // STD_OUTPUT_HANDLE and STD_ERROR_HANDLE.
        for which in [-11i32 as u32, -12i32 as u32] {
            unsafe {
                if GetFileType(GetStdHandle(which)) != 0 {
                    continue;
                }
                // ATTACH_PARENT_PROCESS. Fails harmlessly the second time.
                AttachConsole(u32::MAX);
                if let Ok(console) = File::options().read(true).write(true).open("CONOUT$") {
                    SetStdHandle(which, console.into_raw_handle());
                }
            }
        }
    }
    fn folder() -> Result<PathBuf> {
        Ok(std::env::current_exe().map_err(err)?.with_file_name("bin"))
    }
    pub fn add_to_path() -> Result<()> {
        let bin = folder()?;
        fs::create_dir_all(&bin).map_err(err)?;
        fs::write(bin.join("stillvale.cmd"), SCRIPT).map_err(err)?;
        let bin = bin.to_str().ok_or("Invalid folder")?;
        change_path(|path| super::with(path, bin))
    }
    pub fn remove_from_path() -> Result<()> {
        let bin = folder()?;
        change_path(|path| super::without(path, bin.to_str().unwrap_or_default()))?;
        fs::remove_dir_all(bin).map_err(err)
    }
    fn change_path(change: impl Fn(&str) -> String) -> Result<()> {
        const NOT_FOUND: u32 = 0x8007_0002;
        let key = CURRENT_USER.create("Environment").map_err(err)?;
        let (old, kind) = match key.get_value("Path") {
            Ok(value) => {
                let kind = value.ty();
                (String::try_from(value).map_err(err)?, kind)
            }
            Err(e) if e.code().0 as u32 == NOT_FOUND => (String::new(), Type::ExpandString),
            // Writing now would lose the entries that could not be read.
            Err(e) => return Err(err(e)),
        };
        let new = change(&old);
        if new == old {
            return Ok(());
        }
        if kind == Type::ExpandString {
            key.set_expand_string("Path", new)
        } else {
            key.set_string("Path", new)
        }
        .map_err(err)?;
        #[link(name = "user32")]
        extern "system" {
            fn SendMessageTimeoutW(
                window: isize,
                message: u32,
                wparam: usize,
                lparam: *const u16,
                flags: u32,
                timeout: u32,
                result: *mut usize,
            ) -> isize;
        }
        // WM_SETTINGCHANGE to every window, so new terminals see the change.
        let area: Vec<u16> = "Environment\0".encode_utf16().collect();
        let null = std::ptr::null_mut();
        unsafe { SendMessageTimeoutW(0xffff, 0x1a, 0, area.as_ptr(), 2, 1000, null) };
        Ok(())
    }
}
#[cfg(any(windows, test))]
fn with(path: &str, folder: &str) -> String {
    if path.split(';').any(|p| p.eq_ignore_ascii_case(folder)) {
        return path.into();
    }
    if path.is_empty() || path.ends_with(';') {
        return format!("{path}{folder}");
    }
    format!("{path};{folder}")
}
#[cfg(any(windows, test))]
fn without(path: &str, folder: &str) -> String {
    let rest = path.split(';').filter(|p| !p.eq_ignore_ascii_case(folder));
    rest.collect::<Vec<_>>().join(";")
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn edits_path() {
        let bin = r"C:\Users\Me\AppData\Local\Stillvale\bin";
        for path in ["", r"C:\one", r"C:\one;%USERPROFILE%\two;;C:\three"] {
            let added = with(path, bin);
            assert!(added.starts_with(path) && added.ends_with(bin));
            assert_eq!(with(&added, &bin.to_lowercase()), added);
            assert_eq!(without(&added, bin), path);
        }
        assert_eq!(with(r"C:\one;", bin), format!(r"C:\one;{bin}"));
        assert_eq!(without(r"C:\one;C:\two", bin), r"C:\one;C:\two");
    }
}
