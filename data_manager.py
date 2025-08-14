"""
Data Management Module
Handles data storage, retrieval, and persistence
"""

import json
import sqlite3
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import threading

from config import Config


class DataManager:
    """Data management system for inventory tracking."""
    
    def __init__(self, config: Config):
        """Initialize the data manager."""
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Data storage configuration
        self.data_dir = Path(config.get_data_directory())
        self.data_dir.mkdir(exist_ok=True)
        
        # Database setup
        self.db_path = self.data_dir / "inventory.db"
        self.db_lock = threading.Lock()
        
        # Initialize database
        self._initialize_database()
        
        # Data retention settings
        self.retention_days = config.get('data.retention_days', 30)
        
        self.logger.info("Data manager initialized")
    
    def _initialize_database(self):
        """Initialize the SQLite database with required tables."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create detections table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS detections (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        total_products INTEGER,
                        detection_data TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create product_history table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS product_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        product_id TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        count INTEGER NOT NULL,
                        location TEXT,
                        detection_method TEXT,
                        confidence REAL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create alerts table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS alerts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        alert_type TEXT NOT NULL,
                        product_id TEXT NOT NULL,
                        product_name TEXT,
                        message TEXT,
                        severity TEXT,
                        timestamp TEXT NOT NULL,
                        resolved BOOLEAN DEFAULT FALSE,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create system_events table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS system_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_type TEXT NOT NULL,
                        event_data TEXT,
                        timestamp TEXT NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_detections_timestamp 
                    ON detections(timestamp)
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_product_history_product_id 
                    ON product_history(product_id)
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_product_history_timestamp 
                    ON product_history(timestamp)
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_alerts_timestamp 
                    ON alerts(timestamp)
                ''')
                
                conn.commit()
                
            self.logger.info("Database initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing database: {e}")
            raise
    
    def save_detection(self, detection_result: Any):
        """Save detection result to database."""
        try:
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    # Save main detection record
                    detection_data = json.dumps({
                        'total_products': detection_result.total_products,
                        'products_detected': detection_result.products_detected,
                        'low_stock_items': detection_result.low_stock_items,
                        'missing_items': detection_result.missing_items,
                        'misplaced_items': detection_result.misplaced_items
                    })
                    
                    cursor.execute('''
                        INSERT INTO detections (timestamp, total_products, detection_data)
                        VALUES (?, ?, ?)
                    ''', (
                        detection_result.timestamp,
                        detection_result.total_products,
                        detection_data
                    ))
                    
                    detection_id = cursor.lastrowid
                    
                    # Save individual product detections
                    for product_data in detection_result.products_detected:
                        cursor.execute('''
                            INSERT INTO product_history 
                            (product_id, timestamp, count, location, detection_method, confidence)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (
                            product_data['id'],
                            detection_result.timestamp,
                            product_data['count'],
                            product_data.get('location', ''),
                            'combined',  # Detection method
                            0.8  # Default confidence
                        ))
                    
                    conn.commit()
                    
            self.logger.debug(f"Detection saved with ID: {detection_id}")
            
        except Exception as e:
            self.logger.error(f"Error saving detection: {e}")
    
    def save_alert(self, alert_type: str, product_id: str, product_name: str, 
                  message: str, severity: str = 'medium'):
        """Save alert to database."""
        try:
            timestamp = datetime.now().isoformat()
            
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute('''
                        INSERT INTO alerts 
                        (alert_type, product_id, product_name, message, severity, timestamp)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (alert_type, product_id, product_name, message, severity, timestamp))
                    
                    alert_id = cursor.lastrowid
                    conn.commit()
                    
            self.logger.debug(f"Alert saved with ID: {alert_id}")
            return alert_id
            
        except Exception as e:
            self.logger.error(f"Error saving alert: {e}")
            return None
    
    def save_system_event(self, event_type: str, event_data: Dict[str, Any]):
        """Save system event to database."""
        try:
            timestamp = datetime.now().isoformat()
            
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute('''
                        INSERT INTO system_events (event_type, event_data, timestamp)
                        VALUES (?, ?, ?)
                    ''', (event_type, json.dumps(event_data), timestamp))
                    
                    event_id = cursor.lastrowid
                    conn.commit()
                    
            self.logger.debug(f"System event saved with ID: {event_id}")
            return event_id
            
        except Exception as e:
            self.logger.error(f"Error saving system event: {e}")
            return None
    
    def get_detection_history(self, limit: int = 100, 
                            start_date: Optional[str] = None,
                            end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get detection history from database."""
        try:
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    query = '''
                        SELECT id, timestamp, total_products, detection_data, created_at
                        FROM detections
                        WHERE 1=1
                    '''
                    params = []
                    
                    if start_date:
                        query += ' AND timestamp >= ?'
                        params.append(start_date)
                    
                    if end_date:
                        query += ' AND timestamp <= ?'
                        params.append(end_date)
                    
                    query += ' ORDER BY timestamp DESC LIMIT ?'
                    params.append(limit)
                    
                    cursor.execute(query, params)
                    rows = cursor.fetchall()
                    
                    detections = []
                    for row in rows:
                        detection_data = json.loads(row[3]) if row[3] else {}
                        
                        detections.append({
                            'id': row[0],
                            'timestamp': row[1],
                            'total_products': row[2],
                            'detection_data': detection_data,
                            'created_at': row[4]
                        })
                    
                    return detections
                    
        except Exception as e:
            self.logger.error(f"Error getting detection history: {e}")
            return []
    
    def get_product_history(self, product_id: str, 
                           days: int = 7) -> List[Dict[str, Any]]:
        """Get product count history for specified number of days."""
        try:
            start_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute('''
                        SELECT timestamp, count, location, detection_method, confidence
                        FROM product_history
                        WHERE product_id = ? AND timestamp >= ?
                        ORDER BY timestamp DESC
                    ''', (product_id, start_date))
                    
                    rows = cursor.fetchall()
                    
                    history = []
                    for row in rows:
                        history.append({
                            'timestamp': row[0],
                            'count': row[1],
                            'location': row[2],
                            'detection_method': row[3],
                            'confidence': row[4]
                        })
                    
                    return history
                    
        except Exception as e:
            self.logger.error(f"Error getting product history for {product_id}: {e}")
            return []
    
    def get_active_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get active (unresolved) alerts."""
        try:
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute('''
                        SELECT id, alert_type, product_id, product_name, message, 
                               severity, timestamp, created_at
                        FROM alerts
                        WHERE resolved = FALSE
                        ORDER BY created_at DESC
                        LIMIT ?
                    ''', (limit,))
                    
                    rows = cursor.fetchall()
                    
                    alerts = []
                    for row in rows:
                        alerts.append({
                            'id': row[0],
                            'alert_type': row[1],
                            'product_id': row[2],
                            'product_name': row[3],
                            'message': row[4],
                            'severity': row[5],
                            'timestamp': row[6],
                            'created_at': row[7]
                        })
                    
                    return alerts
                    
        except Exception as e:
            self.logger.error(f"Error getting active alerts: {e}")
            return []
    
    def resolve_alert(self, alert_id: int) -> bool:
        """Mark an alert as resolved."""
        try:
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute('''
                        UPDATE alerts
                        SET resolved = TRUE
                        WHERE id = ?
                    ''', (alert_id,))
                    
                    conn.commit()
                    
                    if cursor.rowcount > 0:
                        self.logger.info(f"Alert {alert_id} marked as resolved")
                        return True
                    else:
                        self.logger.warning(f"Alert {alert_id} not found")
                        return False
                        
        except Exception as e:
            self.logger.error(f"Error resolving alert {alert_id}: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        try:
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    # Count records in each table
                    cursor.execute('SELECT COUNT(*) FROM detections')
                    detections_count = cursor.fetchone()[0]
                    
                    cursor.execute('SELECT COUNT(*) FROM product_history')
                    product_history_count = cursor.fetchone()[0]
                    
                    cursor.execute('SELECT COUNT(*) FROM alerts WHERE resolved = FALSE')
                    active_alerts_count = cursor.fetchone()[0]
                    
                    cursor.execute('SELECT COUNT(*) FROM system_events')
                    system_events_count = cursor.fetchone()[0]
                    
                    # Get date range of data
                    cursor.execute('SELECT MIN(timestamp), MAX(timestamp) FROM detections')
                    date_range = cursor.fetchone()
                    
                    return {
                        'detections_count': detections_count,
                        'product_history_count': product_history_count,
                        'active_alerts_count': active_alerts_count,
                        'system_events_count': system_events_count,
                        'data_date_range': {
                            'start': date_range[0],
                            'end': date_range[1]
                        },
                        'database_size': self._get_database_size()
                    }
                    
        except Exception as e:
            self.logger.error(f"Error getting database statistics: {e}")
            return {}
    
    def cleanup_old_data(self):
        """Clean up old data based on retention policy."""
        try:
            cutoff_date = (datetime.now() - timedelta(days=self.retention_days)).isoformat()
            
            with self.db_lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    # Delete old detections
                    cursor.execute('DELETE FROM detections WHERE timestamp < ?', (cutoff_date,))
                    deleted_detections = cursor.rowcount
                    
                    # Delete old product history
                    cursor.execute('DELETE FROM product_history WHERE timestamp < ?', (cutoff_date,))
                    deleted_history = cursor.rowcount
                    
                    # Delete resolved alerts older than 7 days
                    alert_cutoff = (datetime.now() - timedelta(days=7)).isoformat()
                    cursor.execute('''
                        DELETE FROM alerts 
                        WHERE resolved = TRUE AND timestamp < ?
                    ''', (alert_cutoff,))
                    deleted_alerts = cursor.rowcount
                    
                    # Delete old system events
                    cursor.execute('DELETE FROM system_events WHERE timestamp < ?', (cutoff_date,))
                    deleted_events = cursor.rowcount
                    
                    conn.commit()
                    
                    # Vacuum database to reclaim space
                    cursor.execute('VACUUM')
                    
            self.logger.info(
                f"Data cleanup completed: "
                f"detections={deleted_detections}, "
                f"history={deleted_history}, "
                f"alerts={deleted_alerts}, "
                f"events={deleted_events}"
            )
            
        except Exception as e:
            self.logger.error(f"Error during data cleanup: {e}")
    
    def backup_database(self) -> Optional[str]:
        """Create a backup of the database."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = self.data_dir / f"inventory_backup_{timestamp}.db"
            
            with self.db_lock:
                # Simple file copy for backup
                import shutil
                shutil.copy2(self.db_path, backup_filename)
            
            self.logger.info(f"Database backup created: {backup_filename}")
            return str(backup_filename)
            
        except Exception as e:
            self.logger.error(f"Error creating database backup: {e}")
            return None
    
    def _get_database_size(self) -> int:
        """Get database file size in bytes."""
        try:
            return self.db_path.stat().st_size
        except:
            return 0
    
    def export_data(self, format: str = 'json', 
                   start_date: Optional[str] = None,
                   end_date: Optional[str] = None) -> Optional[str]:
        """Export data in specified format."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if format.lower() == 'json':
                return self._export_json(timestamp, start_date, end_date)
            elif format.lower() == 'csv':
                return self._export_csv(timestamp, start_date, end_date)
            else:
                raise ValueError(f"Unsupported export format: {format}")
                
        except Exception as e:
            self.logger.error(f"Error exporting data: {e}")
            return None
    
    def _export_json(self, timestamp: str, start_date: Optional[str], 
                    end_date: Optional[str]) -> str:
        """Export data as JSON."""
        export_filename = self.data_dir / f"inventory_export_{timestamp}.json"
        
        export_data = {
            'export_timestamp': datetime.now().isoformat(),
            'date_range': {'start': start_date, 'end': end_date},
            'detections': self.get_detection_history(1000, start_date, end_date),
            'alerts': self.get_active_alerts(1000)
        }
        
        with open(export_filename, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        return str(export_filename)
    
    def _export_csv(self, timestamp: str, start_date: Optional[str], 
                   end_date: Optional[str]) -> str:
        """Export data as CSV."""
        import csv
        
        export_filename = self.data_dir / f"inventory_export_{timestamp}.csv"
        
        detections = self.get_detection_history(1000, start_date, end_date)
        
        with open(export_filename, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow(['Timestamp', 'Total Products', 'Low Stock Items', 'Missing Items'])
            
            # Write data
            for detection in detections:
                detection_data = detection.get('detection_data', {})
                writer.writerow([
                    detection['timestamp'],
                    detection['total_products'],
                    len(detection_data.get('low_stock_items', [])),
                    len(detection_data.get('missing_items', []))
                ])
        
        return str(export_filename)