import logging
from datetime import datetime, timedelta
import random

logger = logging.getLogger(__name__)


class CheckpointManager:
    
    def __init__(self, database):
        self.db = database
        self.checkpoints = self._initialize_checkpoints()
        logger.info(f"Checkpoint Manager initialized with {len(self.checkpoints)} checkpoints")
    
    def _initialize_checkpoints(self):
        checkpoints = [
            {
                'id': 'CP001',
                'name': 'Qalandiya Checkpoint',
                'coordinates': [31.9167, 35.2019],
                'region': 'Ramallah',
                'status': 'open',
                'wait_time_minutes': 45,
                'type': 'major',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 15000
            },
            {
                'id': 'CP002',
                'name': 'Huwara Checkpoint',
                'coordinates': [32.1842, 35.2875],
                'region': 'Nablus',
                'status': 'open',
                'wait_time_minutes': 60,
                'type': 'major',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 8000
            },
            {
                'id': 'CP003',
                'name': 'Container Checkpoint',
                'coordinates': [31.7833, 35.2167],
                'region': 'Bethlehem',
                'status': 'open',
                'wait_time_minutes': 30,
                'type': 'major',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 10000
            },
            {
                'id': 'CP004',
                'name': 'Beit El Checkpoint',
                'coordinates': [31.9333, 35.2167],
                'region': 'Ramallah',
                'status': 'open',
                'wait_time_minutes': 25,
                'type': 'medium',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 5000
            },
            {
                'id': 'CP005',
                'name': 'DCO Checkpoint',
                'coordinates': [31.5500, 35.0833],
                'region': 'Hebron',
                'status': 'partial',
                'wait_time_minutes': 90,
                'type': 'major',
                'crossing_frequency': 'restricted',
                'average_daily_traffic': 3000
            },
            {
                'id': 'CP006',
                'name': 'Jalamah Checkpoint',
                'coordinates': [32.4667, 35.1833],
                'region': 'Jenin',
                'status': 'open',
                'wait_time_minutes': 40,
                'type': 'major',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 6000
            },
            {
                'id': 'CP007',
                'name': 'Al-Jalama Checkpoint',
                'coordinates': [32.4500, 35.1500],
                'region': 'Jenin',
                'status': 'closed',
                'wait_time_minutes': None,
                'type': 'medium',
                'crossing_frequency': 'irregular',
                'average_daily_traffic': 0
            },
            {
                'id': 'CP008',
                'name': 'Erez Crossing',
                'coordinates': [31.5333, 34.5167],
                'region': 'North Gaza',
                'status': 'restricted',
                'wait_time_minutes': 180,
                'type': 'international',
                'crossing_frequency': 'very_restricted',
                'average_daily_traffic': 200
            },
            {
                'id': 'CP009',
                'name': 'Kerem Shalom Crossing',
                'coordinates': [31.2333, 34.4667],
                'region': 'South Gaza',
                'status': 'partial',
                'wait_time_minutes': 120,
                'type': 'commercial',
                'crossing_frequency': 'restricted',
                'average_daily_traffic': 500
            },
            {
                'id': 'CP010',
                'name': 'Bethlehem 300 Checkpoint',
                'coordinates': [31.7167, 35.2000],
                'region': 'Bethlehem',
                'status': 'open',
                'wait_time_minutes': 35,
                'type': 'major',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 12000
            },
            {
                'id': 'CP011',
                'name': 'Ennab Checkpoint',
                'coordinates': [32.2167, 35.2833],
                'region': 'Tulkarm',
                'status': 'open',
                'wait_time_minutes': 20,
                'type': 'medium',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 4000
            },
            {
                'id': 'CP012',
                'name': 'Zatara Checkpoint',
                'coordinates': [32.0833, 35.1667],
                'region': 'Nablus',
                'status': 'open',
                'wait_time_minutes': 50,
                'type': 'major',
                'crossing_frequency': 'daily',
                'average_daily_traffic': 9000
            }
        ]
        
        for cp in checkpoints:
            cp['last_updated'] = datetime.now().isoformat()
            cp['next_update_due'] = (datetime.now() + timedelta(minutes=15)).isoformat()
        
        return checkpoints
    
    def get_all_checkpoints(self):
        return self.checkpoints
    
    def get_checkpoint(self, checkpoint_id):
        for cp in self.checkpoints:
            if cp['id'] == checkpoint_id:
                return cp
        return None
    
    def get_checkpoints_by_status(self, status):
        return [cp for cp in self.checkpoints if cp['status'] == status]
    
    def get_checkpoints_by_region(self, region):
        return [cp for cp in self.checkpoints if cp['region'].lower() == region.lower()]
    
    def update_checkpoint(self, checkpoint_id, status=None, wait_time=None):
        checkpoint = self.get_checkpoint(checkpoint_id)
        
        if not checkpoint:
            logger.error(f"Checkpoint {checkpoint_id} not found")
            return None
        
        if status:
            old_status = checkpoint['status']
            checkpoint['status'] = status
            logger.info(f"Checkpoint {checkpoint_id} status: {old_status} -> {status}")
        
        if wait_time is not None:
            checkpoint['wait_time_minutes'] = wait_time
            logger.info(f"Checkpoint {checkpoint_id} wait time: {wait_time} minutes")
        
        checkpoint['last_updated'] = datetime.now().isoformat()
        checkpoint['next_update_due'] = (datetime.now() + timedelta(minutes=15)).isoformat()
        
        return checkpoint
    
    def predict_wait_time(self, checkpoint_id, time_of_day=None):
        checkpoint = self.get_checkpoint(checkpoint_id)
        
        if not checkpoint:
            return None
        
        base_wait = checkpoint.get('wait_time_minutes', 30)
        
        if time_of_day:
            if 7 <= time_of_day <= 9 or 16 <= time_of_day <= 18:
                base_wait = int(base_wait * 1.5)
            elif 22 <= time_of_day or time_of_day <= 5:
                base_wait = int(base_wait * 0.7)
        
        variation = random.uniform(0.8, 1.2)
        predicted = int(base_wait * variation)
        
        return predicted
    
    def get_average_wait_time(self):
        open_checkpoints = [
            cp for cp in self.checkpoints 
            if cp['status'] == 'open' and cp['wait_time_minutes'] is not None
        ]
        
        if not open_checkpoints:
            return 0
        
        total_wait = sum(cp['wait_time_minutes'] for cp in open_checkpoints)
        return round(total_wait / len(open_checkpoints), 1)
    
    def get_alternative_routes(self, blocked_checkpoint_id):
        blocked = self.get_checkpoint(blocked_checkpoint_id)
        
        if not blocked:
            return []
        
        region_checkpoints = self.get_checkpoints_by_region(blocked['region'])
        
        alternatives = [
            cp for cp in region_checkpoints 
            if cp['id'] != blocked_checkpoint_id 
            and cp['status'] in ['open', 'partial']
        ]
        
        alternatives.sort(key=lambda x: x.get('wait_time_minutes', 999))
        
        return alternatives
    
    def simulate_realtime_updates(self):
        for checkpoint in self.checkpoints:
            if random.random() < 0.1:
                current_status = checkpoint['status']
                
                if current_status == 'open':
                    if random.random() < 0.3:
                        checkpoint['status'] = random.choice(['partial', 'closed'])
                
                elif current_status == 'closed':
                    if random.random() < 0.6:
                        checkpoint['status'] = 'partial'
                
                elif current_status == 'partial':
                    if random.random() < 0.5:
                        checkpoint['status'] = 'open'
                    else:
                        checkpoint['status'] = 'closed'
            
            if checkpoint['status'] == 'open' and checkpoint['wait_time_minutes']:
                variation = random.uniform(0.9, 1.1)
                checkpoint['wait_time_minutes'] = int(
                    checkpoint['wait_time_minutes'] * variation
                )
            
            checkpoint['last_updated'] = datetime.now().isoformat()
    
    def get_checkpoint_statistics(self):
        total = len(self.checkpoints)
        open_count = len([cp for cp in self.checkpoints if cp['status'] == 'open'])
        closed_count = len([cp for cp in self.checkpoints if cp['status'] == 'closed'])
        partial_count = len([cp for cp in self.checkpoints if cp['status'] == 'partial'])
        restricted_count = len([cp for cp in self.checkpoints if cp['status'] == 'restricted'])
        
        return {
            'total_checkpoints': total,
            'open': open_count,
            'closed': closed_count,
            'partial': partial_count,
            'restricted': restricted_count,
            'average_wait_time_minutes': self.get_average_wait_time(),
            'most_congested': self._get_most_congested(),
            'least_congested': self._get_least_congested()
        }
    
    def _get_most_congested(self):
        open_cps = [cp for cp in self.checkpoints if cp['status'] == 'open']
        if not open_cps:
            return None
        
        most_congested = max(open_cps, key=lambda x: x.get('wait_time_minutes', 0))
        return {
            'id': most_congested['id'],
            'name': most_congested['name'],
            'wait_time_minutes': most_congested['wait_time_minutes']
        }
    
    def _get_least_congested(self):
        open_cps = [cp for cp in self.checkpoints if cp['status'] == 'open']
        if not open_cps:
            return None
        
        least_congested = min(open_cps, key=lambda x: x.get('wait_time_minutes', 999))
        return {
            'id': least_congested['id'],
            'name': least_congested['name'],
            'wait_time_minutes': least_congested['wait_time_minutes']
        }
