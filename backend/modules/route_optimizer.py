import numpy as np
from sklearn.cluster import KMeans
import math
import logging

logger = logging.getLogger(__name__)

class RouteOptimizer:
    """Optimize waste collection routes using clustering"""
    
    def __init__(self, config):
        self.config = config
        self.num_clusters = config.NUM_CLUSTERS
        logger.info(f"RouteOptimizer initialized with {self.num_clusters} clusters")
    
    def optimize_routes(self, bins, vehicles):
        """Optimize routes using K-Means clustering"""
        if not bins or not vehicles:
            logger.warning("No bins or vehicles provided")
            return []
        
        # Extract coordinates
        coordinates = np.array([
            [b.get('latitude', 0), b.get('longitude', 0)] for b in bins
        ])
        
        # Perform K-Means clustering
        num_clusters = min(self.num_clusters, len(bins))
        kmeans = KMeans(n_clusters=num_clusters, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(coordinates)
        
        logger.info(f"K-Means clustering created {num_clusters} clusters")
        
        # Generate routes for each cluster
        routes = []
        for cluster_id in range(max(clusters) + 1):
            cluster_bins = [bins[i] for i, c in enumerate(clusters) if c == cluster_id]
            route = self._generate_route(cluster_bins, vehicles, cluster_id)
            if route:
                routes.append(route)
        
        logger.info(f"Generated {len(routes)} optimized routes")
        return routes
    
    def _generate_route(self, cluster_bins, vehicles, cluster_id):
        """Generate optimized route for a cluster"""
        if not cluster_bins or not vehicles:
            return None
        
        # Find best vehicle for this route
        best_vehicle = vehicles[0] if vehicles else None
        
        # Calculate route metrics
        total_distance = self._calculate_cluster_distance(cluster_bins)
        fuel_consumed = total_distance / best_vehicle.get('fuel_efficiency_kml', 5) if best_vehicle else 0
        emissions = fuel_consumed * 2.31  # kg CO2 per liter
        
        route = {
            'route_id': f'ROUTE_{cluster_id+1}',
            'vehicle_id': best_vehicle.get('vehicle_id') if best_vehicle else 'VEH_AUTO',
            'bins': [b['bin_id'] for b in cluster_bins],
            'bins_count': len(cluster_bins),
            'distance_km': round(total_distance, 2),
            'fuel_consumed_liters': round(fuel_consumed, 2),
            'emissions_kg_co2': round(emissions, 2),
            'waypoints': [
                {'lat': b.get('latitude'), 'lng': b.get('longitude')} 
                for b in cluster_bins
            ]
        }
        
        return route
    
    def _calculate_cluster_distance(self, bins):
        """Calculate total distance for a cluster using greedy nearest neighbor"""
        if not bins:
            return 0
        
        total_distance = 0
        current = bins[0]
        remaining = set(range(1, len(bins)))
        
        while remaining:
            nearest_idx = min(remaining, 
                            key=lambda i: self._haversine_distance(
                                current.get('latitude', 0), 
                                current.get('longitude', 0),
                                bins[i].get('latitude', 0), 
                                bins[i].get('longitude', 0)
                            ))
            total_distance += self._haversine_distance(
                current.get('latitude', 0), 
                current.get('longitude', 0),
                bins[nearest_idx].get('latitude', 0), 
                bins[nearest_idx].get('longitude', 0)
            )
            current = bins[nearest_idx]
            remaining.remove(nearest_idx)
        
        return total_distance
    
    def _haversine_distance(self, lat1, lng1, lat2, lng2):
        """Calculate distance between two points using Haversine formula"""
        R = 6371  # Earth radius in km
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c