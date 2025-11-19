"""
Simple test script to verify the EVE Online Market Analyzer API is working
"""
import asyncio
from esi_client import ESIClient
from market_service import MarketService


async def test_esi_client():
    """Test the ESI client"""
    print("Testing ESI Client...")
    client = ESIClient()

    # Test getting item name
    print("\n1. Testing get_type_name for Tritanium (ID: 34)...")
    try:
        name = await client.get_type_name(34)
        print(f"   ✓ Success: {name}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False

    # Test getting market orders
    print("\n2. Testing get_market_orders for The Forge region (first 10 orders)...")
    try:
        orders = await client.get_market_orders(10000002)
        print(f"   ✓ Success: Retrieved {len(orders)} total orders")
        if orders:
            print(f"   Sample order: Type ID {orders[0]['type_id']}, Price: {orders[0]['price']:,.2f} ISK")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False

    return True


async def test_market_service():
    """Test the market service"""
    print("\n\nTesting Market Service...")
    service = MarketService()

    # Test item comparison
    print("\n3. Testing item comparison for Tritanium (ID: 34)...")
    try:
        comparison = await service.get_item_comparison(
            type_id=34,
            home_station_id=60003760,  # Jita
            jita_station_id=60003760,
        )
        print(f"   ✓ Success: {comparison['type_name']}")
        print(f"   Jita best sell: {comparison['jita']['best_sell']:,.2f} ISK" if comparison['jita']['best_sell'] else "   No sell orders")
        print(f"   Jita best buy: {comparison['jita']['best_buy']:,.2f} ISK" if comparison['jita']['best_buy'] else "   No buy orders")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False

    return True


async def main():
    """Run all tests"""
    print("=" * 60)
    print("EVE Online Market Analyzer - API Test")
    print("=" * 60)

    esi_ok = await test_esi_client()
    service_ok = await test_market_service()

    print("\n" + "=" * 60)
    if esi_ok and service_ok:
        print("✓ All tests passed!")
        print("\nYou can now start the API server with:")
        print("  python main.py")
        print("\nOr run uvicorn directly:")
        print("  uvicorn main:app --reload")
    else:
        print("✗ Some tests failed. Please check the errors above.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
