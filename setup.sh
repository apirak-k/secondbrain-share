#!/usr/bin/env bash
# second-brain setup (Mac). Safe to re-run.
# Runs lines tagged "mac:" or untagged; skips "win:" and "remove:" lines (and "update:" lines unless --update is given).
# Optional: CLAUDE_DIR=<path> to target a folder other than ~/.claude (for testing).
# Optional: --dry-run to only print what would happen, without changing anything.
# Optional: --update to run only "update:" lines (can combine with --dry-run and --only).
# Optional: --only <list> to run only matching item name(s), comma-separated (can combine with --update and --dry-run).
# Optional: --install-clients <list> to install chosen missing CLIs from claude,codex,agy (can combine with --dry-run).
set -u
dry_run=0
update=0
skip_installs=0
has_install_clients=0
install_clients=""
has_only=0
only_items=""
matched_only=0
planned_clients=""
clients_installed=0

repo="$(cd "$(dirname "$0")" && pwd)"
# installers for claude and uv put their commands here; make them usable in this same run
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
# plugin installs/updates clone over HTTPS; SSH fails on machines with no GitHub host key
export CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1
claude_dir="${CLAUDE_DIR:-$HOME/.claude}"
[ "$(uname -s)" = Darwin ] || { echo "setup.sh is for Mac only (Windows: setup.ps1)"; exit 1; }
codex_dir="${CODEX_DIR:-$HOME/.codex}"
agy_dir="${GEMINI_DIR:-$HOME/.gemini}"
py_cmd="$(command -v python3 || command -v python || true)"
python_supported() {
  [ -n "$py_cmd" ] && "$py_cmd" -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null
}
ensure_python() {
  if ! python_supported; then
    for py_cmd in "$(command -v python || true)" "$(command -v python3 || true)"; do
      python_supported && return 0
    done
    py_cmd=""
    echo "Setup needs Python 3.8+"
    return 1
  fi
}
refresh_path() {
  export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
  hash -r
}
maintenance() {
  # Python may have been installed by the shared list after py_cmd was first looked up.
  python_supported || ensure_python || return 1
  "$py_cmd" "$repo/install/scripts/maintenance.py" --claude "$claude_dir" --codex "$codex_dir" --agy "$agy_dir" "$@"
}
client_planned() {
  case " $planned_clients " in *" $1 "*) return 0 ;; esac
  return 1
}
install_requested_clients() {
  local vendor
  if [ "$has_install_clients" != 1 ] || [ "$clients_installed" = 1 ]; then return 0; fi
  if [ "$dry_run" = 1 ]; then
    maintenance --install-clients="$install_clients" --preview || return 1
    clients_installed=1
    return 0
  fi
  refresh_path
  ensure_python || return 1
  if [ -z "$planned_clients" ]; then
    planned_clients="$(maintenance --resolve-clients="$install_clients")" || return 1
  fi
  maintenance --install-clients="$install_clients" || return 1
  refresh_path
  for vendor in $planned_clients; do
    command -v "$vendor" >/dev/null || { echo "Requested client not found on PATH after install: $vendor"; return 1; }
  done
  clients_installed=1
}
case "${1:-}" in
  --doctor|--backup|--restore|--remove|--uninstall)
    python_supported || { echo "Maintenance needs Python 3.8+"; exit 1; }
    maintenance "$@"
    exit $? ;;
esac
while [ "$#" -gt 0 ]; do
  case "$1" in
    --skip-installs)
      [ "$skip_installs" = 0 ] || { echo "Duplicate option: $1"; exit 2; }
      skip_installs=1 ;;
    --dry-run)
      [ "$dry_run" = 0 ] || { echo "Duplicate option: $1"; exit 2; }
      dry_run=1 ;;
    --update)
      [ "$update" = 0 ] || { echo "Duplicate option: $1"; exit 2; }
      update=1 ;;
    --only)
      [ "$has_only" = 0 ] || { echo "Duplicate option: --only"; exit 2; }
      [ "$#" -ge 2 ] || { echo "Missing value for --only"; exit 2; }
      has_only=1
      only_items="$2"
      shift ;;
    --only=*)
      [ "$has_only" = 0 ] || { echo "Duplicate option: --only"; exit 2; }
      has_only=1
      only_items="${1#--only=}" ;;
    --install-clients)
      [ "$has_install_clients" = 0 ] || { echo "Duplicate option: --install-clients"; exit 2; }
      [ "$#" -ge 2 ] || { echo "Missing value for --install-clients"; exit 2; }
      has_install_clients=1
      install_clients="$2"
      shift ;;
    --install-clients=*)
      [ "$has_install_clients" = 0 ] || { echo "Duplicate option: --install-clients"; exit 2; }
      has_install_clients=1
      install_clients="${1#--install-clients=}" ;;
    *) echo "Unknown setup option: $1"; exit 2 ;;
  esac
  shift
done
if [ "$skip_installs" = 1 ] && [ "$dry_run$update$has_install_clients$has_only" != "0000" ]; then
  echo "Cannot combine --skip-installs with other options"; exit 2
fi
if [ "$update" = 1 ] && [ "$has_install_clients" = 1 ]; then
  echo "Cannot combine --update with --install-clients"; exit 2
fi
if [ "$has_only" = 1 ] && [ "$has_install_clients" = 1 ]; then
  echo "Cannot combine --only with --install-clients"; exit 2
