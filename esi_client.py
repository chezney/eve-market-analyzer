import httpx
from typing import List, Dict, Optional
from config import settings
import asyncio
from item_cache import ItemCache


class ESIClient:
    """Client for interacting with EVE Online ESI API"""

    def __init__(self, access_token: Optional[str] = None):
        self.base_url = settings.esi_base_url
        self.datasource = settings.esi_datasource
        self.timeout = settings.api_timeout
        self.access_token = access_token
        self.item_cache = ItemCache()

    def _get_headers(self) -> Dict[str, str]:
        """Get headers with optional authentication"""
        headers = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    async def get_market_orders(
        self, region_id: int, type_id: Optional[int] = None
    ) -> List[Dict]:
        """
        Fetch market orders for a region

        Args:
            region_id: The region ID to fetch orders from
            type_id: Optional type ID to filter by specific item

        Returns:
            List of market orders
        """
        url = f"{self.base_url}/markets/{region_id}/orders/"
        params = {"datasource": self.datasource, "order_type": "all"}

        if type_id:
            params["type_id"] = type_id

        all_orders = []
        page = 1

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            while True:
                params["page"] = page
                response = await client.get(url, params=params, headers=self._get_headers())
                response.raise_for_status()

                orders = response.json()
                if not orders:
                    break

                all_orders.extend(orders)

                # Check if there are more pages
                x_pages = response.headers.get("X-Pages")
                if x_pages and page >= int(x_pages):
                    break

                page += 1

        return all_orders

    async def get_station_orders(
        self, region_id: int, station_id: int, type_ids: Optional[List[int]] = None
    ) -> List[Dict]:
        """
        Fetch market orders for a specific station

        Args:
            region_id: The region ID where the station is located
            station_id: The station ID to filter by
            type_ids: Optional list of type IDs to filter

        Returns:
            List of market orders for the station
        """
        all_orders = await self.get_market_orders(region_id)

        # Filter by station
        station_orders = [
            order for order in all_orders if order.get("location_id") == station_id
        ]

        # Filter by type IDs if provided
        if type_ids:
            station_orders = [
                order for order in station_orders if order.get("type_id") in type_ids
            ]

        return station_orders

    async def get_type_name(self, type_id: int) -> str:
        """
        Fetch the name of an item type

        Args:
            type_id: The type ID

        Returns:
            The name of the type
        """
        url = f"{self.base_url}/universe/types/{type_id}/"
        params = {"datasource": self.datasource}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("name", f"Unknown Type {type_id}")

    async def get_type_names_batch(self, type_ids: List[int]) -> Dict[int, str]:
        """
        Fetch names for multiple type IDs concurrently
        Uses cache to avoid repeated API calls

        Args:
            type_ids: List of type IDs

        Returns:
            Dictionary mapping type_id to name
        """
        # Check cache first
        cached_names = self.item_cache.get_names_batch(type_ids)
        result = cached_names.copy()

        # Find missing IDs
        missing_ids = [tid for tid in type_ids if tid not in cached_names]

        if missing_ids:
            print(f"Fetching {len(missing_ids)} new item names from API, {len(cached_names)} from cache")
            # Fetch missing names from API
            tasks = [self.get_type_name(type_id) for type_id in missing_ids]
            names = await asyncio.gather(*tasks, return_exceptions=True)

            # Store new names and add to result
            new_names = {}
            for type_id, name in zip(missing_ids, names):
                if isinstance(name, Exception):
                    result[type_id] = f"Unknown Type {type_id}"
                else:
                    result[type_id] = name
                    new_names[type_id] = name

            # Cache the new names
            if new_names:
                self.item_cache.store_names_batch(new_names)
        else:
            print(f"All {len(type_ids)} item names loaded from cache")

        return result

    async def get_region_id_for_station(self, station_id: int) -> int:
        """
        Get the region ID for a given station

        Args:
            station_id: The station ID

        Returns:
            The region ID
        """
        url = f"{self.base_url}/universe/stations/{station_id}/"
        params = {"datasource": self.datasource}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            # Get the solar system ID
            system_id = data.get("system_id")

            # Get the constellation/region from the system
            system_url = f"{self.base_url}/universe/systems/{system_id}/"
            system_response = await client.get(system_url, params=params)
            system_response.raise_for_status()
            system_data = system_response.json()

            return system_data.get("constellation_id")  # This needs to map to region
            # For Jita, the region is The Forge (10000002)

    async def get_structure_orders(self, structure_id: int) -> List[Dict]:
        """
        Fetch market orders for a player-owned structure
        Requires authentication!

        Args:
            structure_id: The structure ID

        Returns:
            List of market orders for the structure
        """
        if not self.access_token:
            raise ValueError("Authentication required for structure market access")

        url = f"{self.base_url}/markets/structures/{structure_id}/"
        params = {"datasource": self.datasource}

        all_orders = []
        page = 1

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            while True:
                params["page"] = page
                response = await client.get(url, params=params, headers=self._get_headers())
                response.raise_for_status()

                orders = response.json()
                if not orders:
                    break

                all_orders.extend(orders)

                # Check if there are more pages
                x_pages = response.headers.get("X-Pages")
                if x_pages and page >= int(x_pages):
                    break

                page += 1

        return all_orders

    async def get_structure_info(self, structure_id: int) -> Dict:
        """
        Get structure information
        Requires authentication!

        Args:
            structure_id: The structure ID

        Returns:
            Structure information
        """
        if not self.access_token:
            raise ValueError("Authentication required for structure info access")

        url = f"{self.base_url}/universe/structures/{structure_id}/"
        params = {"datasource": self.datasource}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params, headers=self._get_headers())
            response.raise_for_status()
            return response.json()

    async def get_market_history(self, region_id: int, type_id: int) -> List[Dict]:
        """
        Get market history for an item in a region
        Returns daily data for the past ~13 months

        Args:
            region_id: The region ID
            type_id: The item type ID

        Returns:
            List of daily market history data
        """
        url = f"{self.base_url}/markets/{region_id}/history/"
        params = {
            "datasource": self.datasource,
            "type_id": type_id
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params, headers=self._get_headers())
            response.raise_for_status()
            return response.json()

    async def get_market_history_batch(self, region_id: int, type_ids: List[int]) -> Dict[int, List[Dict]]:
        """
        Get market history for multiple items concurrently
        
        Args:
            region_id: The region ID
            type_ids: List of type IDs
            
        Returns:
            Dictionary mapping type_id to history data
        """
        # Limit concurrency to avoid hitting API limits
        sem = asyncio.Semaphore(50)
        
        async def fetch_with_sem(type_id):
            async with sem:
                return await self.get_market_history(region_id, type_id)

        tasks = [fetch_with_sem(type_id) for type_id in type_ids]
        histories = await asyncio.gather(*tasks, return_exceptions=True)

        result = {}
        for type_id, history in zip(type_ids, histories):
            if isinstance(history, Exception):
                result[type_id] = []
            else:
                result[type_id] = history

        return result

    async def get_type_volume(self, type_id: int) -> float:
        """
        Get the packaged volume (m³) for an item type

        Args:
            type_id: The type ID

        Returns:
            Volume in m³
        """
        url = f"{self.base_url}/universe/types/{type_id}/"
        params = {"datasource": self.datasource}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params, headers=self._get_headers())
            response.raise_for_status()
            data = response.json()
            return data.get("packaged_volume", data.get("volume", 0.0))

    async def get_type_volumes_batch(self, type_ids: List[int]) -> Dict[int, float]:
        """
        Get volumes for multiple type IDs concurrently
        Uses cache to avoid repeated API calls

        Args:
            type_ids: List of type IDs

        Returns:
            Dictionary mapping type_id to volume
        """
        # Check cache first
        cached_volumes = self.item_cache.get_volumes_batch(type_ids)
        result = cached_volumes.copy()

        # Find missing IDs
        missing_ids = [tid for tid in type_ids if tid not in cached_volumes]

        if missing_ids:
            print(f"Fetching {len(missing_ids)} new item volumes from API, {len(cached_volumes)} from cache")
            
            # Limit concurrency
            sem = asyncio.Semaphore(50)
            
            async def fetch_with_sem(type_id):
                async with sem:
                    return await self.get_type_volume(type_id)
            
            # Fetch missing volumes from API
            tasks = [fetch_with_sem(type_id) for type_id in missing_ids]
            volumes = await asyncio.gather(*tasks, return_exceptions=True)

            # Store new volumes and add to result
            new_volumes = {}
            for type_id, volume in zip(missing_ids, volumes):
                if isinstance(volume, Exception):
                    result[type_id] = 0.0
                else:
                    result[type_id] = volume
                    new_volumes[type_id] = volume

            # Cache the new volumes
            if new_volumes:
                self.item_cache.store_volumes_batch(new_volumes)
        else:
            print(f"All {len(type_ids)} item volumes loaded from cache")

        return result
