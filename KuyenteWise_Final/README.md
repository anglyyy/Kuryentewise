# KuryenteWise

KuryenteWise is a responsive Streamlit app for Filipino households to estimate electricity use, record bills, forecast monthly use, find unusual changes, and compare savings actions.

Course: Applications Development and Emerging Technologies (BSIT-3B)  
Members: Joanah Loraine S. Mante and Angelie G. Opon  
Track: Web Development + AI

## Project links and demo

- Live URL: `https://kuryentewise-ulwakjb2pmvxxytgrdfqxx.streamlit.app/`
- Demo account: `oponangelie9@gmail.com`
- Demo password: `Angelie.789`


## Try it without signing in

The public landing page includes an appliance estimator and savings tip. Choose **Continue as guest** to enter multiple bills and appliances, generate a forecast, and use the dashboard and advisor. Guest data stays in the current Streamlit session and is never sent to Supabase. Sign up or log in and choose **Import guest data** on Home to merge appliances and bills into the account; duplicate bill months keep the account's existing bill.

The code is organized by pages, models, and shared utilities. `VERSION` records the current release label, `CHANGELOG.md` records changes, and Git is the recommended history for team contributions.

## User guide

1. On the public landing page, try the no-account estimator, continue as guest, or sign up/log in.
2. On Home, set the PHP/kWh rate and add appliances with watts, quantity and hours/day. Edit the appliance table or apply a batch action. Add multiple DOE-labeled products or load sample data.
3. Open History and enter each bill's year, month, number of billing days, kWh and PHP total. Existing month entries are updated. You can keep more than 12 months.
4. Review the forecast, confidence range and data source. Add at least three consecutive bills to use a learned model.
5. Open Dashboard for appliance cost shares and usage trends. Open Advisor for saving actions, anomaly checks and household-data chat. Use What-If to compare changed hours. Report provides downloads.
6. Remove individual rows with the indexed selector. Clear All asks for confirmation.

Bills are scaled to a 30-day equivalent for model inputs. The estimate is not a utility bill and depends on the accuracy of entered values.

Home's optional time-of-use settings start blank. Add only bands and rates that apply to your utility plan. Without bands, the app shows comfort and load tips and does not estimate savings from shifting hours. The supplied article mentions a VECO 10 p.m.–7 a.m. window, but a time window alone does not establish that a user's account has discounted TOU pricing, so it is not configured by default.

The **Compare Appliances** page compares DOE models of the same category and similar capacity. Aircon use scales by DOE CSPF ratio. Prices are never prefilled from unsourced claims; type a store price when no verified CSV estimate exists. Any available price is labeled with its check date and source.

## AI components

| Component | Algorithm/model | Specific AI service or API | Purpose |
|---|---|---|---|
| Forecast | Linear Regression, Random Forest, Gradient Boosting; selected by validation MAE, evaluated by household splits | No external AI API; local scikit-learn | Predict next 30-day kWh from the last three bills, the month and the household's appliance estimate; compare with naive last bill, show test metrics and an 80% residual range |
| Question intent | TF-IDF character 2–5-grams + Logistic Regression (C=10); 3-fold cross-validation; trained once per server with `st.cache_resource` | No external AI API; local scikit-learn | Classify English, Tagalog and Cebuano questions into ten intents, including best time to use an appliance. Questions below 40% confidence get a "please rephrase" reply |
| Appliance matching | Alias rules (ac, a/c, air con, aircon, fridge, ref) plus name/word matching | No external AI API; local Python rules | Link questions and saving tips to the right appliance; unknown appliances get an "add it on Home" reply |
| Saving recommendations | Appliance action rules ranked by calculated kWh and PHP savings | No external AI API; local Python rules | Estimate savings for each household appliance |
| Anomaly checks | Median/MAD robust z-score (falls back to a 25%-from-median rule when MAD is 0), PHP/kWh median comparison, appliance estimate gap | No external AI API; local Python rules | Flag unusual monthly usage, rates, and estimate gaps, labelled by year and month name |
| Dashboard analytics | Cost shares, monthly change, linear trend, unit-price change, seasonal comparison | No external AI API; local pandas/NumPy calculations | Explain household usage patterns |

The project uses local, non-generative components and makes no external AI calls. `data/collected_bills.csv` is the input location for real training bills. It must have `household_id,year,month,days,kwh` columns and enough consecutive rows for at least five households; an optional `appliance_est` column holds each household's appliance-list estimate (kWh/month). Without it, training uses the mean of the previous three bills. If the file is empty or too short, the app trains on synthetic households (each with its own −2% to +2% monthly trend and an appliance estimate 60–140% of real usage) and shows a warning on the Bill History page. The provided wattage PDF includes PHP bill totals but does not include billed kWh, so those figures are not misrepresented as training readings.

### Proposal-ready AI description

KuryenteWise is a web-based household energy analytics app. Its forecasting component uses scikit-learn Linear Regression, Random Forest and Gradient Boosting regressors trained on consecutive monthly household bills and selects the lowest validation-MAE model. It reports held-out household test MAE and R² beside a naive last-month baseline and uses held-out residuals for an 80% prediction range. A local TF-IDF character n-gram and Logistic Regression classifier routes supported multilingual questions; rule-based recommendation and anomaly components calculate results directly from the signed-in household's appliances and bills. The AI components call no external AI service or API. Supabase is used for authenticated household storage, not for AI inference.

