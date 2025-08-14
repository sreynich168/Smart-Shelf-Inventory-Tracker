"""
Configuration Management Module
Handles application configuration and settings
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional


class Config:
    """Configuration management for the Smart Shelf Inventory Tracker."""
    
    def __init__(self, config_file: str = "config.json"):
        """Initialize configuration from file."""
        self.config_file = Path(config_file)
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Default configuration
        self.default_config = {
            "system": {
                "scan_interval": 5,  # seconds
                "detection_confidence": 0.5,
                "enable_gui": True,
                "debug_mode": False
            },
            "camera": {
                "index": 0,
                "resolution": [1280, 720],
                "fps": 30
            },
            "detection": {
                "method": "combined",  # color, template, contour, edge, combined
                "nms_threshold": 0.4,
                "min_area": 500,
                "max_detections": 50
            },
            "alerts": {
                "enabled": True,
                "methods": ["console", "file"],
                "cooldown_minutes": 60,
                "email": {
                    "enabled": False,
                    "smtp_server": "smtp.gmail.com",
                    "smtp_port": 587,
                    "username": "",
                    "password": "",
                    "from_email": "inventory@example.com",
                    "to_emails": ["manager@example.com"]
                },
                "file": {
                    "enabled": True,
                    "directory": "alerts"
                }
            },
            "reports": {
                "directory": "reports",
                "auto_generate": True,
                "daily_time": "18:00",
                "weekly_day": "sunday"
            },
            "data": {
                "storage_directory": "data",
                "backup_enabled": True,
                "retention_days": 30
            },
            "products": [
                {
                    "id": "coca_cola_can",
                    "name": "Coca Cola Can",
                    "category": "Beverages",
                    "shelf_location": "A1-Top",
                    "min_stock": 10,
                    "max_stock": 50
                },
                {
                    "id": "pepsi_bottle",
                    "name": "Pepsi 500ml Bottle",
                    "category": "Beverages",
                    "shelf_location": "A1-Middle",
                    "min_stock": 8,
                    "max_stock": 40
                },
                {
                    "id": "bread_loaf",
                    "name": "White Bread Loaf",
                    "category": "Bakery",
                    "shelf_location": "B2-Top",
                    "min_stock": 5,
                    "max_stock": 25
                },
                {
                    "id": "milk_carton",
                    "name": "Milk 1L Carton",
                    "category": "Dairy",
                    "shelf_location": "C1-Bottom",
                    "min_stock": 12,
                    "max_stock": 48
                },
                {
                    "id": "cereal_box",
                    "name": "Cornflakes Cereal Box",
                    "category": "Breakfast",
                    "shelf_location": "D3-Middle",
                    "min_stock": 6,
                    "max_stock": 30
                }
            ]
        }
        
        # Load configuration
        self.config = self._load_config()
        
        self.logger.info(f"Configuration loaded from {self.config_file}")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    loaded_config = json.load(f)
                
                # Merge with defaults to ensure all keys exist
                config = self._merge_configs(self.default_config, loaded_config)
                
                self.logger.info("Configuration loaded from file")
                return config
            else:
                # Create default config file
                self._save_config(self.default_config)
                self.logger.info("Created default configuration file")
                return self.default_config.copy()
                
        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            self.logger.info("Using default configuration")
            return self.default_config.copy()
    
    def _merge_configs(self, default: Dict[str, Any], loaded: Dict[str, Any]) -> Dict[str, Any]:
        """Merge loaded configuration with defaults."""
        merged = default.copy()
        
        for key, value in loaded.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self._merge_configs(merged[key], value)
            else:
                merged[key] = value
        
        return merged
    
    def _save_config(self, config: Dict[str, Any]):
        """Save configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            self.logger.info("Configuration saved to file")
            
        except Exception as e:
            self.logger.error(f"Error saving configuration: {e}")
    
    def save(self):
        """Save current configuration to file."""
        self._save_config(self.config)
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation (e.g., 'system.scan_interval')."""
        keys = key_path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            self.logger.warning(f"Configuration key not found: {key_path}")
            return default
    
    def set(self, key_path: str, value: Any):
        """Set configuration value using dot notation."""
        keys = key_path.split('.')
        config = self.config
        
        try:
            for key in keys[:-1]:
                if key not in config:
                    config[key] = {}
                config = config[key]
            
            config[keys[-1]] = value
            self.logger.debug(f"Configuration updated: {key_path} = {value}")
            
        except Exception as e:
            self.logger.error(f"Error setting configuration: {e}")
    
    # Convenience methods for common configuration values
    def get_scan_interval(self) -> int:
        """Get scan interval in seconds."""
        return self.get('system.scan_interval', 5)
    
    def get_detection_confidence(self) -> float:
        """Get detection confidence threshold."""
        return self.get('detection.confidence', 0.5)
    
    def is_alert_enabled(self) -> bool:
        """Check if alerts are enabled."""
        return self.get('alerts.enabled', True)
    
    def get_alert_config(self) -> Dict[str, Any]:
        """Get alert configuration."""
        return self.get('alerts', {})
    
    def get_camera_config(self) -> Dict[str, Any]:
        """Get camera configuration."""
        return self.get('camera', {})
    
    def get_products(self) -> List[Dict[str, Any]]:
        """Get product configuration."""
        return self.get('products', [])
    
    def get_reports_directory(self) -> str:
        """Get reports directory path."""
        return self.get('reports.directory', 'reports')
    
    def get_data_directory(self) -> str:
        """Get data storage directory path."""
        return self.get('data.storage_directory', 'data')
    
    def is_gui_enabled(self) -> bool:
        """Check if GUI is enabled."""
        return self.get('system.enable_gui', True)
    
    def is_debug_mode(self) -> bool:
        """Check if debug mode is enabled."""
        return self.get('system.debug_mode', False)
    
    def add_product(self, product: Dict[str, Any]):
        """Add a new product to configuration."""
        products = self.get_products()
        
        # Check if product ID already exists
        existing_ids = [p['id'] for p in products]
        if product['id'] in existing_ids:
            raise ValueError(f"Product ID '{product['id']}' already exists")
        
        products.append(product)
        self.set('products', products)
        
        self.logger.info(f"Added product: {product['name']}")
    
    def remove_product(self, product_id: str) -> bool:
        """Remove a product from configuration."""
        products = self.get_products()
        
        for i, product in enumerate(products):
            if product['id'] == product_id:
                removed_product = products.pop(i)
                self.set('products', products)
                self.logger.info(f"Removed product: {removed_product['name']}")
                return True
        
        self.logger.warning(f"Product not found: {product_id}")
        return False
    
    def update_product(self, product_id: str, updates: Dict[str, Any]) -> bool:
        """Update a product in configuration."""
        products = self.get_products()
        
        for product in products:
            if product['id'] == product_id:
                product.update(updates)
                self.set('products', products)
                self.logger.info(f"Updated product: {product_id}")
                return True
        
        self.logger.warning(f"Product not found: {product_id}")
        return False
    
    def validate_config(self) -> List[str]:
        """Validate configuration and return list of issues."""
        issues = []
        
        # Check required sections
        required_sections = ['system', 'camera', 'detection', 'alerts', 'products']
        for section in required_sections:
            if section not in self.config:
                issues.append(f"Missing configuration section: {section}")
        
        # Validate scan interval
        scan_interval = self.get_scan_interval()
        if not isinstance(scan_interval, int) or scan_interval < 1:
            issues.append("Invalid scan_interval: must be positive integer")
        
        # Validate detection confidence
        confidence = self.get_detection_confidence()
        if not isinstance(confidence, (int, float)) or not 0 < confidence <= 1:
            issues.append("Invalid detection_confidence: must be between 0 and 1")
        
        # Validate products
        products = self.get_products()
        if not isinstance(products, list):
            issues.append("Products configuration must be a list")
        else:
            product_ids = set()
            for i, product in enumerate(products):
                if not isinstance(product, dict):
                    issues.append(f"Product {i}: must be a dictionary")
                    continue
                
                required_fields = ['id', 'name', 'category', 'shelf_location', 'min_stock', 'max_stock']
                for field in required_fields:
                    if field not in product:
                        issues.append(f"Product {i}: missing field '{field}'")
                
                # Check for duplicate IDs
                if 'id' in product:
                    if product['id'] in product_ids:
                        issues.append(f"Duplicate product ID: {product['id']}")
                    product_ids.add(product['id'])
                
                # Validate stock levels
                if 'min_stock' in product and 'max_stock' in product:
                    if not isinstance(product['min_stock'], int) or product['min_stock'] < 0:
                        issues.append(f"Product {product.get('id', i)}: invalid min_stock")
                    if not isinstance(product['max_stock'], int) or product['max_stock'] < 0:
                        issues.append(f"Product {product.get('id', i)}: invalid max_stock")
                    if (isinstance(product['min_stock'], int) and 
                        isinstance(product['max_stock'], int) and 
                        product['min_stock'] > product['max_stock']):
                        issues.append(f"Product {product.get('id', i)}: min_stock > max_stock")
        
        return issues