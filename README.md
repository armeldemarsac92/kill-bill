![kill-bill illustration](illustration.png)

# kill-bill

`kill-bill` is a conservative adaptive CPU EPP manager for Linux hosts using
`amd-pstate-epp`.

## CPU EPP Manager

`kill-bill` changes only:

```text
/sys/devices/system/cpu/cpufreq/policy*/energy_performance_preference
```

It does not change governors, min/max frequencies, TDP/PPT/RAPL, suspend state,
or application services.

Profiles:

- `low`: `balance_power`
- `normal`: `balance_performance`
- `high`: `performance`

## Energy Impact

`kill-bill` does not impose a fixed wattage limit and does not cap CPU
frequency. It changes AMD p-state EPP, which is a hardware/firmware hint for the
energy-vs-performance tradeoff.

Expected behavior:

- `low` makes the CPU less eager to spend power on boost and rapid performance
  ramp-up during idle or light-load periods.
- `normal` restores the balanced preference used for ordinary operation.
- `high` favors latency and throughput responsiveness when sustained demand is
  detected.

The exact power savings are platform- and workload-dependent. Under sustained
heavy load, EPP alone may save little or nothing because it is not a TDP/PPT
limit.

The policy reads CPU utilization, normalized load, CPU PSI, I/O PSI, and network
throughput. It uses sustained windows and cooldowns to avoid flapping. The
`policy_bias` config value selects conservative presets: `power`, `normal`, or
`performance`. Explicit threshold values in TOML override the preset.

## Install From Release Archive

Download a release archive and its checksum from the GitHub release page, then
verify and install it:

```bash
sha256sum -c kill-bill-<version>.sha256
tar -xzf kill-bill-<version>.tar.gz
cd kill-bill-<version>
sudo ./deploy/install.sh --dry-run
sudo ./deploy/install.sh
```

Validate the installed command before enabling the service:

```bash
sudo kill-bill --check-config
sudo kill-bill --status
sudo kill-bill --once --dry-run
sudo kill-bill --once
```

Enable the service only after one-shot validation:

```bash
sudo systemctl enable --now kill-bill.service
```

The installer refuses to enable or start the service when `auto-cpufreq` is
active or enabled. It never disables or removes `auto-cpufreq` automatically.

## Source Checkout Usage

Run from source:

```bash
python3 bin/kill-bill --check-config --config config/kill-bill.toml
python3 bin/kill-bill --status --config config/kill-bill.toml
sudo python3 bin/kill-bill --once --dry-run --config config/kill-bill.toml
```

Install locally:

```bash
sudo ./deploy/install.sh --dry-run
sudo ./deploy/install.sh
sudo kill-bill --status
sudo kill-bill --once --dry-run
sudo kill-bill --once
```

## Validation

```bash
grep -H . \
  /sys/devices/system/cpu/cpufreq/policy0/scaling_driver \
  /sys/devices/system/cpu/cpufreq/policy0/scaling_governor \
  /sys/devices/system/cpu/cpufreq/policy0/energy_performance_preference \
  /sys/devices/system/cpu/cpufreq/policy0/energy_performance_available_preferences

grep -H . /sys/devices/system/cpu/cpufreq/policy*/energy_performance_preference
```

Run tests:

```bash
python3 -m unittest discover -s tests
```
