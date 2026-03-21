import logging
import math
import requests
import time

logger = logging.getLogger(__name__)

class MapsIntegration:
    """Map visualization helpers for route rendering (offline-friendly)."""
    
    def __init__(self, config):
        self.config = config
        self.api_key = config.GOOGLE_MAPS_API_KEY
        self.osrm_base_url = "https://router.project-osrm.org/route/v1/driving"
        self.osrm_timeout_seconds = 1.2
        self.max_osrm_chunk_waypoints = 20
        self.max_visualized_routes = 10
        self.max_osrm_calls_per_response = 10
        self.max_osrm_seconds_per_response = 2.0
        self.road_cache = {}
        self.route_palette = [
            '#2563EB', '#DC2626', '#059669', '#D97706', '#7C3AED', '#DB2777',
            '#0891B2', '#65A30D', '#EA580C', '#4F46E5', '#0F766E', '#BE123C'
        ]
        logger.info("MapsIntegration initialized")
    
    def generate_map_visualization(self, routes):
        """Generate visualization payload for frontend map rendering."""
        routes_for_map = (routes or [])[:self.max_visualized_routes]
        osrm_state = {
            'started_at': time.monotonic(),
            'calls': 0,
        }

        map_data = {
            'routes': [],
            'total_routes_available': len(routes or []),
            'visualized_routes_count': len(routes_for_map),
            'center': {
                'lat': self.config.CITY_CENTER_LAT,
                'lng': self.config.CITY_CENTER_LNG
            },
            'zoom': 13
        }
        
        for route in routes_for_map:
            route_color = route.get('vehicle_color') or self._get_vehicle_color(route.get('vehicle_id'))
            waypoints = route.get('waypoints', [])
            city_road_path, path_source = self._build_city_road_path(waypoints, osrm_state)
            route_visual = {
                'route_id': route.get('route_id'),
                'waypoints': waypoints,
                'vehicle_id': route.get('vehicle_id'),
                'route_color': route_color,
                'polyline': self._generate_polyline(waypoints),
                'road_path': city_road_path,
                'path_source': path_source,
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

    def _build_city_road_path(self, waypoints, osrm_state):
        """Build route geometry using real road network via OSRM, with fallback."""
        if not waypoints or len(waypoints) < 2:
            return waypoints or [], 'none'

        combined_path = []
        success_calls = 0
        fallback_calls = 0

        step = max(2, self.max_osrm_chunk_waypoints)
        start_index = 0
        while start_index < len(waypoints) - 1:
            end_index = min(start_index + step, len(waypoints))
            chunk = waypoints[start_index:end_index]
            if len(chunk) < 2:
                break

            osrm_budget_exhausted = (
                osrm_state['calls'] >= self.max_osrm_calls_per_response or
                (time.monotonic() - osrm_state['started_at']) >= self.max_osrm_seconds_per_response
            )

            osrm_path = None if osrm_budget_exhausted else self._fetch_osrm_geometry(chunk, osrm_state)
            if osrm_path:
                success_calls += 1
                if combined_path:
                    combined_path.extend(osrm_path[1:])
                else:
                    combined_path.extend(osrm_path)
            else:
                fallback_calls += 1
                approx = self._build_road_like_path(chunk)
                if combined_path:
                    combined_path.extend(approx[1:])
                else:
                    combined_path.extend(approx)

            if end_index >= len(waypoints):
                break
            start_index = end_index - 1

        if success_calls and not fallback_calls:
            return combined_path, 'osrm'
        if success_calls and fallback_calls:
            return combined_path, 'mixed'
        return combined_path, 'approx'

    def _fetch_osrm_geometry(self, points, osrm_state):
        """Fetch road-constrained geometry from OSRM for a sequence of points."""
        coordinates = ';'.join(
            f"{point.get('lng', 0)},{point.get('lat', 0)}"
            for point in points
        )
        if not coordinates:
            return None

        cached = self.road_cache.get(coordinates)
        if cached is not None:
            return cached

        try:
            osrm_state['calls'] += 1
            response = requests.get(
                f"{self.osrm_base_url}/{coordinates}",
                params={
                    'overview': 'full',
                    'geometries': 'geojson',
                    'steps': 'false',
                    'continue_straight': 'true'
                },
                timeout=self.osrm_timeout_seconds,
            )
            if response.status_code != 200:
                self.road_cache[coordinates] = None
                return None

            payload = response.json()
            routes = payload.get('routes', [])
            if not routes:
                self.road_cache[coordinates] = None
                return None

            geometry = routes[0].get('geometry', {}).get('coordinates', [])
            path = [{'lat': coord[1], 'lng': coord[0]} for coord in geometry if len(coord) >= 2]
            self.road_cache[coordinates] = path if path else None
            return self.road_cache[coordinates]
        except Exception:
            self.road_cache[coordinates] = None
            return None

    def _build_road_like_path(self, waypoints):
        """Create deterministic, road-like intermediate points between waypoints."""
        if not waypoints or len(waypoints) < 2:
            return waypoints or []

        path = []
        for index in range(len(waypoints) - 1):
            from_point = waypoints[index]
            to_point = waypoints[index + 1]

            segment = self._shape_segment(
                from_point.get('lat', 0),
                from_point.get('lng', 0),
                to_point.get('lat', 0),
                to_point.get('lng', 0),
                index
            )

            if index == 0:
                path.extend(segment)
            else:
                path.extend(segment[1:])

        return path

    def _shape_segment(self, lat1, lng1, lat2, lng2, segment_index):
        """Create a small multi-point path to avoid perfectly straight segment rendering."""
        distance_delta = math.hypot(lat2 - lat1, lng2 - lng1)
        if distance_delta == 0:
            return [{'lat': lat1, 'lng': lng1}, {'lat': lat2, 'lng': lng2}]

        bend_strength = min(0.0016, max(0.00025, distance_delta * 0.16))
        bend_direction = 1 if segment_index % 2 == 0 else -1

        # Perpendicular offset (in lat/lng degree space) for a gentle road-like arc.
        unit_lat = (lat2 - lat1) / distance_delta
        unit_lng = (lng2 - lng1) / distance_delta
        perp_lat = -unit_lng
        perp_lng = unit_lat

        mid_lat = (lat1 + lat2) / 2
        mid_lng = (lng1 + lng2) / 2
        bend_lat = mid_lat + perp_lat * bend_strength * bend_direction
        bend_lng = mid_lng + perp_lng * bend_strength * bend_direction

        # Add two guide points so rendered polylines look more like street turns.
        first_turn = {
            'lat': (lat1 * 0.65) + (bend_lat * 0.35),
            'lng': (lng1 * 0.65) + (bend_lng * 0.35)
        }
        second_turn = {
            'lat': (lat2 * 0.65) + (bend_lat * 0.35),
            'lng': (lng2 * 0.65) + (bend_lng * 0.35)
        }

        return [
            {'lat': lat1, 'lng': lng1},
            first_turn,
            {'lat': bend_lat, 'lng': bend_lng},
            second_turn,
            {'lat': lat2, 'lng': lng2}
        ]

    def _get_vehicle_color(self, vehicle_id):
        """Get stable color for each vehicle id."""
        if not vehicle_id:
            return self.route_palette[0]
        index = sum(ord(char) for char in str(vehicle_id)) % len(self.route_palette)
        return self.route_palette[index]