"""
Quick Market Analysis Script

Usage:
    python analyze.py [character_id] [options]

Examples:
    python analyze.py 123456789
    python analyze.py 123456789 --margin 15 --top 10
    python analyze.py  (uses character_id.txt if available)
"""
import asyncio
import httpx
import sys
import argparse
from pathlib import Path


async def analyze_market(character_id, structure_id=None, min_margin=10, top_n=20, min_volume=100):
    """Analyze structure market and display recommendations"""

    api_url = "http://localhost:8000"

    print("=" * 70)
    print("F7C-H0 - BEANBAG Market Analysis")
    print("=" * 70)
    print()
    print(f"Character ID: {character_id}")
    print(f"Structure ID: {structure_id or '1041052227408 (default)'}")
    print(f"Min Profit Margin: {min_margin}%")
    print(f"Min Daily Volume: {min_volume:,} units")
    print(f"Top Recommendations: {top_n}")
    print()
    print("Fetching market data and volume history... (this may take 30-40 seconds)")
    print()

    # Build URL
    params = {
        "character_id": character_id,
        "min_profit_margin": min_margin,
        "top_n": top_n,
        "min_daily_volume": min_volume,
    }

    if structure_id:
        params["structure_id"] = structure_id

    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            response = await client.get(
                f"{api_url}/analyze/structure",
                params=params
            )
            response.raise_for_status()
            data = response.json()

            # Display results
            print("=" * 70)
            print("ANALYSIS COMPLETE")
            print("=" * 70)
            print()
            print(f"Analysis Time: {data.get('analysis_time')}")
            print(f"Total Items Analyzed: {data.get('total_items_analyzed')}")
            print(f"Recommendations Found: {len(data.get('recommendations', []))}")
            print()

            recommendations = data.get('recommendations', [])

            if not recommendations:
                print("No profitable opportunities found with current criteria.")
                print(f"Try lowering --margin below {min_margin}%")
                print()
                return

            print("=" * 70)
            print("TOP TRADING OPPORTUNITIES")
            print("=" * 70)
            print()

            for i, rec in enumerate(recommendations, 1):
                print(f"{i}. {rec['type_name']} (Type ID: {rec['type_id']})")
                print(f"   Strategy: {rec['buy_location']} -> {rec['sell_location']}")
                print(f"   Buy Price:  {rec['buy_price']:>15,.2f} ISK (Available: {rec.get('buy_quantity', 0):,} units)")
                print(f"   Sell Price: {rec['sell_price']:>15,.2f} ISK (Available: {rec.get('sell_quantity', 0):,} units)")
                print(f"   Profit/Unit: {rec['profit_per_unit']:>14,.2f} ISK")
                print(f"   Margin:     {rec['profit_margin_percent']:>15.2f}%")

                # Show volume data
                if rec.get('daily_volume_avg'):
                    print(f"   Daily Volume: {rec['daily_volume_avg']:>12,.0f} units/day (Score: {rec.get('volume_score', 0):.0f}/100)")

                print(f"   >> {rec['recommendation']}")
                print()

            print("=" * 70)
            print("SUMMARY")
            print("=" * 70)

            total_opportunities = len(recommendations)
            avg_margin = sum(r['profit_margin_percent'] for r in recommendations) / total_opportunities
            best_margin = recommendations[0]['profit_margin_percent']

            print(f"Total Opportunities: {total_opportunities}")
            print(f"Average Margin: {avg_margin:.2f}%")
            print(f"Best Margin: {best_margin:.2f}%")
            print()

        except httpx.HTTPStatusError as e:
            print("=" * 70)
            print("ERROR")
            print("=" * 70)
            print()

            if e.response.status_code == 401:
                print("Authentication error!")
                print("Your session may have expired (tokens last 20 minutes)")
                print()
                print("Solution: Run authentication again")
                print("  python login.py")
                print()
            elif e.response.status_code == 403:
                print("Access forbidden!")
                print("Your character may not have access to the structure")
                print()
                print("Make sure:")
                print("  1. You have docking rights at F7C-H0 - BEANBAG")
                print("  2. You authenticated with the correct character")
                print()
            else:
                print(f"HTTP {e.response.status_code}: {e.response.text}")
                print()

        except httpx.TimeoutException:
            print("Request timed out!")
            print("The EVE API may be slow. Try again in a moment.")
            print()

        except Exception as e:
            print(f"Unexpected error: {e}")
            print()
            print("Make sure the server is running:")
            print("  python main.py")
            print()


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Analyze F7C-H0 - BEANBAG market prices vs Jita"
    )
    parser.add_argument(
        "character_id",
        nargs="?",
        help="Your EVE character ID (from authentication)"
    )
    parser.add_argument(
        "--structure",
        type=int,
        help="Structure ID (default: 1041052227408)"
    )
    parser.add_argument(
        "--margin",
        type=float,
        default=10.0,
        help="Minimum profit margin %% (default: 10)"
    )
    parser.add_argument(
        "--top",
        type=int,
        default=20,
        help="Number of recommendations (default: 20)"
    )
    parser.add_argument(
        "--volume",
        type=int,
        default=100,
        help="Minimum daily trading volume (default: 100)"
    )

    args = parser.parse_args()

    # Get character ID
    character_id = args.character_id

    # Try to load from file if not provided
    if not character_id:
        char_file = Path("character_id.txt")
        if char_file.exists():
            character_id = char_file.read_text().strip()
            print(f"Using character ID from character_id.txt: {character_id}")
            print()
        else:
            print("ERROR: Character ID required!")
            print()
            print("Usage:")
            print("  python analyze.py YOUR_CHARACTER_ID")
            print()
            print("Or run authentication first:")
            print("  python login.py")
            print()
            sys.exit(1)

    try:
        asyncio.run(analyze_market(
            character_id=character_id,
            structure_id=args.structure,
            min_margin=args.margin,
            top_n=args.top,
            min_volume=args.volume
        ))
    except KeyboardInterrupt:
        print()
        print("Analysis cancelled by user")
        print()


if __name__ == "__main__":
    main()
