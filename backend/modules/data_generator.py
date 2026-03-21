import random
import pandas as pd
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class DataGenerator:
    """Generate simulated data for bins, vehicles, and workers"""
    
    def __init__(self, config):
        self.config = config
        self.city_lat = config.CITY_CENTER_LAT
        self.city_lng = config.CITY_CENTER_LNG
        self.zone_radius = config.ZONE_RADIUS_KM
        logger.info("DataGenerator initialized")
    
    def generate_bins(self, num_bins=50):
        """Generate simulated bin data"""
        bins = []
        waste_types = ['organic', 'recyclable', 'mixed', 'hazardous']
        
        for i in range(num_bins):
            bin_data = {
                'bin_id': f'BIN_{i+1:04d}',
                'latitude': round(self.city_lat + random.uniform(-0.05, 0.05), 6),
                'longitude': round(self.city_lng + random.uniform(-0.05, 0.05), 6),
                'capacity_liters': random.choice([120, 240, 360]),
                'fill_level': round(random.uniform(0.2, 1.0), 2),
                'waste_type': random.choice(waste_types),
                'zone_id': f'ZONE_{random.randint(1, self.config.NUM_ZONES)}',
                'last_collected': (datetime.now() - timedelta(days=random.randint(1, 14))).isoformat(),
                'priority': 'high' if random.uniform(0, 1) > 0.7 else 'medium'
            }
            bins.append(bin_data)
        
        logger.info(f"Generated {num_bins} bins")
        return bins
    
    def generate_vehicles(self, num_vehicles=5):
        """Generate simulated vehicle data"""
        vehicles = []
        vehicle_types = ['Compact Truck', 'Medium Truck', 'Large Truck', 'Eco Vehicle']
        
        for i in range(num_vehicles):
            vehicle_data = {
                'vehicle_id': f'VEH_{i+1:03d}',
                'type': random.choice(vehicle_types),
                'capacity_liters': random.choice([2000, 5000, 8000, 10000]),
                'fuel_efficiency_kml': round(random.uniform(4, 8), 2),
                'current_fuel_liters': round(random.uniform(10, 50), 2),
                'pollution_level': round(random.uniform(50, 200), 2),
                'status': random.choice(['available', 'maintenance', 'in_use']),
                'current_lat': round(self.city_lat + random.uniform(-0.02, 0.02), 6),
                'current_lng': round(self.city_lng + random.uniform(-0.02, 0.02), 6),
                'last_maintenance': (datetime.now() - timedelta(days=random.randint(1, 90))).isoformat(),
                'health_score': round(random.uniform(60, 100), 2)
            }
            vehicles.append(vehicle_data)
        
        logger.info(f"Generated {num_vehicles} vehicles")
        return vehicles
    
    def generate_workers(self, num_workers=10):
        """Generate simulated worker data"""
        workers = []
        roles = ['driver', 'loader', 'supervisor', 'collector']
        
        for i in range(num_workers):
            worker_data = {
                'worker_id': f'WKR_{i+1:04d}',
                'name': f'Worker_{i+1}',
                'age': random.randint(22, 65),
                'role': random.choice(roles),
                'strength_level': random.randint(1, 10),
                'experience_years': random.randint(0, 30),
                'availability': random.choice(['available', 'unavailable', 'on_leave']),
                'workload_hours': round(random.uniform(0, 8), 2),
                'productivity_score': round(random.uniform(60, 100), 2),
                'assigned_zone': f'ZONE_{random.randint(1, self.config.NUM_ZONES)}'
            }
            workers.append(worker_data)
        
        logger.info(f"Generated {num_workers} workers")
        return workers
    
    def save_to_csv(self, data, filename):
        """Save generated data to CSV"""
        try:
            df = pd.DataFrame(data)
            df.to_csv(filename, index=False)
            logger.info(f"Data saved to {filename}")
            return filename
        except Exception as e:
            logger.error(f"Error saving to CSV: {str(e)}")
            raise