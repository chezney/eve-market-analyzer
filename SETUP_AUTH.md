# EVE Online SSO Authentication Setup Guide

This guide will walk you through setting up EVE Online SSO authentication so you can access market data from player-owned structures like **F7C-H0 - B E A N B A G**.

## Prerequisites

- An EVE Online account
- Access to the structure you want to analyze (docking rights)
- Python and the API dependencies installed

## Step 1: Create an EVE Developer Application

1. Go to **EVE Developers** website:
   ```
   https://developers.eveonline.com/
   ```

2. Click **"Login"** in the top right and sign in with your EVE Online account

3. Navigate to **"Applications"** in the menu

4. Click **"Create New Application"**

5. Fill in the application details:
   - **Name**: `EVE Market Analyzer` (or any name you prefer)
   - **Description**: `Personal market analysis tool`
   - **Connection Type**: Select **"Authentication & API Access"**
   - **Permissions/Scopes**: Select the following scopes:
     - `esi-markets.structure_markets.v1` (Access to structure market data)
     - `esi-universe.read_structures.v1` (Access to structure information)

6. **Callback URL**: Enter exactly:
   ```
   http://localhost:8000/auth/callback
   ```
   **Important**: This must match exactly, including the port!

7. Click **"Create Application"**

8. You will now see your application's details:
   - **Client ID**: A long string of characters
   - **Secret Key**: Click "Show Secret Key" to reveal it

## Step 2: Configure Your .env File

1. Open the `.env` file in your project directory

2. Update the following values with your Client ID and Secret Key:
   ```env
   EVE_CLIENT_ID=your_client_id_here
   EVE_CLIENT_SECRET=your_client_secret_here
   ```

3. Verify the structure ID is set:
   ```env
   HOME_STRUCTURE_ID=1041052227408
   ```

4. Save the file

## Step 3: Install Dependencies

If you haven't already, install the updated dependencies:

```bash
pip install -r requirements.txt
```

## Step 4: Start the API Server

Start the server:

```bash
python main.py
```

Or:

```bash
uvicorn main:app --reload
```

The server should start at `http://localhost:8000`

## Step 5: Authenticate Your Character

### Method 1: Using Your Browser

1. Open your browser and go to:
   ```
   http://localhost:8000/auth/login
   ```

2. You'll see a JSON response with an `authorization_url`. Copy that URL.

3. Paste it into your browser and press Enter

4. You'll be redirected to EVE Online's login page. **Login with the character that has access to the structure**

5. Review the permissions and click **"Authorize"**

6. You'll be redirected back to `http://localhost:8000/auth/callback`

7. You should see a success page showing your **Character Name** and **Character ID**

8. **IMPORTANT**: Copy your **Character ID** - you'll need this for API requests!

### Method 2: Using API Docs (Swagger UI)

1. Open `http://localhost:8000/docs`

2. Find the `/auth/login` endpoint and click "Try it out"

3. Click "Execute"

4. Copy the `authorization_url` from the response

5. Follow steps 3-8 from Method 1 above

## Step 6: Check Authentication Status

Verify you're authenticated:

```bash
curl http://localhost:8000/auth/status
```

You should see:
```json
{
  "authenticated": true,
  "active_characters": 1,
  "character_ids": ["your_character_id"],
  "message": "Authentication active"
}
```

## Step 7: Analyze Structure Market

Now you can analyze your structure's market!

### Using Swagger UI (Easiest)

1. Go to `http://localhost:8000/docs`

2. Find the `/analyze/structure` endpoint

3. Click "Try it out"

4. Fill in the parameters:
   - **character_id**: Your character ID from Step 5
   - **structure_id**: Leave blank to use the default (1041052227408)
   - **min_profit_margin**: 5 (or your preferred minimum margin %)
   - **top_n**: 50 (number of recommendations)

5. Click "Execute"

6. You'll see recommendations comparing prices between Jita and your structure!

### Using curl

```bash
curl "http://localhost:8000/analyze/structure?character_id=YOUR_CHARACTER_ID&structure_id=1041052227408&min_profit_margin=10&top_n=20"
```

Replace `YOUR_CHARACTER_ID` with your actual character ID.

## Example Response

```json
{
  "analysis_time": "2025-11-18T12:00:00",
  "home_station_id": 1041052227408,
  "jita_station_id": 60003760,
  "total_items_analyzed": 542,
  "recommendations": [
    {
      "type_id": 34,
      "type_name": "Tritanium",
      "buy_location": "Jita",
      "sell_location": "Structure",
      "buy_price": 5.50,
      "sell_price": 7.20,
      "profit_per_unit": 1.70,
      "profit_margin_percent": 30.91,
      "recommendation": "Buy in Jita at 5.50 ISK, sell at structure for 7.20 ISK"
    }
  ]
}
```

## Troubleshooting

### Error: "Unauthorized - No token provided"

**Solution**: You need to authenticate first. Go to `/auth/login` and follow the OAuth flow.

### Error: "No valid token for character"

**Solutions**:
1. Your token may have expired (tokens last 20 minutes). Re-authenticate at `/auth/login`
2. Make sure you're using the correct character_id

### Error: "403 Forbidden" when accessing structure

**Possible causes**:
1. Your character doesn't have docking rights to the structure
2. The structure ID is incorrect
3. You didn't grant the required scopes during authorization

**Solution**:
- Verify your character can dock at F7C-H0 - BEANBAG in-game
- Re-authenticate and ensure you grant all requested permissions
- Verify the structure ID is correct

### Error: "Callback URL mismatch"

**Solution**: Make sure the callback URL in your EVE Developer Application exactly matches:
```
http://localhost:8000/auth/callback
```

## Security Notes

### For Production Use

If deploying this publicly, you MUST:

1. **Use HTTPS**: Update callback URL to `https://your-domain.com/auth/callback`

2. **Change the SECRET_KEY** in `.env`:
   ```env
   SECRET_KEY=your-very-long-random-secret-key-here
   ```
   Generate with: `python -c "import secrets; print(secrets.token_urlsafe(32))"`

3. **Use a proper database**: Replace the in-memory token storage with Redis or a database

4. **Implement token refresh**: Tokens expire after 20 minutes - implement automatic refresh

### For Development (Current Setup)

- Tokens are stored in memory (will be lost when server restarts)
- No encryption (OK for localhost only)
- Single user mode

## Next Steps

Once authenticated, you can:

1. **Compare specific items** between Jita and your structure:
   ```
   GET /compare/{type_id}?character_id=YOUR_ID
   ```

2. **Get structure information**:
   ```python
   # Add this endpoint if needed
   GET /structure/info?character_id=YOUR_ID&structure_id=1041052227408
   ```

3. **Automate analysis**: Create scripts that periodically check for profitable opportunities

## Support

- **EVE SSO Documentation**: https://docs.esi.evetech.net/docs/sso/
- **ESI API Browser**: https://esi.evetech.net/ui/
- **EVE Developers**: https://developers.eveonline.com/

## Legal

EVE Online and the EVE logo are the registered trademarks of CCP hf. All rights reserved worldwide.
