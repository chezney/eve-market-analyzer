import asyncio
from unittest.mock import MagicMock, AsyncMock
from market_service import MarketService

async def test_buffer_size_fix():
    print("Testing buffer size fix...")
    
    # Mock ESI Client
    mock_client = AsyncMock()
    
    # Create a MarketService with the mock client
    service = MarketService()
    service.esi_client = mock_client
    
    # Mock data:
    # Create 1000 items.
    # Items 0-49 have high margin (100%) but LOW volume (filtered out).
    # Items 50-69 have good margin (50%) and HIGH volume (should be kept).
    # Items 70+ have low margin.
    
    recommendations = []
    for i in range(1000):
        rec = {
            "type_id": i,
            "buy_location": "Jita",
            "sell_location": "Home",
            "buy_price": 100,
            "sell_price": 200 if i < 50 else (150 if i < 70 else 110),
            "buy_quantity": 100,
            "sell_quantity": 100,
            "profit_per_unit": 100 if i < 50 else (50 if i < 70 else 10),
            "profit_margin_percent": 100.0 if i < 50 else (50.0 if i < 70 else 10.0),
            "recommendation": "Test"
        }
        recommendations.append(rec)
        
    # Mock _get_best_prices to return these "opportunities" indirectly
    # But wait, analyze_structure_market does the calculation itself.
    # We need to mock the internal logic or just test the slicing logic if we could isolate it.
    # Since we can't easily isolate the slicing without running the whole function,
    # let's mock the data sources: get_structure_orders and get_market_orders.
    
    # Mock orders
    structure_orders = [] # We'll assume we are selling at structure
    jita_orders = []      # Buying at Jita
    
    for i in range(1000):
        # Structure sell order (high price)
        structure_orders.append({
            "order_id": 10000 + i,
            "type_id": i,
            "location_id": 12345,
            "price": 200 if i < 50 else (150 if i < 70 else 110),
            "volume_remain": 100,
            "is_buy_order": True # We are selling to a buy order at structure? 
            # Wait, strategy is "Buy in Jita, sell at structure".
            # So structure needs BUY orders (we sell to them).
        })
        
        # Jita sell order (low price) - we buy from here
        jita_orders.append({
            "order_id": 20000 + i,
            "type_id": i,
            "location_id": 60003760,
            "price": 100,
            "volume_remain": 100,
            "is_buy_order": False # Sell order
        })

    mock_client.get_structure_orders.return_value = structure_orders
    mock_client.get_market_orders.return_value = jita_orders
    
    # Mock type names
    mock_client.get_type_names_batch.return_value = {i: f"Item {i}" for i in range(1000)}
    
    # Mock history/volume
    # Items 0-49 (High Margin) -> Low Volume (should be filtered)
    # Items 50-69 (Good Margin) -> High Volume (should be kept)
    
    async def mock_get_market_history_batch(region_id, type_ids):
        result = {}
        for tid in type_ids:
            if tid < 50:
                # Low volume
                result[tid] = [{"date": "2025-01-01", "volume": 1}] * 30
            else:
                # High volume
                result[tid] = [{"date": "2025-01-01", "volume": 1000}] * 30
        return result
        
    mock_client.get_market_history_batch.side_effect = mock_get_market_history_batch
    
    async def mock_get_type_volumes_batch(type_ids):
        return {tid: 1.0 for tid in type_ids}
        
    mock_client.get_type_volumes_batch.side_effect = mock_get_type_volumes_batch
    
    # Run analysis with top_n=20
    # If the bug exists (buffer = top_n * 3 = 60), we analyze items 0-59.
    # Items 0-49 are filtered out (low volume).
    # Items 50-59 are kept.
    # Result: 10 items.
    
    # If the fix works (buffer = 500), we analyze items 0-499.
    # Items 0-49 filtered out.
    # Items 50-69 kept (all 20 good ones).
    # Result: 20 items.
    
    print("Running analysis with top_n=20...")
    response = await service.analyze_structure_market(
        structure_id=12345,
        jita_station_id=60003760,
        min_profit_margin=10.0,
        top_n=20,
        min_daily_volume=100 # Filter threshold
    )
    
    print(f"Found {len(response.recommendations)} recommendations.")
    
    # Verify results
    # We expect 20 items (IDs 50-69)
    found_ids = [rec.type_id for rec in response.recommendations]
    print(f"Found IDs: {found_ids}")
    
    if len(response.recommendations) == 20:
        print("SUCCESS: Found 20 recommendations as expected.")
        if all(tid >= 50 for tid in found_ids):
             print("SUCCESS: All recommendations are high-volume items.")
        else:
             print("FAILURE: Some low-volume items were included?")
    else:
        print(f"FAILURE: Expected 20 recommendations, found {len(response.recommendations)}.")

if __name__ == "__main__":
    asyncio.run(test_buffer_size_fix())
