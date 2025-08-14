"""
Utility Functions
Common helper functions and utilities
"""

import logging
import sys
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import json
import cv2
import numpy as np


def setup_logging(level: int = logging.INFO, log_file: Optional[str] = None):
    """Setup logging configuration."""
    
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Default log file
    if log_file is None:
        log_file = logs_dir / "inventory_tracker.log"
    
    # Configure logging format
    log_format = (
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        format=log_format,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Set specific logger levels
    logging.getLogger('PIL').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    
    logger = logging.getLogger(__name__)
    logger.info(f"Logging initialized - Level: {logging.getLevelName(level)}")


def validate_camera_index(camera_index: int) -> bool:
    """Validate if the camera index is available."""
    try:
        cap = cv2.VideoCapture(camera_index)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            return ret
        return False
    except:
        return False


def get_available_cameras() -> List[int]:
    """Get list of available camera indices."""
    available_cameras = []
    
    # Check cameras 0-9
    for i in range(10):
        if validate_camera_index(i):
            available_cameras.append(i)
    
    return available_cameras


def create_directory_structure():
    """Create the necessary directory structure for the application."""
    directories = [
        "data",
        "reports", 
        "alerts",
        "logs",
        "templates",
        "config"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    
    return directories


def load_json_file(file_path: str) -> Optional[Dict[str, Any]]:
    """Safely load a JSON file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logging.warning(f"JSON file not found: {file_path}")
        return None
    except json.JSONDecodeError as e:
        logging.error(f"Invalid JSON in file {file_path}: {e}")
        return None
    except Exception as e:
        logging.error(f"Error loading JSON file {file_path}: {e}")
        return None


def save_json_file(data: Dict[str, Any], file_path: str) -> bool:
    """Safely save data to a JSON file."""
    try:
        # Ensure directory exists
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        return True
    except Exception as e:
        logging.error(f"Error saving JSON file {file_path}: {e}")
        return False


def format_timestamp(timestamp: str) -> str:
    """Format ISO timestamp to readable format."""
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return timestamp


def calculate_detection_metrics(detections: List[Dict[str, Any]]) -> Dict[str, float]:
    """Calculate metrics from detection results."""
    if not detections:
        return {
            'average_confidence': 0.0,
            'detection_density': 0.0,
            'method_distribution': {}
        }
    
    # Calculate average confidence
    confidences = [d.get('confidence', 0) for d in detections]
    avg_confidence = sum(confidences) / len(confidences)
    
    # Calculate detection density (detections per area)
    total_area = sum(d.get('area', 0) for d in detections)
    detection_density = len(detections) / max(total_area, 1)
    
    # Method distribution
    methods = {}
    for detection in detections:
        method = detection.get('method', 'unknown')
        methods[method] = methods.get(method, 0) + 1
    
    return {
        'average_confidence': avg_confidence,
        'detection_density': detection_density,
        'method_distribution': methods
    }


def validate_product_data(product: Dict[str, Any]) -> List[str]:
    """Validate product data and return list of errors."""
    errors = []
    
    required_fields = ['id', 'name', 'category', 'shelf_location', 'min_stock', 'max_stock']
    
    for field in required_fields:
        if field not in product:
            errors.append(f"Missing required field: {field}")
        elif not product[field]:
            errors.append(f"Empty value for field: {field}")
    
    # Validate stock levels
    if 'min_stock' in product and 'max_stock' in product:
        try:
            min_stock = int(product['min_stock'])
            max_stock = int(product['max_stock'])
            
            if min_stock < 0:
                errors.append("min_stock cannot be negative")
            if max_stock < 0:
                errors.append("max_stock cannot be negative")
            if min_stock > max_stock:
                errors.append("min_stock cannot be greater than max_stock")
                
        except (ValueError, TypeError):
            errors.append("min_stock and max_stock must be integers")
    
    # Validate ID format
    if 'id' in product:
        product_id = str(product['id'])
        if not product_id.replace('_', '').replace('-', '').isalnum():
            errors.append("Product ID can only contain letters, numbers, hyphens, and underscores")
    
    return errors


def resize_image_maintain_aspect(image: np.ndarray, target_width: int, 
                                target_height: int) -> np.ndarray:
    """Resize image while maintaining aspect ratio."""
    h, w = image.shape[:2]
    
    # Calculate scaling factor
    scale = min(target_width / w, target_height / h)
    
    # Calculate new dimensions
    new_w = int(w * scale)
    new_h = int(h * scale)
    
    # Resize image
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    return resized


def create_detection_visualization(image: np.ndarray, 
                                 detections: List[Dict[str, Any]]) -> np.ndarray:
    """Create visualization of detections on image."""
    if not detections:
        return image.copy()
    
    vis_image = image.copy()
    
    # Define colors for different detection methods
    method_colors = {
        'color': (0, 255, 0),      # Green
        'template': (255, 0, 0),   # Blue
        'contour': (0, 0, 255),    # Red
        'edge': (255, 255, 0),     # Cyan
        'combined': (255, 0, 255)  # Magenta
    }
    
    for detection in detections:
        x, y, w, h = detection.get('bbox', (0, 0, 0, 0))
        confidence = detection.get('confidence', 0)
        method = detection.get('method', 'unknown')
        product_id = detection.get('product_id', 'unknown')
        
        # Get color for detection method
        color = method_colors.get(method, (128, 128, 128))
        
        # Draw bounding box
        cv2.rectangle(vis_image, (x, y), (x + w, y + h), color, 2)
        
        # Draw label
        label = f"{product_id} ({confidence:.2f})"
        label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
        
        # Draw label background
        cv2.rectangle(vis_image, (x, y - label_size[1] - 10), 
                     (x + label_size[0], y), color, -1)
        
        # Draw label text
        cv2.putText(vis_image, label, (x, y - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    return vis_image


def check_system_requirements() -> Dict[str, bool]:
    """Check if system requirements are met."""
    requirements = {
        'opencv_available': False,
        'camera_available': False,
        'write_permissions': False,
        'sufficient_memory': False
    }
    
    # Check OpenCV
    try:
        import cv2
        requirements['opencv_available'] = True
    except ImportError:
        pass
    
    # Check camera
    available_cameras = get_available_cameras()
    requirements['camera_available'] = len(available_cameras) > 0
    
    # Check write permissions
    try:
        test_file = Path("test_permissions.tmp")
        test_file.write_text("test")
        test_file.unlink()
        requirements['write_permissions'] = True
    except:
        pass
    
    # Check memory (simplified check)
    try:
        import psutil
        memory = psutil.virtual_memory()
        requirements['sufficient_memory'] = memory.available > 1024 * 1024 * 1024  # 1GB
    except ImportError:
        # Fallback - assume sufficient memory
        requirements['sufficient_memory'] = True
    
    return requirements


def generate_sample_config() -> Dict[str, Any]:
    """Generate a sample configuration file."""
    return {
        "system": {
            "scan_interval": 5,
            "detection_confidence": 0.6,
            "enable_gui": True,
            "debug_mode": False
        },
        "camera": {
            "index": 0,
            "resolution": [1280, 720],
            "fps": 30
        },
        "detection": {
            "method": "combined",
            "nms_threshold": 0.4,
            "min_area": 500,
            "max_detections": 50
        },
        "alerts": {
            "enabled": True,
            "methods": ["console", "file"],
            "cooldown_minutes": 60
        },
        "products": [
            {
                "id": "example_product",
                "name": "Example Product",
                "category": "Test Category",
                "shelf_location": "A1-Top",
                "min_stock": 5,
                "max_stock": 20
            }
        ]
    }


def cleanup_old_files(directory: str, max_age_days: int = 7, pattern: str = "*"):
    """Clean up old files in a directory."""
    try:
        from datetime import datetime, timedelta
        
        dir_path = Path(directory)
        if not dir_path.exists():
            return 0
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        deleted_count = 0
        
        for file_path in dir_path.glob(pattern):
            if file_path.is_file():
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_time < cutoff_date:
                    try:
                        file_path.unlink()
                        deleted_count += 1
                    except OSError:
                        pass  # Skip files that can't be deleted
        
        return deleted_count
        
    except Exception as e:
        logging.error(f"Error cleaning up files in {directory}: {e}")
        return 0


def get_system_info() -> Dict[str, Any]:
    """Get system information for debugging."""
    info = {
        'python_version': sys.version,
        'platform': sys.platform,
        'opencv_version': 'Not available'
    }
    
    try:
        import cv2
        info['opencv_version'] = cv2.__version__
    except ImportError:
        pass
    
    try:
        import psutil
        info['memory_total'] = psutil.virtual_memory().total
        info['memory_available'] = psutil.virtual_memory().available
        info['cpu_count'] = psutil.cpu_count()
    except ImportError:
        pass
    
    return info