fi
only_filter=""
if [ "$has_only" = 1 ]; then
  case "$only_items" in ''|*','|','*|*',,'*) echo "Invalid --only list: $only_items"; exit 2 ;; esac
  IFS=',' read -r -a _only_parts <<< "$only_items"
  for _part in "${_only_parts[@]}"; do
    _part="$(printf '%s' "$_part" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
    [ -n "$_part" ] || { echo "Invalid --only list: $only_items"; exit 2; }
    only_filter="${only_filter} ${_part}"
  done
  [ -n "$only_filter" ] || { echo "Invalid --only list: $only_items"; exit 2; }
fi
if [ "$has_install_clients" = 1 ]; then
  if python_supported; then
    planned_clients="$(maintenance --resolve-clients="$install_clients")" || exit 1
  elif [ "$dry_run" = 1 ]; then
    echo "Preview needs Python 3.8+"; exit 1
  else
    _client='[[:space:]]*(claude|codex|agy)[[:space:]]*'
    _clients_re="^${_client}(,${_client})*$"
    [[ "$(printf '%s' "$install_clients" | LC_ALL=C tr 'A-Z' 'a-z')" =~ $_clients_re ]] || {
      echo "Invalid client list: $install_clients (valid: claude, codex, agy)"; exit 2
    }
  fi
fi
if [ "$dry_run" = 1 ]; then
  if [ -n "$py_cmd" ] && ! python_supported; then echo "Preview needs Python 3.8+"; exit 1; fi
  echo "DRY RUN: nothing will be changed"
  echo "[dry-run] would back up existing settings before changes"
elif python_supported; then
  if [ "$has_install_clients" = 1 ]; then
    maintenance --prepare --clients="$install_clients" || exit 1
  else
    maintenance --prepare || exit 1
  fi
else
  for file in "$claude_dir/CLAUDE.md" "$claude_dir/settings.json" "$codex_dir/AGENTS.md" "$codex_dir/config.toml" "$agy_dir/AGENTS.md" "$agy_dir/config/skills.json"; do
    if [ -e "$file" ] || [ -L "$file" ]; then echo "Existing settings require Python 3.8+ for backup"; exit 1; fi
  done
  py_cmd=""
fi

only_matches() {
  [ "$has_only" = 0 ] && return 0
  case "$only_filter " in *" $1 "*) return 0 ;; esac
  return 1
}
failed=()
run_list() {
  local list="$1" line name command is_update total idx start_sec elapsed now_ts
  local -a names=() commands=()
  [ -f "$list" ] || { echo "Missing list: $list"; return 1; }
  while IFS= read -r line || [ -n "$line" ]; do
    line="$(printf '%s' "$line" | tr -d '\r' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
    case "$line" in
      ''|'#'*|'win:'*) continue ;;
      'mac:'*) line="${line#mac:}" ;;
    esac
    line="$(printf '%s' "$line" | sed -e 's/^[[:space:]]*//')"
    is_update=0
    case "$line" in
      'remove:'*) continue ;;
      'update:'*) is_update=1; line="$(printf '%s' "${line#update:}" | sed -e 's/^[[:space:]]*//')" ;;
    esac
    [ "$is_update" = "$update" ] || continue
    name="$(printf '%s' "${line%%|*}" | sed -e 's/[[:space:]]*$//')"
    command="$(printf '%s' "${line#*|}" | sed -e 's/^[[:space:]]*//')"
    if [ "$command" = "$line" ] || [ -z "$command" ]; then echo "WARNING: $name has no install command"; continue; fi
    only_matches "$name" || continue
    names+=("$name")
    commands+=("$command")
  done < "$list"
  total=${#names[@]}
  [ "$total" -gt 0 ] || return 0
  matched_only=$((matched_only + total))
  for ((idx = 0; idx < total; idx++)); do
    name="${names[$idx]}"
    command="${commands[$idx]}"
    if [ "$name" = "skillshare-sync" ]; then install_requested_clients || return 1; fi
    if [ "$dry_run" = 1 ]; then echo "[dry-run] $name : $command"; continue; fi
    start_sec=$SECONDS
    now_ts="$(date +%H:%M:%S)"
    echo "== [$((idx + 1))/$total] $name ($now_ts)"
    # </dev/null: otherwise an installer that reads stdin eats the rest of the install list
    if eval "$command" </dev/null; then
      elapsed=$((SECONDS - start_sec))
      echo "✓ [$((idx + 1))/$total] $name (${elapsed}s)"
    else
      elapsed=$((SECONDS - start_sec))
      echo "✗ [$((idx + 1))/$total] $name (failed after ${elapsed}s)"
      failed+=("$name")
    fi
  done
  if [ ${#failed[@]} -gt 0 ]; then echo "Failed: ${failed[*]}"; return 1; fi
}

if [ "$skip_installs" = 0 ]; then
  run_list "$repo/install/shared/setup.txt" || exit 1
  refresh_path
fi
if [ "$has_only" = 0 ]; then
  if [ "$dry_run" = 1 ]; then
    if [ "$has_install_clients" = 1 ]; then
      install_requested_clients || exit 1
      maintenance --configure --preview --clients="$install_clients" || exit 1
    elif [ -n "$py_cmd" ]; then
      maintenance --configure --preview || exit 1
    fi
  else
    ensure_python || exit 1
    install_requested_clients || exit 1
    maintenance --configure || exit 1
  fi
fi
if [ "$skip_installs" = 0 ]; then
  for vendor in claude codex agy; do
    if { command -v "$vendor" >/dev/null || { [ "$dry_run" = 1 ] && client_planned "$vendor"; }; } && [ -f "$repo/install/$vendor/setup.txt" ]; then
      run_list "$repo/install/$vendor/setup.txt" || exit 1
    fi
  done
fi
if [ "$has_only" = 1 ] && [ "$matched_only" = 0 ]; then
  echo "No matching setup item for --only: $only_items"
  exit 1
fi
echo "Done."
