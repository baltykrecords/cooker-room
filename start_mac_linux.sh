#!/usr/bin/env bash
# Runs from source on macOS and Linux. The first run installs everything.
#   bash start_mac_linux.sh
cd "$(dirname "$0")" || exit 1

fail() { echo; echo "$1"; exit 1; }

if [ ! -f .venv/installed.ok ] || [ ! -x .venv/bin/python ]; then
  # Intel Macs have no builds of one library for Python 3.14 and newer.
  if [ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = x86_64 ]; then
    versions="3.13 3.12 3.11"
  else
    # The same order as start_windows.bat: 3.15 runs without the AI models.
    versions="3.14 3.13 3.12 3.15 3.11"
  fi
  py=""
  for name in $(printf 'python%s ' $versions) python3; do
    command -v "$name" >/dev/null 2>&1 || continue
    have=$("$name" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)
    case " $versions " in *" $have "*) py=$name; break ;; esac
  done
  if [ -z "$py" ]; then
    echo "This app needs 64-bit Python ($versions), and none was found."
    echo "  macOS:          brew install python@3.13   (or the installer from python.org)"
    fail "  Ubuntu/Debian:  sudo apt install python3 python3-venv"
  fi
  echo "Setting up with $py ..."
  rm -rf .venv
  "$py" -m venv .venv || fail "Could not create the environment. On Ubuntu/Debian: sudo apt install python3-venv"
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt || fail "Setup failed. The message above says why."
  .venv/bin/python setup_models.py || fail "Setup failed. The message above says why."
  echo ok > .venv/installed.ok
fi

if [ "$(uname -s)" = Linux ] && ! .venv/bin/python -c 'import sounddevice' >/dev/null 2>&1; then
  echo "No sound: PortAudio is missing. On Ubuntu/Debian: sudo apt install libportaudio2"
fi
.venv/bin/python run.py || fail "The app stopped with an error. On Linux, if Qt could not load: sudo apt install libxcb-cursor0"
