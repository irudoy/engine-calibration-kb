# Profile Overlay: Alternative Fuels, Flex-Fuel & WMI

## Always Calibrate in Lambda, Never Fixed Gasoline-Scale AFR
- Wideband O2 sensors measure oxygen balance (`lambda`), not fuel chemistry. Keeping targets in `lambda` keeps the combustion equivalence ratio consistent when switching from E0 (`14.7`) to E85 (`~9.8`), M100 (`6.45`), LPG (`15.5`), or CNG (`17.2`).

## Ethanol / E85 & Flex-Fuel Calibration
- **Fuel Mass & Hardware Headroom:** True E85 (`stoich ~9.8`) requires `~50%` more fuel mass (`~42-43%` more volume) than E0 at equal lambda (`~30-38%` more volume for seasonal E70-E85 vs E10 pump gas, and more if running higher boost). Verify fuel pump flow, injector duty cycle, and E85-compatible elastomers/filters first.
- **Charge Cooling & Knock Margin:** Ethanol's high latent heat of vaporization (`~840 kJ/kg` vs `~350 kJ/kg` for gasoline) cools the intake charge and strongly raises knock resistance. Many boosted engines become **MBT-limited** rather than knock-limited on E85 -- **do not keep advancing spark just because knock is absent**; find MBT on a dyno or cap timing conservatively to avoid excessive peak cylinder pressure and bent rods.
- **Flex-Fuel Blending:** Use a live ethanol-content sensor (50-150 Hz frequency = 0-100% ethanol; pulse width = fuel temp) to interpolate between E0 and E85 tables for stoichiometry/fuel multiplier, spark advance, boost target, and cold cranking.
- **Cold-Start Enrichment:** Ethanol has low vapor pressure below ~10-15 C; cold cranking and ASE require substantially more fuel at high ethanol % and low ECT.

## Gaseous Fuels (LPG / CNG) & Methanol / WMI
- **LPG / CNG:** Gaseous port injection displaces intake air volume (lowering volumetric efficiency vs liquid fuel), requires gas-temperature and reducer-pressure compensation, and burns slower at lean/high-RPM loads -> watch exhaust valve recession and elevated EGT under sustained high load.
- **Water-Methanol Injection (WMI):** Water absorbs heat (suppressing knock/EGT without adding fuel); methanol adds both charge cooling and flammable fuel mass (shifting lambda richer). **Mandatory failsafe:** tie WMI flow/pressure sensor directly to ECU boost/spark cut or fallback map -- losing WMI flow on a WMI-dependent spark/boost calibration causes immediate detonation.
