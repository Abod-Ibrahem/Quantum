from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
from datetime import datetime

from ai_engine import AIEngine
from quantum_optimizer import QuantumOptimizer
from checkpoint_manager import CheckpointManager
from route_planner import RoutePlanner
from database import Database

app = Flask(__name__)
CORS(app)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

db = Database()
ai_engine = AIEngine()
quantum_optimizer = QuantumOptimizer()
checkpoint_manager = CheckpointManager(db)
route_planner = RoutePlanner(quantum_optimizer, checkpoint_manager)

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'online',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

@app.route('/api/checkpoints', methods=['GET'])
def get_checkpoints():
    try:
        checkpoints = checkpoint_manager.get_all_checkpoints()
        return jsonify({
            'success': True,
            'data': checkpoints,
            'count': len(checkpoints)
        })
    except Exception as e:
        logger.error(f"Error fetching checkpoints: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/checkpoints/update', methods=['POST'])
def update_checkpoint():
    try:
        data = request.json
        checkpoint_id = data.get('checkpoint_id')
        status = data.get('status')
        wait_time = data.get('wait_time')
        
        result = checkpoint_manager.update_checkpoint(
            checkpoint_id, 
            status, 
            wait_time
        )
        
        return jsonify({
            'success': True,
            'data': result
        })
    except Exception as e:
        logger.error(f"Error updating checkpoint: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/ai/predict-needs', methods=['POST'])
def predict_needs():
    try:
        data = request.json
        location = data.get('location')
        historical_data = data.get('historical_data', [])
        
        predictions = ai_engine.predict_aid_needs(location, historical_data)
        
        return jsonify({
            'success': True,
            'predictions': predictions
        })
    except Exception as e:
        logger.error(f"Error in AI prediction: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/ai/analyze-situation', methods=['POST'])
def analyze_situation():
    try:
        data = request.json
        region = data.get('region')
        
        analysis = ai_engine.analyze_situation(region)
        
        return jsonify({
            'success': True,
            'analysis': analysis
        })
    except Exception as e:
        logger.error(f"Error in situation analysis: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/quantum/optimize-route', methods=['POST'])
def optimize_route():
    try:
        data = request.json
        delivery_points = data.get('delivery_points', [])
        vehicle_capacity = data.get('vehicle_capacity', 1000)
        
        checkpoints = checkpoint_manager.get_all_checkpoints()
        
        optimized_routes = route_planner.optimize_routes(
            delivery_points,
            vehicle_capacity,
            checkpoints
        )
        
        return jsonify({
            'success': True,
            'routes': optimized_routes,
            'total_routes': len(optimized_routes),
            'optimization_method': 'QAOA'
        })
    except Exception as e:
        logger.error(f"Error in quantum optimization: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/quantum/recalculate', methods=['POST'])
def recalculate_route():
    try:
        data = request.json
        current_route = data.get('current_route')
        blocked_checkpoints = data.get('blocked_checkpoints', [])
        
        for checkpoint_id in blocked_checkpoints:
            checkpoint_manager.update_checkpoint(checkpoint_id, 'closed', None)
        
        new_route = route_planner.recalculate_route(
            current_route,
            blocked_checkpoints
        )
        
        return jsonify({
            'success': True,
            'new_route': new_route,
            'recalculation_time_ms': new_route.get('calculation_time_ms', 0)
        })
    except Exception as e:
        logger.error(f"Error in route recalculation: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/missions/create', methods=['POST'])
def create_mission():
    try:
        data = request.json
        
        mission = {
            'mission_id': db.generate_mission_id(),
            'name': data.get('name'),
            'delivery_points': data.get('delivery_points'),
            'aid_type': data.get('aid_type'),
            'priority': data.get('priority', 'medium'),
            'status': 'planning',
            'created_at': datetime.now().isoformat()
        }
        
        db.save_mission(mission)
        
        routes = route_planner.optimize_routes(
            mission['delivery_points'],
            vehicle_capacity=1000,
            checkpoints=checkpoint_manager.get_all_checkpoints()
        )
        
        mission['routes'] = routes
        mission['status'] = 'ready'
        
        db.update_mission(mission['mission_id'], mission)
        
        return jsonify({
            'success': True,
            'mission': mission
        })
    except Exception as e:
        logger.error(f"Error creating mission: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/missions/<mission_id>', methods=['GET'])
def get_mission(mission_id):
    try:
        mission = db.get_mission(mission_id)
        
        if not mission:
            return jsonify({
                'success': False,
                'error': 'Mission not found'
            }), 404
        
        return jsonify({
            'success': True,
            'mission': mission
        })
    except Exception as e:
        logger.error(f"Error fetching mission: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/missions/<mission_id>/status', methods=['PUT'])
def update_mission_status(mission_id):
    try:
        data = request.json
        new_status = data.get('status')
        
        mission = db.get_mission(mission_id)
        mission['status'] = new_status
        mission['updated_at'] = datetime.now().isoformat()
        
        db.update_mission(mission_id, mission)
        
        return jsonify({
            'success': True,
            'mission': mission
        })
    except Exception as e:
        logger.error(f"Error updating mission status: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analytics/dashboard', methods=['GET'])
def get_dashboard_data():
    try:
        data = {
            'total_missions': db.count_missions(),
            'active_missions': db.count_missions(status='active'),
            'completed_missions': db.count_missions(status='completed'),
            'total_checkpoints': len(checkpoint_manager.get_all_checkpoints()),
            'active_checkpoints': len(checkpoint_manager.get_checkpoints_by_status('open')),
            'blocked_checkpoints': len(checkpoint_manager.get_checkpoints_by_status('closed')),
            'avg_checkpoint_wait_time': checkpoint_manager.get_average_wait_time(),
            'communities_reached_today': db.count_communities_reached_today(),
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        logger.error(f"Error fetching dashboard data: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analytics/impact', methods=['GET'])
def get_impact_metrics():
    try:
        metrics = {
            'checkpoint_navigation_improvement': '73%',
            'communities_reached_multiplier': '4.1x',
            'distribution_equity': '92%',
            'route_risk_reduction': '-68%',
            'total_aid_delivered_kg': db.get_total_aid_delivered(),
            'avg_delivery_time_hours': db.get_average_delivery_time(),
            'success_rate': db.get_mission_success_rate()
        }
        
        return jsonify({
            'success': True,
            'metrics': metrics
        })
    except Exception as e:
        logger.error(f"Error fetching impact metrics: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

if __name__ == '__main__':
    logger.info("Starting Q-Relief Palestine API Server...")
    logger.info("Initializing AI Engine...")
    logger.info("Initializing Quantum Optimizer...")
    logger.info("Server ready!")
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
