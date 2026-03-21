"""
Enhanced Pollution Monitoring and Management System
Tracks vehicle emissions and optimizes for environmental sustainability
"""
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class PollutionMonitor:
    """Monitor and manage vehicle emissions"""
    
    def __init__(self, config):
        self.config = config
        self.pollution_threshold = config.MAX_POLLUTION_LEVEL
        
        # Pollution level categories
        self.POLLUTION_CATEGORIES = {
            'excellent': {'range': (0, 75), 'color': 'green', 'priority': 1},
            'good': {'range': (75, 100), 'color': 'yellow', 'priority': 2},
            'moderate': {'range': (100, 125), 'color': 'orange', 'priority': 3},
            'poor': {'range': (125, 150), 'color': 'red', 'priority': 4},
            'critical': {'range': (150, 300), 'color': 'dark-red', 'priority': 5}
        }
        
        logger.info("PollutionMonitor initialized")
    
    def categorize_pollution_level(self, pollution_level):
        """Categorize pollution level"""
        for category, specs in self.POLLUTION_CATEGORIES.items():
            min_level, max_level = specs['range']
            if min_level <= pollution_level < max_level:
                return {
                    'category': category,
                    'color': specs['color'],
                    'priority': specs['priority'],
                    'pollution_level': pollution_level,
                    'status': 'suitable' if pollution_level <= self.pollution_threshold else 'unsuitable'
                }
        
        return {
            'category': 'critical',
            'color': 'dark-red',
            'priority': 5,
            'pollution_level': pollution_level,
            'status': 'unsuitable'
        }
    
    def filter_vehicles_by_pollution(self, vehicles):
        """Filter vehicles by pollution level"""
        suitable = []
        unsuitable = []
        
        for vehicle in vehicles:
            pollution_level = vehicle.get('pollution_level', 150)
            categorization = self.categorize_pollution_level(pollution_level)
            
            vehicle_data = {
                **vehicle,
                'pollution_category': categorization
            }
            
            if pollution_level <= self.pollution_threshold:
                suitable.append(vehicle_data)
            else:
                unsuitable.append(vehicle_data)
        
        logger.info(f"Pollution filter: {len(suitable)} suitable, {len(unsuitable)} unsuitable vehicles")
        
        return {
            'suitable_vehicles': suitable,
            'unsuitable_vehicles': unsuitable,
            'suitable_count': len(suitable),
            'unsuitable_count': len(unsuitable),
            'compliance_rate': (len(suitable) / len(vehicles) * 100) if vehicles else 0
        }
    
    def identify_high_emission_vehicles(self, vehicles):
        """Identify vehicles that need maintenance"""
        high_emission = []
        
        for vehicle in vehicles:
            pollution_level = vehicle.get('pollution_level', 0)
            
            # Flag vehicles with pollution > 130 μg/m³
            if pollution_level > 130:
                high_emission.append({
                    'vehicle_id': vehicle.get('vehicle_id'),
                    'type': vehicle.get('type'),
                    'pollution_level': pollution_level,
                    'maintenance_urgency': 'HIGH' if pollution_level > 150 else 'MEDIUM',
                    'recommended_action': 'Emission test & maintenance' if pollution_level > 150 else 'Schedule maintenance'
                })
        
        logger.info(f"Identified {len(high_emission)} high-emission vehicles")
        
        return high_emission
    
    def calculate_fleet_emissions_score(self, vehicles):
        """Calculate overall fleet emissions score"""
        if not vehicles:
            return {'score': 0, 'grade': 'N/A'}
        
        total_pollution = sum(v.get('pollution_level', 0) for v in vehicles)
        avg_pollution = total_pollution / len(vehicles)
        
        # Calculate score (0-100, higher is better)
        score = max(0, 100 - (avg_pollution / 3))
        
        # Grade assignment
        if score >= 85:
            grade = 'A (Excellent)'
        elif score >= 75:
            grade = 'B (Good)'
        elif score >= 60:
            grade = 'C (Acceptable)'
        elif score >= 40:
            grade = 'D (Poor)'
        else:
            grade = 'F (Critical)'
        
        return {
            'average_pollution_level': round(avg_pollution, 2),
            'score': round(score, 2),
            'grade': grade,
            'total_vehicles': len(vehicles),
            'compliant_vehicles': len([v for v in vehicles if v.get('pollution_level', 0) <= self.pollution_threshold]),
            'non_compliant_vehicles': len([v for v in vehicles if v.get('pollution_level', 0) > self.pollution_threshold])
        }
    
    def calculate_co2_emissions(self, fuel_consumed_liters, pollution_level):
        """Calculate CO2 emissions for a trip"""
        base_emissions = fuel_consumed_liters * 2.31  # kg CO2 per liter
        
        # Adjust based on pollution level (higher pollution = higher emissions multiplier)
        pollution_factor = 0.8 + (pollution_level / 200)  # Range: 0.8 to 1.55
        
        total_emissions = base_emissions * pollution_factor
        
        return {
            'base_co2_kg': round(base_emissions, 2),
            'adjusted_co2_kg': round(total_emissions, 2),
            'pollution_factor': round(pollution_factor, 2),
            'fuel_liters': fuel_consumed_liters
        }
    
    def suggest_vehicle_replacement(self, vehicles):
        """Suggest vehicles for replacement based on emissions"""
        replacement_candidates = []
        
        for vehicle in vehicles:
            pollution_level = vehicle.get('pollution_level', 0)
            health_score = vehicle.get('health_score', 100)
            
            # Candidates if: high pollution + low health score
            if pollution_level > 140 and health_score < 70:
                replacement_candidates.append({
                    'vehicle_id': vehicle.get('vehicle_id'),
                    'type': vehicle.get('type'),
                    'pollution_level': pollution_level,
                    'health_score': health_score,
                    'urgency': 'CRITICAL' if pollution_level > 170 else 'HIGH',
                    'reason': 'High emissions + Poor health'
                })
        
        logger.info(f"Identified {len(replacement_candidates)} vehicles for replacement consideration")
        
        return replacement_candidates
    
    def generate_pollution_report(self, vehicles):
        """Generate comprehensive pollution report"""
        emissions_score = self.calculate_fleet_emissions_score(vehicles)
        high_emission = self.identify_high_emission_vehicles(vehicles)
        replacement_candidates = self.suggest_vehicle_replacement(vehicles)
        filter_results = self.filter_vehicles_by_pollution(vehicles)
        
        return {
            'report_generated_at': datetime.now().isoformat(),
            'fleet_emissions_score': emissions_score,
            'compliant_vehicles': filter_results['suitable_count'],
            'non_compliant_vehicles': filter_results['unsuitable_count'],
            'compliance_rate_percent': round(filter_results['compliance_rate'], 2),
            'high_emission_vehicles': high_emission,
            'replacement_candidates': replacement_candidates,
            'recommendations': self._generate_recommendations(emissions_score, high_emission, replacement_candidates)
        }
    
    def _generate_recommendations(self, emissions_score, high_emission, replacement_candidates):
        """Generate actionable recommendations"""
        recommendations = []
        
        if emissions_score['grade'] in ['F (Critical)', 'D (Poor)']:
            recommendations.append({
                'priority': 'CRITICAL',
                'action': 'Implement urgent emission reduction program',
                'details': 'Schedule immediate maintenance for all high-emission vehicles'
            })
        
        if high_emission:
            recommendations.append({
                'priority': 'HIGH',
                'action': 'Schedule maintenance for high-emission vehicles',
                'details': f'{len(high_emission)} vehicles require emission testing and maintenance'
            })
        
        if replacement_candidates:
            recommendations.append({
                'priority': 'HIGH',
                'action': 'Plan vehicle replacement initiative',
                'details': f'{len(replacement_candidates)} vehicles are candidates for replacement'
            })
        
        if emissions_score['grade'] in ['A (Excellent)', 'B (Good)']:
            recommendations.append({
                'priority': 'LOW',
                'action': 'Continue current maintenance schedule',
                'details': 'Fleet is maintaining good emission standards'
            })
        
        return recommendations