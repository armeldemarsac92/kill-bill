![otterstack-powerd illustration](illustration.png)

# kill-bill

`kill-bill` currently ships `otterstack-powerd`, a conservative adaptive CPU EPP
manager for Linux hosts using `amd-pstate-epp`.

## otterstack-powerd

`otterstack-powerd` changes only:

```text
/sys/devices/system/cpu/cpufreq/policy*/energy_performance_preference
```

It does not change governors, min/max frequencies, TDP/PPT/RAPL, suspend state,
or OpenStack/Kolla services.

Profiles:

- `low`: `balance_power`
- `normal`: `balance_performance`
- `high`: `performance`

The policy reads CPU utilization, normalized load, CPU PSI, I/O PSI, and network
throughput. It uses sustained windows and cooldowns to avoid flapping. The
`policy_bias` config value selects conservative presets: `power`, `normal`, or
`performance`. Explicit threshold values in TOML override the preset.

## Local Usage

Run from source:

```bash
rtk python3 bin/otterstack-powerd --check-config --config config/otterstack-powerd.toml
rtk python3 bin/otterstack-powerd --status --config config/otterstack-powerd.toml
rtk sudo python3 bin/otterstack-powerd --once --dry-run --config config/otterstack-powerd.toml
```

Install locally:

```bash
rtk sudo ./deploy/install.sh --dry-run
rtk sudo ./deploy/install.sh
rtk sudo otterstack-powerd --status
rtk sudo otterstack-powerd --once --dry-run
rtk sudo otterstack-powerd --once
```

Enable the service only after one-shot validation:

```bash
rtk sudo systemctl enable --now otterstack-powerd.service
```

The installer refuses to enable or start the service when `auto-cpufreq` is
active or enabled. It never disables or removes `auto-cpufreq` automatically.

## Validation

```bash
rtk proxy grep -H . \
  /sys/devices/system/cpu/cpufreq/policy0/scaling_driver \
  /sys/devices/system/cpu/cpufreq/policy0/scaling_governor \
  /sys/devices/system/cpu/cpufreq/policy0/energy_performance_preference \
  /sys/devices/system/cpu/cpufreq/policy0/energy_performance_available_preferences

rtk proxy grep -H . /sys/devices/system/cpu/cpufreq/policy*/energy_performance_preference
```

Run tests:

```bash
rtk python3 -m unittest discover -s tests
```
