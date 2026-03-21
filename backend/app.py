import sys
import os
from flask import Flask, render_template, jsonify, request
import logging

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import get_config
from backend.modules.data_generator import DataGenerator
from backend.modules.zone_manager import ZoneManager
from backend.modules.vehicle_selector import VehicleSelector
from backend.modules.worker_assigner import WorkerAssigner
from backend.modules.route_optimizer import RouteOptimizer
from backend.modules.real_world_data_generator import GHMCDataGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app(config=None):
    """Application factory"""
    app = Flask(__name__, template_folder='../frontend', static_folder='../frontend')
    
    # Get our custom config
    if config is None:
        config = get_config()
    
    # Add our config attributes to Flask app.config
    app.config.DEBUG = config.DEBUG
    app.config.TESTING = config.TESTING
    app.config.SECRET_KEY = config.SECRET_KEY
    app.config.GOOGLE_MAPS_API_KEY = config.GOOGLE_MAPS_API_KEY
    app.config.DATABASE_URL = config.DATABASE_URL
    app.config.FILL_LEVEL_THRESHOLD = config.FILL_LEVEL_THRESHOLD
    app.config.MIN_CLUSTER_SIZE = config.MIN_CLUSTER_SIZE
    app.config.MAX_CLUSTER_SIZE = config.MAX_CLUSTER_SIZE
    app.config.NUM_CLUSTERS = config.NUM_CLUSTERS
    app.config.CITY_CENTER_LAT = config.CITY_CENTER_LAT
    app.config.CITY_CENTER_LNG = config.CITY_CENTER_LNG
    app.config.ZONE_RADIUS_KM = config.ZONE_RADIUS_KM
    app.config.NUM_ZONES = config.NUM_ZONES
    app.config.FUEL_EFFICIENCY_THRESHOLD = config.FUEL_EFFICIENCY_THRESHOLD
    app.config.MAX_POLLUTION_LEVEL = config.MAX_POLLUTION_LEVEL
    app.config.MIN_AGE_FOR_HEAVY_WORK = config.MIN_AGE_FOR_HEAVY_WORK
    app.config.MAX_AGE_FOR_HEAVY_WORK = config.MAX_AGE_FOR_HEAVY_WORK
    
    # Initialize system modules (all in-memory, no database)
    data_gen = DataGenerator(app.config)
    zone_mgr = ZoneManager(app.config)
    vehicle_sel = VehicleSelector(app.config)
    worker_assign = WorkerAssigner(app.config)
    route_opt = RouteOptimizer(app.config)
    ghmc_data_gen = GHMCDataGenerator(app.config)
    
    logger.info("✅ Application initialized with all modules (No Database)")
    
    @app.route('/')
    def index():
        """Main dashboard"""
        return render_template('index.html')
    
    @app.route('/api/data/generate', methods=['POST'])
    def generate_data():
        """Generate simulated data"""
        try:
            num_bins = request.json.get('num_bins', 50)
            num_vehicles = request.json.get('num_vehicles', 5)
            num_workers = request.json.get('num_workers', 10)
            
            logger.info(f"Generating data: {num_bins} bins, {num_vehicles} vehicles, {num_workers} workers")
            
            bins_data = data_gen.generate_bins(num_bins)
            vehicles_data = data_gen.generate_vehicles(num_vehicles)
            workers_data = data_gen.generate_workers(num_workers)
            
            return jsonify({
                'status': 'success',
                'bins': bins_data,
                'vehicles': vehicles_data,
                'workers': workers_data
            })
        except Exception as e:
            logger.error(f"Error generating data: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500

    @app.route('/api/data/generate-ghmc', methods=['GET'])
    def generate_ghmc_data():
        """Generate realistic GHMC-style data for prototype demonstration."""
        try:
            zones = ghmc_data_gen.generate_ghmc_collection_zones()
            bins = ghmc_data_gen.generate_collection_bins(num_per_zone=80)
            vehicles = ghmc_data_gen.generate_ghmc_fleet()
            workers = ghmc_data_gen.generate_workers(num_workers=120)
            collection_metrics = ghmc_data_gen.get_collection_metrics()

            fleet_metrics = {
                'total_vehicles': len(vehicles),
                'total_zones': len(zones),
                'total_bins': len(bins),
                'collection_metrics': collection_metrics
            }

            logger.info(
                "GHMC data generated: %s bins, %s vehicles, %s workers, %s zones",
                len(bins), len(vehicles), len(workers), len(zones)
            )

            return jsonify({
                'status': 'success',
                'data_source': 'ghmc_simulated',
                'bins': bins,
                'vehicles': vehicles,
                'workers': workers,
                'zones': zones,
                'fleet_metrics': fleet_metrics
            })
        except Exception as e:
            logger.error(f"Error generating GHMC data: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/zones/analyze', methods=['POST'])
    def analyze_zones():
        """Analyze zones and prioritize bins"""
        try:
            zones = zone_mgr.divide_city()
            bins = request.json.get('bins', [])
            prioritized_bins = zone_mgr.prioritize_bins(bins)
            zoned_bins = zone_mgr.assign_bins_to_zones(bins)
            
            logger.info(f"Zone analysis complete: {len(prioritized_bins)} prioritized bins")
            
            return jsonify({
                'status': 'success',
                'zones': zones,
                'prioritized_bins': prioritized_bins,
                'zoned_bins': zoned_bins
            })
        except Exception as e:
            logger.error(f"Error analyzing zones: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/vehicles/select', methods=['POST'])
    def select_vehicles():
        """Select optimal vehicles for collection"""
        try:
            vehicles = request.json.get('vehicles', [])
            bins = request.json.get('bins', [])
            
            selected = vehicle_sel.select_suitable_vehicles(vehicles, bins)
            
            logger.info(f"Vehicle selection complete: {len(selected)} suitable vehicles")
            
            return jsonify({
                'status': 'success',
                'selected_vehicles': selected
            })
        except Exception as e:
            logger.error(f"Error selecting vehicles: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/workers/assign', methods=['POST'])
    def assign_workers():
        """Assign workers to collection tasks"""
        try:
            workers = request.json.get('workers', [])
            tasks = request.json.get('tasks', [])
            
            # Create tasks if not provided
            if not tasks:
                tasks = [
                    {'task_id': f'TASK_{i}', 'zone_id': f'ZONE_{i+1}', 'bins_count': 5}
                    for i in range(min(3, len(workers)))
                ]
            
            assignments = worker_assign.assign_workers_to_tasks(workers, tasks)
            
            logger.info(f"Worker assignment complete: {len(assignments)} assignments")
            
            return jsonify({
                'status': 'success',
                'assignments': assignments
            })
        except Exception as e:
            logger.error(f"Error assigning workers: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/routes/optimize', methods=['POST'])
    def optimize_routes():
        """Run optimization flow: prioritize bins, choose vehicles, assign workers, optimize and map routes."""
        try:
            bins = request.json.get('bins', [])
            vehicles = request.json.get('vehicles', [])

            workers = request.json.get('workers', [])

            prioritized_bins = zone_mgr.prioritize_bins(bins)
            bins_for_routing = prioritized_bins if prioritized_bins else bins

            selected_vehicles = vehicle_sel.select_suitable_vehicles(vehicles, bins_for_routing)
            vehicles_for_routing = selected_vehicles if selected_vehicles else [
                vehicle for vehicle in vehicles if vehicle.get('status') == 'available'
            ]

            if not vehicles_for_routing:
                vehicles_for_routing = vehicles

            routes = route_opt.optimize_routes(bins_for_routing, vehicles_for_routing)

            tasks = [
                {
                    'task_id': f"TASK_{index + 1}",
                    'zone_id': f"ZONE_{((index % app.config.NUM_ZONES) + 1)}",
                    'bins_count': route.get('bins_count', 0)
                }
                for index, route in enumerate(routes)
            ]
            assignments = worker_assign.assign_workers_to_tasks(workers, tasks) if workers else []
            logger.info(
                "Route workflow complete: %s routes, %s prioritized bins, %s selected vehicles, %s assignments",
                len(routes), len(prioritized_bins), len(selected_vehicles), len(assignments)
            )
            
            return jsonify({
                'status': 'success',
                'prioritized_bins_count': len(prioritized_bins),
                'routes': routes,
                'selected_vehicles': selected_vehicles,
                'assignments': assignments
            })
        except Exception as e:
            logger.error(f"Error optimizing routes: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500

    @app.route('/api/workflow/run', methods=['POST'])
    def run_full_workflow():
        """Execute full decision-support workflow in a single API call."""
        try:
            payload = request.get_json(silent=True) or {}
            use_ghmc_data = payload.get('use_ghmc_data', False)

            if use_ghmc_data:
                bins = ghmc_data_gen.generate_collection_bins(num_per_zone=80)
                vehicles = ghmc_data_gen.generate_ghmc_fleet()
                workers = ghmc_data_gen.generate_workers(num_workers=120)
            else:
                bins = payload.get('bins') or data_gen.generate_bins(payload.get('num_bins', 50))
                vehicles = payload.get('vehicles') or data_gen.generate_vehicles(payload.get('num_vehicles', 10))
                workers = payload.get('workers') or data_gen.generate_workers(payload.get('num_workers', 20))

            zones = zone_mgr.divide_city()
            prioritized_bins = zone_mgr.prioritize_bins(bins)
            bins_for_routing = prioritized_bins if prioritized_bins else bins
            selected_vehicles = vehicle_sel.select_suitable_vehicles(vehicles, bins_for_routing)
            vehicles_for_routing = selected_vehicles if selected_vehicles else vehicles
            routes = route_opt.optimize_routes(bins_for_routing, vehicles_for_routing)

            tasks = [
                {
                    'task_id': f"TASK_{index + 1}",
                    'zone_id': f"ZONE_{((index % app.config.NUM_ZONES) + 1)}",
                    'bins_count': route.get('bins_count', 0)
                }
                for index, route in enumerate(routes)
            ]
            assignments = worker_assign.assign_workers_to_tasks(workers, tasks)
            metrics = {
                'total_distance': sum(route.get('distance_km', 0) for route in routes),
                'total_fuel_consumed': sum(route.get('fuel_consumed_liters', 0) for route in routes),
                'total_emissions': sum(route.get('emissions_kg_co2', 0) for route in routes),
                'average_workload': sum(worker.get('workload_hours', 0) for worker in workers) / len(workers) if workers else 0,
                'vehicle_count': len(vehicles),
                'worker_count': len(workers),
                'route_count': len(routes)
            }

            return jsonify({
                'status': 'success',
                'data_source': 'ghmc_simulated' if use_ghmc_data else 'custom',
                'bins': bins,
                'vehicles': vehicles,
                'workers': workers,
                'zones': zones,
                'prioritized_bins': prioritized_bins,
                'selected_vehicles': selected_vehicles,
                'assignments': assignments,
                'routes': routes,
                'metrics': metrics
            })
        except Exception as e:
            logger.error(f"Error running full workflow: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/analytics/performance', methods=['POST'])
    def get_performance_metrics():
        """Calculate system performance metrics"""
        try:
            routes = request.json.get('routes', [])
            vehicles = request.json.get('vehicles', [])
            workers = request.json.get('workers', [])
            
            metrics = {
                'total_distance': sum(r.get('distance_km', 0) for r in routes),
                'total_fuel_consumed': sum(r.get('fuel_consumed_liters', 0) for r in routes),
                'total_emissions': sum(r.get('emissions_kg_co2', 0) for r in routes),
                'average_workload': sum(w.get('workload_hours', 0) for w in workers) / len(workers) if workers else 0,
                'vehicle_count': len(vehicles),
                'worker_count': len(workers),
                'route_count': len(routes)
            }
            
            logger.info(f"Performance metrics calculated: {metrics}")
            
            return jsonify({
                'status': 'success',
                'metrics': metrics
            })
        except Exception as e:
            logger.error(f"Error calculating metrics: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({
            'status': 'healthy',
            'message': 'Smart City Waste Collection System is running (No Database)'
        })
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'status': 'error', 'message': 'Not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {str(error)}")
        return jsonify({'status': 'error', 'message': 'Internal server error'}), 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    logger.info("Starting Flask application on http://localhost:5000")
    app.run(debug=True, port=5000, host='0.0.0.0')