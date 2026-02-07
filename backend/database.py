import json
import os
from datetime import datetime, timedelta
import logging
import uuid

logger = logging.getLogger(__name__)


class Database:
    
    def __init__(self, data_dir='data'):
        self.data_dir = data_dir
        self.missions = []
        self.checkpoints_history = []
        self.deliveries = []
        self.analytics = {}
        
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        
        self._load_data()
        
        logger.info("Database initialized")
    
    def _load_data(self):
        try:
            missions_file = os.path.join(self.data_dir, 'missions.json')
            if os.path.exists(missions_file):
                with open(missions_file, 'r') as f:
                    self.missions = json.load(f)
                logger.info(f"Loaded {len(self.missions)} missions")
            
            checkpoints_file = os.path.join(self.data_dir, 'checkpoints_history.json')
            if os.path.exists(checkpoints_file):
                with open(checkpoints_file, 'r') as f:
                    self.checkpoints_history = json.load(f)
            
            deliveries_file = os.path.join(self.data_dir, 'deliveries.json')
            if os.path.exists(deliveries_file):
                with open(deliveries_file, 'r') as f:
                    self.deliveries = json.load(f)
            
        except Exception as e:
            logger.error(f"Error loading data: {str(e)}")
    
    def _save_data(self):
        try:
            with open(os.path.join(self.data_dir, 'missions.json'), 'w') as f:
                json.dump(self.missions, f, indent=2)
            
            with open(os.path.join(self.data_dir, 'checkpoints_history.json'), 'w') as f:
                json.dump(self.checkpoints_history, f, indent=2)
            
            with open(os.path.join(self.data_dir, 'deliveries.json'), 'w') as f:
                json.dump(self.deliveries, f, indent=2)
            
        except Exception as e:
            logger.error(f"Error saving data: {str(e)}")
    
    def generate_mission_id(self):
        return f"M{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"
    
    def save_mission(self, mission):
        self.missions.append(mission)
        self._save_data()
        logger.info(f"Mission {mission['mission_id']} saved")
        return mission
    
    def get_mission(self, mission_id):
        for mission in self.missions:
            if mission['mission_id'] == mission_id:
                return mission
        return None
    
    def update_mission(self, mission_id, updated_data):
        for i, mission in enumerate(self.missions):
            if mission['mission_id'] == mission_id:
                self.missions[i].update(updated_data)
                self._save_data()
                logger.info(f"Mission {mission_id} updated")
                return self.missions[i]
        return None
    
    def get_all_missions(self):
        return self.missions
    
    def count_missions(self, status=None):
        if status:
            return len([m for m in self.missions if m.get('status') == status])
        return len(self.missions)
    
    def get_recent_missions(self, limit=10):
        sorted_missions = sorted(
            self.missions,
            key=lambda x: x.get('created_at', ''),
            reverse=True
        )
        return sorted_missions[:limit]
    
    def log_checkpoint_event(self, checkpoint_id, event_type, data):
        event = {
            'id': str(uuid.uuid4()),
            'checkpoint_id': checkpoint_id,
            'event_type': event_type,
            'data': data,
            'timestamp': datetime.now().isoformat()
        }
        self.checkpoints_history.append(event)
        self._save_data()
        return event
    
    def get_checkpoint_history(self, checkpoint_id, days=7):
        cutoff_date = datetime.now() - timedelta(days=days)
        
        history = [
            event for event in self.checkpoints_history
            if event['checkpoint_id'] == checkpoint_id
            and datetime.fromisoformat(event['timestamp']) > cutoff_date
        ]
        
        return sorted(history, key=lambda x: x['timestamp'], reverse=True)
    
    def record_delivery(self, mission_id, location, items):
        delivery = {
            'id': str(uuid.uuid4()),
            'mission_id': mission_id,
            'location': location,
            'items': items,
            'timestamp': datetime.now().isoformat(),
            'delivered_by': 'system'
        }
        self.deliveries.append(delivery)
        self._save_data()
        logger.info(f"Delivery recorded for mission {mission_id}")
        return delivery
    
    def get_deliveries_by_mission(self, mission_id):
        return [d for d in self.deliveries if d['mission_id'] == mission_id]
    
    def count_deliveries_today(self):
        today = datetime.now().date()
        return len([
            d for d in self.deliveries
            if datetime.fromisoformat(d['timestamp']).date() == today
        ])
    
    def count_communities_reached_today(self):
        today = datetime.now().date()
        communities = set()
        
        for delivery in self.deliveries:
            if datetime.fromisoformat(delivery['timestamp']).date() == today:
                communities.add(delivery['location'])
        
        return len(communities)
    
    def get_total_aid_delivered(self):
        total = 0
        for delivery in self.deliveries:
            for item in delivery.get('items', []):
                if item.get('unit') == 'kg':
                    total += item.get('quantity', 0)
        return int(total)
    
    def get_average_delivery_time(self):
        completed_missions = [
            m for m in self.missions 
            if m.get('status') == 'completed' 
            and 'completion_time' in m
        ]
        
        if not completed_missions:
            return 0
        
        total_time = sum(m.get('completion_time', 0) for m in completed_missions)
        return round(total_time / len(completed_missions), 2)
    
    def get_mission_success_rate(self):
        if not self.missions:
            return 0
        
        completed = len([m for m in self.missions if m.get('status') == 'completed'])
        total = len(self.missions)
        
        return round((completed / total) * 100, 1)
    
    def get_dashboard_stats(self):
        return {
            'total_missions': len(self.missions),
            'active_missions': self.count_missions('active'),
            'completed_missions': self.count_missions('completed'),
            'pending_missions': self.count_missions('pending'),
            'failed_missions': self.count_missions('failed'),
            'total_deliveries': len(self.deliveries),
            'deliveries_today': self.count_deliveries_today(),
            'communities_reached_today': self.count_communities_reached_today(),
            'total_aid_delivered_kg': self.get_total_aid_delivered(),
            'avg_delivery_time_hours': self.get_average_delivery_time(),
            'success_rate': self.get_mission_success_rate()
        }
    
    def get_mission_stats_by_region(self):
        stats = {}
        
        for mission in self.missions:
            region = mission.get('region', 'unknown')
            
            if region not in stats:
                stats[region] = {
                    'total': 0,
                    'completed': 0,
                    'active': 0,
                    'pending': 0
                }
            
            stats[region]['total'] += 1
            status = mission.get('status', 'unknown')
            if status in stats[region]:
                stats[region][status] += 1
        
        return stats
    
    def get_checkpoint_usage_stats(self):
        stats = {}
        
        for event in self.checkpoints_history:
            cp_id = event['checkpoint_id']
            
            if cp_id not in stats:
                stats[cp_id] = {
                    'total_events': 0,
                    'closures': 0,
                    'openings': 0,
                    'status_changes': 0
                }
            
            stats[cp_id]['total_events'] += 1
            
            event_type = event.get('event_type', '')
            if 'close' in event_type.lower():
                stats[cp_id]['closures'] += 1
            elif 'open' in event_type.lower():
                stats[cp_id]['openings'] += 1
            elif 'status' in event_type.lower():
                stats[cp_id]['status_changes'] += 1
        
        return stats
    
    def search_missions(self, query, field='name'):
        results = []
        query_lower = query.lower()
        
        for mission in self.missions:
            if field in mission:
                if query_lower in str(mission[field]).lower():
                    results.append(mission)
        
        return results
    
    def filter_missions(self, filters):
        results = self.missions
        
        for key, value in filters.items():
            results = [m for m in results if m.get(key) == value]
        
        return results
    
    def cleanup_old_data(self, days=90):
        cutoff_date = datetime.now() - timedelta(days=days)
        
        self.checkpoints_history = [
            event for event in self.checkpoints_history
            if datetime.fromisoformat(event['timestamp']) > cutoff_date
        ]
        
        self.missions = [
            mission for mission in self.missions
            if mission.get('status') != 'completed'
            or datetime.fromisoformat(mission.get('created_at', datetime.now().isoformat())) > cutoff_date
        ]
        
        self._save_data()
        logger.info(f"Cleaned up data older than {days} days")
    
    def create_backup(self):
        backup_file = os.path.join(
            self.data_dir,
            f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        backup_data = {
            'missions': self.missions,
            'checkpoints_history': self.checkpoints_history,
            'deliveries': self.deliveries,
            'timestamp': datetime.now().isoformat()
        }
        
        with open(backup_file, 'w') as f:
            json.dump(backup_data, f, indent=2)
        
        logger.info(f"Backup created: {backup_file}")
        return backup_file
    
    def restore_from_backup(self, backup_file):
        try:
            with open(backup_file, 'r') as f:
                backup_data = json.load(f)
            
            self.missions = backup_data.get('missions', [])
            self.checkpoints_history = backup_data.get('checkpoints_history', [])
            self.deliveries = backup_data.get('deliveries', [])
            
            self._save_data()
            logger.info(f"Data restored from: {backup_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error restoring backup: {str(e)}")
            return False
