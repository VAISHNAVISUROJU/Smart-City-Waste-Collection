import math
import logging

logger = logging.getLogger(__name__)

class ZoneManager:
    """Manage city zones and bin prioritization"""
    
    def __init__(self, config):
        self.config = config
        self.num_zones = config.NUM_ZONES
        self.threshold = config.FILL_LEVEL_THRESHOLD
        logger.info(f"ZoneManager initialized with {self.num_zones} zones")
    
    def divide_city(self):
        """Divide city into zones"""
        zones = []
        angle_step = 360 / self.num_zones
        
        for i in range(self.num_zones):
            angle = math.radians(i * angle_step)
            zone = {
                'zone_id': f'ZONE_{i+1}',
                'center_lat': round(self.config.CITY_CENTER_LAT + 0.02 * math.cos(angle), 6),
                'center_lng': round(self.config.CITY_CENTER_LNG + 0.02 * math.sin(angle), 6),
                'radius_km': self.config.ZONE_RADIUS_KM,
                'status': 'active',
                'bins_count': 0
            }
            zones.append(zone)
        
        logger.info(f"City divided into {len(zones)} zones")
        return zones
    
    def prioritize_bins(self, bins):
        """Prioritize bins by fill level"""
        if not bins:
            return []
        
        prioritized = sorted(
            [b for b in bins if b.get('fill_level', 0) >= self.threshold],
            key=lambda x: x.get('fill_level', 0),
            reverse=True
        )
        logger.info(f"Prioritized {len(prioritized)} bins above threshold")
        return prioritized
    
    def assign_bins_to_zones(self, bins):
        """Assign bins to zones based on location"""
        zones = self.divide_city()
        zoned_bins = {z['zone_id']: [] for z in zones}
        
        for bin_data in bins:
            closest_zone = self._find_closest_zone(
                bin_data.get('latitude', 0),
                bin_data.get('longitude', 0),
                zones
            )
            zoned_bins[closest_zone['zone_id']].append(bin_data)
        
        logger.info(f"Assigned {len(bins)} bins to zones")
        return zoned_bins
    
    def _calculate_distance_km(self, lat1, lng1, lat2, lng2):
        """Calculate great-circle distance between two points using the Haversine formula."""
        # Earth radius in kilometers
        R = 6371.0

        lat1_rad = math.radians(lat1)
        lng1_rad = math.radians(lng1)
        lat2_rad = math.radians(lat2)
        lng2_rad = math.radians(lng2)

        dlat = lat2_rad - lat1_rad
        dlng = lng2_rad - lng1_rad

        a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlng / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return R * c
    
    def _find_closest_zone(self, lat, lng, zones):
        """Find closest zone to a location"""
        min_distance = float('inf')
        closest_zone = zones[0]
        
        for zone in zones:
            distance = self._calculate_distance_km(
                lat,
                lng,
                zone['center_lat'],
                zone['center_lng']
            )
            if distance < min_distance:
                min_distance = distance
                closest_zone = zone
        
        return closest_zone