# KuryenteWise
AI Electricity Bill Predictor and Energy-Saving Advisor for Filipino Households.
Course: Applications Development and Emerging Technologies (BSIT-3B)
Members: Joanah Loraine S. Mante, Angelie G. Opon

## Run locally
```
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then add your Gemini key
streamlit run app.py
```
The app works without a Gemini key (rule-based tips fallback).

## Deploy (Streamlit Community Cloud)
Push to GitHub > share.streamlit.io > New app > select repo, main file `app.py` > Advanced settings > Secrets (paste the contents of secrets.toml).

## User guide
1. Click **Load Demo Data** (or add your own appliances and rate).
2. Home: see estimated monthly bill.
3. **Bill History & Prediction**: add past months, see next-month forecast.
4. **Dashboard**: charts per appliance.
5. **AI Advisor**: tips and what-if simulator.

## Libraries / AI
Streamlit, pandas, NumPy, scikit-learn (Random Forest, Linear Regression), Plotly, Google Gemini API.
