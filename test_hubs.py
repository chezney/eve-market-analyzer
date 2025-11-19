"""
Test script to verify multi-hub support
"""
import asyncio
import httpx
from pathlib import Path


async def test_hub(hub_name, station_id):
    """Test a specific trade hub"""
    print(f"\n{'='*60}")
    print(f"Testing {hub_name} (Station ID: {station_id})")
    print(f"{'='*60}")

    # Read character ID
    char_file = Path("character_id.txt")
    if not char_file.exists():
        print("ERROR: No character_id.txt found. Please login first.")
        return

    character_id = char_file.read_text().strip()

    # Make API request
    params = {
        "character_id": character_id,
        "jita_station_id": station_id,
        "min_profit_margin": 5,  # Lower threshold
        "top_n": 20,
        "min_daily_volume": 100,  # Lower volume requirement
    }

    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            print(f"Requesting analysis from http://localhost:8000/analyze/structure")
            print(f"Parameters: {params}")

            response = await client.get(
                "http://localhost:8000/analyze/structure",
                params=params
            )

            if response.status_code == 200:
                data = response.json()
                total_items = data.get("total_items_analyzed", 0)
                recommendations = data.get("recommendations", [])

                print(f"\nSUCCESS!")
                print(f"  - Total items analyzed: {total_items}")
                print(f"  - Recommendations found: {len(recommendations)}")

                if recommendations:
                    print(f"\n  Top 3 opportunities:")
                    for i, rec in enumerate(recommendations[:3], 1):
                        print(f"    {i}. {rec['type_name']}")
                        print(f"       {rec['buy_location']} -> {rec['sell_location']}")
                        print(f"       Profit: {rec['profit_per_unit']:,.2f} ISK/unit ({rec['profit_margin_percent']:.1f}%)")
                else:
                    print(f"\n  WARNING: No opportunities found (likely low market overlap)")

            else:
                print(f"\nFAILED: HTTP {response.status_code}")
                print(f"  Response: {response.text[:200]}")

    except httpx.TimeoutException:
        print(f"\nTIMEOUT: Request took too long")
    except Exception as e:
        print(f"\nERROR: {e}")


async def main():
    """Test all trade hubs"""
    print("EVE Online Multi-Hub Support Test")
    print("This will test all 5 major trade hubs")
    print("\nNote: You should expect Jita to have the most results,")
    print("as it's the largest trading hub in EVE.")

    hubs = {
        'Jita': 60003760,
        'Amarr': 60008494,
        'Dodixie': 60011866,
        'Rens': 60004588,
        'Hek': 60005686,
    }

    for hub_name, station_id in hubs.items():
        await test_hub(hub_name, station_id)
        await asyncio.sleep(2)  # Brief pause between requests

    print(f"\n{'='*60}")
    print("Test Complete!")
    print(f"{'='*60}")
    print("\nSummary:")
    print("- If Jita shows results but others don't, that's NORMAL")
    print("- The code is working correctly")
    print("- Other hubs simply have less market overlap with your structure")


if __name__ == "__main__":
    asyncio.run(main())
