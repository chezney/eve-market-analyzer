from typing import List, Dict, Tuple, Optional
from esi_client import ESIClient
from models import PriceRecommendation, MarketAnalysisResponse
from datetime import datetime
from collections import defaultdict
import asyncio


class MarketService:
    """Service for analyzing market data and generating recommendations"""

    def __init__(self, access_token: Optional[str] = None):
        self.esi_client = ESIClient(access_token=access_token)

        # Trade hub station to region mapping
        self.hub_regions = {
            60003760: 10000002,  # Jita 4-4 -> The Forge
            60008494: 10000043,  # Amarr VIII -> Domain
            60011866: 10000032,  # Dodixie IX -> Sinq Laison
            60004588: 10000030,  # Rens VI -> Heimatar
            60005686: 10000042,  # Hek VIII -> Metropolis
        }

        # Trade hub station to name mapping
        self.hub_names = {
            60003760: "Jita",
            60008494: "Amarr",
            60011866: "Dodixie",
            60004588: "Rens",
            60005686: "Hek",
        }

        # Legacy support
        self.forge_region_id = 10000002

    def _get_best_prices(
        self, orders: List[Dict]
    ) -> Tuple[float, float, int, int]:
        """
        Get best buy and sell prices from a list of orders with quantities

        Args:
            orders: List of market orders

        Returns:
            Tuple of (best_sell_price, best_buy_price, sell_quantity, buy_quantity)
        """
        sell_orders = [
            order for order in orders if not order.get("is_buy_order", True)
        ]
        buy_orders = [order for order in orders if order.get("is_buy_order", False)]

        # Get best sell order (lowest price)
        if sell_orders:
            best_sell_order = min(sell_orders, key=lambda o: o["price"])
            best_sell = best_sell_order["price"]
            sell_quantity = best_sell_order.get("volume_remain", 0)
        else:
            best_sell = None
            sell_quantity = 0

        # Get best buy order (highest price)
        if buy_orders:
            best_buy_order = max(buy_orders, key=lambda o: o["price"])
            best_buy = best_buy_order["price"]
            buy_quantity = best_buy_order.get("volume_remain", 0)
        else:
            best_buy = None
            buy_quantity = 0

        return best_sell, best_buy, sell_quantity, buy_quantity

    async def analyze_market(
        self,
        home_station_id: int,
        jita_station_id: int,
        min_profit_margin: float = 5.0,
        top_n: int = 50,
    ) -> MarketAnalysisResponse:
        """
        Analyze market prices between Jita and home station

        Args:
            home_station_id: Your home station ID
            jita_station_id: Jita station ID (default 60003760)
            min_profit_margin: Minimum profit margin % to show (default 5%)
            top_n: Number of top recommendations to return

        Returns:
            MarketAnalysisResponse with recommendations
        """
        # Fetch all orders from The Forge region (where Jita is)
        print(f"Fetching market data from The Forge region...")
        all_orders = await self.esi_client.get_market_orders(self.forge_region_id)

        print(f"Processing {len(all_orders)} orders...")

        # Group orders by station and type
        jita_orders = defaultdict(list)
        home_orders = defaultdict(list)

        for order in all_orders:
            location_id = order.get("location_id")
            type_id = order.get("type_id")

            if location_id == jita_station_id:
                jita_orders[type_id].append(order)
            elif location_id == home_station_id:
                home_orders[type_id].append(order)

        print(f"Found {len(jita_orders)} items in Jita")
        print(f"Found {len(home_orders)} items in home station")

        # Find items present in both stations
        common_items = set(jita_orders.keys()) & set(home_orders.keys())
        print(f"Found {len(common_items)} items in both stations")

        recommendations = []

        for type_id in common_items:
            jita_sell, jita_buy, jita_sell_qty, jita_buy_qty = self._get_best_prices(jita_orders[type_id])
            home_sell, home_buy, home_sell_qty, home_buy_qty = self._get_best_prices(home_orders[type_id])

            # Opportunity 1: Buy in Jita, sell at home station
            if jita_sell and home_buy:
                profit = home_buy - jita_sell
                margin = (profit / jita_sell) * 100

                if margin >= min_profit_margin:
                    recommendations.append(
                        {
                            "type_id": type_id,
                            "buy_location": "Jita",
                            "sell_location": "Home",
                            "buy_price": jita_sell,
                            "sell_price": home_buy,
                            "buy_quantity": jita_sell_qty,
                            "sell_quantity": home_buy_qty,
                            "profit_per_unit": profit,
                            "profit_margin_percent": margin,
                            "recommendation": f"Buy in Jita at {jita_sell:,.2f} ISK, sell at home for {home_buy:,.2f} ISK",
                        }
                    )

            # Opportunity 2: Buy at home, sell in Jita
            if home_sell and jita_buy:
                profit = jita_buy - home_sell
                margin = (profit / home_sell) * 100

                if margin >= min_profit_margin:
                    recommendations.append(
                        {
                            "type_id": type_id,
                            "buy_location": "Home",
                            "sell_location": "Jita",
                            "buy_price": home_sell,
                            "sell_price": jita_buy,
                            "buy_quantity": home_sell_qty,
                            "sell_quantity": jita_buy_qty,
                            "profit_per_unit": profit,
                            "profit_margin_percent": margin,
                            "recommendation": f"Buy at home for {home_sell:,.2f} ISK, sell in Jita for {jita_buy:,.2f} ISK",
                        }
                    )

        # Sort by profit margin
        recommendations.sort(key=lambda x: x["profit_margin_percent"], reverse=True)

        # Get top N recommendations
        top_recommendations = recommendations[:top_n]

        # Fetch item names
        type_ids = [rec["type_id"] for rec in top_recommendations]
        if type_ids:
            print(f"Fetching names for {len(type_ids)} items...")
            type_names = await self.esi_client.get_type_names_batch(type_ids)

            # Add names to recommendations
            for rec in top_recommendations:
                rec["type_name"] = type_names.get(rec["type_id"], f"Unknown {rec['type_id']}")
        else:
            print("No recommendations found matching criteria")

        # Convert to Pydantic models
        recommendation_models = [
            PriceRecommendation(**rec) for rec in top_recommendations
        ]

        return MarketAnalysisResponse(
            analysis_time=datetime.utcnow(),
            home_station_id=home_station_id,
            jita_station_id=jita_station_id,
            recommendations=recommendation_models,
            total_items_analyzed=len(common_items),
        )

    async def get_item_comparison(
        self, type_id: int, home_station_id: int, jita_station_id: int
    ) -> Dict:
        """
        Compare prices for a specific item between Jita and home station

        Args:
            type_id: The item type ID
            home_station_id: Your home station ID
            jita_station_id: Jita station ID

        Returns:
            Dictionary with price comparison
        """
        # Fetch orders for both stations
        all_orders = await self.esi_client.get_market_orders(
            self.forge_region_id, type_id=type_id
        )

        jita_orders = [o for o in all_orders if o.get("location_id") == jita_station_id]
        home_orders = [o for o in all_orders if o.get("location_id") == home_station_id]

        jita_sell, jita_buy, jita_sell_qty, jita_buy_qty = self._get_best_prices(jita_orders)
        home_sell, home_buy, home_sell_qty, home_buy_qty = self._get_best_prices(home_orders)

        # Get item name
        item_name = await self.esi_client.get_type_name(type_id)

        return {
            "type_id": type_id,
            "type_name": item_name,
            "jita": {"best_sell": jita_sell, "best_buy": jita_buy, "sell_quantity": jita_sell_qty, "buy_quantity": jita_buy_qty},
            "home": {"best_sell": home_sell, "best_buy": home_buy, "sell_quantity": home_sell_qty, "buy_quantity": home_buy_qty},
            "opportunities": self._calculate_opportunities(
                jita_sell, jita_buy, home_sell, home_buy,
                jita_sell_qty, jita_buy_qty, home_sell_qty, home_buy_qty
            ),
        }

    def _calculate_opportunities(
        self, jita_sell: float, jita_buy: float, home_sell: float, home_buy: float,
        jita_sell_qty: int, jita_buy_qty: int, home_sell_qty: int, home_buy_qty: int
    ) -> List[Dict]:
        """Calculate trading opportunities"""
        opportunities = []

        if jita_sell and home_buy:
            profit = home_buy - jita_sell
            margin = (profit / jita_sell) * 100
            opportunities.append(
                {
                    "strategy": "Buy in Jita, sell at home",
                    "buy_price": jita_sell,
                    "sell_price": home_buy,
                    "buy_quantity": jita_sell_qty,
                    "sell_quantity": home_buy_qty,
                    "profit_per_unit": profit,
                    "profit_margin_percent": margin,
                }
            )

        if home_sell and jita_buy:
            profit = jita_buy - home_sell
            margin = (profit / home_sell) * 100
            opportunities.append(
                {
                    "strategy": "Buy at home, sell in Jita",
                    "buy_price": home_sell,
                    "sell_price": jita_buy,
                    "buy_quantity": home_sell_qty,
                    "sell_quantity": jita_buy_qty,
                    "profit_per_unit": profit,
                    "profit_margin_percent": margin,
                }
            )

        return opportunities

    async def analyze_structure_market(
        self,
        structure_id: int,
        jita_station_id: int,
        min_profit_margin: float = 5.0,
        top_n: int = 50,
        min_daily_volume: int = 100,
    ) -> MarketAnalysisResponse:
        """
        Analyze market prices between Jita and a player-owned structure
        Requires authentication!

        Args:
            structure_id: Your structure ID
            jita_station_id: Jita station ID (default 60003760)
            min_profit_margin: Minimum profit margin % to show (default 5%)
            top_n: Number of top recommendations to return
            min_daily_volume: Minimum average daily trading volume (default 100)

        Returns:
            MarketAnalysisResponse with recommendations
        """
        # Fetch structure orders (requires auth)
        print(f"Fetching market data from structure {structure_id}...")
        structure_orders_list = await self.esi_client.get_structure_orders(structure_id)

        # Get the correct region for the trade hub
        hub_region_id = self.hub_regions.get(jita_station_id, self.forge_region_id)
        print(f"Trade hub station ID: {jita_station_id}, Region ID: {hub_region_id}")
        print(f"Fetching market data from trade hub (region {hub_region_id})...")
        jita_orders_list = await self.esi_client.get_market_orders(hub_region_id)

        print(f"Processing {len(structure_orders_list)} structure orders and {len(jita_orders_list)} Jita orders...")

        # Group orders by type
        structure_orders = defaultdict(list)
        region_orders = defaultdict(list)  # All orders in the region

        for order in structure_orders_list:
            type_id = order.get("type_id")
            structure_orders[type_id].append(order)

        for order in jita_orders_list:
            type_id = order.get("type_id")
            region_orders[type_id].append(order)

        print(f"Found {len(structure_orders)} items in structure")
        print(f"Found {len(region_orders)} items in region {hub_region_id}")

        # Find items present in both locations
        common_items = set(structure_orders.keys()) & set(region_orders.keys())
        print(f"Found {len(common_items)} items in both locations")

        # Log to file for debugging
        with open("market_analysis.log", "a") as f:
            from datetime import datetime
            f.write(f"\n{datetime.now()} - Region: {hub_region_id}\n")
            f.write(f"  Structure items: {len(structure_orders)}\n")
            f.write(f"  Region items: {len(region_orders)}\n")
            f.write(f"  Common items: {len(common_items)}\n")
            f.write(f"  Min profit margin: {min_profit_margin}%\n")

        # Get hub name for display
        hub_name = self.hub_names.get(jita_station_id, "Hub")

        recommendations = []

        for type_id in common_items:
            region_sell, region_buy, region_sell_qty, region_buy_qty = self._get_best_prices(region_orders[type_id])
            structure_sell, structure_buy, structure_sell_qty, structure_buy_qty = self._get_best_prices(structure_orders[type_id])

            # Opportunity 1: Buy in region, sell at structure
            if region_sell and structure_buy:
                profit = structure_buy - region_sell
                margin = (profit / region_sell) * 100

                if margin >= min_profit_margin:
                    recommendations.append(
                        {
                            "type_id": type_id,
                            "buy_location": hub_name,
                            "sell_location": "Structure",
                            "buy_price": region_sell,
                            "sell_price": structure_buy,
                            "buy_quantity": region_sell_qty,
                            "sell_quantity": structure_buy_qty,
                            "profit_per_unit": profit,
                            "profit_margin_percent": margin,
                            "recommendation": f"Buy in {hub_name} region at {region_sell:,.2f} ISK, sell at structure for {structure_buy:,.2f} ISK",
                        }
                    )

            # Opportunity 2: Buy at structure, sell in region
            if structure_sell and region_buy:
                profit = region_buy - structure_sell
                margin = (profit / structure_sell) * 100

                if margin >= min_profit_margin:
                    recommendations.append(
                        {
                            "type_id": type_id,
                            "buy_location": "Structure",
                            "sell_location": hub_name,
                            "buy_price": structure_sell,
                            "sell_price": region_buy,
                            "buy_quantity": structure_sell_qty,
                            "sell_quantity": region_buy_qty,
                            "profit_per_unit": profit,
                            "profit_margin_percent": margin,
                            "recommendation": f"Buy at structure for {structure_sell:,.2f} ISK, sell in {hub_name} region for {region_buy:,.2f} ISK",
                        }
                    )

        # Log recommendation counts by direction
        buy_region_count = sum(1 for r in recommendations if r['buy_location'] == hub_name)
        buy_structure_count = sum(1 for r in recommendations if r['buy_location'] == 'Structure')

        with open("market_analysis.log", "a") as f:
            f.write(f"  Recommendations: {len(recommendations)} total\n")
            f.write(f"    Buy from {hub_name}, sell at Structure: {buy_region_count}\n")
            f.write(f"    Buy from Structure, sell in {hub_name}: {buy_structure_count}\n")

        # Sort by profit margin
        recommendations.sort(key=lambda x: x["profit_margin_percent"], reverse=True)

        # We fetch more than requested because many high-margin items have low volume
        # and will be filtered out. We need a large enough buffer to find good items.
        # Increased to 2000 to find items that might be lower on the margin list but have good volume.
        buffer_size = max(top_n * 10, 2000)
        initial_recommendations = recommendations[:buffer_size]

        if not initial_recommendations:
            print("No recommendations found matching criteria")
            return MarketAnalysisResponse(
                analysis_time=datetime.utcnow(),
                home_station_id=structure_id,
                jita_station_id=jita_station_id,
                recommendations=[],
                total_items_analyzed=len(common_items),
            )

        # Fetch item names
        type_ids = [rec["type_id"] for rec in initial_recommendations]
        print(f"Fetching names for {len(type_ids)} items...")
        type_names = await self.esi_client.get_type_names_batch(type_ids)

        # Fetch market history for volume analysis
        print(f"Fetching market history for volume analysis...")
        market_histories = await self.esi_client.get_market_history_batch(
            hub_region_id, type_ids
        )

        # Fetch item volumes for cargo optimization
        print(f"Fetching item volumes for cargo optimization...")
        item_volumes = await self.esi_client.get_type_volumes_batch(type_ids)

        # Add names and volume data to recommendations
        filtered_recommendations = []
        for rec in initial_recommendations:
            type_id = rec["type_id"]
            rec["type_name"] = type_names.get(type_id, f"Unknown {type_id}")

            # Analyze volume from market history
            history = market_histories.get(type_id, [])
            if history and len(history) > 0:
                # Get last 7 days of data
                recent_history = history[-7:] if len(history) >= 7 else history

                # Calculate average daily volume
                total_volume = sum(day.get("volume", 0) for day in recent_history)
                avg_daily_volume = total_volume / len(recent_history)

                # Calculate volume score (0-100 based on volume and consistency)
                if len(recent_history) >= 7:
                    volumes = [day.get("volume", 0) for day in recent_history]
                    avg_vol = sum(volumes) / len(volumes)
                    # Score based on average volume (log scale)
                    import math
                    volume_score = min(100, (math.log10(avg_vol + 1) / math.log10(1000000)) * 100)
                else:
                    volume_score = 0

                rec["daily_volume_avg"] = avg_daily_volume
                rec["daily_volume_total"] = total_volume
                rec["volume_score"] = volume_score
            else:
                # No history data - likely inactive item
                rec["daily_volume_avg"] = 0
                rec["daily_volume_total"] = 0
                rec["volume_score"] = 0

            # Add cargo volume data for all items
            item_vol = item_volumes.get(type_id, 0.0)
            rec["item_volume"] = item_vol
            rec["profit_per_m3"] = rec["profit_per_unit"] / item_vol if item_vol > 0 else 0

            # Add to filtered list if it meets volume criteria
            # This ensures that the 'top N' results returned are actually useful
            if rec["daily_volume_avg"] >= min_daily_volume:
                filtered_recommendations.append(rec)

        print(f"Filtered {len(initial_recommendations)} down to {len(filtered_recommendations)} with good volume")

        # Log filtered counts by direction
        filtered_buy_region = sum(1 for r in filtered_recommendations if r['buy_location'] == hub_name)
        filtered_buy_structure = sum(1 for r in filtered_recommendations if r['buy_location'] == 'Structure')

        with open("market_analysis.log", "a") as f:
            f.write(f"  After volume filter: {len(filtered_recommendations)} remain\n")
            f.write(f"    Buy from {hub_name}: {filtered_buy_region}\n")
            f.write(f"    Buy from Structure: {filtered_buy_structure}\n")

        # Separate recommendations by direction to ensure both are represented
        buy_from_hub = [r for r in filtered_recommendations if r['buy_location'] == hub_name]
        buy_from_structure = [r for r in filtered_recommendations if r['buy_location'] == 'Structure']

        # Take top N from each direction (this ensures both directions are shown)
        final_recommendations = buy_from_hub[:top_n] + buy_from_structure[:top_n]

        # Log final counts
        final_buy_region = sum(1 for r in final_recommendations if r['buy_location'] == hub_name)
        final_buy_structure = sum(1 for r in final_recommendations if r['buy_location'] == 'Structure')

        with open("market_analysis.log", "a") as f:
            f.write(f"  Final top {top_n}: {len(final_recommendations)} items\n")
            f.write(f"    Buy from {hub_name}: {final_buy_region}\n")
            f.write(f"    Buy from Structure: {final_buy_structure}\n")

        # Convert to Pydantic models
        recommendation_models = [
            PriceRecommendation(**rec) for rec in final_recommendations
        ]

        return MarketAnalysisResponse(
            analysis_time=datetime.utcnow(),
            home_station_id=structure_id,
            jita_station_id=jita_station_id,
            recommendations=recommendation_models,
            total_items_analyzed=len(common_items),
        )

    async def analyze_structure_vs_all_hubs(
        self,
        structure_id: int,
        min_profit_margin: float = 5.0,
        top_n: int = 10,
        min_daily_volume: int = 100,
    ) -> MarketAnalysisResponse:
        """
        Analyze market prices between all major trade hubs and a player-owned structure
        Requires authentication!

        Args:
            structure_id: Your structure ID
            min_profit_margin: Minimum profit margin % to show (default 5%)
            top_n: Number of top recommendations to return PER DIRECTION
            min_daily_volume: Minimum average daily trading volume (default 100)

        Returns:
            MarketAnalysisResponse with recommendations from all hubs
        """
        print(f"Fetching market data from structure {structure_id}...")
        structure_orders_list = await self.esi_client.get_structure_orders(structure_id)

        # Fetch market data from ALL regions concurrently
        print(f"Fetching market data from all 5 trade hub regions...")
        region_tasks = [
            self.esi_client.get_market_orders(region_id)
            for region_id in self.hub_regions.values()
        ]
        all_region_orders = await asyncio.gather(*region_tasks)

        # Map region orders to hub names
        hub_orders = {}
        for hub_station_id, region_id in self.hub_regions.items():
            hub_name = self.hub_names[hub_station_id]
            region_idx = list(self.hub_regions.values()).index(region_id)
            hub_orders[hub_name] = all_region_orders[region_idx]
            print(f"  {hub_name}: {len(all_region_orders[region_idx])} orders")

        # Group structure orders by type
        structure_orders = defaultdict(list)
        for order in structure_orders_list:
            type_id = order.get("type_id")
            structure_orders[type_id].append(order)

        print(f"Found {len(structure_orders)} items in structure")

        # Analyze each hub and collect all recommendations
        all_recommendations = []

        for hub_name, region_orders_list in hub_orders.items():
            # Group region orders by type
            region_orders = defaultdict(list)
            for order in region_orders_list:
                type_id = order.get("type_id")
                region_orders[type_id].append(order)

            # Find common items
            common_items = set(structure_orders.keys()) & set(region_orders.keys())

            # Generate recommendations for this hub
            for type_id in common_items:
                region_sell, region_buy, region_sell_qty, region_buy_qty = self._get_best_prices(region_orders[type_id])
                structure_sell, structure_buy, structure_sell_qty, structure_buy_qty = self._get_best_prices(structure_orders[type_id])

                # Opportunity 1: Buy in region, sell at structure
                if region_sell and structure_buy:
                    profit = structure_buy - region_sell
                    margin = (profit / region_sell) * 100
                    if margin >= min_profit_margin:
                        all_recommendations.append({
                            "type_id": type_id,
                            "buy_location": hub_name,
                            "sell_location": "Structure",
                            "buy_price": region_sell,
                            "sell_price": structure_buy,
                            "buy_quantity": region_sell_qty,
                            "sell_quantity": structure_buy_qty,
                            "profit_per_unit": profit,
                            "profit_margin_percent": margin,
                            "recommendation": f"Buy in {hub_name} at {region_sell:,.2f} ISK, sell at structure for {structure_buy:,.2f} ISK",
                        })

                # Opportunity 2: Buy at structure, sell in region
                if structure_sell and region_buy:
                    profit = region_buy - structure_sell
                    margin = (profit / structure_sell) * 100
                    if margin >= min_profit_margin:
                        all_recommendations.append({
                            "type_id": type_id,
                            "buy_location": "Structure",
                            "sell_location": hub_name,
                            "buy_price": structure_sell,
                            "sell_price": region_buy,
                            "buy_quantity": structure_sell_qty,
                            "sell_quantity": region_buy_qty,
                            "profit_per_unit": profit,
                            "profit_margin_percent": margin,
                            "recommendation": f"Buy at structure for {structure_sell:,.2f} ISK, sell in {hub_name} for {region_buy:,.2f} ISK",
                        })

        print(f"Generated {len(all_recommendations)} total recommendations across all hubs")

        # Sort by profit margin
        all_recommendations.sort(key=lambda x: x["profit_margin_percent"], reverse=True)

        # Get unique type IDs for name and volume lookup (limit to top candidates)
        # Get unique type IDs for name and volume lookup (limit to top candidates)
        # We fetch more than requested because many high-margin items have low volume
        buffer_size = max(top_n * 10, 2000)
        initial_recommendations = all_recommendations[:buffer_size]  # Large buffer per direction
        unique_type_ids = list(set(rec["type_id"] for rec in initial_recommendations))

        print(f"Fetching names for {len(unique_type_ids)} items...")
        type_names = await self.esi_client.get_type_names_batch(unique_type_ids)

        print(f"Fetching market history for volume analysis...")
        # Use The Forge (Jita) region for history since it has the most data
        type_histories = await self.esi_client.get_market_history_batch(
            self.forge_region_id, unique_type_ids
        )

        print(f"Fetching item volumes for cargo optimization...")
        item_volumes = await self.esi_client.get_type_volumes_batch(unique_type_ids)

        # Add names, volume data, and filter
        filtered_recommendations = []
        for rec in initial_recommendations:
            type_id = rec["type_id"]
            rec["type_name"] = type_names.get(type_id, f"Unknown Item {type_id}")

            history = type_histories.get(type_id, [])
            if history:
                recent_history = history[-30:]  # Last 30 days
                avg_daily_volume = sum(day.get("volume", 0) for day in recent_history) / len(recent_history)
                total_daily_volume = sum(day.get("volume", 0) for day in recent_history)

                rec["daily_volume_avg"] = avg_daily_volume
                rec["daily_volume_total"] = total_daily_volume
                rec["volume_score"] = avg_daily_volume * rec["profit_margin_percent"]
            else:
                rec["daily_volume_avg"] = 0
                rec["daily_volume_total"] = 0
                rec["volume_score"] = 0

            # Add cargo volume data for all items
            item_vol = item_volumes.get(type_id, 0.0)
            rec["item_volume"] = item_vol
            rec["profit_per_m3"] = rec["profit_per_unit"] / item_vol if item_vol > 0 else 0

            # Add to filtered list if it meets volume criteria
            if rec["daily_volume_avg"] >= min_daily_volume:
                filtered_recommendations.append(rec)

        print(f"Filtered down to {len(filtered_recommendations)} with good volume")

        # Separate by direction and take top N from each
        buy_from_hub = [r for r in filtered_recommendations if r['buy_location'] != 'Structure']
        buy_from_structure = [r for r in filtered_recommendations if r['buy_location'] == 'Structure']

        final_recommendations = buy_from_hub[:top_n] + buy_from_structure[:top_n]

        # Convert to Pydantic models
        recommendation_models = [
            PriceRecommendation(**rec) for rec in final_recommendations
        ]

        return MarketAnalysisResponse(
            analysis_time=datetime.utcnow(),
            home_station_id=structure_id,
            jita_station_id=0,  # Not applicable for all-hubs analysis
            recommendations=recommendation_models,
            total_items_analyzed=len(structure_orders),
        )

    async def analyze_what_to_buy(
        self,
        structure_id: int,
        min_profit_margin: float = 5.0,
        top_n: int = 50,
    ) -> MarketAnalysisResponse:
        """
        Analyze what items to buy from trade hubs and sell at your structure
        Focuses on high-volume items with good profit margins

        Args:
            structure_id: Your structure ID
            min_profit_margin: Minimum profit margin % to show (default 5%)
            top_n: Number of top recommendations to return

        Returns:
            MarketAnalysisResponse with buy recommendations sorted by volume*margin
        """
        print(f"Fetching market data from structure {structure_id}...")
        structure_orders_list = await self.esi_client.get_structure_orders(structure_id)

        # Fetch market data from ALL regions concurrently
        print(f"Fetching market data from all 5 trade hub regions...")
        region_tasks = [
            self.esi_client.get_market_orders(region_id)
            for region_id in self.hub_regions.values()
        ]
        all_region_orders = await asyncio.gather(*region_tasks)

        # Map region orders to hub names and station IDs
        hub_data = {}
        for hub_station_id, region_id in self.hub_regions.items():
            hub_name = self.hub_names[hub_station_id]
            region_idx = list(self.hub_regions.values()).index(region_id)
            hub_data[hub_name] = {
                'orders': all_region_orders[region_idx],
                'station_id': hub_station_id,
                'region_id': region_id
            }
            print(f"  {hub_name}: {len(all_region_orders[region_idx])} orders")

        # Group structure orders by type
        structure_orders = defaultdict(list)
        for order in structure_orders_list:
            type_id = order.get("type_id")
            structure_orders[type_id].append(order)

        print(f"Found {len(structure_orders)} items in structure")

        # Find buy opportunities: Buy from trade hubs, sell at structure
        buy_opportunities = []

        for hub_name, hub_info in hub_data.items():
            # Group hub orders by type
            hub_orders = defaultdict(list)
            for order in hub_info['orders']:
                type_id = order.get("type_id")
                hub_orders[type_id].append(order)

            # Find items that exist in both hub and structure
            common_items = set(structure_orders.keys()) & set(hub_orders.keys())

            for type_id in common_items:
                hub_sell, hub_buy, hub_sell_qty, hub_buy_qty = self._get_best_prices(hub_orders[type_id])
                structure_sell, structure_buy, structure_sell_qty, structure_buy_qty = self._get_best_prices(structure_orders[type_id])

                # We want to buy from hub (hub_sell) and sell at structure (structure_buy)
                if hub_sell and structure_buy:
                    profit = structure_buy - hub_sell
                    margin = (profit / hub_sell) * 100

                    if margin >= min_profit_margin:
                        buy_opportunities.append({
                            "type_id": type_id,
                            "buy_location": hub_name,
                            "sell_location": "Structure",
                            "buy_price": hub_sell,
                            "sell_price": structure_buy,
                            "buy_quantity": hub_sell_qty,
                            "sell_quantity": structure_buy_qty,
                            "profit_per_unit": profit,
                            "profit_margin_percent": margin,
                            "recommendation": f"Buy in {hub_name} at {hub_sell:,.2f} ISK, sell at structure for {structure_buy:,.2f} ISK",
                        })

        print(f"Found {len(buy_opportunities)} buy opportunities across all hubs")

        if not buy_opportunities:
            return MarketAnalysisResponse(
                analysis_time=datetime.utcnow(),
                home_station_id=structure_id,
                jita_station_id=0,
                recommendations=[],
                total_items_analyzed=len(structure_orders),
            )

        # Get unique type IDs for detailed analysis
        # We fetch more than requested because many high-margin items have low volume
        buy_opportunities.sort(key=lambda x: x["profit_margin_percent"], reverse=True)
        buffer_size = max(top_n * 10, 2000)
        initial_opportunities = buy_opportunities[:buffer_size]
        
        unique_type_ids = list(set(rec["type_id"] for rec in initial_opportunities))

        print(f"Fetching names for {len(unique_type_ids)} items...")
        type_names = await self.esi_client.get_type_names_batch(unique_type_ids)

        print(f"Fetching market history for volume analysis...")
        # Use The Forge (Jita) region for history since it has the most comprehensive data
        type_histories = await self.esi_client.get_market_history_batch(
            self.forge_region_id, unique_type_ids
        )

        print(f"Fetching item volumes for cargo optimization...")
        item_volumes = await self.esi_client.get_type_volumes_batch(unique_type_ids)

        # Add names, volume data, and calculate composite score
        for rec in initial_opportunities:
            type_id = rec["type_id"]
            rec["type_name"] = type_names.get(type_id, f"Unknown Item {type_id}")

            # Get volume data from market history
            history = type_histories.get(type_id, [])
            if history and len(history) > 0:
                # Get last 30 days of data
                recent_history = history[-30:] if len(history) >= 30 else history
                total_volume = sum(day.get("volume", 0) for day in recent_history)
                avg_daily_volume = total_volume / len(recent_history)

                rec["daily_volume_avg"] = avg_daily_volume
                rec["daily_volume_total"] = total_volume
            else:
                rec["daily_volume_avg"] = 0
                rec["daily_volume_total"] = 0

            # Add cargo volume data
            item_vol = item_volumes.get(type_id, 0.0)
            rec["item_volume"] = item_vol
            rec["profit_per_m3"] = rec["profit_per_unit"] / item_vol if item_vol > 0 else 0

            # Calculate composite score: volume * margin
            # This prioritizes items that are both high volume AND good margin
            rec["volume_score"] = rec["daily_volume_avg"] * rec["profit_margin_percent"]

        # Sort by composite score (volume * margin) to find best trading opportunities
        buy_opportunities.sort(key=lambda x: x["volume_score"], reverse=True)

        # Take top N
        top_recommendations = buy_opportunities[:top_n]

        print(f"Returning top {len(top_recommendations)} buy recommendations")

        # Convert to Pydantic models
        recommendation_models = [
            PriceRecommendation(**rec) for rec in top_recommendations
        ]

        return MarketAnalysisResponse(
            analysis_time=datetime.utcnow(),
            home_station_id=structure_id,
            jita_station_id=0,
            recommendations=recommendation_models,
            total_items_analyzed=len(structure_orders),
        )
