#!/usr/bin/env bash
set -Eeuo pipefail

DRY_RUN=0
ENABLE_SERVICE=0
START_SERVICE=0
FORCE_CONFIG=0

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
DESTDIR="${DESTDIR:-}"

LIB_DIR="${DESTDIR}/usr/local/lib/otterstack-powerd"
BIN_PATH="${DESTDIR}/usr/local/sbin/otterstack-powerd"
CONFIG_PATH="${DESTDIR}/etc/otterstack-powerd.toml"
UNIT_PATH="${DESTDIR}/etc/systemd/system/otterstack-powerd.service"

usage() {
  cat <<'USAGE'
Usage: install.sh [--dry-run] [--enable] [--start] [--force-config]

Installs otterstack-powerd files locally.

Options:
  --dry-run       Print actions without changing the system.
  --enable        Enable otterstack-powerd.service after install.
  --start         Start otterstack-powerd.service after install.
  --force-config  Replace /etc/otterstack-powerd.toml.
USAGE
}

log() {
  printf '%s\n' "$*"
}

run() {
  if [[ "${DRY_RUN}" == "1" ]]; then
    printf '+'
    printf ' %q' "$@"
    printf '\n'
    return 0
  fi
  "$@"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      ;;
    --enable)
      ENABLE_SERVICE=1
      ;;
    --start)
      START_SERVICE=1
      ;;
    --force-config)
      FORCE_CONFIG=1
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      usage >&2
      exit 2
      ;;
  esac
  shift
done

if [[ "${DRY_RUN}" != "1" && "${EUID}" -ne 0 ]]; then
  log "error: install.sh must run as root unless --dry-run is used" >&2
  exit 1
fi

auto_cpufreq_conflicts() {
  command -v systemctl >/dev/null 2>&1 || return 1
  systemctl is-active --quiet auto-cpufreq.service && return 0
  systemctl is-enabled --quiet auto-cpufreq.service >/dev/null 2>&1 && return 0
  return 1
}

if [[ "${ENABLE_SERVICE}" == "1" || "${START_SERVICE}" == "1" ]]; then
  if auto_cpufreq_conflicts; then
    log "error: auto-cpufreq is active or enabled; disable it before enabling otterstack-powerd" >&2
    exit 1
  fi
fi

run install -d -m 0755 "${LIB_DIR}"
if [[ "${DRY_RUN}" == "1" ]]; then
  log "+ remove old ${LIB_DIR}/otterstack_powerd"
else
  rm -rf -- "${LIB_DIR}/otterstack_powerd"
fi
run cp -a "${REPO_ROOT}/src/otterstack_powerd" "${LIB_DIR}/"
run install -d -m 0755 "$(dirname -- "${BIN_PATH}")"
run install -m 0755 "${REPO_ROOT}/bin/otterstack-powerd" "${BIN_PATH}"

run install -d -m 0755 "$(dirname -- "${CONFIG_PATH}")"
if [[ ! -e "${CONFIG_PATH}" || "${FORCE_CONFIG}" == "1" ]]; then
  run install -m 0644 "${REPO_ROOT}/config/otterstack-powerd.toml" "${CONFIG_PATH}"
else
  log "keeping existing ${CONFIG_PATH}; use --force-config to replace it"
fi

run install -d -m 0755 "$(dirname -- "${UNIT_PATH}")"
run install -m 0644 "${REPO_ROOT}/systemd/otterstack-powerd.service" "${UNIT_PATH}"

if [[ -z "${DESTDIR}" ]]; then
  run "${BIN_PATH}" --check-config --config "${CONFIG_PATH}"
  if command -v systemctl >/dev/null 2>&1; then
    run systemctl daemon-reload
    if [[ "${ENABLE_SERVICE}" == "1" ]]; then
      run systemctl enable otterstack-powerd.service
    fi
    if [[ "${START_SERVICE}" == "1" ]]; then
      run systemctl start otterstack-powerd.service
    fi
  fi
fi

log "otterstack-powerd install complete"
