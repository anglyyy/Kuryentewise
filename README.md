# KuryenteWise

KuryenteWise helps Filipino households estimate electricity costs, forecast the next bill and compare ways to save.

Course — Applications Development and Emerging Technologies (BSIT-3B)

Members — Joanah Loraine S. Mante and Angelie G. Opon

## Set up Supabase

1. Open your Supabase project. Under **Authentication → Sign In / Providers**, enable **Email** and allow new users to sign up. Keep **Confirm email** enabled for deployment. For quick testing in a development project, you can turn it off to sign in immediately after signup.
2. Under **Authentication → URL Configuration**, set **Site URL** to `http://localhost:8501` for local testing. Set it to your deployed HTTPS app URL when you go live. With confirmation enabled, users open the email link, then log in with their password. For public signups, configure a sender for confirmation emails in Supabase. [Supabase password authentication](https://supabase.com/docs/guides/auth/passwords)
3. Run [supabase_auth_migration.sql](supabase_auth_migration.sql) in the **SQL Editor**. It supports a fresh project and one using the original profile-code schema. Upgrading? Back up the database first. The migration preserves the old tables in the restricted `kw_legacy` schema. New accounts start with empty households because the old codes contain no verified account ownership.
4. The three active tables in **public** are `profiles`, `appliances`, and `bill_history`. Each uses a UUID `user_id` and row-level security. In **Table Editor**, check that RLS is enabled on all three.
5. Get your project URL and **publishable** key from the project’s **Connect** dialog or **Settings → API Keys**. A legacy **anon** key also works. Put them in the Streamlit secrets described below. [Supabase API keys](https://supabase.com/docs/guides/getting-started/api-keys)

## Run locally

From the folder containing `app.py`, create a fresh Python environment. These commands use Windows PowerShell and Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .streamlit/secrets.toml)) {
    Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml
}
```

On macOS or Linux, use `python3 -m venv .venv`, activate it with `source .venv/bin/activate`, and copy the example file if needed. Edit `.streamlit/secrets.toml` to set `SUPABASE_URL` and `SUPABASE_KEY`. Accounts and autosave require these settings. `GEMINI_API_KEY` is optional. The Advisor provides built-in tips when Gemini is unavailable. Git ignores the local secrets file.

```powershell
streamlit run app.py
```

On Windows, you can also launch the configured project with `run.bat`. Open [KuryenteWise on localhost](http://localhost:8501). If PowerShell prevents activation, use `.\.venv\Scripts\python.exe -m streamlit run app.py` after installing the requirements with that same interpreter.

## User guide

Open **Sign up**, enter your full name and email, then enter the same password twice (at least eight characters). If email confirmation is enabled, confirm your address and use **Log in**. Once signed in, choose a page from the bottom menu.

| Page | What you can do |
| --- | --- |
| Home | Add appliances and set your electricity rate to estimate monthly usage and cost. **Load Demo Data** replaces the current household inputs with a sample. |
| History | Enter past bills in chronological order and see a next-month forecast. Three months of history unlock the model-based forecast. |
| Dashboard | Compare appliance costs and monthly trends. |
| Advisor | Generate savings tips or ask a question in the chat. |
| What-If | Change daily usage with the sliders to compare projected costs. |
| Report | Download your household report as HTML or Markdown, or export the appliance table as CSV. |

The bottom menu keeps your session open while you move between pages. Your saved rate, appliances and bills return when you sign in again. Reports are generated from the active household. Use **Log out** in the account area to end the session. A full browser reload can require a new login.

## Test locally with two accounts

1. Sign up as the first test user. On Home, add an appliance with a recognizable name. In History, enter a bill. Open Report and check both values.
2. On a narrow screen, tap each of the six menu items. Check that the active item turns blue, the menu stays at the bottom as you scroll, and you can reach the last control, including the Advisor chat box.
3. Log out. The login card should appear, including when you open a bookmarked Report URL. Sign up as a second user. Home and History should be empty and Report should prompt you to add appliances.
4. Sign back in as the first user. Check that the original appliance and bill return. Also try a wrong password and mismatched signup passwords to verify the form feedback.

## Deploy to Streamlit Community Cloud

Push the project files to your GitHub repository. In [Streamlit Community Cloud](https://share.streamlit.io), choose **Create app**, then select the repository, branch and path to `app.py`. In **Advanced settings**, choose Python 3.12 and enter the same TOML settings under **Secrets**. Deploy and update Supabase’s Site URL to the deployed app address. [Community Cloud deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

Built with Streamlit, pandas, NumPy, scikit-learn, Plotly, Supabase and Google Gemini. The forecasting model trains on synthetic household data.

## Login design and password recovery

The login and signup forms use the existing KuryenteWise logo in a frosted-glass card. The native password eye button reveals or hides the value. **Remember me** retains the email after logging out in the same tab. A full browser refresh can clear it. Google and Facebook buttons are omitted because their OAuth providers and callbacks require additional configuration.

To enable **Forgot password?**, open **Authentication → Email Templates → Reset Password** in Supabase and replace the message body with the following. The app accepts the code directly.

```html
<h2>Reset your KuryenteWise password</h2>
<p>Enter this code in KuryenteWise to choose a new password.</p>
<p><strong>{{ .Token }}</strong></p>
<p>If you did not request a reset, you can ignore this email.</p>
```

Then set `PASSWORD_RESET_ENABLED = true` in your local `.streamlit/secrets.toml` or Streamlit Cloud secrets. Use the Supabase email provider settings to configure delivery for your deployment. The app sends a recovery code with `reset_password_for_email`, verifies it with `verify_otp(type="recovery")` and sets the password with `update_user`. A friendly setup message appears until recovery is enabled. [Supabase email template documentation](https://supabase.com/docs/guides/auth/auth-email-templates)

Test with `python -m streamlit run app.py`. Check Log in and Sign up at desktop and phone widths, toggle the password eye, test invalid inputs, and sign in to check the bottom menu. For recovery, request a code, enter it, set a new password, and log in again.

## Interview Data & References

Source: **Joanah / Angelie Opon**, household respondent, interview (2026).
The dataset in [data/household_interviews.csv](data/household_interviews.csv) contains
nine self-reported monthly kWh readings across three households, spanning
**February–November 2026**. These are three separate three-month histories.

| Household | Reading period (2026) | Monthly usage (kWh) |
| --- | --- | --- |
| House 1 | February, March, April | 400, 380, 500 |
| House 2 | September, October, November | 200, 190, 250 |
| House 3 | June, July, August | 90, 100, 120 |

Only electricity usage was collected during the interview. Peso bill amounts are
**estimated at ₱13.20/kWh**, using `bill = round(kwh * 13.2, 2)`; they are not
reported or verified bills. The CSV preserves the collected kWh figures and their
source. The sample loader adds estimated bills and provenance metadata in session
state. Changing the current electricity rate affects forecasts, not these original
sample bill estimates.

On Home, select **House 1**, **House 2**, or **House 3**, then click
**Load Sample Household**. Open History to view the readings and prediction, or
Report to preview/download a report with the interview reference. No appliance
inventory was collected, so a loaded sample starts with an empty appliance list.
Reports support these history-only samples. Sample sessions are kept in the current
tab, with autosave paused; **Return to My Household** restores your previous inputs
and resumes normal autosave. A reload or logout ends the sample session.

The Random Forest and Linear Regression models remain trained on **synthetic data**.
The three interviewed households are used strictly as **sample/validation cases,
not training data**, and do not contribute to the displayed synthetic train/test
metrics. Each history provides the three months required to generate a forecast.
Without a measured following month, these cases alone do not establish forecast
accuracy.
