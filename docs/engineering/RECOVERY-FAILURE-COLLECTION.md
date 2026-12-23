# Recovery evidence after a failed Beryllium boot

Use this only if an experimental kernel returns to the POCO logo, black screen, or fails before Android starts and you have returned to TWRP/OrangeFox. It is read-only and does not flash or modify partitions.

## Capture previous-boot diagnostics

Download `scripts/synthink/collect_recovery_failure_evidence.sh` to the phone, then run from a root recovery shell:

```sh
su -c 'sh /sdcard/Download/collect_recovery_failure_evidence.sh /sdcard/Download/SynThink-boot-failure'
```

It copies only `console-ramoops*`, `dmesg-ramoops*`, and `/proc/last_kmsg` when available. It separately labels the current recovery kernel's dmesg (which is not the failed kernel's log) and records a read-only partition symlink listing.

If no pstore or last_kmsg exists, the report is explicitly `BLOCKED_NO_PREVIOUS_BOOT_LOG`. Do not interpret an empty pstore as proof that the boot was clean.

## CI triage

Place the reviewed pstore files under `device-evidence/failure/pstore/` and optional `last_kmsg.txt` under `device-evidence/failure/`, then run **Beryllium boot-chain evidence audit**. The workflow:
- checks the collector's shell syntax and all Python regression tests;
- classifies kernel panic/oops/watchdog signatures in previous-boot logs;
- fails the triage step when a fatal signature is found;
- reports no-pstore as BLOCKED and a clean log as INCONCLUSIVE, never as a boot success.

The repository is public. Inspect and redact pstore text before committing it. Do not upload boot images, keys, account data, or unrelated full logs. This recovery capture is for diagnosing early boot failure; only the separate runtime acceptance gate can prove Android reached bootanimation and HOME.
