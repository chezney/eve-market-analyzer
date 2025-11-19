from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse, HTMLResponse
from market_service import MarketService
from models import MarketAnalysisResponse
from config import settings
from auth import eve_auth
import uvicorn

app = FastAPI(
    title="EVE Online Market Analyzer",
    description="API for comparing market prices between Jita and your home station",
    version="1.0.0",
)

market_service = MarketService()

# Store state for OAuth flow (use database in production)
oauth_states = {}


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "EVE Online Market Analyzer API",
        "version": "1.0.0",
        "authenticated": len(eve_auth.token_manager.tokens) > 0,
        "endpoints": {
            "/analyze": "Analyze market between Jita and home station",
            "/compare/{type_id}": "Compare specific item prices",
            "/auth/login": "Login with EVE Online SSO",
            "/auth/status": "Check authentication status",
            "/health": "Health check endpoint",
        },
    }


@app.get("/auth/login")
async def login():
    """Initiate EVE Online SSO login"""
    if not settings.eve_client_id or not settings.eve_client_secret:
        raise HTTPException(
            status_code=500,
            detail="EVE SSO not configured. Please set EVE_CLIENT_ID and EVE_CLIENT_SECRET in .env file"
        )

    auth_url, state = eve_auth.get_authorization_url()
    oauth_states[state] = True  # Store state to validate callback

    return {
        "message": "Please visit the authorization URL to login",
        "authorization_url": auth_url,
        "instructions": [
            "1. Click the authorization_url above (or copy to browser)",
            "2. Login with your EVE Online account",
            "3. Authorize the application",
            "4. You will be redirected back to the callback URL",
            "5. The API will automatically receive your access token"
        ]
    }


@app.get("/auth/callback")
async def auth_callback(code: str = Query(...), state: str = Query(...)):
    """Handle EVE SSO callback"""
    # Validate state
    if state not in oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state parameter")

    # Remove used state
    del oauth_states[state]

    try:
        # Exchange code for token
        token_data = await eve_auth.exchange_code_for_token(code)

        # Get character info
        character_info = await eve_auth.get_character_info(token_data["access_token"])

        # Store token
        character_id = character_info["character_id"]
        eve_auth.token_manager.store_token(character_id, token_data)

        return HTMLResponse(content=f"""
        <html>
            <head><title>Authentication Successful</title></head>
            <body style="font-family: Arial, sans-serif; padding: 50px; text-align: center;">
                <h1 style="color: green;">✓ Authentication Successful!</h1>
                <p><strong>Character:</strong> {character_info['character_name']}</p>
                <p><strong>Character ID:</strong> {character_id}</p>
                <p>You can now close this window and use the API with structure access.</p>
                <hr>
                <p>Your character ID is: <code>{character_id}</code></p>
                <p>Use this ID in API requests that require authentication.</p>
                <br>
                <a href="http://localhost:8000/docs">Go to API Documentation</a>
            </body>
        </html>
        """)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Authentication failed: {str(e)}")


@app.get("/auth/status")
async def auth_status():
    """Check authentication status"""
    tokens = eve_auth.token_manager.tokens

    if not tokens:
        return {
            "authenticated": False,
            "message": "No active sessions. Please login at /auth/login"
        }

    return {
        "authenticated": True,
        "active_characters": len(tokens),
        "character_ids": list(tokens.keys()),
        "message": "Authentication active"
    }


@app.get("/auth/logout")
async def logout(character_id: str = Query(..., description="Character ID to logout")):
    """Logout and clear stored tokens"""
    eve_auth.token_manager.clear_token(character_id)
    return {"message": f"Logged out character {character_id}"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "eve-market-analyzer"}


@app.get("/analyze", response_model=MarketAnalysisResponse)
async def analyze_market(
    home_station_id: int = Query(
        default=None,
        description="Your home station ID. If not provided, uses config value.",
    ),
    jita_station_id: int = Query(
        default=60003760, description="Jita station ID (default: Jita 4-4)"
    ),
    min_profit_margin: float = Query(
        default=5.0,
        description="Minimum profit margin % to show recommendations",
        ge=0,
        le=100,
    ),
    top_n: int = Query(
        default=50, description="Number of top recommendations to return", ge=1, le=500
    ),
):
    """
    Analyze market prices between Jita and your home station.

    Returns recommendations for profitable trading opportunities based on price differences.

    **Parameters:**
    - **home_station_id**: Your home station ID (uses config if not provided)
    - **jita_station_id**: Jita trading hub station ID (default: 60003760 - Jita 4-4)
    - **min_profit_margin**: Minimum profit margin % to include (default: 5%)
    - **top_n**: Number of recommendations to return (default: 50)

    **Returns:**
    - List of trading recommendations sorted by profit margin
    - Each recommendation includes buy/sell locations, prices, and profit calculations
    """
    try:
        # Use home_station_id from query param or config
        home_id = home_station_id if home_station_id else settings.home_station_id

        print(f"Starting market analysis...")
        print(f"Home Station: {home_id}")
        print(f"Jita Station: {jita_station_id}")
        print(f"Min Profit Margin: {min_profit_margin}%")

        result = await market_service.analyze_market(
            home_station_id=home_id,
            jita_station_id=jita_station_id,
            min_profit_margin=min_profit_margin,
            top_n=top_n,
        )

        return result

    except Exception as e:
        print(f"Error during market analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error analyzing market: {str(e)}")


