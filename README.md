# EVE Online Market Analyzer

A comprehensive market analysis tool for EVE Online that helps traders identify profitable opportunities between their structure and major trade hubs.

## Features

- **Multi-Hub Analysis**: Compare prices across all 5 major trade hubs (Jita, Amarr, Dodixie, Rens, Hek)
- **Structure Support**: Analyze player-owned structures with OAuth2 authentication
- **Volume Analysis**: Includes market history and daily trading volume data
- **Cargo Optimization**: Calculate profit per m³ to optimize cargo space
- **Easy-to-use GUI**: Simple Tkinter interface for non-technical users
- **REST API**: FastAPI backend for programmatic access
- **SQLite Caching**: Fast item name and volume lookups

## Screenshots

The GUI provides an intuitive interface for market analysis with sortable results and filtering options.

## Installation

### Prerequisites

- Python 3.8+
- EVE Online Developer Application (for OAuth2)

### Setup

1. Clone the repository:
```bash
git clone https://github.com/YOUR_USERNAME/eve-market-analyzer.git
cd eve-market-analyzer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file with your EVE Online application credentials:
```env
EVE_CLIENT_ID=your_client_id_here
EVE_SECRET_KEY=your_secret_key_here
EVE_CALLBACK_URL=http://localhost:3000/auth/callback
HOME_STRUCTURE_ID=your_structure_id_here
```

### Getting EVE Online API Credentials

1. Go to [EVE Online Developers](https://developers.eveonline.com/)
2. Create a new application
3. Add the following scopes:
   - `esi-markets.structure_markets.v1`
4. Set the callback URL to `http://localhost:3000/auth/callback`
5. Copy your Client ID and Secret Key to the `.env` file

## Usage

### GUI Application

1. Start the login server:
```bash
python login.py
```

2. In a new terminal, start the API server:
```bash
python main.py
```

3. In another terminal, start the GUI:
```bash
python gui.py
```

4. Click "Login with EVE Online" and authorize the application
5. Select your analysis mode and click "Analyze Market"

### Analysis Modes

- **All Hubs**: Compare against all 5 major trade hubs simultaneously
- **Single Hub**: Compare against a specific trade hub (Jita, Amarr, etc.)

### Results

Results show:
- Item names
- Buy/sell locations
- Prices and quantities
- Profit per unit and total profit
- Profit margin percentage
- Daily trading volume
- Profit per m³ for cargo optimization

## API Documentation

The FastAPI server runs on `http://localhost:8000` and provides:

- `/docs` - Interactive API documentation (Swagger UI)
- `/analyze/structure` - Single hub analysis
- `/analyze/all_hubs` - Multi-hub analysis  
- `/analyze/what_to_buy` - Best items to buy from hubs (backend only)
- `/auth/*` - OAuth2 authentication endpoints

## Project Structure

```
eve-market-analyzer/
├── main.py              # FastAPI server
├── gui.py               # Tkinter GUI
├── login.py             # OAuth2 login server
├── esi_client.py        # ESI API client
├── market_service.py    # Market analysis logic
├── auth_service.py      # Authentication handling
├── config.py            # Configuration management
├── models.py            # Pydantic data models
├── item_cache.py        # SQLite caching layer
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Configuration

Edit `.env` to customize:

- `ESI_BASE_URL`: ESI API endpoint (default: tranquility)
- `ESI_DATASOURCE`: Data source (default: tranquility)
- `API_TIMEOUT`: API request timeout in seconds
- `HOME_STRUCTURE_ID`: Your default structure ID

## Features in Detail

### Item Caching

The application uses SQLite to cache item names and volumes, dramatically speeding up repeated analyses.

### Market History

Pulls 30 days of market history from ESI to calculate:
- Average daily trading volume
- Total volume
- Volume consistency score

### Profit Calculations

- **Profit per Unit**: Sell price - Buy price
- **Profit Margin %**: (Profit / Buy price) × 100
- **Total Profit**: min(buy_qty, sell_qty) × profit_per_unit
- **Profit per m³**: profit_per_unit / item_volume

### Sorting Options

- Sort by Margin % (find best percentages)
- Sort by Total Profit (find biggest trades)
- Sort by ISK/m³ (optimize cargo space)

## Troubleshooting

**Authentication Expired**: EVE SSO tokens last 20 minutes. Click "Login with EVE Online" again.

**No Results**: Lower the minimum profit margin or minimum daily volume filters.

**Slow Performance**: First run is slow while building the cache. Subsequent runs are much faster.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- CCP Games for the EVE Online ESI API
- EVE Online community for market trading knowledge

## Disclaimer

This tool is not affiliated with or endorsed by CCP Games. EVE Online and all associated logos and designs are the intellectual property of CCP hf.
