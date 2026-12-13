# Surveyed households

Built by `scripts/build_households.py` from `KuryenteWise_real_household_data.xlsx`
(22 households, 81 bills, 178 appliance rows). `households.csv` has a `reliability` column:

- high: Main household (VECO bills, 14 months incl. 3 real bills)
- medium: tenants' own meter readings (H6-H21), interview only, no meter photos
- low: H1-H5, kWh derived from peso bill / 18 with an ASSUMED first reading

Appliance wattages and duty cycles are typical values, not measurements.