## Architecture and data flow

```mermaid
flowchart TD
  Visitor[Visitor] --> Landing[Public Streamlit landing and estimator]
  Landing --> Auth[Supabase email authentication]
  Auth --> App[Authenticated Streamlit pages]
  App --> State[Session household state]
  State --> DB[(Supabase PostgreSQL with RLS)]
  State --> Forecast[Feature builder and household-split regressors]
  CSV[data/collected_bills.csv] --> Forecast
  Forecast --> UI[Forecast, range, evaluation]
  State --> Rules[Recommendation, anomaly, dashboard rules]
  State --> Intent[TF-IDF + Logistic Regression intent classifier]
  Rules --> UI
  Intent --> Answers[Intent response computed from household values]
  Answers --> UI
```

## Libraries and tools

| Library/tool | Use |
|---|---|
| Python 3.12 | Application language |
| Streamlit | Responsive web UI and navigation |
| pandas, NumPy | Household data and calculations |
| scikit-learn | Forecast regressors and intent classifier |
| Plotly | Interactive dashboard charts |
| Supabase Python client | Authentication and authenticated database calls |
| Supabase PostgreSQL | User-scoped storage protected by row-level security |
| pytest | Unit tests |

Exact dependency versions are pinned in `requirements.txt`. Release label: `0.5.0` (`VERSION`). Keep team changes in Git commits and summarize releases in `CHANGELOG.md`.

## Setup

1. Create a Supabase project. Enable email/password sign-up. Set the local Site URL to `http://localhost:8501`.
2. For a new database run `supabase_schema.sql`, then `supabase_tou_migration.sql`. For an existing database, run `supabase_auth_migration.sql`, then `supabase_bill_year_days_migration.sql` and `supabase_tou_migration.sql` in the SQL editor.
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`. Set `SUPABASE_URL` and the publishable/anon `SUPABASE_KEY`. Never commit actual keys; Streamlit Cloud secrets are configured in the app settings.
4. Create and activate a Python 3.12 virtual environment, then install dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml
git init
git add .
git commit -m "KuryenteWise 0.3.0"
streamlit run app.py
```

Edit the copied secrets before signing up. The public estimator is usable without database credentials.

## Tests

Run `python -m pytest -q` from the project root. `tests/test_new_features.py` covers batch edits, guest session privacy/import and forecast fallback, TOU honesty and multilingual intent classification, price validation and fallback lookup, and comparison break-even math. Existing tests cover forecasting, the advisor, datasets and pages.

## Price data collection

`data/catalog/prices.csv` contains indicative price ranges supplied in the project brief. Midpoints are used as typical estimates when only a range was given. The original text did not provide direct product URLs or a check date, so these rows are labeled unverified and should be checked before purchase. The team can replace them with retailer checks, recording brand, capacity, low/typical/high price, PHP currency, source name and direct URL, date checked, and notes. Require `price_low <= price_typical <= price_high`; validate changes with `python scripts/build_prices.py`.

## Deploy to Streamlit Community Cloud

1. Push the project to GitHub and create an app at [Streamlit Community Cloud](https://share.streamlit.io), selecting `app.py` and Python 3.12.
2. Add `SUPABASE_URL` and `SUPABASE_KEY` in app secrets.
3. Set the Supabase Site URL to the deployed HTTPS app address and test account signup, email confirmation, login, persistence and row-level security using two accounts.
4. Replace the live URL and demo placeholders above only after confirming the deployed link and demo account work.

A hosted URL and credentials cannot be truthfully filled in until deployment and account setup are performed by the project owners.

## Screenshots

Add current screenshots before submission. Capture the responsive landing page and no-account estimator, bill history with forecast/source, dashboard, advisor, and report. Save them as `screenshots/landing.png`, `screenshots/history.png`, `screenshots/dashboard.png`, `screenshots/advisor.png`, and `screenshots/report.png`. Keep real email addresses, API keys and private household data out of screenshots.

## Real data: DOE labels and surveyed households (v0.4.0)

- `data/catalog/`: 1,726 DOE energy-label rows (aircons, refrigerators, fans, washers, lighting). Used by the Advisor to name a labelled replacement model and estimate kWh/PHP saved. See `data/catalog/README.md`.
- `data/households/`: 22 surveyed households (81 bills, 178 appliance rows) with a reliability flag. Used for peer comparison and as a real-world check of the appliance estimate (median error about 34%).
- The forecast model trains on simulated households plus the 59 usable real rows from the survey (rows with at least one earlier consecutive bill). It is still mostly simulated: pure real-data training needs 5+ households with 4 consecutive bills each (30+ rows) in `data/collected_bills.csv`, and the survey has only 4 that long. The Bill History check holds each surveyed household out in turn; today the model (16.2 kWh error) ties with repeating the last bill (16.4 kWh).
- Home > "Sample data" loads any surveyed household or adds a DOE-labelled aircon, refrigerator or fan.
