"""
Enhanced Vehicle Selector with Pollution Management
Integrates pollution monitoring into vehicle selection
"""
import logging
from backend.modules.pollution_monitor import PollutionMonitor

logger = logging.getLogger(__name__)

class EnhancedVehicleSelector:
    """Select suitable vehicles with pollution awareness"""
    
    def __init__(self, config):
        self.config = config
        self.fuel_threshold = config.FUEL_EFFICIENCY_THRESHOLD
        self.pollution_threshold = config.MAX_POLLUTION_LEVEL
        self.pollution_monitor = PollutionMonitor(config)
        logger.info("EnhancedVehicleSelector initialized")
    
    def select_suitable_vehicles(self, vehicles, bins, prioritize_low_emission=True):
        """
        Select vehicles with pollution consideration
        
        Args:
            vehicles: List of available vehicles
            bins: List of bins to collect
            prioritize_low_emission: If True, prefer cleaner vehicles
        """
        if not bins:
            logger.warning("No bins provided for vehicle selection")
            return []
        
        total_waste = sum(b.get('capacity_liters', 0) * b.get('fill_level', 0) for b in bins)
        
        # Filter by pollution first
        pollution_filtered = self.pollution_monitor.filter_vehicles_by_pollution(vehicles)
        suitable_vehicles = pollution_filtered['suitable_vehicles']
        
        logger.info(f"Pollution filter: {len(suitable_vehicles)} compliant vehicles from {len(vehicles)} total")
        
        selected = []
        for vehicle in suitable_vehicles:
            if self._is_suitable(vehicle, total_waste):
                score = self._calculate_suitability_score(vehicle, prioritize_low_emission)
                selected.append({
                    **vehicle,
                    'suitability_score': score
                })
        
        # Sort by suitability score (descending)
        selected.sort(key=lambda x: x['suitability_score'], reverse=True)
        
        logger.info(f"Selected {len(selected)} suitable vehicles (prioritize_low_emission={prioritize_low_emission})")
        
        return {
            'selected_vehicles': selected,
            'selection_count': len(selected),
            'pollution_compliant_count': len(suitable_vehicles),
            'pollution_non_compliant_count': pollution_filtered['unsuitable_count'],
            'compliance_rate': round(pollution_filtered['compliance_rate'], 2)
        }
    
    def _is_suitable(self, vehicle, total_waste):
        """Check if vehicle meets all constraints including pollution"""
        status_ok = vehicle.get('status') == 'available'
        capacity_ok = vehicle.get('capacity_liters', 0) >= total_waste * 0.5
        fuel_ok = vehicle.get('fuel_efficiency_kml', 0) >= self.fuel_threshold
        pollution_ok = vehicle.get('pollution_level', 0) <= self.pollution_threshold
        health_ok = vehicle.get('health_score', 0) >= 70
        
        all_suitable = status_ok and capacity_ok and fuel_ok and pollution_ok and health_ok
        
        if not all_suitable:
            reasons = []
            if not status_ok:
                reasons.append('status')
            if not capacity_ok:
                reasons.append('capacity')
            if not fuel_ok:
                reasons.append('fuel_efficiency')
            if not pollution_ok:
                reasons.append('pollution')
            if not health_ok:
                reasons.append('health_score')
            
            logger.debug(f"Vehicle {vehicle.get('vehicle_id')} rejected: {', '.join(reasons)}")
        
        return all_suitable
    
    def _calculate_suitability_score(self, vehicle, prioritize_low_emission=True):
        """Calculate suitability score with pollution consideration"""
        fuel_score = (vehicle.get('fuel_efficiency_kml', 0) / 10) * 0.25
        health_score = (vehicle.get('health_score', 0) / 100) * 0.35
        pollution_score = (1 - vehicle.get('pollution_level', 150) / 200) * 0.40
        
        if prioritize_low_emission:
            # Increase pollution weight
            pollution_score = (1 - vehicle.get('pollution_level', 150) / 200) * 0.50
            fuel_score = (vehicle.get('fuel_efficiency_kml', 0) / 10) * 0.25
            health_score = (vehicle.get('health_score', 0) / 100) * 0.25
        
        score = fuel_score + health_score + pollution_score
        
        return max(0, score)
    
    def get_pollution_impact_report(self, selected_vehicles):
        """Generate pollution impact report for selected vehicles"""
        if not selected_vehicles:
            return {}
        
        report = self.pollution_monitor.generate_pollution_report(selected_vehicles)
        
        return {
            'pollution_report': report,
            'vehicle_selection_summary': {
                'total_vehicles_selected': len(selected_vehicles),
                'avg_pollution_level': round(
                    sum(v.get('pollution_level', 0) for v in selected_vehicles) / len(selected_vehicles), 2
                ),
                'cleanest_vehicle': min(selected_vehicles, key=lambda v: v.get('pollution_level', 150)),
                'dirtiest_vehicle': max(selected_vehicles, key=lambda v: v.get('pollution_level', 0))
            }
        }