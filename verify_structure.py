"""
Script to verify a structure ID
"""
import asyncio
import httpx


async def verify_structure(structure_id: int):
    """Verify a structure ID and get its information"""
    base_url = "https://esi.evetech.net/latest"

    print(f"Verifying Structure ID: {structure_id}")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Try to get structure information
        structure_url = f"{base_url}/universe/structures/{structure_id}/"
        params = {"datasource": "tranquility"}

        try:
            print("\nAttempting to fetch structure info (unauthenticated)...")
            response = await client.get(structure_url, params=params)
            response.raise_for_status()
            data = response.json()

            print("\nSUCCESS! Structure found:")
            print(f"  Name: {data.get('name', 'N/A')}")
            print(f"  System ID: {data.get('solar_system_id', 'N/A')}")
            print(f"  Type ID: {data.get('type_id', 'N/A')}")
            print(f"  Owner ID: {data.get('owner_id', 'N/A')}")

            # Get system name
            system_id = data.get('solar_system_id')
            if system_id:
                system_url = f"{base_url}/universe/systems/{system_id}/"
                system_response = await client.get(system_url, params=params)
                system_data = system_response.json()
                print(f"  System Name: {system_data.get('name', 'N/A')}")

            return True

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401 or e.response.status_code == 403:
                print("\nSTRUCTURE EXISTS but requires authentication!")
                print(f"  Structure ID {structure_id} is VALID")
                print(f"  Status Code: {e.response.status_code} {'Unauthorized' if e.response.status_code == 401 else 'Forbidden'}")
                print("\nThis means:")
                print("  - The structure ID is correct")
                print("  - You need authentication to access details")
                print("  - Market data will also require authentication")
                return True
            elif e.response.status_code == 404:
                print("\nSTRUCTURE NOT FOUND!")
                print(f"  Structure ID {structure_id} does not exist")
                print(f"  Status Code: 404 Not Found")
                return False
            else:
                print(f"\nHTTP Error {e.response.status_code}: {e}")
                print(f"Response: {e.response.text}")
                return False

        except Exception as e:
            print(f"\nError: {e}")
            return False


async def test_market_access(structure_id: int):
    """Test if we can access market data for the structure"""
    base_url = "https://esi.evetech.net/latest"

    print("\n" + "=" * 60)
    print("Testing Market Data Access...")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Try to get market orders
        market_url = f"{base_url}/markets/structures/{structure_id}/"
        params = {"datasource": "tranquility"}

        try:
            print(f"\nAttempting to fetch market orders (unauthenticated)...")
            response = await client.get(market_url, params=params)
            response.raise_for_status()
            orders = response.json()

            print(f"\nSUCCESS! Retrieved {len(orders)} market orders")
            if orders:
                print("\nSample order:")
                print(f"  Type ID: {orders[0].get('type_id')}")
                print(f"  Price: {orders[0].get('price'):,.2f} ISK")
                print(f"  Volume: {orders[0].get('volume_remain')}")
            return True

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                print("\nMarket data requires AUTHENTICATION")
                print("  Status Code: 403 Forbidden")
                print("\nYou will need to implement EVE SSO authentication")
                return False
            else:
                print(f"\nHTTP Error {e.response.status_code}")
                print(f"Response: {e.response.text}")
                return False

        except Exception as e:
            print(f"\nError: {e}")
            return False


async def main():
    structure_id = 1041052227408

    structure_valid = await verify_structure(structure_id)

    if structure_valid:
        await test_market_access(structure_id)

        print("\n" + "=" * 60)
        print("SUMMARY")
        print("=" * 60)
        print(f"Structure ID: {structure_id}")
        print("\nTo use this structure in the API, you have two options:")
        print("\n1. IMPLEMENT AUTHENTICATION (Recommended)")
        print("   - Add EVE SSO OAuth2 flow")
        print("   - Get access token from your character")
        print("   - Access full market data")
        print("\n2. MANUAL DATA ENTRY")
        print("   - Check prices in-game manually")
        print("   - Input data into a custom endpoint")
        print("   - Less automated but works immediately")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("The structure ID appears to be invalid.")
        print("Please verify the ID in-game.")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
