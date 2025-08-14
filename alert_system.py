"""
Alert System Module
Handles notifications and alerts for inventory events
"""

import smtplib
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

from config import Config


class AlertSystem:
    """Alert and notification system for inventory events."""
    
    def __init__(self, config: Config):
        """Initialize the alert system."""
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Alert configuration
        self.alert_config = config.get_alert_config()
        
        # Alert history to prevent spam
        self.alert_history = {}
        self.alert_cooldown = 3600  # 1 hour cooldown per product
        
        # Initialize alert methods
        self.alert_methods = {
            'email': self._send_email_alert,
            'file': self._write_file_alert,
            'console': self._print_console_alert
        }
        
        self.logger.info("Alert system initialized")
    
    def send_alerts(self, alerts: List[Dict[str, Any]]):
        """Send alerts using configured methods."""
        if not self.config.is_alert_enabled():
            self.logger.debug("Alerts are disabled in configuration")
            return
        
        if not alerts:
            return
        
        # Filter alerts based on cooldown
        filtered_alerts = self._filter_alerts_by_cooldown(alerts)
        
        if not filtered_alerts:
            self.logger.debug("All alerts filtered due to cooldown")
            return
        
        # Send alerts using each configured method
        enabled_methods = self.alert_config.get('methods', ['console'])
        
        for method in enabled_methods:
            if method in self.alert_methods:
                try:
                    self.alert_methods[method](filtered_alerts)
                    self.logger.info(f"Alerts sent via {method}")
                except Exception as e:
                    self.logger.error(f"Failed to send alerts via {method}: {e}")
        
        # Update alert history
        self._update_alert_history(filtered_alerts)
    
    def _filter_alerts_by_cooldown(self, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter alerts based on cooldown period."""
        current_time = datetime.now().timestamp()
        filtered_alerts = []
        
        for alert in alerts:
            alert_key = f"{alert['product_id']}_{alert['type']}"
            last_alert_time = self.alert_history.get(alert_key, 0)
            
            if current_time - last_alert_time >= self.alert_cooldown:
                filtered_alerts.append(alert)
        
        return filtered_alerts
    
    def _update_alert_history(self, alerts: List[Dict[str, Any]]):
        """Update alert history with sent alerts."""
        current_time = datetime.now().timestamp()
        
        for alert in alerts:
            alert_key = f"{alert['product_id']}_{alert['type']}"
            self.alert_history[alert_key] = current_time
        
        # Clean up old history entries (older than 24 hours)
        cutoff_time = current_time - 86400  # 24 hours
        self.alert_history = {
            key: time for key, time in self.alert_history.items()
            if time >= cutoff_time
        }
    
    def _send_email_alert(self, alerts: List[Dict[str, Any]]):
        """Send alerts via email."""
        email_config = self.alert_config.get('email', {})
        
        if not email_config.get('enabled', False):
            self.logger.debug("Email alerts disabled")
            return
        
        # Email configuration
        smtp_server = email_config.get('smtp_server', 'localhost')
        smtp_port = email_config.get('smtp_port', 587)
        username = email_config.get('username', '')
        password = email_config.get('password', '')
        from_email = email_config.get('from_email', 'inventory@example.com')
        to_emails = email_config.get('to_emails', ['manager@example.com'])
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = f"Inventory Alert - {len(alerts)} Issues Detected"
            
            # Create email body
            body = self._create_email_body(alerts)
            msg.attach(MIMEText(body, 'html'))
            
            # Send email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                if username and password:
                    server.starttls()
                    server.login(username, password)
                
                server.send_message(msg)
            
            self.logger.info(f"Email alert sent to {to_emails}")
            
        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")
            raise
    
    def _create_email_body(self, alerts: List[Dict[str, Any]]) -> str:
        """Create HTML email body for alerts."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f8f9fa; padding: 20px; border-radius: 5px; margin-bottom: 20px; }}
                .alert {{ margin: 10px 0; padding: 15px; border-radius: 5px; }}
                .low-stock {{ background-color: #fff3cd; border-left: 4px solid #ffc107; }}
                .missing {{ background-color: #f8d7da; border-left: 4px solid #dc3545; }}
                .misplaced {{ background-color: #d1ecf1; border-left: 4px solid #17a2b8; }}
                .product-name {{ font-weight: bold; color: #495057; }}
                .details {{ margin-top: 5px; color: #6c757d; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>🏪 Smart Shelf Inventory Alert</h2>
                <p><strong>Time:</strong> {timestamp}</p>
                <p><strong>Total Alerts:</strong> {len(alerts)}</p>
            </div>
        """
        
        # Group alerts by type
        alert_groups = {}
        for alert in alerts:
            alert_type = alert['type']
            if alert_type not in alert_groups:
                alert_groups[alert_type] = []
            alert_groups[alert_type].append(alert)
        
        # Add each alert group
        for alert_type, group_alerts in alert_groups.items():
            type_title = alert_type.replace('_', ' ').title()
            html += f"<h3>{type_title} Alerts ({len(group_alerts)})</h3>"
            
            for alert in group_alerts:
                css_class = alert_type.replace('_', '-')
                html += f'<div class="alert {css_class}">'
                html += f'<div class="product-name">{alert["product_name"]}</div>'
                html += '<div class="details">'
                
                if alert_type == 'low_stock':
                    html += f"Current Stock: {alert['current_count']} / Minimum: {alert['min_stock']}"
                elif alert_type == 'missing':
                    html += f"Location: {alert['location']}"
                elif alert_type == 'misplaced':
                    html += f"Found in: {alert.get('found_location', 'Unknown')}"
                    html += f" | Should be in: {alert.get('expected_location', 'Unknown')}"
                
                html += '</div></div>'
        
        html += """
            <div style="margin-top: 30px; padding: 15px; background-color: #e9ecef; border-radius: 5px;">
                <p style="margin: 0; color: #6c757d; font-size: 12px;">
                    This alert was generated by the Smart Shelf Inventory Tracker system.
                    Please take appropriate action to resolve the inventory issues.
                </p>
            </div>
        </body>
        </html>
        """
        
        return html
    
    def _write_file_alert(self, alerts: List[Dict[str, Any]]):
        """Write alerts to file."""
        file_config = self.alert_config.get('file', {})
        
        if not file_config.get('enabled', True):
            self.logger.debug("File alerts disabled")
            return
        
        alerts_dir = Path(file_config.get('directory', 'alerts'))
        alerts_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = alerts_dir / f"inventory_alerts_{timestamp}.json"
        
        # Prepare alert data
        alert_data = {
            'timestamp': datetime.now().isoformat(),
            'total_alerts': len(alerts),
            'alerts': alerts
        }
        
        try:
            with open(filename, 'w') as f:
                json.dump(alert_data, f, indent=2, default=str)
            
            self.logger.info(f"Alerts written to file: {filename}")
            
        except Exception as e:
            self.logger.error(f"Failed to write alerts to file: {e}")
            raise
    
    def _print_console_alert(self, alerts: List[Dict[str, Any]]):
        """Print alerts to console."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        print(f"\n{'='*60}")
        print(f"🚨 INVENTORY ALERT - {timestamp}")
        print(f"{'='*60}")
        print(f"Total alerts: {len(alerts)}")
        print()
        
        # Group alerts by type
        alert_groups = {}
        for alert in alerts:
            alert_type = alert['type']
            if alert_type not in alert_groups:
                alert_groups[alert_type] = []
            alert_groups[alert_type].append(alert)
        
        # Print each alert group
        for alert_type, group_alerts in alert_groups.items():
            type_title = alert_type.replace('_', ' ').title()
            icon = self._get_alert_icon(alert_type)
            
            print(f"{icon} {type_title} ({len(group_alerts)}):")
            print("-" * 40)
            
            for alert in group_alerts:
                print(f"  • {alert['product_name']} (ID: {alert['product_id']})")
                
                if alert_type == 'low_stock':
                    print(f"    Stock: {alert['current_count']} / Min: {alert['min_stock']}")
                elif alert_type == 'missing':
                    print(f"    Location: {alert['location']}")
                elif alert_type == 'misplaced':
                    found_loc = alert.get('found_location', 'Unknown')
                    expected_loc = alert.get('expected_location', 'Unknown')
                    print(f"    Found in: {found_loc} | Expected: {expected_loc}")
                
                print()
        
        print(f"{'='*60}\n")
    
    def _get_alert_icon(self, alert_type: str) -> str:
        """Get icon for alert type."""
        icons = {
            'low_stock': '⚠️',
            'missing': '❌',
            'misplaced': '🔄',
            'theft': '🚨'
        }
        return icons.get(alert_type, '📢')
    
    def test_alert_system(self) -> bool:
        """Test the alert system with a dummy alert."""
        test_alert = [{
            'type': 'low_stock',
            'product_id': 'test_001',
            'product_name': 'Test Product',
            'current_count': 2,
            'min_stock': 5
        }]
        
        try:
            self.send_alerts(test_alert)
            self.logger.info("Alert system test completed successfully")
            return True
        except Exception as e:
            self.logger.error(f"Alert system test failed: {e}")
            return False