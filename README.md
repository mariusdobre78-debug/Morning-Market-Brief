# Morning Market Brief

A full Streamlit product for scanning overnight financial news and turning it into a morning stock-market briefing.

## What this app does
- Pulls overnight news from the Marketaux API
- Scores stories by likely market impact
- Groups headlines into High / Medium / Low impact
- Shows a morning summary, data table, and charts
- Lets you filter by catalyst and impact tier

## What you need
1. A free API key from Marketaux: https://www.marketaux.com/documentation
2. Python 3.10+ installed

## Local setup
```bash
cd morning_market_product
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export MARKETAUX_API_KEY='your_key_here'
streamlit run app.py
```

On Windows PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:MARKETAUX_API_KEY='your_key_here'
streamlit run app.py
```

## Easiest deployment
### Streamlit Community Cloud
1. Create a GitHub repository.
2. Upload all files in this folder.
3. Go to Streamlit Community Cloud.
4. Click **Create app**.
5. Select your GitHub repo and set `app.py` as the entrypoint.
6. Add `MARKETAUX_API_KEY` in the app secrets/settings.
7. Deploy.

Useful docs:
- Streamlit deployment guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app
- Streamlit deployment steps: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Alternative deployment
### Render
- Build command: `pip install -r requirements.txt`
- Start command: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`

## Suggested daily workflow
- Open the dashboard around 7:00–8:30am ET.
- Filter to High and Medium impact.
- Read the generated summary first.
- Review catalyst concentration and time clustering.
- Open the links for any names on your watchlist.

## Next upgrades
- Premarket movers and volume confirmation
- Watchlist-specific alerts
- Email delivery every morning
- Database history for multi-day trend analysis
