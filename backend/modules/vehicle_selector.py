import logging

logger = logging.getLogger(__name__)

class VehicleSelector:
    """Select suitable vehicles for waste collection"""
    
    def __init__(self, config):
        self.config = config
        self.fuel_threshold = config.FUEL_EFFICIENCY_THRESHOLD
        self.pollution_threshold = config.MAX_POLLUTION_LEVEL
        logger.info("VehicleSelector initialized")
    
    def select_suitable_vehicles(self, vehicles, bins):
        """Select vehicles based on constraints"""
        if not bins:
            logger.warning("No bins provided for vehicle selection")
            return []
        
        total_waste = sum(b.get('capacity_liters', 0) * b.get('fill_level', 0) for b in bins)
        
        suitable = []
        for vehicle in vehicles:
            if self._is_suitable(vehicle, total_waste):
                score = self._calculate_suitability_score(vehicle)
                suitable.append({
                    **vehicle,
                    'suitability_score': score
                })
        
        suitable = sorted(suitable, key=lambda x: x['suitability_score'], reverse=True)
        logger.info(f"Selected {len(suitable)} suitable vehicles")
        return suitable
    
    def _is_suitable(self, vehicle, total_waste):
        """Check if vehicle meets selection criteria"""
        status_ok = vehicle.get('status') == 'available'
        capacity_ok = vehicle.get('capacity_liters', 0) >= total_waste * 0.5
        fuel_ok = vehicle.get('fuel_efficiency_kml', 0) >= self.fuel_threshold
        pollution_ok = vehicle.get('pollution_level', 0) <= self.pollution_threshold
        health_ok = vehicle.get('health_score', 0) >= 70
        
        return status_ok and capacity_ok and fuel_ok and pollution_ok and health_ok
    
    def _calculate_suitability_score(self, vehicle):
        """Calculate suitability score for ranking"""
        fuel_score = (vehicle.get('fuel_efficiency_kml', 0) / 10) * 0.3
        health_score = (vehicle.get('health_score', 0) / 100) * 0.4
        pollution_score = (1 - vehicle.get('pollution_level', 150) / 200) * 0.3
        
        return max(0, fuel_score + health_score + pollution_score)