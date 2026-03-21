import logging

logger = logging.getLogger(__name__)

class WorkerAssigner:
    """Assign workers to collection tasks"""
    
    def __init__(self, config):
        self.config = config
        self.min_age = config.MIN_AGE_FOR_HEAVY_WORK
        self.max_age = config.MAX_AGE_FOR_HEAVY_WORK
        logger.info("WorkerAssigner initialized")
    
    def assign_workers_to_tasks(self, workers, tasks):
        """Assign workers based on capability matching"""
        assignments = []
        
        available_workers = [w for w in workers if w.get('availability') == 'available']
        logger.info(f"Found {len(available_workers)} available workers")
        
        for task in tasks:
            best_worker = self._find_best_worker(available_workers, task)
            if best_worker:
                assignment = {
                    'task_id': task.get('task_id', f'TASK_{len(assignments)}'),
                    'worker_id': best_worker['worker_id'],
                    'worker_name': best_worker['name'],
                    'role': best_worker['role'],
                    'zone_assigned': task.get('zone_id', 'ZONE_1'),
                    'estimated_workload': task.get('bins_count', 0) * 0.5,
                    'capability_match': self._calculate_capability_match(best_worker, task)
                }
                assignments.append(assignment)
                best_worker['availability'] = 'assigned'
        
        logger.info(f"Created {len(assignments)} worker assignments")
        return assignments
    
    def _find_best_worker(self, workers, task):
        """Find worker best suited for task"""
        suitable = []
        
        for worker in workers:
            if worker.get('availability') == 'available':
                match_score = self._calculate_capability_match(worker, task)
                if match_score > 0.5:
                    suitable.append((worker, match_score))
        
        if suitable:
            return max(suitable, key=lambda x: x[1])[0]
        return None
    
    def _calculate_capability_match(self, worker, task):
        """Calculate worker-task capability match"""
        age = worker.get('age', 40)
        strength = worker.get('strength_level', 5)
        experience = worker.get('experience_years', 0)
        
        age_score = 1.0 if self.min_age <= age <= self.max_age else 0.6
        strength_score = (strength / 10) * 0.4
        experience_score = min(experience / 20, 1.0) * 0.3
        productivity = (worker.get('productivity_score', 80) / 100) * 0.3
        
        return (age_score * 0.2 + strength_score + experience_score + productivity)