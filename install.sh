#!/bin/sh
# Installs or updates Stillvale on macOS, Debian and Ubuntu.
set -eu

fail() {
  echo "$1" >&2
  exit 1
}

# Wrapped in a function so a partial download never runs.
main() {
  url=${STILLVALE_URL:-https://github.com/stillvale/stillvale/releases/latest/download}
  case "$(uname -s) $(uname -m)" in
    "Darwin arm64") file=Stillvale-macOS-arm64.zip ;;
    "Linux x86_64")
      command -v apt-get >/dev/null || fail "Stillvale supports Debian and Ubuntu based systems."
      file=Stillvale-Linux-x64.deb
      ;;
    *) fail "There is no Stillvale build for $(uname -s) $(uname -m)." ;;
  esac

  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  # apt reads the package as a separate user.
  chmod 755 "$tmp"
  cd "$tmp"
  echo "Downloading $file"
  curl -fsSL -o "$file" "$url/$file" -o SHA256SUMS "$url/SHA256SUMS" || fail "Download failed."
  grep " $file\$" SHA256SUMS >expected || fail "No checksum for $file."
  if command -v sha256sum >/dev/null; then
    sha256sum -c expected
  else
    shasum -a 256 -c expected
  fi || fail "The download is damaged. Try again."

  if [ "$(uname -s)" = Linux ]; then
    if [ "$(id -u)" = 0 ]; then
      apt-get update && apt-get install -y "./$file"
    else
      sudo apt-get update && sudo apt-get install -y "./$file"
    fi
    echo "Installed. Open Stillvale from your app menu or run: stillvale"
    return
  fi

  apps=/Applications
  [ -w "$apps" ] || apps=$HOME/Applications
  mkdir -p "$apps"
  ditto -x -k "$file" .
  rm -rf "$apps/Stillvale.app"
  mv Stillvale.app "$apps/"
  add_command
  echo "Installed. Open Stillvale from your applications."
}

# Adds the stillvale command on macOS. The Debian package brings its own.
add_command() {
  bin=$HOME/.local/bin
  mkdir -p "$bin"
  rm -f "$bin/stillvale"
  cat >"$bin/stillvale" <<SCRIPT
#!/bin/sh
[ \$# -gt 0 ] || exec open "$apps/Stillvale.app"
exec "$apps/Stillvale.app/Contents/MacOS/stillvale" "\$@"
SCRIPT
  chmod 755 "$bin/stillvale"
  case ":$PATH:" in *":$bin:"*) return ;; esac

  profile=$HOME/.bash_profile
  case ${SHELL##*/} in
    zsh) profile=${ZDOTDIR:-$HOME}/.zprofile ;;
    bash)
      # bash only reads the first of these.
      for file in .bash_profile .bash_login .profile; do
        [ -f "$HOME/$file" ] && profile=$HOME/$file && break
      done
      ;;
    *)
      echo "To use the stillvale command, add $bin to your PATH."
      return
      ;;
  esac
  if ! grep -qs '\.local/bin' "$profile"; then
    # shellcheck disable=SC2016
    printf '\n%s\n' 'export PATH="$HOME/.local/bin:$PATH"' >>"$profile"
  fi
  echo "Open a new terminal window to use the stillvale command."
}

main
