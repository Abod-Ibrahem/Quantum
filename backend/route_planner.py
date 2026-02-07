import logging
from datetime import datetime
import time

logger = logging.getLogger(__name__)

class RoutePlanner:
    
    def __init__(self, quantum_optimizer, checkpoint_manager):
        self.quantum_optimizer = quantum_optimizer
        self.checkpoint_manager = checkpoint_manager
        logger.info("Route Planner initialized")
    
    def optimize_routes(self, delivery_points, vehicle_capacity, checkpoints):
        start_time = time.time()
        
        try:
            logger.info(f"Planning routes for {len(delivery_points)} delivery points")
            
            routes = self.quantum_optimizer.optimize_checkpoint_routing(
                delivery_points,
                checkpoints,
                vehicle_capacity
            )
            
            enhanced_routes = []
            for route in routes:
                enhanced = self._enhance_route(route, checkpoints)
                enhanced_routes.append(enhanced)
            
            calculation_time = int((time.time() - start_time) * 1000)
            
            logger.info(f"Route optimization complete in {calculation_time}ms")
            
            return {
                'routes': enhanced_routes,
                'calculation_time_ms': calculation_time,
                'total_vehicles': len(enhanced_routes),
                'total_distance_km': sum(r['total_distance_km'] for r in enhanced_routes),
                'total_time_hours': sum(r['estimated_time_hours'] for r in enhanced_routes),
                'optimization_method': 'Quantum QAOA'
            }
            
        except Exception as e:
            logger.error(f"Route optimization failed: {str(e)}")
            raise
    
    def recalculate_route(self, current_route, blocked_checkpoints):
        start_time = time.time()
        
        logger.info(f"Recalculating route due to {len(blocked_checkpoints)} blocked checkpoints")
        
        all_checkpoints = self.checkpoint_manager.get_all_checkpoints()
        remaining_points = current_route.get('remaining_points', current_route.get('points', []))
        
        if not remaining_points:
            return {
                'status': 'completed',
                'message': 'No remaining delivery points'
            }
        
        new_routes = self.quantum_optimizer.optimize_checkpoint_routing(
            remaining_points,
            all_checkpoints,
            current_route.get('vehicle_capacity', 1000)
        )
        
        if new_routes:
            new_route = new_routes[0]
            enhanced = self._enhance_route(new_route, all_checkpoints)
            
            calculation_time = int((time.time() - start_time) * 1000)
            
            enhanced['calculation_time_ms'] = calculation_time
            enhanced['reason'] = 'checkpoint_closure'
            enhanced['blocked_checkpoints'] = blocked_checkpoints
            
            logger.info(f"Route recalculated in {calculation_time}ms")
            
            return enhanced
        
        return None
    
    def _enhance_route(self, route, checkpoints):
        enhanced = route.copy()
        
        enhanced['checkpoint_details'] = []
        for i in range(len(route['points']) - 1):
            point1 = route['points'][i]
            point2 = route['points'][i + 1]
            
            segment_checkpoints = self._find_checkpoints_on_segment(
                point1, point2, checkpoints
            )
            
            for cp in segment_checkpoints:
                enhanced['checkpoint_details'].append({
                    'checkpoint_id': cp['id'],
                    'name': cp['name'],
                    'status': cp['status'],
                    'wait_time_minutes': cp.get('wait_time_minutes'),
                    'segment': f"{point1['name']} -> {point2['name']}"
                })
        
        enhanced['risk_assessment'] = self._assess_route_risk(route, checkpoints)
        enhanced['alternatives'] = self._find_alternative_paths(route, checkpoints)
        enhanced['waypoint_etas'] = self._calculate_etas(route)
        
        return enhanced
    
    def _find_checkpoints_on_segment(self, point1, point2, checkpoints):
        segment_checkpoints = []
        
        for checkpoint in checkpoints:
            if self._is_checkpoint_on_route(point1, point2, checkpoint):
                segment_checkpoints.append(checkpoint)
        
        return segment_checkpoints
    
    def _is_checkpoint_on_route(self, point1, point2, checkpoint):
        lat1, lon1 = point1['coordinates']
        lat2, lon2 = point2['coordinates']
        cp_lat, cp_lon = checkpoint['coordinates']
        
        min_lat = min(lat1, lat2) - 0.05
        max_lat = max(lat1, lat2) + 0.05
        min_lon = min(lon1, lon2) - 0.05
        max_lon = max(lon1, lon2) + 0.05
        
        return (min_lat <= cp_lat <= max_lat and min_lon <= cp_lon <= max_lon)
    
    def _assess_route_risk(self, route, checkpoints):
        risk_score = 0
        risk_factors = []
        
        for cp_detail in route.get('checkpoint_details', []):
            if cp_detail['status'] == 'closed':
                risk_score += 10
                risk_factors.append(f"Closed checkpoint: {cp_detail['name']}")
            elif cp_detail['status'] == 'restricted':
                risk_score += 7
                risk_factors.append(f"Restricted checkpoint: {cp_detail['name']}")
            elif cp_detail['status'] == 'partial':
                risk_score += 3
                risk_factors.append(f"Partially open checkpoint: {cp_detail['name']}")
        
        total_wait = sum(
            cp.get('wait_time_minutes', 0) 
            for cp in route.get('checkpoint_details', [])
        )
        
        if total_wait > 180:
            risk_score += 5
            risk_factors.append(f"High total wait time: {total_wait} minutes")
        
        if risk_score >= 15:
            risk_level = 'high'
        elif risk_score >= 7:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'risk_factors': risk_factors,
            'total_checkpoint_wait_minutes': total_wait
        }
    
    def _find_alternative_paths(self, route, checkpoints):
        alternatives = []
        
        blocked_cps = [
            cp for cp in route.get('checkpoint_details', [])
            if cp['status'] in ['closed', 'restricted']
        ]
        
        if blocked_cps:
            for blocked_cp in blocked_cps:
                alts = self.checkpoint_manager.get_alternative_routes(
                    blocked_cp['checkpoint_id']
                )
                
                if alts:
                    alternatives.append({
                        'instead_of': blocked_cp['name'],
                        'alternatives': [
                            {
                                'name': alt['name'],
                                'wait_time_minutes': alt.get('wait_time_minutes'),
                                'status': alt['status']
                            }
                            for alt in alts[:3]
                        ]
                    })
        
        return alternatives
    
    def _calculate_etas(self, route):
        etas = []
        cumulative_time = 0
        
        for point in route['points']:
            etas.append({
                'location': point['name'],
                'eta_hours': round(cumulative_time, 2),
                'eta_formatted': self._format_time(cumulative_time)
            })
            
            cumulative_time += 0.5
        
        return etas
    
    def _format_time(self, hours):
        h = int(hours)
        m = int((hours - h) * 60)
        return f"{h}h {m}m"
    
    def get_route_summary(self, route):
        summary = {
            'vehicle_id': route['vehicle_id'],
            'total_stops': len(route['points']),
            'total_distance': f"{route['total_distance_km']} km",
            'estimated_time': f"{route['estimated_time_hours']} hours",
            'checkpoints_to_cross': route['checkpoints_crossed'],
            'risk_level': route['risk_assessment']['risk_level'],
            'stops': [point['name'] for point in route['points']]
        }
        
        return summary
