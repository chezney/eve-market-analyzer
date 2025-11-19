"""
Script to search for station/structure information
"""
import asyncio
import httpx


async def search_structure(search_term: str):
    """Search for a structure by name"""
    base_url = "https://esi.evetech.net/latest"

    print(f"Searching for: {search_term}")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Search for the structure
        search_url = f"{base_url}/search/"
        params = {
            "categories": "structure,station",
            "search": search_term,
            "strict": "false",
            "datasource": "tranquility"
        }

        try:
            print("\nSearching EVE Online database...")
            response = await client.get(search_url, params=params)
            response.raise_for_status()
            results = response.json()

            print(f"\nSearch results: {results}")

            # Check for stations
            if "station" in results:
                print(f"\nFound {len(results['station'])} station(s):")
                for station_id in results['station']:
                    station_url = f"{base_url}/universe/stations/{station_id}/"
                    station_response = await client.get(station_url, params={"datasource": "tranquility"})
                    station_data = station_response.json()
                    print(f"  - ID: {station_id}")
                    print(f"    Name: {station_data.get('name')}")
                    print(f"    System ID: {station_data.get('system_id')}")
                    print()

            # Check for structures (player-owned)
            if "structure" in results:
                print(f"\nFound {len(results['structure'])} structure(s):")
                print("\nNOTE: Player-owned structures require authentication to access.")
                print("Structure IDs found:")
                for structure_id in results['structure']:
                    print(f"  - Structure ID: {structure_id}")
                print("\nTo access structure market data, you need:")
                print("1. ESI authentication token")
                print("2. Access rights to the structure")
                print("3. Character must be in the structure's access list")

        except httpx.HTTPStatusError as e:
            print(f"HTTP Error: {e}")
            print(f"Response: {e.response.text}")
        except Exception as e:
            print(f"Error: {e}")


async def search_system(system_name: str):
    """Search for a solar system"""
    base_url = "https://esi.evetech.net/latest"

    print(f"\nSearching for system: {system_name}")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30.0) as client:
        search_url = f"{base_url}/search/"
        params = {
            "categories": "solarsystem",
            "search": system_name,
            "strict": "false",
            "datasource": "tranquility"
        }

        try:
            response = await client.get(search_url, params=params)
            response.raise_for_status()
            results = response.json()

            if "solarsystem" in results:
                print(f"\nFound {len(results['solarsystem'])} system(s):")
                for system_id in results['solarsystem']:
                    system_url = f"{base_url}/universe/systems/{system_id}/"
                    system_response = await client.get(system_url, params={"datasource": "tranquility"})
                    system_data = system_response.json()
                    print(f"  - System ID: {system_id}")
                    print(f"    Name: {system_data.get('name')}")
                    print(f"    Constellation ID: {system_data.get('constellation_id')}")

                    # Get structures in system (requires auth for player structures)
                    print(f"    Note: Structures in nullsec/lowsec require authentication")
                    print()
        except Exception as e:
            print(f"Error: {e}")


async def main():
    print("EVE Online Structure/Station Finder")
    print("=" * 60)

    # Search for F7C-H0
    await search_system("F7C-H0")

    # Search for BEANBAG or variations
    await search_structure("BEANBAG")
    await search_structure("B E A N B A G")
    await search_structure("F7C-H0")

    print("\n" + "=" * 60)
    print("IMPORTANT NOTES:")
    print("=" * 60)
    print("F7C-H0 is in NULL SECURITY space (Initiative Holding territory).")
    print()
    print("Player-owned structures (Keepstars, Fortizars, etc.) have limitations:")
    print("1. You CANNOT access structure market data without authentication")
    print("2. You need an ESI token from a character with access to the structure")
    print("3. Public market data only works for NPC stations")
    print()
    print("If you want to compare with nullsec structures, you need to:")
    print("1. Authenticate with EVE SSO (Single Sign-On)")
    print("2. Use a character that has docking rights at the structure")
    print("3. Implement OAuth2 flow in the API")
    print()
    print("RECOMMENDATION:")
    print("- Use NPC stations (Jita, Amarr, etc.) for comparison")
    print("- Or manually check prices in-game for F7C-H0")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
