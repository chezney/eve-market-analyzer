from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class MarketOrder(BaseModel):
    """Represents a single market order from ESI"""
    order_id: int
    type_id: int
    location_id: int
    volume_total: int
    volume_remain: int
    min_volume: int
    price: float
    is_buy_order: bool
    duration: int
    issued: datetime
    range: str


class ItemPrice(BaseModel):
    """Price information for a specific item"""
    type_id: int
    type_name: Optional[str] = None
    jita_sell_price: Optional[float] = None
    jita_buy_price: Optional[float] = None
    home_sell_price: Optional[float] = None
    home_buy_price: Optional[float] = None
    price_difference: Optional[float] = None
    profit_margin: Optional[float] = None


class PriceRecommendation(BaseModel):
    """Recommendation for price arbitrage"""
    type_id: int
    type_name: str
    buy_location: str
    sell_location: str
    buy_price: float
    sell_price: float
    profit_per_unit: float
    profit_margin_percent: float
    recommendation: str
    # Order quantities
    buy_quantity: Optional[int] = None  # Available quantity at buy price (sell orders)
    sell_quantity: Optional[int] = None  # Available quantity at sell price (buy orders)
    # Volume metrics
    daily_volume_avg: Optional[float] = None  # Average daily volume (last 7 days)
    daily_volume_total: Optional[int] = None  # Total volume last 7 days
    volume_score: Optional[float] = None  # Trading activity score (0-100)
    # Item volume
    item_volume: Optional[float] = None  # m³ per unit
    profit_per_m3: Optional[float] = None  # ISK profit per m³


class MarketAnalysisResponse(BaseModel):
    """Response for market analysis"""
    analysis_time: datetime
    home_station_id: int
    jita_station_id: int
    recommendations: List[PriceRecommendation]
    total_items_analyzed: int
