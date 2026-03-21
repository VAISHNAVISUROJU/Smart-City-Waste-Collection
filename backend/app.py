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
from backend.modules.maps_integration import MapsIntegration
from backend.modules.hyderabad_zone_data import HyderabadZoneDataManager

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

    runtime_config = config() if isinstance(config, type) else config
    
    # Add our config attributes to Flask app.config
    config_attrs = [
        "DEBUG",
        "TESTING",
        "SECRET_KEY",
        "GOOGLE_MAPS_API_KEY",
        "DATABASE_URL",
        "FILL_LEVEL_THRESHOLD",
        "MIN_CLUSTER_SIZE",
        "MAX_CLUSTER_SIZE",
        "NUM_CLUSTERS",
        "CITY_CENTER_LAT",
        "CITY_CENTER_LNG",
        "ZONE_RADIUS_KM",
        "NUM_ZONES",
        "FUEL_EFFICIENCY_THRESHOLD",
        "MAX_POLLUTION_LEVEL",
        "MIN_AGE_FOR_HEAVY_WORK",
        "MAX_AGE_FOR_HEAVY_WORK",
    ]
    for attr in config_attrs:
        app.config[attr] = getattr(runtime_config, attr, None)
    
    # Set default for NUM_ZONES if not found in config
    if app.config.get('NUM_ZONES') is None:
        app.config['NUM_ZONES'] = 5
        setattr(runtime_config, 'NUM_ZONES', 5)
    
    # Initialize system modules (all in-memory, no database)
    data_gen = DataGenerator(runtime_config)
    zone_mgr = ZoneManager(runtime_config)
    vehicle_sel = VehicleSelector(runtime_config)
    worker_assign = WorkerAssigner(runtime_config)
    route_opt = RouteOptimizer(runtime_config)
    ghmc_data_gen = GHMCDataGenerator(runtime_config)
    maps_integration = MapsIntegration(runtime_config)
    hyderabad_zone_data = HyderabadZoneDataManager(runtime_config)
    
    logger.info("✅ Application initialized with all modules (No Database)")
    
    @app.route('/')
    def index():
        """Zone selection landing page"""
        return render_template('index.html')

    @app.route('/zone/<int:zone_id>')
    @app.route('/zone-<int:zone_id>')
    def zone_page(zone_id):
        """Dedicated zone page for editing and optimization review."""
        if zone_id < 1 or zone_id > hyderabad_zone_data.get_zone_total():
            return render_template('index.html'), 404
        return render_template('zone.html', zone_id=zone_id)

    @app.route('/api/zones/hyderabad', methods=['GET'])
    def list_hyderabad_zones():
        """Return fixed Hyderabad zone and circle summary for admin selection."""
        zones = hyderabad_zone_data.list_zones()
        return jsonify({
            'status': 'success',
            'zones': zones,
            'city_zone_total': hyderabad_zone_data.get_zone_total(),
            'city_circle_total': hyderabad_zone_data.get_circle_total(),
            'city_fleet_total': sum(zone.get('vehicles_count', 0) for zone in zones),
            'city_dumper_bins_total': sum(zone.get('bins_count', 0) for zone in zones),
            'fleet_summary': hyderabad_zone_data.get_fleet_summary()
        })

    @app.route('/api/zones/<int:zone_id>/data', methods=['GET'])
    def get_zone_data(zone_id):
        """Return complete editable zone data for one zone page."""
        zone = hyderabad_zone_data.get_zone(zone_id)
        if not zone:
            return jsonify({'status': 'error', 'message': 'Invalid zone id'}), 404

        return jsonify({
            'status': 'success',
            'zone': zone
        })

    @app.route('/api/zones/<int:zone_id>/simulate-bins', methods=['POST'])
    def simulate_zone_bins(zone_id):
        """Simulate bin quantities for a zone (no manual bin entry)."""
        zone = hyderabad_zone_data.simulate_zone_bins(zone_id)
        if not zone:
            return jsonify({'status': 'error', 'message': 'Invalid zone id'}), 404

        return jsonify({
            'status': 'success',
            'zone': zone
        })

    @app.route('/api/zones/<int:zone_id>/optimize', methods=['POST'])
    def optimize_single_zone(zone_id):
        """Run route optimization for one zone using simulated bin data."""
        payload = request.get_json(silent=True) or {}
        force_simulate = payload.get('simulate_bins', True)
        if force_simulate:
            simulated_zone = hyderabad_zone_data.simulate_zone_bins(zone_id)
            if not simulated_zone:
                return jsonify({'status': 'error', 'message': 'Invalid zone id'}), 404

        zone_payload = hyderabad_zone_data.get_optimizer_payload(zone_id)
        if not zone_payload:
            return jsonify({'status': 'error', 'message': 'Invalid zone id'}), 404

        bins = zone_payload['bins']
        vehicles = zone_payload['vehicles']
        transfer_stations = hyderabad_zone_data.get_transfer_stations(zone_id)
        dumping_yard = hyderabad_zone_data.get_dumping_yard()

        pollution_limit = app.config.get('MAX_POLLUTION_LEVEL', 150)
        eligible_vehicles = [
            vehicle for vehicle in vehicles
            if vehicle.get('pollution_level', pollution_limit + 1) <= pollution_limit
        ]

        def normalize_type(vehicle_type):
            return str(vehicle_type or '').strip().lower()

        secondary_keywords = ('swachh', 'small tipper', '6 ton tipper', 'dumper placer')
        tertiary_keywords = ('10 ton tipper', '25 ton tipper')

        secondary_vehicles = [
            vehicle for vehicle in eligible_vehicles
            if any(keyword in normalize_type(vehicle.get('type')) for keyword in secondary_keywords)
        ]
        tertiary_vehicles = [
            vehicle for vehicle in eligible_vehicles
            if any(keyword in normalize_type(vehicle.get('type')) for keyword in tertiary_keywords)
        ]

        # Fallbacks keep optimizer operational even if one category is absent in current zone fleet.
        if not secondary_vehicles:
            secondary_vehicles = eligible_vehicles[:]
        if not tertiary_vehicles:
            tertiary_vehicles = eligible_vehicles[:]

        if not eligible_vehicles:
            eligible_vehicles = sorted(vehicles, key=lambda vehicle: vehicle.get('pollution_level', 999))[:1]
            secondary_vehicles = eligible_vehicles[:]
            tertiary_vehicles = eligible_vehicles[:]

        bins_for_routing = [
            bin_item for bin_item in bins
            if bin_item.get('fill_level', 0) >= app.config.get('FILL_LEVEL_THRESHOLD', 0.8)
        ]
        if not bins_for_routing:
            bins_for_routing = bins

        if bins:
            fallback_lat = sum(bin_item.get('latitude', 0) for bin_item in bins) / len(bins)
            fallback_lng = sum(bin_item.get('longitude', 0) for bin_item in bins) / len(bins)
        else:
            fallback_lat = 0
            fallback_lng = 0

        bin_lookup = {bin_item.get('bin_id'): bin_item for bin_item in bins}
        circle_bins_map = {}
        for bin_item in bins:
            circle_name = bin_item.get('circle_name') or 'Unknown Circle'
            if circle_name not in circle_bins_map:
                circle_bins_map[circle_name] = []
            circle_bins_map[circle_name].append(bin_item)

        circle_centers = {}
        for circle_name, circle_bins in circle_bins_map.items():
            if not circle_bins:
                continue
            center_lat = sum(item.get('latitude', 0) for item in circle_bins) / len(circle_bins)
            center_lng = sum(item.get('longitude', 0) for item in circle_bins) / len(circle_bins)
            circle_centers[circle_name] = {
                'lat': round(center_lat, 6),
                'lng': round(center_lng, 6),
            }

        def nearest_station(latitude, longitude, stations, circle_name=None):
            if not stations:
                return None

            matching_stations = [
                station for station in stations
                if (station.get('circle_name') or '').strip().lower() == (circle_name or '').strip().lower()
            ] if circle_name else []

            station_pool = matching_stations if matching_stations else stations
            return min(
                station_pool,
                key=lambda station: route_opt._haversine_distance(
                    latitude,
                    longitude,
                    station.get('latitude', 0),
                    station.get('longitude', 0),
                ),
            )

        secondary_target_routes = min(len(secondary_vehicles), len(bins_for_routing)) if bins_for_routing else 1
        secondary_routes = route_opt.optimize_routes(
            bins_for_routing,
            secondary_vehicles,
            target_routes=secondary_target_routes,
        )
        secondary_vehicle_lookup = {vehicle.get('vehicle_id'): vehicle for vehicle in secondary_vehicles}

        transfer_loads = {}
        for route in secondary_routes:
            route_bins = route.get('bins', [])
            total_load = sum(bin_lookup.get(bin_id, {}).get('capacity_liters', 0) * bin_lookup.get(bin_id, {}).get('fill_level', 0) for bin_id in route_bins)
            route_circle = ''
            if route_bins:
                route_circle = (bin_lookup.get(route_bins[0], {}) or {}).get('circle_name', '')

            last_bin = bin_lookup.get(route_bins[-1], {}) if route_bins else {}
            ref_lat = last_bin.get('latitude', route.get('waypoints', [{}])[-1].get('lat', 0))
            ref_lng = last_bin.get('longitude', route.get('waypoints', [{}])[-1].get('lng', 0))

            station = nearest_station(ref_lat, ref_lng, transfer_stations, circle_name=route_circle)
            station_id = station.get('station_id') if station else 'TS_UNASSIGNED'

            route['route_id'] = f"SEC_{route.get('route_id')}"
            route['route_phase'] = 'secondary'
            route['collection_mode'] = 'bin_to_transfer_station'
            route['circle_name'] = route_circle
            route['circle_center'] = circle_centers.get(route_circle, {'lat': ref_lat, 'lng': ref_lng})
            route['transfer_station_id'] = station_id
            route['transfer_station_name'] = station.get('name') if station else 'Unassigned Transfer Station'
            route['transfer_station_circle'] = station.get('circle_name') if station else ''
            route['transfer_load_kg'] = round(total_load, 2)

            # Re-anchor secondary route to circle center -> routed bins -> transfer station.
            circle_center_point = route.get('circle_center') or {'lat': ref_lat, 'lng': ref_lng}
            station_point = {
                'lat': station.get('latitude') if station else ref_lat,
                'lng': station.get('longitude') if station else ref_lng,
            }
            bin_points = [
                {'lat': bin_lookup.get(bin_id, {}).get('latitude'), 'lng': bin_lookup.get(bin_id, {}).get('longitude')}
                for bin_id in route_bins
                if bin_lookup.get(bin_id)
            ]

            route['waypoints'] = [circle_center_point] + bin_points + [station_point]
            updated_distance = route_opt._calculate_waypoint_distance(route['waypoints'])
            route['distance_km'] = round(updated_distance, 2)

            secondary_vehicle = secondary_vehicle_lookup.get(route.get('vehicle_id'))
            fuel_efficiency = secondary_vehicle.get('fuel_efficiency_kml', 5) if secondary_vehicle else 5
            fuel_consumed = updated_distance / fuel_efficiency if fuel_efficiency > 0 else 0
            route['fuel_consumed_liters'] = round(fuel_consumed, 2)
            route['emissions_kg_co2'] = round(fuel_consumed * 2.31, 2)

            if station:
                transfer_loads.setdefault(station_id, {
                    'station': station,
                    'load_kg': 0.0,
                })
                transfer_loads[station_id]['load_kg'] += total_load

        circle_loads = {}
        for route in secondary_routes:
            circle_name = route.get('circle_name') or 'Unknown Circle'
            station_circle = route.get('transfer_station_circle') or circle_name
            station_id = route.get('transfer_station_id')
            station_details = transfer_loads.get(station_id, {}).get('station') if station_id else None

            if circle_name not in circle_loads:
                circle_loads[circle_name] = {
                    'circle_name': station_circle,
                    'load_kg': 0.0,
                    'latitude': station_details.get('latitude') if station_details else None,
                    'longitude': station_details.get('longitude') if station_details else None,
                }

            circle_loads[circle_name]['load_kg'] += route.get('transfer_load_kg', 0)

            if station_details:
                circle_loads[circle_name]['latitude'] = station_details.get('latitude', circle_loads[circle_name]['latitude'])
                circle_loads[circle_name]['longitude'] = station_details.get('longitude', circle_loads[circle_name]['longitude'])

        tertiary_bins = []
        for index, payload in enumerate(circle_loads.values(), start=1):
            load_kg = max(payload['load_kg'], 1.0)
            tertiary_bins.append({
                'bin_id': f'CIRCLE_LOAD_{index:03d}',
                'latitude': payload.get('latitude') or fallback_lat,
                'longitude': payload.get('longitude') or fallback_lng,
                'capacity_liters': load_kg,
                'fill_level': 1.0,
                'waste_type': 'circle_transfer_load',
                'circle_name': payload.get('circle_name'),
                'zone_id': f"ZONE_{zone_id}",
                'priority': 'high',
            })

        tertiary_target_routes = min(len(tertiary_vehicles), len(tertiary_bins)) if tertiary_bins else 0
        tertiary_routes = route_opt.optimize_routes(
            tertiary_bins,
            tertiary_vehicles,
            target_routes=tertiary_target_routes,
        ) if tertiary_target_routes else []
        tertiary_vehicle_lookup = {vehicle.get('vehicle_id'): vehicle for vehicle in tertiary_vehicles}

        circle_lookup = {bin_item['bin_id']: bin_item.get('circle_name') for bin_item in tertiary_bins}

        for route in tertiary_routes:
            route['route_id'] = f"TER_{route.get('route_id')}"
            route['route_phase'] = 'tertiary'
            route['collection_mode'] = 'circle_to_dumping_yard'
            route['dumping_yard_name'] = dumping_yard.get('name')
            route['dumping_yard_location'] = {
                'lat': dumping_yard.get('latitude'),
                'lng': dumping_yard.get('longitude'),
            }
            origin_circles = [
                circle_lookup.get(bin_id)
                for bin_id in route.get('bins', [])
                if circle_lookup.get(bin_id)
            ]
            route['source_circles'] = origin_circles

            source_circle_centers = [
                {'circle_name': circle_name, **circle_centers[circle_name]}
                for circle_name in origin_circles
                if circle_name in circle_centers
            ]
            route['source_circle_centers'] = source_circle_centers

            route_waypoints = route.get('waypoints', [])
            dumping_point = {
                'lat': dumping_yard.get('latitude'),
                'lng': dumping_yard.get('longitude'),
            }

            if route_waypoints:
                if source_circle_centers:
                    center_lat = sum(item.get('lat', 0) for item in source_circle_centers) / len(source_circle_centers)
                    center_lng = sum(item.get('lng', 0) for item in source_circle_centers) / len(source_circle_centers)
                    route['route_center'] = {'lat': round(center_lat, 6), 'lng': round(center_lng, 6)}
                elif origin_circles and origin_circles[0] in circle_centers:
                    route['route_center'] = circle_centers[origin_circles[0]]
                else:
                    route['route_center'] = {'lat': route_waypoints[0].get('lat', 0), 'lng': route_waypoints[0].get('lng', 0)}

                base_points = route_waypoints[1:-1] if len(route_waypoints) > 2 else []
                route['waypoints'] = [route['route_center']] + base_points + [dumping_point]
                updated_distance = route_opt._calculate_waypoint_distance(route['waypoints'])
                route['distance_km'] = round(updated_distance, 2)

                selected_vehicle = tertiary_vehicle_lookup.get(route.get('vehicle_id'))
                fuel_efficiency = selected_vehicle.get('fuel_efficiency_kml', 5) if selected_vehicle else 5

                fuel_consumed = updated_distance / fuel_efficiency if fuel_efficiency > 0 else 0
                route['fuel_consumed_liters'] = round(fuel_consumed, 2)
                route['emissions_kg_co2'] = round(fuel_consumed * 2.31, 2)

        routes = secondary_routes + tertiary_routes
        map_data = maps_integration.generate_map_visualization(routes)

        secondary_collected_kg = sum(route.get('transfer_load_kg', 0) for route in secondary_routes)

        zone = hyderabad_zone_data.get_zone(zone_id)

        return jsonify({
            'status': 'success',
            'zone': zone,
            'routed_bins_count': len(bins_for_routing),
            'routes': routes,
            'map_data': map_data,
            'transfer_stations_count_zone': len(transfer_stations),
            'transfer_stations_count_city': len(hyderabad_zone_data.get_transfer_stations()),
            'daily_target_mt': 4500,
            'secondary_collected_mt': round(secondary_collected_kg / 1000, 2),
            'tertiary_destination': dumping_yard,
        })
    
    @app.route('/api/data/generate', methods=['POST'])
    def generate_data():
        """Generate simulated data"""
        try:
            data = request.get_json(silent=True) or {}
            num_bins = data.get('num_bins', 50)
            num_vehicles = data.get('num_vehicles', 5)
            num_workers = data.get('num_workers', 10)
            fixed_vehicle_data = data.get('fixed_vehicle_data', False)
            
            logger.info(f"Generating data: {num_bins} bins, {num_vehicles} vehicles, {num_workers} workers")
            
            bins_data = data_gen.generate_bins(num_bins)
            vehicles_data = data_gen.generate_vehicles(num_vehicles, fixed_by_zone=fixed_vehicle_data)
            workers_data = data_gen.generate_workers(num_workers)
            
            return jsonify({
                'status': 'success',
                'bins': bins_data,
                'vehicles': vehicles_data,
                'workers': workers_data,
                'fixed_vehicle_data': fixed_vehicle_data
            })
        except Exception as e:
            logger.error(f"Error generating data: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500

    @app.route('/api/data/generate-ghmc', methods=['GET'])
    def generate_ghmc_data():
        """Generate realistic GHMC-style data for prototype demonstration."""
        try:
            fixed_vehicle_data = request.args.get('fixed_vehicle_data', 'true').lower() == 'true'
            zones = ghmc_data_gen.generate_ghmc_collection_zones()
            bins = ghmc_data_gen.generate_collection_bins(num_per_zone=80, use_public_dataset=True)
            vehicles = ghmc_data_gen.generate_ghmc_fleet(fixed_by_zone=fixed_vehicle_data)
            workers = ghmc_data_gen.generate_workers(num_workers=120)
            collection_metrics = ghmc_data_gen.get_collection_metrics()

            bins_source = bins[0].get('source') if bins else None
            data_source = 'ghmc_public_dataset' if bins_source == 'ghmc_public_dataset' else 'ghmc_simulated_fallback'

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
                'data_source': data_source,
                'bins': bins,
                'vehicles': vehicles,
                'workers': workers,
                'zones': zones,
                'fleet_metrics': fleet_metrics,
                'fixed_vehicle_data': fixed_vehicle_data
            })
        except Exception as e:
            logger.error(f"Error generating GHMC data: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/zones/analyze', methods=['POST'])
    def analyze_zones():
        """Analyze zones and prioritize bins"""
        try:
            zones = zone_mgr.divide_city()
            data = request.get_json(silent=True) or {}
            bins = data.get('bins', [])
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
            data = request.get_json(silent=True) or {}
            vehicles = data.get('vehicles', [])
            bins = data.get('bins', [])
            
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
            data = request.get_json(silent=True) or {}
            workers = data.get('workers', [])
            tasks = data.get('tasks', [])
            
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
            data = request.get_json(silent=True) or {}
            bins = data.get('bins', [])
            vehicles = data.get('vehicles', [])

            workers = data.get('workers', [])

            prioritized_bins = zone_mgr.prioritize_bins(bins)
            bins_for_routing = prioritized_bins if prioritized_bins else bins

            selected_vehicles = vehicle_sel.select_suitable_vehicles(vehicles, bins_for_routing)
            vehicles_for_routing = [
                vehicle for vehicle in vehicles if vehicle.get('status') == 'available'
            ]
            if not vehicles_for_routing:
                vehicles_for_routing = vehicles

            routes = route_opt.optimize_routes(bins_for_routing, vehicles_for_routing)
            map_data = maps_integration.generate_map_visualization(routes)

            tasks = [
                {
                    'task_id': f"TASK_{index + 1}",
                    'zone_id': f"ZONE_{((index % app.config['NUM_ZONES']) + 1)}",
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
                'assignments': assignments,
                'map_data': map_data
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
            fixed_vehicle_data = payload.get('fixed_vehicle_data', use_ghmc_data)

            if use_ghmc_data:
                bins = ghmc_data_gen.generate_collection_bins(num_per_zone=80, use_public_dataset=True)
                vehicles = ghmc_data_gen.generate_ghmc_fleet(fixed_by_zone=fixed_vehicle_data)
                workers = ghmc_data_gen.generate_workers(num_workers=120)
            else:
                bins = payload.get('bins') or data_gen.generate_bins(payload.get('num_bins', 50))
                vehicles = payload.get('vehicles') or data_gen.generate_vehicles(
                    payload.get('num_vehicles', 10),
                    fixed_by_zone=fixed_vehicle_data
                )
                workers = payload.get('workers') or data_gen.generate_workers(payload.get('num_workers', 20))

            zones = zone_mgr.divide_city()
            prioritized_bins = zone_mgr.prioritize_bins(bins)
            bins_for_routing = prioritized_bins if prioritized_bins else bins
            selected_vehicles = vehicle_sel.select_suitable_vehicles(vehicles, bins_for_routing)
            vehicles_for_routing = [
                vehicle for vehicle in vehicles if vehicle.get('status') == 'available'
            ]
            if not vehicles_for_routing:
                vehicles_for_routing = vehicles
            routes = route_opt.optimize_routes(bins_for_routing, vehicles_for_routing)
            map_data = maps_integration.generate_map_visualization(routes)

            bins_source = bins[0].get('source') if bins else None
            workflow_data_source = 'ghmc_public_dataset' if use_ghmc_data and bins_source == 'ghmc_public_dataset' else ('ghmc_simulated_fallback' if use_ghmc_data else 'custom')

            tasks = [
                {
                    'task_id': f"TASK_{index + 1}",
                    'zone_id': f"ZONE_{((index % app.config['NUM_ZONES']) + 1)}",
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
                'data_source': workflow_data_source,
                'bins': bins,
                'vehicles': vehicles,
                'workers': workers,
                'zones': zones,
                'prioritized_bins': prioritized_bins,
                'selected_vehicles': selected_vehicles,
                'assignments': assignments,
                'routes': routes,
                'map_data': map_data,
                'metrics': metrics,
                'fixed_vehicle_data': fixed_vehicle_data
            })
        except Exception as e:
            logger.error(f"Error running full workflow: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/analytics/performance', methods=['POST'])
    def get_performance_metrics():
        """Calculate system performance metrics"""
        try:
            data = request.get_json(silent=True) or {}
            routes = data.get('routes', [])
            vehicles = data.get('vehicles', [])
            workers = data.get('workers', [])
            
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