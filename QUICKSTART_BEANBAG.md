# Quick Start Guide: F7C-H0 - BEANBAG Market Analysis

This is a simplified guide to get you analyzing market prices at F7C-H0 - BEANBAG as quickly as possible.

## What You'll Get

Compare market prices between **Jita 4-4** (main trade hub) and **F7C-H0 - BEANBAG** (your nullsec structure) to find profitable trading opportunities.

## 5-Minute Setup

### Step 1: Install Dependencies (1 minute)

```bash
cd C:\Jupyter\Eve
pip install -r requirements.txt
```

### Step 2: Create EVE Developer App (2 minutes)

1. Go to: https://developers.eveonline.com/applications
2. Login with your EVE account
3. Click "Create New Application"
4. Fill in:
   - Name: `Market Analyzer`
   - Connection Type: `Authentication & API Access`
   - Scopes: Check these two:
     - `esi-markets.structure_markets.v1`
     - `esi-universe.read_structures.v1`
   - Callback URL: `http://localhost:8000/auth/callback`
5. Click Create
6. Copy your **Client ID** and **Secret Key**

### Step 3: Configure .env (1 minute)

Edit `.env` file and replace:

```env
EVE_CLIENT_ID=paste_your_client_id_here
EVE_CLIENT_SECRET=paste_your_secret_key_here
```

The structure ID is already set: `HOME_STRUCTURE_ID=1041052227408`

### Step 4: Start Server (30 seconds)

```bash
python main.py
```

### Step 5: Authenticate (1 minute)

1. Open browser: http://localhost:8000/auth/login
2. Copy the `authorization_url` from the response
3. Paste URL in browser
4. Login with your EVE character (must have access to F7C-H0)
5. Click "Authorize"
6. **Save your Character ID** from the success page!

## Using the API

### Check You're Authenticated

```bash
curl http://localhost:8000/auth/status
```

### Analyze F7C-H0 Market

Replace `YOUR_CHARACTER_ID` with your actual character ID:

```bash
curl "http://localhost:8000/analyze/structure?character_id=YOUR_CHARACTER_ID&min_profit_margin=10&top_n=20"
```

### Using Swagger UI (Easier!)

1. Go to: http://localhost:8000/docs
2. Find `/analyze/structure` endpoint
3. Click "Try it out"
4. Enter your `character_id`
5. Adjust `min_profit_margin` and `top_n` as desired
6. Click "Execute"
7. See your recommendations!

## What You'll See

The API returns recommendations like:

```json
{
  "type_name": "Tritanium",
  "buy_location": "Jita",
  "sell_location": "Structure",
  "buy_price": 5.50,
  "sell_price": 7.20,
  "profit_per_unit": 1.70,
  "profit_margin_percent": 30.91,
  "recommendation": "Buy in Jita at 5.50 ISK, sell at structure for 7.20 ISK"
}
```

## Parameters You Can Adjust

- **min_profit_margin**: Only show items with at least this profit % (default: 5%)
- **top_n**: How many recommendations to show (default: 50)

Example: Only show items with 20%+ profit, top 10:
```bash
curl "http://localhost:8000/analyze/structure?character_id=YOUR_ID&min_profit_margin=20&top_n=10"
```

## Troubleshooting

**"No valid token"**: Your session expired (20 min). Go back to `/auth/login`

**"403 Forbidden"**: Your character doesn't have docking rights at F7C-H0

**"Unauthorized"**: You need to set up EVE SSO first (Step 2-3)

**"Structure ID required"**: Make sure HOME_STRUCTURE_ID is set in .env

## Next Steps

- Set up automatic analysis (cron job or scheduled task)
- Export results to CSV/Excel
- Set up alerts for high-margin opportunities
- Analyze specific items: `GET /compare/{type_id}`

## Full Documentation

- Complete setup: `SETUP_AUTH.md`
- All endpoints: `README.md`
- API docs: http://localhost:8000/docs

## Your Configuration

- **Structure**: F7C-H0 - B E A N B A G
- **Structure ID**: 1041052227408
- **Comparison Hub**: Jita 4-4 (60003760)
- **Region**: The Forge (10000002)

Happy trading! o7
