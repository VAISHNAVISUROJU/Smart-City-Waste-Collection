import unittest
from backend.modules.data_generator import DataGenerator
from backend.modules.zone_manager import ZoneManager
from backend.modules.vehicle_selector import VehicleSelector
from backend.modules.worker_assigner import WorkerAssigner
from backend.modules.route_optimizer import RouteOptimizer

class MockConfig:
    CITY_CENTER_LAT = 40.7128
    CITY_CENTER_LNG = -74.0060
    NUM_ZONES = 6
    ZONE_RADIUS_KM = 5
    FILL_LEVEL_THRESHOLD = 0.8
    NUM_CLUSTERS = 5
    FUEL_EFFICIENCY_THRESHOLD = 5.0
    MAX_POLLUTION_LEVEL = 150
    MIN_AGE_FOR_HEAVY_WORK = 25
    MAX_AGE_FOR_HEAVY_WORK = 60

class TestDataGenerator(unittest.TestCase):
    def setUp(self):
        self.config = MockConfig()
        self.gen = DataGenerator(self.config)
    
    def test_generate_bins(self):
        bins = self.gen.generate_bins(10)
        self.assertEqual(len(bins), 10)
        self.assertTrue(all('bin_id' in b for b in bins))
    
    def test_generate_vehicles(self):
        vehicles = self.gen.generate_vehicles(5)
        self.assertEqual(len(vehicles), 5)
        self.assertTrue(all('vehicle_id' in v for v in vehicles))
    
    def test_generate_workers(self):
        workers = self.gen.generate_workers(10)
        self.assertEqual(len(workers), 10)
        self.assertTrue(all('worker_id' in w for w in workers))

class TestZoneManager(unittest.TestCase):
    def setUp(self):
        self.config = MockConfig()
        self.mgr = ZoneManager(self.config)
    
    def test_divide_city(self):
        zones = self.mgr.divide_city()
        self.assertEqual(len(zones), 6)

class TestVehicleSelector(unittest.TestCase):
    def setUp(self):
        self.config = MockConfig()
        self.selector = VehicleSelector(self.config)

class TestWorkerAssigner(unittest.TestCase):
    def setUp(self):
        self.config = MockConfig()
        self.assigner = WorkerAssigner(self.config)

class TestRouteOptimizer(unittest.TestCase):
    def setUp(self):
        self.config = MockConfig()
        self.optimizer = RouteOptimizer(self.config)

if __name__ == '__main__':
    unittest.main()