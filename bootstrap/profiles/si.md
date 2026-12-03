# Profile Overlay: Spark-Ignition (SI) Gasoline

## Key Operational Targets (Starting Baselines -- Always Verify on Engine)
- **Idle & Light Cruise:** `lambda = 1.00` (catalyst window); lean-burn non-cat cruise up to `1.05-1.10` only if combustion stability (COV_IMEP) permits.
- **High Load NA (WOT):** `lambda = 0.85-0.88` (rich best torque; gasoline AFR `12.5-13.0`).
- **High Load Forced Induction (Boosted):** `lambda = 0.78-0.84` (gasoline AFR `11.5-12.3`) for charge cooling, knock suppression, and EGT/catalyst protection.
- **Catalyst / EGT Enrichment:** Trigger component protection enrichment when modeled or measured pre-turbine/pre-cat EGT approaches `880-950 C`.

## SI-Specific Calibration Traps
- **PFI vs GDI Injection Timing:** PFI typically targets End-of-Injection (EOI) on a closed hot intake valve at low load for vaporization, shifting earlier at high RPM/duty. GDI requires Start-of-Injection (SOI) timing during intake stroke (homogeneous) to avoid piston-top wetting (soot/LSPI) or split injection (cat heating / high load cooling).
- **LSPI (Low-Speed Pre-Ignition):** Downsized turbocharged GDI engines at low RPM (`1500-3000`) and high BMEP/boost are vulnerable to destructive stochastic pre-ignition before spark; mitigate by limiting low-RPM torque/boost, avoiding excessive intake-stroke wall wetting, and keeping rich/cool targets.
- **VVT Coupling:** Advancing intake cam (earlier IVC) boosts low/mid-range trapped air mass and raises effective compression ratio -> lowers knock threshold. Always re-check spark after VVT changes.
- **OEM Torque Model Integrity:** On Bosch/Siemens/Ford/GM/modern Hitachi ECUs, changing spark or airflow without aligning torque/efficiency maps causes false torque-intervention throttle cuts or harsh automatic transmission shifts.
