## 0.4.0

- Added DOE energy-label catalog (`data/catalog/`, built from the five PDF lists) and `utils/catalog.py`.
- AI Advisor: new "upgrade" intent (English/Tagalog/Cebuano) and an "Upgrade options" table citing DOE label numbers.
- Added surveyed-household dataset (`data/households/`, 22 households) and a peer comparison on the Advisor page.
- Added `scripts/build_catalog.py` and `scripts/build_households.py` so the data can be rebuilt.
- Forecast model now trains on the simulated households plus 59 real rows from the 22 surveyed households (`models/predictor.py`). Because those households are now trained on, the Bill History check became leave-one-household-out. Result: model 16.2 kWh vs 16.4 kWh for repeating the last bill, i.e. no measurable gain yet.
- Home page: load any surveyed household as sample data, or add an aircon, refrigerator or fan from the DOE label list.
- Finding: per-category correction factors learned from the 22 households did not beat the plain watts x hours estimate
  in leave-one-out testing, so none were added to the estimator.

# Changelog

## 0.5.0 — 2026-12-15

- Added an editable appliance table with live estimated 30-day kWh/PHP totals and validated batch actions.
- Added guest bills and catalog products, guest-only session storage, and one-click account import with duplicate-month protection.
- Added optional user-entered TOU bands, appliance scheduling, an hourly use chart, and multilingual best-time advice. Flat-rate mode makes no peso-saving claim.
- Added DOE model comparison, cumulative ownership-cost charts, CSPF scaling for aircons, and break-even estimates.
- Added price lookup. Ranges without a retailer link or check date are kept in `prices_unverified.csv` and are not shown.
- Added `supabase_tou_migration.sql` for user TOU settings and scheduling preferences.
- Added feature regression tests.

## Unreleased

- Confirm before demo data replaces saved data.
- Refrigerator estimates apply an assumed 42% duty cycle; removed the unsafe "use it one hour less" tip.
- Forecast ranges are labelled by how they were calculated.
- Added a check of the model against surveyed households (`data/real_household_bills.csv`).
- The advisor handles long saving questions and messages naming several appliances.
- Added forgot password, stay signed in after refresh, privacy notice and account deletion (`supabase_delete_account.sql`).

## 0.3.0 — 2026-12-11

### Forecast model
- Fixed a train/serve mismatch: the `appliance_est` feature was a copy of the 3-bill mean in training but the user's appliance total at prediction time. Synthetic households now carry their own appliance estimate (real usage × 0.6–1.4), and training rows use it (`models/predictor.py`).
- `data/collected_bills.csv` accepts an optional `appliance_est` column; the 3-bill mean is used only when it is missing or empty.
- Replaced the fixed +2%/month synthetic growth with a random per-household trend (−2% to +2%/month). The demo history (370→340 kWh) now forecasts about 346 kWh instead of about 379 kWh.
- Forecast results include `synthetic` and `margin`; the Bill History page shows a warning, not just a caption, when metrics come from simulated training data.

### Ask KuryenteWise (intent classifier)
- The classifier is trained once and its cross-validated accuracy computed once with `@st.cache_resource` (`train_classifier()`, `chat_accuracy()`), instead of on every question and page rerun.
- Added a 0.4 confidence threshold on `predict_proba`; uncertain questions get a "not sure what you mean" reply listing supported topics. Logistic Regression now uses `C=10` so in-domain probabilities clear the threshold.
- New `bill` intent with English, Cebuano and Tagalog phrases (e.g. "pila akong bayad karong bulan", "magkano bill ko ngayong buwan") that replies with the latest bill; these were misclassified as "anomaly".
- Added appliance phrases (TV, laptop, washing machine) to the `appliance` intent.
- An `appliance` question about an appliance that is not in the list now says so instead of falling through to saving tips; a `biggest` question with no appliances asks the user to add some.
- Appliance matching recognizes "ac", "AC", "a/c", "air con", "aircon", "air conditioner", "fridge" and "ref" case-insensitively (`appliance_kinds()`, `find_appliance()`).

### Anomaly detection
- Removed the always-true `if mad >= 0`. When MAD is 0 the check now flags only values more than 25% from the median and never prints "inf".
- All messages use "2026 June"-style labels, including the PHP-per-kWh message.

### Smaller fixes
- Saving recommendations use the same alias matching, so appliances named "AC" or "Air con" get the aircon tip.
- `home.py`: adding an "Other (custom)" appliance with 0 W shows an error asking for the wattage instead of silently using 100 W.
- Bill History: billing-days input widened to 25–35.
- Report: removed the dead `st.session_state["ai_tips"]` branch; the HTML report now includes the 80% range and training source, matching the Markdown report.
- Removed the unused `utils/ai_advisor.py` (nothing imported it).

### Landing page and dependencies
- Redesigned the account pop-up: wide two-panel layout with a blue welcome panel, icon inputs, full-width submit button and a "Don't have an account? / Already have an account?" switch (`landing.py`, `utils/auth.py`).
- Pinned Streamlit to 1.50.0 (needed for `width=` on buttons and medium-width dialogs).

### Tests
- Added `tests/test_v030_fixes.py` (29 tests) covering each fix above, including AppTest checks of the Home, Bill History and Report pages.

### Carried over from the previous Unreleased section
- Removed external generative AI and all external generative AI key/model settings; AI features now run locally with scikit-learn and explainable calculations.
- Added household-split bill forecasting, 30-day normalization, validation model selection, held-out evaluation, uncertainty range and household walk-forward comparison.
- Added multilingual intent classification, ranked savings actions, anomaly checks and dashboard insights.
- Added public landing page and no-account estimator.
- Added bill year and billing days, multi-year history migration, automatic sorting and indexed removal.
- Added confirmation before Clear All, input limits, tests and pinned dependencies.
- Rewrote setup, AI proposal description, architecture, user guide and deploy documentation.
