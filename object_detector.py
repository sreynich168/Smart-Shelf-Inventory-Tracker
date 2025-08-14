"""
Object Detection Module
Handles product detection using computer vision techniques
"""

import cv2
import numpy as np
import logging
from typing import List, Dict, Tuple, Optional, Any
from pathlib import Path
import json

from config import Config


class ObjectDetector:
    """Object detection system for product recognition."""
    
    def __init__(self, config: Config):
        """Initialize the object detector."""
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Detection parameters
        self.confidence_threshold = config.get_detection_confidence()
        self.nms_threshold = 0.4
        
        # Color detection for basic product identification
        self.color_ranges = self._load_color_ranges()
        
        # Template matching for specific products
        self.templates = self._load_templates()
        
        # Background subtraction for motion detection
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True
        )
        
        self.logger.info("Object detector initialized")
    
    def _load_color_ranges(self) -> Dict[str, Dict[str, Tuple[int, int, int]]]:
        """Load color ranges for basic product detection."""
        # Default color ranges in HSV format
        return {
            'red_product': {
                'lower': (0, 50, 50),
                'upper': (10, 255, 255)
            },
            'blue_product': {
                'lower': (100, 50, 50),
                'upper': (130, 255, 255)
            },
            'green_product': {
                'lower': (40, 50, 50),
                'upper': (80, 255, 255)
            },
            'yellow_product': {
                'lower': (20, 50, 50),
                'upper': (30, 255, 255)
            }
        }
    
    def _load_templates(self) -> Dict[str, np.ndarray]:
        """Load product templates for template matching."""
        templates = {}
        template_dir = Path("templates")
        
        if template_dir.exists():
            for template_file in template_dir.glob("*.png"):
                template_name = template_file.stem
                template = cv2.imread(str(template_file), cv2.IMREAD_GRAYSCALE)
                if template is not None:
                    templates[template_name] = template
                    self.logger.info(f"Loaded template: {template_name}")
        
        return templates
    
    def detect_products(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect products in the given frame.
        Returns list of detection results.
        """
        detections = []
        
        try:
            # Preprocess frame
            processed_frame = self._preprocess_frame(frame)
            
            # Method 1: Color-based detection
            color_detections = self._detect_by_color(processed_frame)
            detections.extend(color_detections)
            
            # Method 2: Template matching
            template_detections = self._detect_by_template(processed_frame)
            detections.extend(template_detections)
            
            # Method 3: Contour-based detection
            contour_detections = self._detect_by_contours(processed_frame)
            detections.extend(contour_detections)
            
            # Method 4: Edge-based detection
            edge_detections = self._detect_by_edges(processed_frame)
            detections.extend(edge_detections)
            
            # Filter and merge overlapping detections
            filtered_detections = self._filter_detections(detections, frame.shape)
            
            self.logger.debug(f"Detected {len(filtered_detections)} products")
            return filtered_detections
            
        except Exception as e:
            self.logger.error(f"Error in product detection: {e}")
            return []
    
    def _preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """Preprocess frame for better detection."""
        # Convert to RGB if needed
        if len(frame.shape) == 3:
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(frame, (5, 5), 0)
            
            # Enhance contrast
            lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            enhanced = cv2.merge([l, a, b])
            enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
            
            return enhanced
        
        return frame
    
    def _detect_by_color(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect products based on color ranges."""
        detections = []
        
        try:
            # Convert to HSV for better color detection
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            for product_type, color_range in self.color_ranges.items():
                # Create mask for color range
                mask = cv2.inRange(hsv, color_range['lower'], color_range['upper'])
                
                # Clean up mask
                kernel = np.ones((5, 5), np.uint8)
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
                
                # Find contours
                contours, _ = cv2.findContours(
                    mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
                )
                
                # Process contours
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area > 500:  # Minimum area threshold
                        x, y, w, h = cv2.boundingRect(contour)
                        
                        # Calculate confidence based on area and shape
                        confidence = min(area / 5000, 1.0)  # Normalize area to confidence
                        
                        if confidence >= self.confidence_threshold:
                            detections.append({
                                'product_id': product_type,
                                'bbox': (x, y, w, h),
                                'confidence': confidence,
                                'method': 'color',
                                'center': (x + w//2, y + h//2),
                                'area': area
                            })
        
        except Exception as e:
            self.logger.error(f"Error in color detection: {e}")
        
        return detections
    
    def _detect_by_template(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect products using template matching."""
        detections = []
        
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            for product_id, template in self.templates.items():
                # Multi-scale template matching
                scales = [0.5, 0.75, 1.0, 1.25, 1.5]
                
                for scale in scales:
                    # Resize template
                    width = int(template.shape[1] * scale)
                    height = int(template.shape[0] * scale)
                    resized_template = cv2.resize(template, (width, height))
                    
                    # Skip if template is larger than image
                    if width > gray.shape[1] or height > gray.shape[0]:
                        continue
                    
                    # Perform template matching
                    result = cv2.matchTemplate(
                        gray, resized_template, cv2.TM_CCOEFF_NORMED
                    )
                    
                    # Find matches above threshold
                    locations = np.where(result >= self.confidence_threshold)
                    
                    for pt in zip(*locations[::-1]):
                        x, y = pt
                        confidence = float(result[y, x])
                        
                        detections.append({
                            'product_id': product_id,
                            'bbox': (x, y, width, height),
                            'confidence': confidence,
                            'method': 'template',
                            'center': (x + width//2, y + height//2),
                            'area': width * height
                        })
        
        except Exception as e:
            self.logger.error(f"Error in template detection: {e}")
        
        return detections
    
    def _detect_by_contours(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect products using contour analysis."""
        detections = []
        
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply threshold to get binary image
            _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
            
            # Find contours
            contours, _ = cv2.findContours(
                thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            for i, contour in enumerate(contours):
                area = cv2.contourArea(contour)
                perimeter = cv2.arcLength(contour, True)
                
                if area > 1000 and perimeter > 100:  # Size thresholds
                    # Calculate shape properties
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = float(w) / h
                    extent = float(area) / (w * h)
                    
                    # Simple shape classification
                    product_type = self._classify_shape(aspect_ratio, extent, area)
                    
                    # Calculate confidence based on shape properties
                    confidence = min(extent, 0.9)  # Use extent as confidence metric
                    
                    if confidence >= self.confidence_threshold:
                        detections.append({
                            'product_id': f'shape_{product_type}',
                            'bbox': (x, y, w, h),
                            'confidence': confidence,
                            'method': 'contour',
                            'center': (x + w//2, y + h//2),
                            'area': area,
                            'shape_properties': {
                                'aspect_ratio': aspect_ratio,
                                'extent': extent,
                                'perimeter': perimeter
                            }
                        })
        
        except Exception as e:
            self.logger.error(f"Error in contour detection: {e}")
        
        return detections
    
    def _detect_by_edges(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect products using edge detection."""
        detections = []
        
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply Canny edge detection
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            
            # Find contours from edges
            contours, _ = cv2.findContours(
                edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 800:  # Minimum area for edge-based detection
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # Calculate confidence based on edge density
                    roi_edges = edges[y:y+h, x:x+w]
                    edge_density = np.sum(roi_edges > 0) / (w * h)
                    confidence = min(edge_density * 2, 0.9)  # Scale edge density
                    
                    if confidence >= self.confidence_threshold:
                        detections.append({
                            'product_id': 'edge_detected',
                            'bbox': (x, y, w, h),
                            'confidence': confidence,
                            'method': 'edge',
                            'center': (x + w//2, y + h//2),
                            'area': area,
                            'edge_density': edge_density
                        })
        
        except Exception as e:
            self.logger.error(f"Error in edge detection: {e}")
        
        return detections
    
    def _classify_shape(self, aspect_ratio: float, extent: float, area: float) -> str:
        """Classify detected shape into product categories."""
        if 0.8 <= aspect_ratio <= 1.2:  # Nearly square
            if area > 5000:
                return 'large_box'
            else:
                return 'small_box'
        elif aspect_ratio > 1.5:  # Wide rectangle
            return 'bottle_lying'
        elif aspect_ratio < 0.7:  # Tall rectangle
            return 'bottle_standing'
        else:
            return 'unknown_shape'
    
    def _filter_detections(self, detections: List[Dict[str, Any]], 
                          frame_shape: Tuple[int, int, int]) -> List[Dict[str, Any]]:
        """Filter and merge overlapping detections."""
        if not detections:
            return []
        
        # Sort by confidence
        detections.sort(key=lambda x: x['confidence'], reverse=True)
        
        # Apply Non-Maximum Suppression
        filtered = []
        
        for detection in detections:
            # Check if this detection overlaps significantly with any filtered detection
            overlap = False
            x1, y1, w1, h1 = detection['bbox']
            
            for filtered_detection in filtered:
                x2, y2, w2, h2 = filtered_detection['bbox']
                
                # Calculate IoU (Intersection over Union)
                iou = self._calculate_iou((x1, y1, w1, h1), (x2, y2, w2, h2))
                
                if iou > self.nms_threshold:
                    overlap = True
                    break
            
            if not overlap:
                # Ensure detection is within frame bounds
                if (0 <= x1 < frame_shape[1] and 0 <= y1 < frame_shape[0] and
                    x1 + w1 <= frame_shape[1] and y1 + h1 <= frame_shape[0]):
                    filtered.append(detection)
        
        return filtered
    
    def _calculate_iou(self, box1: Tuple[int, int, int, int], 
                      box2: Tuple[int, int, int, int]) -> float:
        """Calculate Intersection over Union (IoU) for two bounding boxes."""
        x1, y1, w1, h1 = box1
        x2, y2, w2, h2 = box2
        
        # Calculate intersection
        xi1 = max(x1, x2)
        yi1 = max(y1, y2)
        xi2 = min(x1 + w1, x2 + w2)
        yi2 = min(y1 + h1, y2 + h2)
        
        if xi2 <= xi1 or yi2 <= yi1:
            return 0.0
        
        intersection = (xi2 - xi1) * (yi2 - yi1)
        
        # Calculate union
        area1 = w1 * h1
        area2 = w2 * h2
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0