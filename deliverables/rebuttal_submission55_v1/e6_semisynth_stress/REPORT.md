# E6: Semi-Synthetic Counterfactual Stress Test on Real-Device MTC Baselines

> **Disclaimer**: Semi-synthetic counterfactual stress test on real-device MTC baselines. Quantifies structural boundary differences across heterogeneous real-device RAM and timezone distributions; does NOT replace end-to-end real-device attacks.

- Generated (UTC): `2026-12-17T08:25:37.659686+00:00`
- Repro command: `deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B deliverables/rebuttal_submission55_v1/e6_semisynth_stress/run.py`
- Active tzdb: `2026f`

## 1. Memory Upward Spoofing (`W_new in {2, 4, 8, 16}` GiB, positive iff `W_new > upper_power2(N)`)

### `dev_plus_reserved_261` (evaluable `247/261`)
- Unperturbed baseline alarms (FP): `R_REL=0`, `W>8=0`, `W>4=150`, `W>2=231`
- All upward spoofs (`223` pairs): `R_REL=223`, `W>8=185`, `W>4=222`, `W>2=223`
- Within-spec (`W_new <= 8`, `38` pairs): `R_REL=38`, `W>8=0`, `W>4=37`, `W>2=38`

### `all_primary_891` (evaluable `826/891`)
- Unperturbed baseline alarms (FP): `R_REL=0`, `W>8=0`, `W>4=507`, `W>2=785`
- All upward spoofs (`795` pairs): `R_REL=795`, `W>8=633`, `W>4=784`, `W>2=794`
- Within-spec (`W_new <= 8`, `162` pairs): `R_REL=162`, `W>8=0`, `W>4=151`, `W>2=161`

## 2. Timezone Spoofing vs Legitimate Synchronized Shift

### `dev_plus_reserved_261` (evaluable `261/261`)
- Unperturbed baseline alarms (FP): `R_TZ=0`, `web_off>-480=1`
- Web-only spoof (`±60/±120/±480` min, `1305` pairs): `R_TZ=1305`, `web_off>-480=783`
- Sync legit shift (fixed `GMT±HH:MM`, `1305` pairs, FP): `R_TZ=0`, `web_off>-480=783`
- Sync legit shift (5 IANA cities, `1305` pairs, FP): `R_TZ=0`, `web_off>-480=1044`

### `all_primary_891` (evaluable `891/891`)
- Unperturbed baseline alarms (FP): `R_TZ=0`, `web_off>-480=3`
- Web-only spoof (`±60/±120/±480` min, `4456` pairs): `R_TZ=4456`, `web_off>-480=2675`
- Sync legit shift (fixed `GMT±HH:MM`, `4456` pairs, FP): `R_TZ=0`, `web_off>-480=2675`
- Sync legit shift (5 IANA cities, `4455` pairs, FP): `R_TZ=0`, `web_off>-480=3564`
