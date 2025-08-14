"""
Core Inventory Tracking System
Handles real-time monitoring, detection, and inventory management
"""

import cv2
import time
import threading
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from pathlib import Path

from object_detector import ObjectDetector
from alert_system import AlertSystem
from report_generator import ReportGenerator
from data_manager import DataManager
from config import Config


@dataclass
class Product:
    """Product information structure."""
    id: str
    name: str
    category: str
    shelf_location: str
    min_stock: int
    max_stock: int
    current_count: int = 0
    last_updated: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DetectionResult:
    """Detection result structure."""
    timestamp: str
    total_products: int
    products_detected: List[Dict[str, Any]]
    low_stock_items: List[str]
    missing_items: List[str]
    misplaced_items: List[str]


class InventoryTracker:
    """Main inventory tracking system."""
    
    def __init__(self, config: Config, camera_index: int = 0):
        """Initialize the inventory tracker."""
        self.config = config
        self.camera_index = camera_index
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize components
        self.detector = ObjectDetector(config)
        self.alert_system = AlertSystem(config)
        self.report_generator = ReportGenerator(config)
        self.data_manager = DataManager(config)
        
        # Tracking state
        self.is_monitoring = False
        self.monitoring_thread: Optional[threading.Thread] = None
        self.camera: Optional[cv2.VideoCapture] = None
        self.last_detection: Optional[DetectionResult] = None
        
        # Load product database
        self.products = self._load_products()
        
        self.logger.info("Inventory tracker initialized successfully")
    
    def _load_products(self) -> Dict[str, Product]:
        """Load product database from configuration."""
        products = {}
        product_data = self.config.get_products()
        
        for product_info in product_data:
            product = Product(
                id=product_info['id'],
                name=product_info['name'],
                category=product_info['category'],
                shelf_location=product_info['shelf_location'],
                min_stock=product_info['min_stock'],
                max_stock=product_info['max_stock']
            )
            products[product.id] = product
            
        self.logger.info(f"Loaded {len(products)} products from configuration")
        return products
    
    def start_monitoring(self) -> bool:
        """Start the inventory monitoring process."""
        if self.is_monitoring:
            self.logger.warning("Monitoring is already running")
            return False
        
        try:
            # Initialize camera
            self.camera = cv2.VideoCapture(self.camera_index)
            if not self.camera.isOpened():
                raise RuntimeError(f"Failed to open camera {self.camera_index}")
            
            # Configure camera settings
            self._configure_camera()
            
            # Start monitoring thread
            self.is_monitoring = True
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop,
                daemon=True
            )
            self.monitoring_thread.start()
            
            self.logger.info("Inventory monitoring started")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start monitoring: {e}")
            self.cleanup()
            return False
    
    def stop_monitoring(self) -> bool:
        """Stop the inventory monitoring process."""
        if not self.is_monitoring:
            self.logger.warning("Monitoring is not running")
            return False
        
        self.is_monitoring = False
        
        # Wait for monitoring thread to finish
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5.0)
        
        self.cleanup()
        self.logger.info("Inventory monitoring stopped")
        return True
    
    def cleanup(self):
        """Clean up resources."""
        if self.camera:
            self.camera.release()
            self.camera = None
        cv2.destroyAllWindows()
    
    def _configure_camera(self):
        """Configure camera settings for optimal detection."""
        if not self.camera:
            return
        
        # Set camera properties
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.camera.set(cv2.CAP_PROP_FPS, 30)
        
        # Allow camera to warm up
        time.sleep(2)
        
        self.logger.info("Camera configured successfully")
    
    def _monitoring_loop(self):
        """Main monitoring loop running in separate thread."""
        scan_interval = self.config.get_scan_interval()
        last_scan_time = 0
        
        while self.is_monitoring:
            try:
                current_time = time.time()
                
                # Check if it's time for next scan
                if current_time - last_scan_time >= scan_interval:
                    self._perform_scan()
                    last_scan_time = current_time
                
                # Small sleep to prevent CPU overuse
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(1)  # Wait before retrying
    
    def _perform_scan(self):
        """Perform a single inventory scan."""
        if not self.camera or not self.camera.isOpened():
            self.logger.error("Camera not available for scanning")
            return
        
        try:
            # Capture frame
            ret, frame = self.camera.read()
            if not ret:
                self.logger.warning("Failed to capture frame")
                return
            
            # Perform object detection
            detections = self.detector.detect_products(frame)
            
            # Process detection results
            result = self._process_detections(detections, frame)
            
            # Update product counts
            self._update_product_counts(result)
            
            # Check for alerts
            self._check_alerts(result)
            
            # Save detection result
            self.last_detection = result
            self.data_manager.save_detection(result)
            
            self.logger.debug(f"Scan completed: {result.total_products} products detected")
            
        except Exception as e:
            self.logger.error(f"Error during scan: {e}")
    
    def _process_detections(self, detections: List[Dict], frame) -> DetectionResult:
        """Process raw detection results into structured format."""
        timestamp = datetime.now().isoformat()
        products_detected = []
        low_stock_items = []
        missing_items = []
        misplaced_items = []
        
        # Count products by category/location
        product_counts = {}
        for detection in detections:
            product_id = detection.get('product_id', 'unknown')
            if product_id in product_counts:
                product_counts[product_id] += 1
            else:
                product_counts[product_id] = 1
        
        # Process each product in database
        for product_id, product in self.products.items():
            current_count = product_counts.get(product_id, 0)
            
            # Update product count
            product.current_count = current_count
            product.last_updated = timestamp
            
            # Add to detected products list
            products_detected.append({
                'id': product_id,
                'name': product.name,
                'count': current_count,
                'location': product.shelf_location
            })
            
            # Check for low stock
            if current_count < product.min_stock:
                if current_count == 0:
                    missing_items.append(product_id)
                else:
                    low_stock_items.append(product_id)
        
        # TODO: Implement misplaced item detection logic
        # This would require more sophisticated location tracking
        
        return DetectionResult(
            timestamp=timestamp,
            total_products=sum(product_counts.values()),
            products_detected=products_detected,
            low_stock_items=low_stock_items,
            missing_items=missing_items,
            misplaced_items=misplaced_items
        )
    
    def _update_product_counts(self, result: DetectionResult):
        """Update product counts in the database."""
        for product_data in result.products_detected:
            product_id = product_data['id']
            if product_id in self.products:
                self.products[product_id].current_count = product_data['count']
                self.products[product_id].last_updated = result.timestamp
    
    def _check_alerts(self, result: DetectionResult):
        """Check for alert conditions and send notifications."""
        alerts = []
        
        # Low stock alerts
        for product_id in result.low_stock_items:
            if product_id in self.products:
                product = self.products[product_id]
                alerts.append({
                    'type': 'low_stock',
                    'product_id': product_id,
                    'product_name': product.name,
                    'current_count': product.current_count,
                    'min_stock': product.min_stock
                })
        
        # Missing item alerts
        for product_id in result.missing_items:
            if product_id in self.products:
                product = self.products[product_id]
                alerts.append({
                    'type': 'missing',
                    'product_id': product_id,
                    'product_name': product.name,
                    'location': product.shelf_location
                })
        
        # Send alerts
        if alerts:
            self.alert_system.send_alerts(alerts)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current system status."""
        status = {
            'status': 'monitoring' if self.is_monitoring else 'stopped',
            'total_products': len(self.products),
            'low_stock_count': 0,
            'missing_count': 0,
            'last_scan': 'Never'
        }
        
        if self.last_detection:
            status['low_stock_count'] = len(self.last_detection.low_stock_items)
            status['missing_count'] = len(self.last_detection.missing_items)
            status['last_scan'] = self.last_detection.timestamp
        
        return status
    
    def get_config_info(self) -> Dict[str, Any]:
        """Get configuration information."""
        return {
            'scan_interval': self.config.get_scan_interval(),
            'camera_index': self.camera_index,
            'detection_confidence': self.config.get_detection_confidence(),
            'alert_enabled': self.config.is_alert_enabled(),
            'products_configured': len(self.products)
        }
    
    def generate_daily_report(self) -> str:
        """Generate and return daily inventory report."""
        return self.report_generator.generate_daily_report(
            self.products,
            self.last_detection
        )
    
    def get_product_info(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get information for a specific product."""
        if product_id in self.products:
            return self.products[product_id].to_dict()
        return None
    
    def get_all_products(self) -> List[Dict[str, Any]]:
        """Get information for all products."""
        return [product.to_dict() for product in self.products.values()]