import numpy as np
from sklearn.cluster import KMeans
import math
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class RouteOptimizer:
    """Optimize waste collection routes using clustering"""
    
    def __init__(self, config):
        self.config = config
        self.num_clusters = config.NUM_CLUSTERS
        self.max_two_opt_bins = 28
        self.max_two_opt_passes = 4
        logger.info(f"RouteOptimizer initialized with {self.num_clusters} clusters")
    
    def optimize_routes(self, bins, vehicles, target_routes=None):
        """Optimize routes using K-Means clustering"""
        if not bins or not vehicles:
            logger.warning("No bins or vehicles provided")
            return []

        cluster_groups = self._build_route_clusters(bins, vehicles, target_routes)
        routes = []
        usage_count = {
            vehicle.get('vehicle_id'): 0
            for vehicle in vehicles
            if vehicle.get('vehicle_id')
        }
        for cluster_id, cluster_bins in enumerate(cluster_groups):
            route = self._generate_route(cluster_bins, vehicles, cluster_id, usage_count)
            if route:
                routes.append(route)
        
        logger.info(f"Generated {len(routes)} optimized routes")
        return routes

    def _build_route_clusters(self, bins, vehicles, target_routes):
        """Build clusters with circle-aware grouping first, then KMeans refinement."""
        circle_groups = defaultdict(list)
        has_circle_data = any(bin_item.get('circle_name') for bin_item in bins)

        if has_circle_data:
            for bin_item in bins:
                circle_name = bin_item.get('circle_name') or 'UNKNOWN_CIRCLE'
                circle_groups[circle_name].append(bin_item)

            target_total = target_routes if target_routes is not None else self._estimate_route_count(bins, vehicles)
            target_total = max(1, min(int(target_total), len(bins), len(vehicles)))
            cluster_budget = self._allocate_clusters_for_circles(circle_groups, target_total)

            grouped_clusters = []
            for circle_name, circle_bins in circle_groups.items():
                circle_target = cluster_budget.get(circle_name, 1)
                grouped_clusters.extend(self._kmeans_split(circle_bins, vehicles, circle_target))
            return grouped_clusters

        return self._kmeans_split(bins, vehicles, target_routes)

    def _kmeans_split(self, bins, vehicles, target_routes=None):
        """Split bins with dynamic KMeans cluster count."""
        if not bins:
            return []

        if len(bins) == 1:
            return [bins]

        coordinates = np.array([
            [bin_item.get('latitude', 0), bin_item.get('longitude', 0)]
            for bin_item in bins
        ])

        dynamic_clusters = self._estimate_route_count(bins, vehicles)
        requested_clusters = target_routes if target_routes is not None else dynamic_clusters
        num_clusters = max(1, min(int(requested_clusters), len(bins), len(vehicles)))

        if num_clusters == 1:
            return [bins]

        kmeans = KMeans(n_clusters=num_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(coordinates)
        logger.info(f"K-Means clustering created {num_clusters} clusters")

        clusters = []
        for cluster_id in range(num_clusters):
            cluster_bins = [bins[index] for index, label in enumerate(labels) if label == cluster_id]
            if cluster_bins:
                clusters.append(cluster_bins)
        return clusters

    def _allocate_clusters_for_circles(self, circle_groups, target_total):
        """Distribute target route count across circles proportionally to bin volume."""
        if not circle_groups:
            return {}

        circle_names = list(circle_groups.keys())
        max_possible = sum(max(1, len(circle_groups[name])) for name in circle_names)
        budget_total = max(1, min(target_total, max_possible))

        allocation = {name: 1 for name in circle_names}
        remaining = budget_total - len(circle_names)
        if remaining <= 0:
            return allocation

        total_bins = sum(len(circle_groups[name]) for name in circle_names)
        if total_bins <= 0:
            return allocation

        # First pass: proportional assignment.
        for name in circle_names:
            circle_size = len(circle_groups[name])
            capacity_left = max(0, circle_size - allocation[name])
            if capacity_left <= 0 or remaining <= 0:
                continue

            share = int((circle_size / total_bins) * remaining)
            add = min(capacity_left, share)
            allocation[name] += add

        used = sum(allocation.values())
        remaining = budget_total - used

        # Second pass: round-robin fill for any leftover budget.
        while remaining > 0:
            progressed = False
            for name in circle_names:
                if remaining <= 0:
                    break
                if allocation[name] < len(circle_groups[name]):
                    allocation[name] += 1
                    remaining -= 1
                    progressed = True
            if not progressed:
                break

        return allocation

    def _estimate_route_count(self, bins, vehicles):
        """Estimate route count from bin load and total available carrying capacity."""
        if not bins or not vehicles:
            return 1

        total_bin_load = sum(
            bin_item.get('capacity_liters', 0) * bin_item.get('fill_level', 0)
            for bin_item in bins
        )

        capacities = [
            max(vehicle.get('carrying_limit_kg', 0), vehicle.get('capacity_liters', 0))
            for vehicle in vehicles
        ]
        positive_capacities = [capacity for capacity in capacities if capacity > 0]

        if not positive_capacities:
            return min(len(bins), len(vehicles))

        avg_capacity = sum(positive_capacities) / len(positive_capacities)
        if avg_capacity <= 0:
            return min(len(bins), len(vehicles))

        estimated = math.ceil(total_bin_load / avg_capacity)
        return max(1, min(estimated, len(vehicles), len(bins)))
    
    def _generate_route(self, cluster_bins, vehicles, cluster_id, usage_count=None):
        """Generate optimized route for a cluster"""
        if not cluster_bins or not vehicles:
            return None
        
        # Find best vehicle for this route
        best_vehicle = self._select_vehicle_for_cluster(cluster_bins, vehicles, usage_count or {})

        # Build realistic sequence: vehicle start -> nearest-neighbor + 2-opt bins -> vehicle return
        ordered_bins = self._order_bins_for_route(cluster_bins, best_vehicle)
        route_waypoints = self._build_route_waypoints(ordered_bins, best_vehicle)
        
        # Calculate route metrics
        total_distance = self._calculate_waypoint_distance(route_waypoints)
        fuel_consumed = total_distance / best_vehicle.get('fuel_efficiency_kml', 5) if best_vehicle else 0
        emissions = fuel_consumed * 2.31  # kg CO2 per liter
        
        route = {
            'route_id': f'ROUTE_{cluster_id+1}',
            'vehicle_id': best_vehicle.get('vehicle_id') if best_vehicle else 'VEH_AUTO',
            'vehicle_color': best_vehicle.get('color') if best_vehicle else None,
            'vehicle_pollution_level': best_vehicle.get('pollution_level') if best_vehicle else None,
            'bins': [bin_item['bin_id'] for bin_item in ordered_bins],
            'bins_count': len(ordered_bins),
            'distance_km': round(total_distance, 2),
            'fuel_consumed_liters': round(fuel_consumed, 2),
            'emissions_kg_co2': round(emissions, 2),
            'waypoints': route_waypoints
        }
        
        return route

    def _select_vehicle_for_cluster(self, cluster_bins, vehicles, usage_count):
        """Select vehicle while maximizing utilization and minimizing high-pollution reuse."""
        if not vehicles:
            return None

        total_cluster_waste = sum(
            bin_item.get('capacity_liters', 0) * bin_item.get('fill_level', 0)
            for bin_item in cluster_bins
        )
        min_required_capacity = total_cluster_waste

        available_vehicles = [vehicle for vehicle in vehicles if vehicle.get('status', 'available') == 'available']
        candidate_pool = available_vehicles if available_vehicles else vehicles

        suitable = [
            vehicle for vehicle in candidate_pool
            if max(vehicle.get('carrying_limit_kg', 0), vehicle.get('capacity_liters', 0)) >= min_required_capacity
        ]
        if not suitable:
            suitable = candidate_pool

        def vehicle_rank(vehicle):
            vehicle_id = vehicle.get('vehicle_id')
            count = usage_count.get(vehicle_id, 0)
            return (
                count,
                vehicle.get('pollution_level', 999),
                -vehicle.get('fuel_efficiency_kml', 0),
                -vehicle.get('health_score', 0)
            )

        ranked_pool = sorted(suitable, key=vehicle_rank)

        chosen = ranked_pool[0]
        vehicle_id = chosen.get('vehicle_id')
        if vehicle_id is not None:
            usage_count[vehicle_id] = usage_count.get(vehicle_id, 0) + 1
        return chosen

    def _order_bins_for_route(self, bins, vehicle):
        """Order bins using nearest-neighbor then improve with 2-opt."""
        if not bins:
            return []

        start_lat = vehicle.get('current_lat', bins[0].get('latitude'))
        start_lng = vehicle.get('current_lng', bins[0].get('longitude'))

        remaining = bins[:]
        ordered = []
        current_lat, current_lng = start_lat, start_lng

        while remaining:
            next_bin = min(
                remaining,
                key=lambda bin_item: self._haversine_distance(
                    current_lat,
                    current_lng,
                    bin_item.get('latitude', 0),
                    bin_item.get('longitude', 0)
                )
            )
            ordered.append(next_bin)
            remaining.remove(next_bin)
            current_lat, current_lng = next_bin.get('latitude', 0), next_bin.get('longitude', 0)

        return self._two_opt_bins(ordered, start_lat, start_lng)

    def _two_opt_bins(self, ordered_bins, start_lat, start_lng):
        """Bounded 2-opt local optimization for bin sequence."""
        if len(ordered_bins) < 4:
            return ordered_bins

        # Prevent expensive optimization on very large routes.
        if len(ordered_bins) > self.max_two_opt_bins:
            return ordered_bins

        best = ordered_bins[:]
        best_distance = self._sequence_distance(best, start_lat, start_lng)

        pass_count = 0
        improved = True
        while improved and pass_count < self.max_two_opt_passes:
            improved = False
            pass_count += 1
            for i in range(1, len(best) - 2):
                for j in range(i + 1, len(best) - 1):
                    candidate = best[:]
                    candidate[i:j + 1] = reversed(candidate[i:j + 1])
                    candidate_distance = self._sequence_distance(candidate, start_lat, start_lng)
                    if candidate_distance < best_distance:
                        best = candidate
                        best_distance = candidate_distance
                        improved = True
                        break
                if improved:
                    break

        return best

    def _sequence_distance(self, sequence, start_lat, start_lng):
        """Calculate full loop distance from vehicle start through bins and back."""
        if not sequence:
            return 0

        total = 0
        current_lat, current_lng = start_lat, start_lng
        for bin_item in sequence:
            lat, lng = bin_item.get('latitude', 0), bin_item.get('longitude', 0)
            total += self._haversine_distance(current_lat, current_lng, lat, lng)
            current_lat, current_lng = lat, lng

        total += self._haversine_distance(current_lat, current_lng, start_lat, start_lng)
        return total

    def _build_route_waypoints(self, ordered_bins, vehicle):
        """Build waypoint loop with depot start/end for realistic city collection trips."""
        start_lat = vehicle.get('current_lat', ordered_bins[0].get('latitude') if ordered_bins else 0)
        start_lng = vehicle.get('current_lng', ordered_bins[0].get('longitude') if ordered_bins else 0)

        waypoints = [{'lat': start_lat, 'lng': start_lng}]
        for bin_item in ordered_bins:
            waypoints.append({'lat': bin_item.get('latitude'), 'lng': bin_item.get('longitude')})
        waypoints.append({'lat': start_lat, 'lng': start_lng})
        return waypoints

    def _calculate_waypoint_distance(self, waypoints):
        """Calculate distance of ordered waypoints."""
        if not waypoints or len(waypoints) < 2:
            return 0

        total_distance = 0
        for index in range(len(waypoints) - 1):
            from_point = waypoints[index]
            to_point = waypoints[index + 1]
            total_distance += self._haversine_distance(
                from_point.get('lat', 0),
                from_point.get('lng', 0),
                to_point.get('lat', 0),
                to_point.get('lng', 0)
            )
        return total_distance
    
    def _haversine_distance(self, lat1, lng1, lat2, lng2):
        """Calculate distance between two points using Haversine formula"""
        R = 6371  # Earth radius in km
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c