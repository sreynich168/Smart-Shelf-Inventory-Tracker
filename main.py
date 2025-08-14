#!/usr/bin/env python3
"""
Smart Shelf Inventory Tracker - Main Entry Point
Real-time camera-based inventory monitoring system
"""

import sys
import argparse
import logging
from pathlib import Path
from typing import Optional

from inventory_tracker import InventoryTracker
from gui import InventoryGUI
from config import Config
from utils import setup_logging


def main():
    """Main entry point for the Smart Shelf Inventory Tracker."""
    parser = argparse.ArgumentParser(
        description="Smart Shelf Inventory Tracker - Real-time monitoring system"
    )
    parser.add_argument(
        "--config", 
        type=str, 
        default="config.json",
        help="Path to configuration file"
    )
    parser.add_argument(
        "--camera", 
        type=int, 
        default=0,
        help="Camera index (default: 0)"
    )
    parser.add_argument(
        "--gui", 
        action="store_true",
        help="Launch with GUI interface"
    )
    parser.add_argument(
        "--debug", 
        action="store_true",
        help="Enable debug logging"
    )
    parser.add_argument(
        "--report", 
        action="store_true",
        help="Generate report and exit"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.debug else logging.INFO
    setup_logging(log_level)
    logger = logging.getLogger(__name__)
    
    try:
        # Load configuration
        config = Config(args.config)
        logger.info("Configuration loaded successfully")
        
        # Initialize inventory tracker
        tracker = InventoryTracker(config, camera_index=args.camera)
        logger.info("Inventory tracker initialized")
        
        if args.report:
            # Generate report and exit
            logger.info("Generating report...")
            report = tracker.generate_daily_report()
            print("\n" + "="*50)
            print("DAILY INVENTORY REPORT")
            print("="*50)
            print(report)
            print("="*50)
            return 0
        
        if args.gui:
            # Launch GUI application
            logger.info("Starting GUI application...")
            app = InventoryGUI(tracker)
            app.run()
        else:
            # Run console application
            logger.info("Starting console application...")
            run_console_app(tracker)
            
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        return 0
    except Exception as e:
        logger.error(f"Application error: {str(e)}")
        return 1
    
    return 0


def run_console_app(tracker: InventoryTracker):
    """Run the console-based application."""
    logger = logging.getLogger(__name__)
    
    print("\n" + "="*60)
    print("SMART SHELF INVENTORY TRACKER")
    print("="*60)
    print("Commands:")
    print("  'start' - Begin monitoring")
    print("  'stop'  - Stop monitoring")
    print("  'status' - Show current status")
    print("  'report' - Generate current report")
    print("  'config' - Show configuration")
    print("  'quit'   - Exit application")
    print("="*60 + "\n")
    
    monitoring = False
    
    while True:
        try:
            command = input("Inventory Tracker > ").strip().lower()
            
            if command == 'quit' or command == 'exit':
                if monitoring:
                    tracker.stop_monitoring()
                print("Goodbye!")
                break
                
            elif command == 'start':
                if not monitoring:
                    print("Starting inventory monitoring...")
                    tracker.start_monitoring()
                    monitoring = True
                    print("✓ Monitoring started. Press Ctrl+C to stop.")
                else:
                    print("⚠ Monitoring is already running.")
                    
            elif command == 'stop':
                if monitoring:
                    print("Stopping inventory monitoring...")
                    tracker.stop_monitoring()
                    monitoring = False
                    print("✓ Monitoring stopped.")
                else:
                    print("⚠ Monitoring is not running.")
                    
            elif command == 'status':
                status = tracker.get_status()
                print(f"\nStatus: {status['status']}")
                print(f"Products detected: {status['total_products']}")
                print(f"Low stock items: {status['low_stock_count']}")
                print(f"Missing items: {status['missing_count']}")
                print(f"Last scan: {status['last_scan']}")
                
            elif command == 'report':
                print("\nGenerating current inventory report...")
                report = tracker.generate_daily_report()
                print(report)
                
            elif command == 'config':
                config_info = tracker.get_config_info()
                print("\nConfiguration:")
                for key, value in config_info.items():
                    print(f"  {key}: {value}")
                    
            elif command == 'help':
                print("\nAvailable commands:")
                print("  start  - Begin monitoring")
                print("  stop   - Stop monitoring")
                print("  status - Show current status")
                print("  report - Generate current report")
                print("  config - Show configuration")
                print("  quit   - Exit application")
                
            elif command == '':
                continue
                
            else:
                print(f"⚠ Unknown command: '{command}'. Type 'help' for available commands.")
                
        except KeyboardInterrupt:
            if monitoring:
                print("\n\nStopping monitoring...")
                tracker.stop_monitoring()
                monitoring = False
                print("Monitoring stopped. Type 'quit' to exit.")
            else:
                print("\n\nUse 'quit' to exit the application.")


if __name__ == "__main__":
    sys.exit(main())