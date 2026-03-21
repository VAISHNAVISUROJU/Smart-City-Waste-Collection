import logging

logger = logging.getLogger(__name__)

class MapsIntegration:
    """Integration with Google Maps API"""
    
    def __init__(self, config):
        self.config = config
        self.api_key = config.GOOGLE_MAPS_API_KEY
        logger.info("MapsIntegration initialized")
    
    def generate_map_visualization(self, routes):
        """Generate Google Maps visualization data"""
        map_data = {
            'routes': [],
            'center': {
                'lat': self.config.CITY_CENTER_LAT,
                'lng': self.config.CITY_CENTER_LNG
            },
            'zoom': 13
        }
        
        for route in routes:
            route_visual = {
                'route_id': route.get('route_id'),
                'waypoints': route.get('waypoints', []),
                'vehicle_id': route.get('vehicle_id'),
                'polyline': self._generate_polyline(route.get('waypoints', [])),
                'distance': route.get('distance_km'),
                'duration_minutes': self._estimate_duration(route.get('distance_km', 0))
            }
            map_data['routes'].append(route_visual)
        
        logger.info(f"Generated visualization for {len(map_data['routes'])} routes")
        return map_data
    
    def _generate_polyline(self, waypoints):
        """Generate polyline from waypoints"""
        if not waypoints:
            return ""
        return str(waypoints)
    
    def _estimate_duration(self, distance_km):
        """Estimate travel duration"""
        avg_speed_kmh = 30
        return round((distance_km / avg_speed_kmh) * 60, 0)