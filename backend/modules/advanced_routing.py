import numpy as np
from itertools import combinations
import random

class AdvancedRoutingSolver:
    """Advanced routing with 2-opt and simulated annealing"""
    
    def __init__(self, config):
        self.config = config
        self.improvement_threshold = 0.01
    
    def solve_tsp_2opt(self, waypoints, max_iterations=1000):
        """Solve TSP using 2-opt local search"""
        route = list(range(len(waypoints)))
        best_route = route[:]
        best_distance = self._calculate_route_distance(route, waypoints)
        
        improvement = True
        iterations = 0
        
        while improvement and iterations < max_iterations:
            improvement = False
            iterations += 1
            
            for i, j in combinations(range(1, len(route)-1), 2):
                new_route = self._2opt_swap(route, i, j)
                new_distance = self._calculate_route_distance(new_route, waypoints)
                
                if new_distance < best_distance:
                    best_distance = new_distance
                    best_route = new_route
                    route = new_route
                    improvement = True
                    break
        
        return best_route, best_distance
    
    def solve_tsp_simulated_annealing(self, waypoints, initial_temp=100, cooling_rate=0.95):
        """Solve TSP using simulated annealing"""
        current_route = list(range(len(waypoints)))
        current_distance = self._calculate_route_distance(current_route, waypoints)
        
        best_route = current_route[:]
        best_distance = current_distance
        
        temp = initial_temp
        
        while temp > 0.1:
            new_route = self._random_2opt_swap(current_route)
            new_distance = self._calculate_route_distance(new_route, waypoints)
            
            if new_distance < current_distance:
                current_route = new_route
                current_distance = new_distance
                
                if new_distance < best_distance:
                    best_route = new_route
                    best_distance = new_distance
            else:
                probability = np.exp(-(new_distance - current_distance) / temp)
                if random.random() < probability:
                    current_route = new_route
                    current_distance = new_distance
            
            temp *= cooling_rate
        
        return best_route, best_distance
    
    def _2opt_swap(self, route, i, j):
        """Perform 2-opt swap"""
        return route[:i] + route[i:j+1][::-1] + route[j+1:]
    
    def _random_2opt_swap(self, route):
        """Perform random 2-opt swap"""
        i = random.randint(1, len(route)-2)
        j = random.randint(i+1, len(route)-1)
        return self._2opt_swap(route, i, j)
    
    def _calculate_route_distance(self, route, waypoints):
        """Calculate total route distance"""
        distance = 0
        for i in range(len(route)-1):
            distance += self._distance(waypoints[route[i]], waypoints[route[i+1]])
        return distance
    
    def _distance(self, point1, point2):
        """Calculate the great-circle distance between two geographic points.

        Both points are given as (latitude, longitude) in degrees, and the
        distance is computed using the Haversine formula and returned in
        kilometers.
        """
        # Radius of the Earth in kilometers
        R = 6371.0

        lat1, lon1 = point1
        lat2, lon2 = point2

        # Convert degrees to radians
        lat1_rad = np.radians(lat1)
        lon1_rad = np.radians(lon1)
        lat2_rad = np.radians(lat2)
        lon2_rad = np.radians(lon2)

        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad

        a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2.0) ** 2
        c = 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))

        return R * c
