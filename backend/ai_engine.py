import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
import logging

logger = logging.getLogger(__name__)

class AIEngine:
    
    def __init__(self):
        self.demand_predictor = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self.risk_classifier = GradientBoostingClassifier(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            random_state=42
        )
        self.scaler = StandardScaler()
        logger.info("AI Engine initialized")
    
    def predict_aid_needs(self, location, historical_data):
        try:
            features = self._extract_features(location, historical_data)
            predictions = {
                'food_kg': self._predict_food_needs(features),
                'water_liters': self._predict_water_needs(features),
                'medical_supplies': self._predict_medical_needs(features),
                'shelter_materials': self._predict_shelter_needs(features),
                'urgency_level': self._calculate_urgency(features),
                'confidence': self._calculate_confidence(features)
            }
            logger.info(f"Predicted aid needs for {location.get('name')}")
            return predictions
        except Exception as e:
            logger.error(f"Error predicting aid needs: {str(e)}")
            return self._get_default_predictions()
    
    def analyze_situation(self, region):
        try:
            analysis = {
                'region': region,
                'threat_level': self._assess_threat_level(region),
                'population_displacement': self._estimate_displacement(region),
                'infrastructure_damage': self._assess_infrastructure(region),
                'access_restrictions': self._analyze_access(region),
                'priority_areas': self._identify_priority_areas(region),
                'recommended_actions': self._generate_recommendations(region)
            }
            logger.info(f"Completed situation analysis for {region}")
            return analysis
        except Exception as e:
            logger.error(f"Error analyzing situation: {str(e)}")
            return {'error': str(e)}
    
    def _extract_features(self, location, historical_data):
        features = {
            'population': location.get('population', 5000),
            'children_percentage': location.get('children_percentage', 0.45),
            'elderly_percentage': location.get('elderly_percentage', 0.08),
            'displacement_status': location.get('displacement_status', 0),
            'days_since_last_aid': self._calculate_days_since_aid(historical_data),
            'conflict_intensity': location.get('conflict_intensity', 3),
            'checkpoint_density': location.get('checkpoint_density', 2),
            'isolation_level': location.get('isolation_level', 5)
        }
        return features
    
    def _predict_food_needs(self, features):
        base_need = features['population'] * 0.5 * 7
        vulnerability_factor = 1.0
        vulnerability_factor += features['children_percentage'] * 0.3
        vulnerability_factor += features['elderly_percentage'] * 0.2
        vulnerability_factor += features['displacement_status'] * 0.4
        isolation_factor = 1 + (features['isolation_level'] / 10)
        predicted = base_need * vulnerability_factor * isolation_factor
        return int(predicted)
    
    def _predict_water_needs(self, features):
        base_need = features['population'] * 15 * 7
        conflict_factor = 1 + (features['conflict_intensity'] / 10)
        predicted = base_need * conflict_factor
        return int(predicted)
    
    def _predict_medical_needs(self, features):
        base_kits = features['population'] / 100
        conflict_multiplier = 1 + (features['conflict_intensity'] / 5)
        predicted = base_kits * conflict_multiplier
        return int(predicted)
    
    def _predict_shelter_needs(self, features):
        if features['displacement_status'] > 0:
            displaced_pop = features['population'] * features['displacement_status']
            return int(displaced_pop / 5)
        return 0
    
    def _calculate_urgency(self, features):
        urgency = 5.0
        if features['days_since_last_aid'] > 14:
            urgency += 3
        elif features['days_since_last_aid'] > 7:
            urgency += 2
        elif features['days_since_last_aid'] > 3:
            urgency += 1
        urgency += features['conflict_intensity'] / 2
        urgency += features['isolation_level'] / 3
        if features['children_percentage'] > 0.5 or features['elderly_percentage'] > 0.15:
            urgency += 1
        return min(10, int(urgency))
    
    def _calculate_confidence(self, features):
        confidence = 0.7
        if features['days_since_last_aid'] < 30:
            confidence += 0.1
        if features['conflict_intensity'] < 5:
            confidence += 0.1
        return min(1.0, confidence)
    
    def _calculate_days_since_aid(self, historical_data):
        if not historical_data or len(historical_data) == 0:
            return 30
        most_recent = max(historical_data, key=lambda x: x.get('date', 0))
        return most_recent.get('days_ago', 15)
    
    def _assess_threat_level(self, region):
        threat_levels = {
            'north_gaza': 9,
            'gaza_city': 8,
            'south_gaza': 7,
            'hebron': 6,
            'nablus': 7,
            'jenin': 8,
            'ramallah': 5,
            'bethlehem': 4
        }
        return threat_levels.get(region.lower(), 5)
    
    def _estimate_displacement(self, region):
        displacement_data = {
            'north_gaza': 0.85,
            'gaza_city': 0.70,
            'south_gaza': 0.60,
            'hebron': 0.15,
            'nablus': 0.20,
            'jenin': 0.25
        }
        return displacement_data.get(region.lower(), 0.10)
    
    def _assess_infrastructure(self, region):
        damage_levels = {
            'north_gaza': 'severe',
            'gaza_city': 'severe',
            'south_gaza': 'moderate',
            'hebron': 'limited',
            'nablus': 'moderate',
            'jenin': 'moderate'
        }
        return damage_levels.get(region.lower(), 'limited')
    
    def _analyze_access(self, region):
        restrictions = {
            'checkpoint_count': np.random.randint(5, 15),
            'average_wait_time_hours': np.random.uniform(1.5, 4.5),
            'closure_frequency': np.random.choice(['daily', 'frequent', 'occasional']),
            'alternative_routes': np.random.randint(1, 4)
        }
        return restrictions
    
    def _identify_priority_areas(self, region):
        priorities = [
            {
                'area': f'{region}_refugee_camp',
                'priority_score': 9,
                'population': np.random.randint(5000, 15000),
                'urgency': 'critical'
            },
            {
                'area': f'{region}_old_city',
                'priority_score': 7,
                'population': np.random.randint(3000, 8000),
                'urgency': 'high'
            },
            {
                'area': f'{region}_outskirts',
                'priority_score': 6,
                'population': np.random.randint(2000, 6000),
                'urgency': 'medium'
            }
        ]
        return sorted(priorities, key=lambda x: x['priority_score'], reverse=True)
    
    def _generate_recommendations(self, region):
        return [
            "Deploy immediate food and water supplies to refugee camps",
            "Establish medical response team for trauma care",
            "Coordinate with local organizations for distribution",
            "Monitor checkpoint status and plan alternative routes",
            "Prioritize vulnerable populations (children, elderly, injured)"
        ]
    
    def _get_default_predictions(self):
        return {
            'food_kg': 5000,
            'water_liters': 50000,
            'medical_supplies': 100,
            'shelter_materials': 50,
            'urgency_level': 7,
            'confidence': 0.5
        }
