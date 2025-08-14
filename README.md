# Smart Shelf Inventory Tracker

A real-time camera-based monitoring system using OpenCV that detects products on shelves, counts available stock, and sends alerts when items are low or missing.

## 🌟 Features

- **📦 Real-time Object Detection** - Automatically detect and count products on shelves
- **🔍 Multiple Detection Methods** - Color-based, template matching, contour analysis, and edge detection
- **⚠️ Smart Alerts** - Low stock and missing item notifications via console, file, or email
- **📊 Comprehensive Reporting** - Daily and weekly inventory reports with trends
- **🖥️ GUI Interface** - User-friendly graphical interface for easy monitoring
- **💾 Data Management** - SQLite database for storing detection history and analytics
- **🔧 Configurable** - Fully customizable via JSON configuration file
- **📤 Data Export** - Export data in JSON or CSV formats

## 🚀 Quick Start

### Prerequisites

- Python 3.7 or higher
- Webcam or USB camera
- Required Python packages (see requirements.txt)

### Installation

1. **Clone or download the project files**

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Run the application:**

**With GUI (Recommended):**
```bash
python main.py --gui
```

**Console Mode:**
```bash
python main.py
```

**Generate Report:**
```bash
python main.py --report
```

### First Run

On the first run, the application will:
- Create necessary directories (data, reports, alerts, logs)
- Generate a default configuration file
- Initialize the SQLite database
- Set up sample products for demonstration

## 📋 Usage

### GUI Mode

The GUI provides an intuitive interface with:
- **Control Panel**: Start/stop monitoring, generate reports, export data
- **Status Display**: Real-time system status and statistics
- **Product Inventory**: Live view of all products and their stock levels
- **Alerts Log**: Recent alerts and system events

### Console Mode

Interactive console commands:
- `start` - Begin monitoring
- `stop` - Stop monitoring  
- `status` - Show current status
- `report` - Generate current report
- `config` - Show configuration
- `quit` - Exit application

## ⚙️ Configuration

The system is configured via `config.json`:

```json
{
  "system": {
    "scan_interval": 5,
    "detection_confidence": 0.6
  },
  "camera": {
    "index": 0,
    "resolution": [1280, 720]
  },
  "alerts": {
    "enabled": true,
    "methods": ["console", "file"]
  }
}
```

### Key Settings

- **scan_interval**: How often to scan for products (seconds)
- **detection_confidence**: Minimum confidence threshold (0.0-1.0)
- **camera.index**: Camera index (0 for default camera)
- **alerts.methods**: Alert delivery methods (console, file, email)

## 🏪 Product Setup

Products are defined in the configuration file:

```json
{
  "id": "product_001",
  "name": "Example Product",
  "category": "Category Name", 
  "shelf_location": "A1-Top",
  "min_stock": 5,
  "max_stock": 25
}
```

### Product Fields

- **id**: Unique identifier
- **name**: Display name
- **category**: Product category
- **shelf_location**: Physical location on shelf
- **min_stock**: Minimum stock level (triggers low stock alert)
- **max_stock**: Maximum stock capacity

## 🔍 Detection Methods

The system uses multiple computer vision techniques:

1. **Color-based Detection**: Identifies products by color ranges
2. **Template Matching**: Matches products against stored templates
3. **Contour Analysis**: Detects objects by shape and size
4. **Edge Detection**: Uses edge patterns for identification

### Improving Detection Accuracy

1. **Lighting**: Ensure consistent, good lighting
2. **Camera Position**: Position camera for clear shelf view
3. **Templates**: Add product template images to `templates/` directory
4. **Configuration**: Adjust detection confidence and thresholds

## 📊 Reports and Analytics

### Daily Reports

Automatically generated reports include:
- Stock level summaries
- Low stock and missing items
- Product-by-category breakdowns
- Actionable recommendations

### Data Export

Export options:
- **JSON**: Complete data with metadata
- **CSV**: Simplified format for spreadsheets

## 🚨 Alert System

### Alert Types

- **Low Stock**: Product below minimum threshold
- **Missing**: Product completely out of stock
- **Misplaced**: Product detected in wrong location (future feature)

### Delivery Methods

- **Console**: Real-time console notifications
- **File**: JSON files saved to alerts directory
- **Email**: SMTP email notifications (configurable)

### Email Setup

Configure SMTP settings in config.json:

```json
"email": {
  "enabled": true,
  "smtp_server": "smtp.gmail.com",
  "smtp_port": 587,
  "username": "your-email@gmail.com",
  "password": "your-app-password",
  "to_emails": ["manager@store.com"]
}
```

## 💾 Data Management

### Database

- SQLite database stores all detection history
- Automatic cleanup of old data (configurable retention)
- Database statistics and backup features

### File Structure

```
project/
├── main.py                 # Application entry point
├── config.json            # Configuration file
├── requirements.txt       # Python dependencies
├── data/                  # Database and data files
├── reports/              # Generated reports
├── alerts/               # Alert files
├── logs/                 # Application logs
└── templates/            # Product template images
```

## 🔧 Advanced Configuration

### Camera Settings

```json
"camera": {
  "index": 0,
  "resolution": [1280, 720],
  "fps": 30
}
```

### Detection Tuning

```json
"detection": {
  "method": "combined",
  "nms_threshold": 0.4,
  "min_area": 500,
  "max_detections": 50
}
```

### Performance Optimization

- Adjust `scan_interval` for your monitoring needs
- Lower `detection_confidence` for more sensitive detection
- Reduce camera resolution for better performance
- Enable debug mode for detailed logging

## 🛠️ Troubleshooting

### Common Issues

**Camera not detected:**
- Check camera connection and permissions
- Try different camera index (0, 1, 2, etc.)
- Ensure camera is not used by other applications

**Poor detection accuracy:**
- Improve lighting conditions
- Adjust detection confidence threshold
- Add product template images
- Check camera focus and positioning

**Performance issues:**
- Increase scan interval
- Reduce camera resolution
- Close other resource-intensive applications

### Debug Mode

Enable debug mode in configuration:

```json
"system": {
  "debug_mode": true
}
```

Or run with debug flag:
```bash
python main.py --debug
```

## 🔮 Future Enhancements

- YOLO/EfficientDet integration for improved accuracy
- Barcode/QR code recognition
- Cloud dashboard with remote monitoring
- Mobile app notifications
- Advanced analytics and forecasting
- Multi-camera support

## 📄 License

This project is provided as-is for educational and commercial use.

## 🤝 Contributing

Contributions are welcome! Areas for improvement:
- Additional detection algorithms
- Better GUI design
- Performance optimizations
- Documentation improvements

---

**Smart Shelf Inventory Tracker** - Bringing computer vision to retail inventory management! 🏪📊