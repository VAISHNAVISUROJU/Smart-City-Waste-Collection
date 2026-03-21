"""Self-contained GHMC-style realistic data generator for prototype workflows."""
import random
import os
from datetime import datetime, timedelta
import logging
import pandas as pd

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
        self.dataset_url = getattr(config, 'GHMC_BINS_DATASET_URL', '')
        self.cache_file = getattr(config, 'GHMC_BINS_CACHE_FILE', 'cache/ghmc_bins_cache.csv')
        self.zone_pollution_map = {
            'ZONE_1': 92.0,
            'ZONE_2': 105.0,
            'ZONE_3': 117.0,
            'ZONE_4': 129.0,
            'ZONE_5': 141.0,
            'ZONE_6': 148.0
        }
        logger.info("GHMC Data Generator initialized")

    def generate_ghmc_fleet(self, fixed_by_zone=False):
        """Generate realistic GHMC-style fleet composition (scaled prototype)."""
        if fixed_by_zone:
            return self._generate_fixed_ghmc_fleet()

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

    def _generate_fixed_ghmc_fleet(self):
        """Generate deterministic GHMC fleet with fixed zone-wise pollution values."""
        vehicles = []
        fleet_mix = [
            ("Swachh Auto 3.3m3", 24, 3300, 18, 90),
            ("RCV", 12, 8000, 7, 82),
            ("Swachh Auto 1.5T", 12, 4500, 14, 88),
        ]

        zones = list(self.zone_pollution_map.keys())
        index = 1
        for vehicle_type, count, capacity_liters, fuel_efficiency_kml, health_score in fleet_mix:
            for _ in range(count):
                zone_id = zones[(index - 1) % len(zones)]
                zone_number = int(zone_id.split('_')[1])
                vehicles.append({
                    'vehicle_id': f'VEH_{index:04d}',
                    'type': vehicle_type,
                    'capacity_liters': capacity_liters,
                    'fuel_efficiency_kml': float(fuel_efficiency_kml),
                    'current_fuel_liters': 50.0,
                    'pollution_level': self.zone_pollution_map[zone_id],
                    'status': 'available',
                    'current_lat': round(self.city_lat + ((zone_number - 3.5) * 0.005), 6),
                    'current_lng': round(self.city_lng + ((zone_number - 3.5) * 0.005), 6),
                    'assigned_zone': zone_id,
                    'last_maintenance': (datetime.now() - timedelta(days=zone_number * 4)).isoformat(),
                    'health_score': float(health_score),
                    'pollution_profile': 'fixed_zone_based'
                })
                index += 1

        logger.info("Generated %s fixed GHMC vehicles with zone-wise pollution values", len(vehicles))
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

    def generate_collection_bins(self, num_per_zone=80, use_public_dataset=True):
        """Generate bins distributed across GHMC zones or load from GHMC public dataset."""
        if use_public_dataset:
            dataset_bins = self.load_bins_from_public_dataset()
            if dataset_bins:
                logger.info("Using GHMC public dataset bins: %s records", len(dataset_bins))
                return dataset_bins

            cached_bins = self._load_cached_bins()
            if cached_bins:
                logger.info("Using cached GHMC dataset bins: %s records", len(cached_bins))
                return cached_bins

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

    def load_bins_from_public_dataset(self):
        """Load GHMC bins from internet CSV/Excel dataset and normalize for workflow."""
        if not self.dataset_url:
            logger.warning("GHMC_BINS_DATASET_URL not configured; skipping internet dataset load")
            return []

        try:
            if self.dataset_url.lower().endswith(('.xlsx', '.xls')):
                dataframe = pd.read_excel(self.dataset_url)
            else:
                dataframe = pd.read_csv(self.dataset_url)

            normalized_bins = self._normalize_dataset_bins(dataframe)
            if normalized_bins:
                self._cache_bins(normalized_bins)
            return normalized_bins
        except Exception as exc:
            logger.warning("Unable to load GHMC public dataset from URL: %s", exc)
            return []

    def _normalize_dataset_bins(self, dataframe):
        """Normalize external dataset columns into internal bin schema."""
        if dataframe is None or dataframe.empty:
            return []

        column_map = {col.lower().strip(): col for col in dataframe.columns}

        def find_column(candidates):
            for candidate in candidates:
                if candidate in column_map:
                    return column_map[candidate]
            return None

        lat_col = find_column(['latitude', 'lat', 'y'])
        lng_col = find_column(['longitude', 'lng', 'lon', 'x'])
        bin_id_col = find_column(['bin_id', 'binid', 'id', 'asset_id'])
        fill_col = find_column(['fill_level', 'fill', 'fill_percentage', 'fill_percent'])
        zone_col = find_column(['zone_id', 'zone', 'circle', 'ward'])
        capacity_col = find_column(['capacity_liters', 'capacity', 'bin_capacity'])
        waste_col = find_column(['waste_type', 'waste', 'type'])

        if not lat_col or not lng_col:
            logger.warning("Dataset missing latitude/longitude columns; cannot normalize")
            return []

        normalized = []
        for index, row in dataframe.iterrows():
            try:
                latitude = float(row[lat_col])
                longitude = float(row[lng_col])
            except Exception:
                continue

            raw_fill = row[fill_col] if fill_col and pd.notna(row[fill_col]) else 0.75
            fill_level = float(raw_fill)
            if fill_level > 1:
                fill_level = min(fill_level / 100, 1.0)

            raw_zone = str(row[zone_col]).strip() if zone_col and pd.notna(row[zone_col]) else ''
            if raw_zone.upper().startswith('ZONE_'):
                zone_id = raw_zone.upper()
            elif raw_zone.isdigit():
                zone_id = f"ZONE_{raw_zone}"
            else:
                zone_id = f"ZONE_{(index % len(self.ZONE_NAMES)) + 1}"

            bin_id = str(row[bin_id_col]).strip() if bin_id_col and pd.notna(row[bin_id_col]) else f'BIN_DATA_{index+1:05d}'
            capacity = int(row[capacity_col]) if capacity_col and pd.notna(row[capacity_col]) else 240
            waste_type = str(row[waste_col]).strip().lower() if waste_col and pd.notna(row[waste_col]) else 'mixed'

            normalized.append({
                'bin_id': bin_id,
                'latitude': round(latitude, 6),
                'longitude': round(longitude, 6),
                'capacity_liters': capacity,
                'fill_level': round(max(0, min(fill_level, 1)), 2),
                'waste_type': waste_type,
                'zone_id': zone_id,
                'last_collected': datetime.now().isoformat(),
                'priority': 'high' if fill_level >= 0.8 else 'medium',
                'source': 'ghmc_public_dataset'
            })

        return normalized

    def _cache_bins(self, bins):
        """Persist normalized dataset bins to local cache file."""
        try:
            cache_dir = os.path.dirname(self.cache_file)
            if cache_dir:
                os.makedirs(cache_dir, exist_ok=True)
            pd.DataFrame(bins).to_csv(self.cache_file, index=False)
        except Exception as exc:
            logger.warning("Failed to cache GHMC bins dataset: %s", exc)

    def _load_cached_bins(self):
        """Load normalized bins from local cache file if available."""
        try:
            if not os.path.exists(self.cache_file):
                return []
            cached_df = pd.read_csv(self.cache_file)
            return self._normalize_dataset_bins(cached_df)
        except Exception as exc:
            logger.warning("Failed to load cached GHMC bins dataset: %s", exc)
            return []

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