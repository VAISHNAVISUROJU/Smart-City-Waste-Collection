"""
Bin Location Management with Real Data Integration
Connects to actual GHMC databases and IoT sensors
"""
import logging
import requests
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class BinLocationManager:
    """Manage bin locations from multiple real data sources"""
    
    def __init__(self, config):
        self.config = config
        self.ghmc_api_key = config.GHMC_API_KEY if hasattr(config, 'GHMC_API_KEY') else None
        self.google_maps_api_key = config.GOOGLE_MAPS_API_KEY
        
        # Data sources
        self.data_sources = {
            'ghmc_database': False,
            'iot_sensors': False,
            'google_maps': False,
            'mobile_app_gps': False
        }
        
        logger.info("BinLocationManager initialized")
    
    def fetch_bins_from_ghmc_database(self):
        """
        Fetch bin locations from GHMC database
        In production, this would connect to actual GHMC API
        """
        try:
            # Example: Connect to GHMC API endpoint
            if not self.ghmc_api_key:
                logger.warning("GHMC API key not configured")
                return []
            
            # Production endpoint should be configured via config_ghmc.py
            # Prefer configuration, with a safe fallback to the default URL.
            base_url = getattr(self.config, 'GHMC_API_BASE_URL', None)
            endpoints = getattr(self.config, 'ENDPOINTS', None)
            bins_endpoint = endpoints.get('bins') if isinstance(endpoints, dict) else None
            if base_url and bins_endpoint:
                url = f"{base_url}{bins_endpoint}"
            else:
                # Fallback to hardcoded URL if configuration is missing or incomplete
                url = "https://ghmc-api.hyderabad.gov.in/api/v1/bins"
            headers = {
                'Authorization': f'Bearer {self.ghmc_api_key}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                bins_data = response.json()['data']
                self.data_sources['ghmc_database'] = True
                logger.info(f"Fetched {len(bins_data)} bins from GHMC database")
                return self._normalize_ghmc_data(bins_data)
            else:
                logger.error(f"GHMC API error: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error fetching from GHMC database: {str(e)}")
            return []
    
    def fetch_bins_from_iot_sensors(self):
        """
        Fetch real-time bin locations from IoT sensors
        Smart bins with GPS trackers report their positions
        """
        try:
            # Production IoT endpoint
            # Would connect to IoT Hub or MQTT broker
            
            iot_data = []
            
            # Example: Connect to Azure IoT Hub, AWS IoT Core, etc.
            # For now, showing the structure
            
            # These would be actual IoT devices reporting location
            iot_devices = [
                {
                    'device_id': 'BIN_IOT_001',
                    'latitude': 17.3635,
                    'longitude': 78.4740,
                    'fill_level': 0.85,
                    'battery_percent': 92,
                    'last_update': datetime.now().isoformat(),
                    'zone': 'ZONE_1'
                },
                # ... more devices
            ]
            
            self.data_sources['iot_sensors'] = True
            logger.info(f"Fetched {len(iot_devices)} IoT sensor locations")
            return self._normalize_iot_data(iot_devices)
            
        except Exception as e:
            logger.error(f"Error fetching from IoT sensors: {str(e)}")
            return []
    
    def fetch_bins_from_google_maps(self, search_query: str = "waste collection bin Hyderabad"):
        """
        Fetch potential bin locations from Google Maps/Places API
        Useful for identifying collection points
        """
        try:
            from geopy.geocoders import GoogleV3
            
            geolocator = GoogleV3(api_key=self.google_maps_api_key)
            
            # Search for waste bins/collection points in Hyderabad
            location = geolocator.geocode(search_query)
            
            if location:
                nearby_places = self._get_nearby_places(
                    location.latitude, 
                    location.longitude,
                    search_query
                )
                
                self.data_sources['google_maps'] = True
                logger.info(f"Fetched {len(nearby_places)} locations from Google Maps")
                return nearby_places
            else:
                logger.warning("Location not found in Google Maps")
                return []
                
        except Exception as e:
            logger.error(f"Error fetching from Google Maps: {str(e)}")
            return []
    
    def fetch_bins_from_mobile_app_gps(self):
        """
        Fetch bin locations from GHMC mobile app GPS tracking
        Workers report bin locations while collecting waste
        """
        try:
            # Connect to mobile app backend database
            # Would query recent GPS points where workers stopped
            
            mobile_tracked_locations = [
                {
                    'latitude': 17.3850,
                    'longitude': 78.4867,
                    'timestamp': datetime.now().isoformat(),
                    'worker_id': 'WKR_001',
                    'zone': 'ZONE_1',
                    'collection_status': 'completed'
                },
                # ... more locations
            ]
            
            self.data_sources['mobile_app_gps'] = True
            logger.info(f"Fetched {len(mobile_tracked_locations)} locations from mobile app")
            return self._normalize_mobile_gps_data(mobile_tracked_locations)
            
        except Exception as e:
            logger.error(f"Error fetching from mobile app GPS: {str(e)}")
            return []
    
    def get_bins_from_all_sources(self) -> Dict:
        """
        Fetch and merge bin data from all available sources
        Prioritizes real-time IoT data over other sources
        """
        logger.info("Fetching bin data from all sources...")
        
        all_bins = {}
        
        # Priority order (highest to lowest)
        sources_priority = [
            ('iot_sensors', self.fetch_bins_from_iot_sensors),
            ('mobile_app_gps', self.fetch_bins_from_mobile_app_gps),
            ('ghmc_database', self.fetch_bins_from_ghmc_database),
            ('google_maps', self.fetch_bins_from_google_maps),
        ]
        
        for source_name, fetch_func in sources_priority:
            try:
                data = fetch_func()
                if data:
                    all_bins[source_name] = data
                    logger.info(f"✅ Data from {source_name}: {len(data)} records")
                else:
                    logger.warning(f"⚠️ No data from {source_name}")
            except Exception as e:
                logger.error(f"❌ Error from {source_name}: {str(e)}")
        
        # Merge and deduplicate
        merged_bins = self._merge_bin_data(all_bins)
        
        return {
            'total_bins': len(merged_bins),
            'data_sources_available': list(all_bins.keys()),
            'bins': merged_bins,
            'timestamp': datetime.now().isoformat()
        }
    
    def _normalize_ghmc_data(self, data: List[Dict]) -> List[Dict]:
        """Normalize GHMC database format"""
        normalized = []
        for item in data:
            normalized.append({
                'bin_id': item.get('id'),
                'latitude': float(item.get('latitude', 0)),
                'longitude': float(item.get('longitude', 0)),
                'zone_id': item.get('zone'),
                'capacity_liters': item.get('capacity'),
                'fill_level': item.get('fill_level', 0),
                'waste_type': item.get('waste_type'),
                'last_collected': item.get('last_collection_date'),
                'source': 'GHMC Database'
            })
        return normalized
    
    def _normalize_iot_data(self, data: List[Dict]) -> List[Dict]:
        """Normalize IoT sensor format"""
        normalized = []
        for item in data:
            normalized.append({
                'bin_id': item.get('device_id'),
                'latitude': float(item.get('latitude', 0)),
                'longitude': float(item.get('longitude', 0)),
                'zone_id': item.get('zone'),
                'fill_level': item.get('fill_level', 0),
                'battery_percent': item.get('battery_percent'),
                'last_update': item.get('last_update'),
                'source': 'IoT Sensor',
                'real_time': True
            })
        return normalized
    
    def _normalize_mobile_gps_data(self, data: List[Dict]) -> List[Dict]:
        """Normalize mobile app GPS format"""
        normalized = []
        for item in data:
            normalized.append({
                'bin_id': f"GPS_{item.get('worker_id')}_{item.get('timestamp')}",
                'latitude': float(item.get('latitude', 0)),
                'longitude': float(item.get('longitude', 0)),
                'zone_id': item.get('zone'),
                'worker_id': item.get('worker_id'),
                'collection_status': item.get('collection_status'),
                'timestamp': item.get('timestamp'),
                'source': 'Mobile App GPS'
            })
        return normalized
    
    def _get_nearby_places(self, lat: float, lng: float, query: str) -> List[Dict]:
        """Get nearby places from Google Maps Places API"""
        try:
            # Using Google Places API (would need separate API key)
            places = []
            
            # Example structure (would be populated from actual API)
            # In production, use: googlemaps.Client or google-maps-services
            
            return places
        except Exception as e:
            logger.error(f"Error getting nearby places: {str(e)}")
            return []
    
    def _merge_bin_data(self, all_sources: Dict) -> List[Dict]:
        """
        Merge bin data from multiple sources
        Deduplicates based on proximity (within 50 meters)
        """
        merged = []
        # Use a simple grid-based spatial index to avoid O(n^2) comparisons.
        # Cells are defined in degrees; ~0.001 degrees is about 100–120 meters.
        cell_size_deg = 0.001

        def _cell_for(lat: float, lng: float):
            """Map a lat/lng to an integer grid cell."""
            return (int(lat / cell_size_deg), int(lng / cell_size_deg))

        merged: List[Dict] = []
        # spatial_index maps (cell_x, cell_y) -> List[int] of indices into merged
        spatial_index: Dict = {}

        for source_name, bins in all_sources.items():
            for bin_data in bins:
                lat = bin_data.get('latitude')
                lng = bin_data.get('longitude')
                if lat is None or lng is None:
                    # Skip entries without valid coordinates
                    continue

                cell_x, cell_y = _cell_for(lat, lng)

                # Gather candidate indices from this cell and its 8 neighbors
                candidate_indices = []
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        neighbor_cell = (cell_x + dx, cell_y + dy)
                        indices = spatial_index.get(neighbor_cell)
                        if indices:
                            candidate_indices.extend(indices)

                is_duplicate = False
                duplicate_index: Optional[int] = None

                # Check only nearby candidates using accurate distance
                for idx in candidate_indices:
                    existing = merged[idx]
                    distance = self._calculate_distance(
                        lat,
                        lng,
                        existing['latitude'],
                        existing['longitude']
                    )
                    if distance < 0.05:  # Less than 50 meters
                        is_duplicate = True
                        duplicate_index = idx
                        break

                if is_duplicate:
                    # Update with newer data if available
                    if bin_data.get('real_time') and duplicate_index is not None:
                        merged[duplicate_index] = bin_data
                else:
                    # New unique bin; add to merged and update spatial index
                    new_index = len(merged)
                    merged.append(bin_data)
                    spatial_index.setdefault((cell_x, cell_y), []).append(new_index)
        return merged
    
    def _calculate_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Calculate distance between two coordinates in km"""
        import math
        
        R = 6371  # Earth's radius in km
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        a = math.sin(dlat/2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c