"""Self-contained GHMC-style realistic data generator for prototype workflows."""
import random
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class GHMCDataGenerator:
    """Generate realistic GHMC-style fleet, bins, workers, and metrics."""

    ZONE_NAMES = [
        "Charminar",
        "Khairatabad",
        "Kukatpally",
        "Serilingampally",
        "LB Nagar",
        "Secunderabad"
    ]

    def __init__(self, config):
        self.config = config
        self.city_lat = config.CITY_CENTER_LAT
        self.city_lng = config.CITY_CENTER_LNG
        logger.info("GHMC Data Generator initialized")

    def generate_ghmc_fleet(self):
        """Generate realistic GHMC-style fleet composition (scaled prototype)."""
        vehicles = []
        fleet_mix = [
            ("Swachh Auto 3.3m3", 45, 3300, 18, 90),
            ("RCV", 20, 8000, 7, 80),
            ("Swachh Auto 1.5T", 15, 4500, 14, 88),
        ]

        index = 1
        for vehicle_type, count, capacity_liters, fuel_efficiency_kml, health_base in fleet_mix:
            for _ in range(count):
                vehicles.append({
                    'vehicle_id': f'VEH_{index:04d}',
                    'type': vehicle_type,
                    'capacity_liters': capacity_liters,
                    'fuel_efficiency_kml': round(random.uniform(max(4, fuel_efficiency_kml - 2), fuel_efficiency_kml + 2), 2),
                    'current_fuel_liters': round(random.uniform(15, 70), 2),
                    'pollution_level': round(random.uniform(35, 140), 2),
                    'status': 'available' if random.random() > 0.15 else random.choice(['maintenance', 'in_use']),
                    'current_lat': round(self.city_lat + random.uniform(-0.06, 0.06), 6),
                    'current_lng': round(self.city_lng + random.uniform(-0.06, 0.06), 6),
                    'last_maintenance': (datetime.now() - timedelta(days=random.randint(1, 90))).isoformat(),
                    'health_score': round(random.uniform(max(60, health_base - 15), 100), 2)
                })
                index += 1

        logger.info("Generated %s GHMC-style vehicles", len(vehicles))
        return vehicles

    def generate_ghmc_collection_zones(self):
        """Generate GHMC operational zones around the configured city center."""
        zones = []
        angle_step = 360 / len(self.ZONE_NAMES)
        for i, zone_name in enumerate(self.ZONE_NAMES):
            angle_rad = (i * angle_step) * 3.141592653589793 / 180
            zones.append({
                'zone_id': f'ZONE_{i + 1}',
                'name': zone_name,
                'population': random.randint(500000, 900000),
                'center_lat': round(self.city_lat + 0.03 * random.uniform(0.7, 1.3) * random.choice([1, -1]), 6),
                'center_lng': round(self.city_lng + 0.03 * random.uniform(0.7, 1.3) * random.choice([1, -1]), 6),
                'radius_km': self.config.ZONE_RADIUS_KM,
                'status': 'active'
            })
        logger.info("Generated %s GHMC-style zones", len(zones))
        return zones

    def generate_collection_bins(self, num_per_zone=80):
        """Generate bins distributed across GHMC zones."""
        zones = self.generate_ghmc_collection_zones()
        bins = []
        bin_counter = 1
        for zone in zones:
            for _ in range(num_per_zone):
                bins.append({
                    'bin_id': f'BIN_{bin_counter:05d}',
                    'latitude': round(zone['center_lat'] + random.uniform(-0.012, 0.012), 6),
                    'longitude': round(zone['center_lng'] + random.uniform(-0.012, 0.012), 6),
                    'capacity_liters': random.choice([120, 240, 360, 660]),
                    'fill_level': round(random.uniform(0.35, 1.0), 2),
                    'waste_type': random.choice(['organic', 'mixed', 'recyclable']),
                    'zone_id': zone['zone_id'],
                    'last_collected': (datetime.now() - timedelta(hours=random.randint(6, 72))).isoformat(),
                    'priority': 'high' if random.random() > 0.55 else 'medium'
                })
                bin_counter += 1

        logger.info("Generated %s GHMC-style bins", len(bins))
        return bins

    def generate_workers(self, num_workers=120):
        """Generate workers with role/capability attributes for assignment."""
        roles = ['driver', 'loader', 'collector', 'supervisor']
        workers = []
        for index in range(1, num_workers + 1):
            workers.append({
                'worker_id': f'WKR_{index:05d}',
                'name': f'GHMC_Worker_{index}',
                'age': random.randint(21, 62),
                'role': random.choices(roles, weights=[0.25, 0.35, 0.30, 0.10], k=1)[0],
                'strength_level': random.randint(3, 10),
                'experience_years': random.randint(0, 25),
                'availability': 'available' if random.random() > 0.1 else random.choice(['on_leave', 'unavailable']),
                'workload_hours': round(random.uniform(0, 7.5), 2),
                'productivity_score': round(random.uniform(65, 98), 2),
                'assigned_zone': f'ZONE_{random.randint(1, len(self.ZONE_NAMES))}'
            })
        logger.info("Generated %s GHMC-style workers", len(workers))
        return workers

    def get_collection_metrics(self):
        """Return realistic collection metrics for dashboard display."""
        return {
            'average_daily_collection': 370,
            'total_fleet_daily_capacity_tonnes': 412.5,
            'special_drive_stats': {
                'days': 13,
                'total_tonnes': 5200
            },
            'ewaste_stats': {
                'days': 2,
                'total_collected': 95,
                'vehicles_deployed': 120
            }
        }