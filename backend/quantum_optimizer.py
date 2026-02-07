import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit.circuit import Parameter
from qiskit_aer import AerSimulator
from scipy.optimize import minimize
import logging

logger = logging.getLogger(__name__)

class QuantumOptimizer:
    
    def __init__(self):
        self.simulator = AerSimulator()
        self.p_layers = 3
        logger.info("Quantum Optimizer initialized with QAOA")
    
    def optimize_checkpoint_routing(self, delivery_points, checkpoints, vehicle_capacity):
        try:
            logger.info(f"Starting quantum optimization for {len(delivery_points)} points")
            Q = self._build_qubo_matrix(delivery_points, checkpoints, vehicle_capacity)
            solution = self._solve_qaoa(Q)
            routes = self._solution_to_routes(solution, delivery_points, checkpoints)
            logger.info(f"Quantum optimization complete: {len(routes)} routes generated")
            return routes
        except Exception as e:
            logger.error(f"Quantum optimization error: {str(e)}")
            return self._classical_fallback(delivery_points, checkpoints, vehicle_capacity)
    
    def _build_qubo_matrix(self, delivery_points, checkpoints, vehicle_capacity):
        n_points = len(delivery_points)
        n_vehicles = max(2, n_points // 5)
        size = n_points * n_vehicles
        Q = np.zeros((size, size))
        distances = self._calculate_distance_matrix(delivery_points, checkpoints)
        
        for i in range(n_points):
            for j in range(n_points):
                if i != j:
                    for v in range(n_vehicles):
                        idx_i = i * n_vehicles + v
                        idx_j = j * n_vehicles + v
                        Q[idx_i][idx_j] = distances[i][j]
                        checkpoint_penalty = self._checkpoint_penalty(
                            delivery_points[i], 
                            delivery_points[j], 
                            checkpoints
                        )
                        Q[idx_i][idx_j] += checkpoint_penalty
        
        for i in range(n_points):
            for v1 in range(n_vehicles):
                for v2 in range(n_vehicles):
                    idx1 = i * n_vehicles + v1
                    idx2 = i * n_vehicles + v2
                    if v1 != v2:
                        Q[idx1][idx2] += 1000
        
        Q = self._add_capacity_constraints(Q, delivery_points, n_vehicles, vehicle_capacity)
        return Q
    
    def _solve_qaoa(self, Q):
        n = Q.shape[0]
        qr = QuantumRegister(n, 'q')
        cr = ClassicalRegister(n, 'c')
        qc = QuantumCircuit(qr, cr)
        qc.h(range(n))
        
        beta = [Parameter(f'β{i}') for i in range(self.p_layers)]
        gamma = [Parameter(f'γ{i}') for i in range(self.p_layers)]
        
        for layer in range(self.p_layers):
            qc = self._add_phase_separator(qc, Q, gamma[layer])
            qc = self._add_mixer(qc, beta[layer])
        
        qc.measure(range(n), range(n))
        
        def objective_function(params):
            beta_vals = params[:self.p_layers]
            gamma_vals = params[self.p_layers:]
            bound_circuit = qc.bind_parameters({
                **{beta[i]: beta_vals[i] for i in range(self.p_layers)},
                **{gamma[i]: gamma_vals[i] for i in range(self.p_layers)}
            })
            job = self.simulator.run(bound_circuit, shots=1024)
            result = job.result()
            counts = result.get_counts()
            expectation = self._calculate_expectation(counts, Q)
            return -expectation
        
        init_params = np.random.uniform(0, 2*np.pi, 2*self.p_layers)
        
        result = minimize(
            objective_function,
            init_params,
            method='COBYLA',
            options={'maxiter': 100}
        )
        
        best_params = result.x
        beta_vals = best_params[:self.p_layers]
        gamma_vals = best_params[self.p_layers:]
        
        bound_circuit = qc.bind_parameters({
            **{beta[i]: beta_vals[i] for i in range(self.p_layers)},
            **{gamma[i]: gamma_vals[i] for i in range(self.p_layers)}
        })
        
        job = self.simulator.run(bound_circuit, shots=1024)
        result = job.result()
        counts = result.get_counts()
        
        best_bitstring = max(counts, key=counts.get)
        solution = np.array([int(b) for b in best_bitstring])
        
        return solution
    
    def _add_phase_separator(self, qc, Q, gamma):
        n = len(qc.qubits)
        for i in range(n):
            for j in range(i+1, n):
                if abs(Q[i][j]) > 1e-6:
                    qc.rzz(2 * gamma * Q[i][j], i, j)
        return qc
    
    def _add_mixer(self, qc, beta):
        n = len(qc.qubits)
        for i in range(n):
            qc.rx(2 * beta, i)
        return qc
    
    def _calculate_expectation(self, counts, Q):
        expectation = 0
        total_shots = sum(counts.values())
        
        for bitstring, count in counts.items():
            x = np.array([int(b) for b in bitstring])
            cost = x.T @ Q @ x
            expectation += cost * (count / total_shots)
        
        return expectation
    
    def _calculate_distance_matrix(self, delivery_points, checkpoints):
        n = len(delivery_points)
        distances = np.zeros((n, n))
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    dist = self._euclidean_distance(
                        delivery_points[i]['coordinates'],
                        delivery_points[j]['coordinates']
                    )
                    distances[i][j] = dist
        
        return distances
    
    def _euclidean_distance(self, coord1, coord2):
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        dlat = abs(lat2 - lat1) * 111
        dlon = abs(lon2 - lon1) * 111 * np.cos(np.radians(lat1))
        return np.sqrt(dlat**2 + dlon**2)
    
    def _checkpoint_penalty(self, point1, point2, checkpoints):
        penalty = 0
        
        for checkpoint in checkpoints:
            if self._route_crosses_checkpoint(point1, point2, checkpoint):
                if checkpoint.get('status') == 'closed':
                    penalty += 1000
                elif checkpoint.get('status') == 'open':
                    wait_time = checkpoint.get('wait_time_minutes', 30)
                    penalty += wait_time / 60
        
        return penalty
    
    def _route_crosses_checkpoint(self, point1, point2, checkpoint):
        midpoint = [
            (point1['coordinates'][0] + point2['coordinates'][0]) / 2,
            (point1['coordinates'][1] + point2['coordinates'][1]) / 2
        ]
        
        dist_to_checkpoint = self._euclidean_distance(
            midpoint,
            checkpoint['coordinates']
        )
        
        return dist_to_checkpoint < 5
    
    def _add_capacity_constraints(self, Q, delivery_points, n_vehicles, vehicle_capacity):
        for v in range(n_vehicles):
            total_load = 0
            for i, point in enumerate(delivery_points):
                idx = i * n_vehicles + v
                load = point.get('required_capacity', 100)
                if total_load + load > vehicle_capacity:
                    Q[idx][idx] += 500
                total_load += load
        
        return Q
    
    def _solution_to_routes(self, solution, delivery_points, checkpoints):
        n_points = len(delivery_points)
        n_vehicles = len(solution) // n_points
        routes = []
        
        for v in range(n_vehicles):
            route_points = []
            
            for i in range(n_points):
                idx = i * n_vehicles + v
                if idx < len(solution) and solution[idx] == 1:
                    route_points.append(delivery_points[i])
            
            if route_points:
                ordered_points = self._order_points(route_points)
                
                routes.append({
                    'vehicle_id': v + 1,
                    'points': ordered_points,
                    'total_distance_km': self._calculate_route_distance(ordered_points),
                    'estimated_time_hours': self._estimate_time(ordered_points, checkpoints),
                    'checkpoints_crossed': self._count_checkpoints(ordered_points, checkpoints)
                })
        
        return routes
    
    def _order_points(self, points):
        if len(points) <= 1:
            return points
        
        ordered = [points[0]]
        remaining = points[1:]
        
        while remaining:
            last_point = ordered[-1]
            nearest = min(
                remaining,
                key=lambda p: self._euclidean_distance(
                    last_point['coordinates'],
                    p['coordinates']
                )
            )
            ordered.append(nearest)
            remaining.remove(nearest)
        
        return ordered
    
    def _calculate_route_distance(self, points):
        if len(points) < 2:
            return 0
        
        total = 0
        for i in range(len(points) - 1):
            total += self._euclidean_distance(
                points[i]['coordinates'],
                points[i+1]['coordinates']
            )
        return round(total, 2)
    
    def _estimate_time(self, points, checkpoints):
        distance = self._calculate_route_distance(points)
        travel_time = distance / 40
        checkpoint_time = 0
        
        for i in range(len(points) - 1):
            for checkpoint in checkpoints:
                if self._route_crosses_checkpoint(points[i], points[i+1], checkpoint):
                    checkpoint_time += checkpoint.get('wait_time_minutes', 30) / 60
        
        return round(travel_time + checkpoint_time, 2)
    
    def _count_checkpoints(self, points, checkpoints):
        count = 0
        for i in range(len(points) - 1):
            for checkpoint in checkpoints:
                if self._route_crosses_checkpoint(points[i], points[i+1], checkpoint):
                    count += 1
        return count
    
    def _classical_fallback(self, delivery_points, checkpoints, vehicle_capacity):
        logger.warning("Using classical fallback optimization")
        n_vehicles = max(2, len(delivery_points) // 5)
        routes = []
        points_copy = delivery_points.copy()
        
        for v in range(n_vehicles):
            if not points_copy:
                break
            
            route_points = [points_copy.pop(0)]
            current_capacity = route_points[0].get('required_capacity', 100)
            
            while points_copy and current_capacity < vehicle_capacity:
                nearest = min(
                    points_copy,
                    key=lambda p: self._euclidean_distance(
                        route_points[-1]['coordinates'],
                        p['coordinates']
                    )
                )
                
                if current_capacity + nearest.get('required_capacity', 100) <= vehicle_capacity:
                    route_points.append(nearest)
                    current_capacity += nearest.get('required_capacity', 100)
                    points_copy.remove(nearest)
                else:
                    break
            
            routes.append({
                'vehicle_id': v + 1,
                'points': route_points,
                'total_distance_km': self._calculate_route_distance(route_points),
                'estimated_time_hours': self._estimate_time(route_points, checkpoints),
                'checkpoints_crossed': self._count_checkpoints(route_points, checkpoints)
            })
        
        return routes