@app.get("/compare/{type_id}")
async def compare_item(
    type_id: int,
    home_station_id: int = Query(
        default=None, description="Your home station ID"
    ),
    jita_station_id: int = Query(
        default=60003760, description="Jita station ID"
    ),
):
    """
    Compare prices for a specific item between Jita and your home station.

    **Parameters:**
    - **type_id**: The EVE Online item type ID
    - **home_station_id**: Your home station ID (uses config if not provided)
    - **jita_station_id**: Jita station ID (default: 60003760)

    **Returns:**
    - Detailed price comparison for the specific item
    - Best buy and sell prices at both locations
    - Trading opportunities and profit calculations
    """
    try:
        home_id = home_station_id if home_station_id else settings.home_station_id

        result = await market_service.get_item_comparison(
            type_id=type_id,
            home_station_id=home_id,
            jita_station_id=jita_station_id,
        )

        return result

    except Exception as e:
        print(f"Error comparing item {type_id}: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"Error comparing item: {str(e)}"
        )


@app.get("/analyze/structure", response_model=MarketAnalysisResponse)
async def analyze_structure_market(
    character_id: str = Query(..., description="Your authenticated character ID"),
    structure_id: int = Query(
        default=None,
        description="Structure ID to analyze. If not provided, uses HOME_STRUCTURE_ID from config.",
    ),
    jita_station_id: int = Query(
        default=60003760, description="Jita station ID (default: Jita 4-4)"
    ),
    min_profit_margin: float = Query(
        default=5.0,
        description="Minimum profit margin % to show recommendations",
        ge=0,
        le=100,
    ),
    top_n: int = Query(
        default=50, description="Number of top recommendations to return", ge=1, le=500
    ),
    min_daily_volume: int = Query(
        default=100, description="Minimum average daily trading volume", ge=0
    ),
):
    """
    Analyze market prices between Jita and a player-owned structure.
    **Requires authentication!**

    You must first login at /auth/login and use your character_id from the response.

    **Parameters:**
    - **character_id**: Your authenticated character ID (required)
    - **structure_id**: Structure ID to analyze (uses config if not provided)
    - **jita_station_id**: Jita trading hub station ID (default: 60003760)
    - **min_profit_margin**: Minimum profit margin % to include (default: 5%)
    - **top_n**: Number of recommendations to return (default: 50)
    - **min_daily_volume**: Minimum average daily trading volume (default: 100)

    **Returns:**
    - List of trading recommendations sorted by profit margin
    - Each recommendation includes buy/sell locations, prices, and profit calculations
    """
    try:
        # Get access token for this character
        access_token = eve_auth.token_manager.get_token(character_id)
        if not access_token:
            raise HTTPException(
                status_code=401,
                detail=f"No valid token for character {character_id}. Please login at /auth/login"
            )

        # Use structure_id from query param or config
        struct_id = structure_id if structure_id else settings.home_structure_id
        if not struct_id:
            raise HTTPException(
                status_code=400,
                detail="Structure ID required. Either provide it as parameter or set HOME_STRUCTURE_ID in .env"
            )

        print(f"Starting structure market analysis...")
        print(f"Structure ID: {struct_id}")
        print(f"Jita Station: {jita_station_id}")
        print(f"Min Profit Margin: {min_profit_margin}%")
        print(f"Using character: {character_id}")

        # Create authenticated market service
        auth_market_service = MarketService(access_token=access_token)

        result = await auth_market_service.analyze_structure_market(
            structure_id=struct_id,
            jita_station_id=jita_station_id,
            min_profit_margin=min_profit_margin,
            top_n=top_n,
            min_daily_volume=min_daily_volume,
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error during structure market analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error analyzing structure market: {str(e)}")


@app.get("/analyze/all_hubs", response_model=MarketAnalysisResponse)
async def analyze_all_hubs_market(
    character_id: str = Query(..., description="Your authenticated character ID"),
    structure_id: int = Query(
        default=None,
        description="Structure ID to analyze. If not provided, uses HOME_STRUCTURE_ID from config.",
    ),
    min_profit_margin: float = Query(
        default=5.0,
        description="Minimum profit margin % to show recommendations",
        ge=0,
        le=100,
    ),
    top_n: int = Query(
        default=50, description="Number of top recommendations to return PER DIRECTION", ge=1, le=500
    ),
    min_daily_volume: int = Query(
        default=100, description="Minimum average daily trading volume", ge=0
    ),
):
    """
    Analyze market prices between ALL major trade hubs and a player-owned structure.
    **Requires authentication!**

    This endpoint compares your structure against all 5 major trade hubs simultaneously:
    - Jita (The Forge)
    - Amarr (Domain)
    - Dodixie (Sinq Laison)
    - Rens (Heimatar)
    - Hek (Metropolis)

    **Parameters:**
    - **character_id**: Your authenticated character ID (required)
    - **structure_id**: Structure ID to analyze (uses config if not provided)
    - **min_profit_margin**: Minimum profit margin % to include (default: 5%)
    - **top_n**: Number of recommendations to return PER DIRECTION (default: 50)
    - **min_daily_volume**: Minimum average daily trading volume (default: 100)

    **Returns:**
    - List of trading recommendations from ALL hubs sorted by profit margin
    - Each recommendation shows the specific hub to trade with
    """
    try:
        # Get access token for this character
        access_token = eve_auth.token_manager.get_token(character_id)
        if not access_token:
            raise HTTPException(
                status_code=401,
                detail=f"No valid token for character {character_id}. Please login at /auth/login"
            )

        # Use structure_id from query param or config
        struct_id = structure_id if structure_id else settings.home_structure_id
        if not struct_id:
            raise HTTPException(
                status_code=400,
                detail="Structure ID required. Either provide it as parameter or set HOME_STRUCTURE_ID in .env"
            )

        print(f"Starting ALL HUBS market analysis...")
        print(f"Structure ID: {struct_id}")
        print(f"Min Profit Margin: {min_profit_margin}%")
        print(f"Using character: {character_id}")

        # Create authenticated market service
        auth_market_service = MarketService(access_token=access_token)

        result = await auth_market_service.analyze_structure_vs_all_hubs(
            structure_id=struct_id,
            min_profit_margin=min_profit_margin,
            top_n=top_n,
            min_daily_volume=min_daily_volume,
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error during all-hubs market analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error analyzing all-hubs market: {str(e)}")


@app.get("/analyze/what_to_buy", response_model=MarketAnalysisResponse)
async def analyze_what_to_buy(
    character_id: str = Query(..., description="Your authenticated character ID"),
    structure_id: int = Query(
        default=None,
        description="Structure ID to analyze. If not provided, uses HOME_STRUCTURE_ID from config.",
    ),
    min_profit_margin: float = Query(
        default=5.0,
        description="Minimum profit margin % to show recommendations",
        ge=0,
        le=100,
    ),
    top_n: int = Query(
        default=50, description="Number of top recommendations to return", ge=1, le=500
    ),
):
    """
    Analyze what items to buy from trade hubs and sell at your structure.
    **Requires authentication!**

    This endpoint finds high-volume items with good profit margins across all 5 major trade hubs.
    Results are sorted by a composite score (volume * margin) to prioritize the best opportunities.

    **Parameters:**
    - **character_id**: Your authenticated character ID (required)
    - **structure_id**: Structure ID to analyze (uses config if not provided)
    - **min_profit_margin**: Minimum profit margin % to include (default: 5%)
    - **top_n**: Number of top recommendations to return (default: 50)

    **Returns:**
    - List of items to buy from trade hubs, sorted by trading volume * profit margin
    - Shows which hub has the best price for each item
    """
    try:
        # Get access token for this character
        access_token = eve_auth.token_manager.get_token(character_id)
        if not access_token:
            raise HTTPException(
                status_code=401,
                detail=f"No valid token for character {character_id}. Please login at /auth/login"
            )

        # Use structure_id from query param or config
        struct_id = structure_id if structure_id else settings.home_structure_id
        if not struct_id:
            raise HTTPException(
                status_code=400,
                detail="Structure ID required. Either provide it as parameter or set HOME_STRUCTURE_ID in .env"
            )

        print(f"Starting WHAT TO BUY analysis...")
        print(f"Structure ID: {struct_id}")
        print(f"Min Profit Margin: {min_profit_margin}%")
        print(f"Using character: {character_id}")

        # Create authenticated market service
        auth_market_service = MarketService(access_token=access_token)

        result = await auth_market_service.analyze_what_to_buy(
            structure_id=struct_id,
            min_profit_margin=min_profit_margin,
            top_n=top_n,
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error during what-to-buy analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error analyzing what to buy: {str(e)}")


@app.get("/stations/common")
async def get_common_stations():
    """
    Get a list of commonly used station IDs in EVE Online.

    Useful for finding your home station ID.
    """
    return {
        "common_stations": {
            "Jita 4-4": {
                "station_id": 60003760,
                "region": "The Forge",
                "description": "Main trading hub",
            },
            "Amarr": {
                "station_id": 60008494,
                "region": "Domain",
                "description": "Amarr trade hub",
            },
            "Dodixie": {
                "station_id": 60011866,
                "region": "Sinq Laison",
                "description": "Dodixie trade hub",
            },
            "Rens": {
                "station_id": 60004588,
                "region": "Heimatar",
                "description": "Rens trade hub",
            },
            "Hek": {
                "station_id": 60005686,
                "region": "Metropolis",
                "description": "Hek trade hub",
            },
        },
        "note": "To find your station ID, you can search in-game or use the EVE Online ESI API browser at https://esi.evetech.net/ui/",
    }


if __name__ == "__main__":
    print("Starting EVE Online Market Analyzer API...")
    print(f"Home Station ID: {settings.home_station_id}")
    print(f"Jita Station ID: {settings.jita_station_id}")
    print(f"Home Structure ID: {settings.home_structure_id}")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
