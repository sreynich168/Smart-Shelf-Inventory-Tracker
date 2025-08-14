"""
GUI Module
Provides graphical user interface for the inventory tracker
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
import json

from inventory_tracker import InventoryTracker


class InventoryGUI:
    """Graphical user interface for the Smart Shelf Inventory Tracker."""
    
    def __init__(self, tracker: InventoryTracker):
        """Initialize the GUI."""
        self.tracker = tracker
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # GUI state
        self.is_monitoring = False
        self.update_thread: Optional[threading.Thread] = None
        self.should_update = False
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Smart Shelf Inventory Tracker")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # Configure styles
        self.setup_styles()
        
        # Create GUI elements
        self.create_widgets()
        
        # Start update loop
        self.start_update_loop()
        
        self.logger.info("GUI initialized")
    
    def setup_styles(self):
        """Configure GUI styles and colors."""
        style = ttk.Style()
        
        # Configure theme
        style.theme_use('clam')
        
        # Custom colors
        self.colors = {
            'primary': '#2E86AB',      # Blue
            'secondary': '#A23B72',    # Purple
            'success': '#F18F01',      # Orange
            'warning': '#C73E1D',      # Red
            'background': '#F5F5F5',   # Light gray
            'text': '#333333'          # Dark gray
        }
        
        # Configure styles
        style.configure('Title.TLabel', font=('Arial', 16, 'bold'))
        style.configure('Header.TLabel', font=('Arial', 12, 'bold'))
        style.configure('Status.TLabel', font=('Arial', 10))
        
        # Button styles
        style.configure('Action.TButton', font=('Arial', 10, 'bold'))
        style.map('Action.TButton',
                 background=[('active', self.colors['primary']),
                           ('!active', '#4A90A4')])
    
    def create_widgets(self):
        """Create and arrange GUI widgets."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Smart Shelf Inventory Tracker", 
                               style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Control panel
        self.create_control_panel(main_frame)
        
        # Status panel
        self.create_status_panel(main_frame)
        
        # Product display
        self.create_product_display(main_frame)
        
        # Log panel
        self.create_log_panel(main_frame)
        
        # Menu bar
        self.create_menu()
    
    def create_control_panel(self, parent):
        """Create the control panel with buttons."""
        control_frame = ttk.LabelFrame(parent, text="Controls", padding="10")
        control_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N), padx=(0, 10))
        
        # Start/Stop button
        self.start_stop_btn = ttk.Button(
            control_frame, 
            text="Start Monitoring",
            command=self.toggle_monitoring,
            style='Action.TButton'
        )
        self.start_stop_btn.grid(row=0, column=0, pady=(0, 10), sticky=tk.W+tk.E)
        
        # Generate Report button
        report_btn = ttk.Button(
            control_frame,
            text="Generate Report",
            command=self.generate_report
        )
        report_btn.grid(row=1, column=0, pady=(0, 5), sticky=tk.W+tk.E)
        
        # Export Data button
        export_btn = ttk.Button(
            control_frame,
            text="Export Data",
            command=self.export_data
        )
        export_btn.grid(row=2, column=0, pady=(0, 5), sticky=tk.W+tk.E)
        
        # Settings button
        settings_btn = ttk.Button(
            control_frame,
            text="Settings",
            command=self.show_settings
        )
        settings_btn.grid(row=3, column=0, pady=(0, 5), sticky=tk.W+tk.E)
        
        control_frame.columnconfigure(0, weight=1)
    
    def create_status_panel(self, parent):
        """Create the status information panel."""
        status_frame = ttk.LabelFrame(parent, text="System Status", padding="10")
        status_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N), padx=(5, 5))
        
        # Status indicator
        self.status_var = tk.StringVar(value="Stopped")
        status_label = ttk.Label(status_frame, text="Status:")
        status_label.grid(row=0, column=0, sticky=tk.W)
        
        self.status_display = ttk.Label(status_frame, textvariable=self.status_var,
                                       style='Status.TLabel')
        self.status_display.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        # Statistics
        self.stats_vars = {
            'total_products': tk.StringVar(value="0"),
            'low_stock': tk.StringVar(value="0"),
            'missing': tk.StringVar(value="0"),
            'last_scan': tk.StringVar(value="Never")
        }
        
        ttk.Label(status_frame, text="Total Products:").grid(row=1, column=0, sticky=tk.W)
        ttk.Label(status_frame, textvariable=self.stats_vars['total_products']).grid(
            row=1, column=1, sticky=tk.W, padx=(10, 0))
        
        ttk.Label(status_frame, text="Low Stock:").grid(row=2, column=0, sticky=tk.W)
        ttk.Label(status_frame, textvariable=self.stats_vars['low_stock']).grid(
            row=2, column=1, sticky=tk.W, padx=(10, 0))
        
        ttk.Label(status_frame, text="Missing:").grid(row=3, column=0, sticky=tk.W)
        ttk.Label(status_frame, textvariable=self.stats_vars['missing']).grid(
            row=3, column=1, sticky=tk.W, padx=(10, 0))
        
        ttk.Label(status_frame, text="Last Scan:").grid(row=4, column=0, sticky=tk.W)
        ttk.Label(status_frame, textvariable=self.stats_vars['last_scan']).grid(
            row=4, column=1, sticky=tk.W, padx=(10, 0))
        
        status_frame.columnconfigure(1, weight=1)
    
    def create_product_display(self, parent):
        """Create the product inventory display."""
        product_frame = ttk.LabelFrame(parent, text="Product Inventory", padding="10")
        product_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), 
                          pady=(10, 0))
        
        # Create treeview for products
        columns = ('Name', 'Category', 'Location', 'Current', 'Min', 'Max', 'Status')
        self.product_tree = ttk.Treeview(product_frame, columns=columns, show='headings',
                                        height=12)
        
        # Configure column headings
        for col in columns:
            self.product_tree.heading(col, text=col)
            self.product_tree.column(col, width=100)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(product_frame, orient=tk.VERTICAL, 
                                   command=self.product_tree.yview)
        h_scrollbar = ttk.Scrollbar(product_frame, orient=tk.HORIZONTAL,
                                   command=self.product_tree.xview)
        
        self.product_tree.configure(yscrollcommand=v_scrollbar.set,
                                   xscrollcommand=h_scrollbar.set)
        
        # Grid layout
        self.product_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Configure grid weights
        product_frame.columnconfigure(0, weight=1)
        product_frame.rowconfigure(0, weight=1)
        
        # Populate initial data
        self.update_product_display()
    
    def create_log_panel(self, parent):
        """Create the log/alerts panel."""
        log_frame = ttk.LabelFrame(parent, text="Recent Alerts & Events", padding="10")
        log_frame.grid(row=1, column=2, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), 
                      padx=(5, 0))
        
        # Text widget for logs
        self.log_text = tk.Text(log_frame, width=30, height=20, wrap=tk.WORD)
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL,
                                     command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        # Grid layout
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Configure grid weights
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # Add initial log message
        self.add_log_message("System initialized successfully", "INFO")
    
    def create_menu(self):
        """Create the application menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Generate Report", command=self.generate_report)
        file_menu.add_command(label="Export Data", command=self.export_data)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Settings", command=self.show_settings)
        tools_menu.add_command(label="Test Alerts", command=self.test_alerts)
        tools_menu.add_command(label="Database Stats", command=self.show_database_stats)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
    
    def toggle_monitoring(self):
        """Toggle monitoring on/off."""
        if self.is_monitoring:
            # Stop monitoring
            if self.tracker.stop_monitoring():
                self.is_monitoring = False
                self.start_stop_btn.config(text="Start Monitoring")
                self.status_var.set("Stopped")
                self.add_log_message("Monitoring stopped", "INFO")
            else:
                messagebox.showerror("Error", "Failed to stop monitoring")
        else:
            # Start monitoring
            if self.tracker.start_monitoring():
                self.is_monitoring = True
                self.start_stop_btn.config(text="Stop Monitoring")
                self.status_var.set("Monitoring")
                self.add_log_message("Monitoring started", "INFO")
            else:
                messagebox.showerror("Error", "Failed to start monitoring")
    
    def generate_report(self):
        """Generate and display a report."""
        try:
            report = self.tracker.generate_daily_report()
            
            # Create a new window to display the report
            report_window = tk.Toplevel(self.root)
            report_window.title("Daily Inventory Report")
            report_window.geometry("800x600")
            
            # Text widget with scrollbar
            text_frame = ttk.Frame(report_window, padding="10")
            text_frame.pack(fill=tk.BOTH, expand=True)
            
            report_text = tk.Text(text_frame, wrap=tk.WORD, font=('Courier', 10))
            scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, 
                                     command=report_text.yview)
            report_text.configure(yscrollcommand=scrollbar.set)
            
            report_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # Insert report text
            report_text.insert(tk.END, report)
            report_text.config(state=tk.DISABLED)
            
            # Save button
            save_btn = ttk.Button(report_window, text="Save Report",
                                 command=lambda: self.save_report(report))
            save_btn.pack(pady=10)
            
            self.add_log_message("Report generated", "INFO")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate report: {str(e)}")
    
    def export_data(self):
        """Export inventory data."""
        try:
            # Ask user for format
            format_choice = messagebox.askyesnocancel(
                "Export Format",
                "Export as JSON? (Yes = JSON, No = CSV, Cancel = Abort)"
            )
            
            if format_choice is None:  # Canceled
                return
            
            format_type = "json" if format_choice else "csv"
            
            # Get data manager and export
            data_manager = self.tracker.data_manager
            filename = data_manager.export_data(format_type)
            
            if filename:
                messagebox.showinfo("Export Complete", f"Data exported to:\n{filename}")
                self.add_log_message(f"Data exported to {format_type.upper()}", "INFO")
            else:
                messagebox.showerror("Export Error", "Failed to export data")
                
        except Exception as e:
            messagebox.showerror("Error", f"Export failed: {str(e)}")
    
    def save_report(self, report_content: str):
        """Save report to file."""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(report_content)
                
                messagebox.showinfo("Saved", f"Report saved to:\n{filename}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save report: {str(e)}")
    
    def show_settings(self):
        """Show settings dialog."""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("500x400")
        settings_window.resizable(False, False)
        
        # Create notebook for settings categories
        notebook = ttk.Notebook(settings_window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # General settings tab
        general_frame = ttk.Frame(notebook)
        notebook.add(general_frame, text="General")
        
        # System settings
        ttk.Label(general_frame, text="Scan Interval (seconds):").grid(
            row=0, column=0, sticky=tk.W, padx=10, pady=5)
        scan_interval_var = tk.StringVar(value=str(self.tracker.config.get_scan_interval()))
        ttk.Entry(general_frame, textvariable=scan_interval_var).grid(
            row=0, column=1, padx=10, pady=5)
        
        ttk.Label(general_frame, text="Detection Confidence:").grid(
            row=1, column=0, sticky=tk.W, padx=10, pady=5)
        confidence_var = tk.StringVar(value=str(self.tracker.config.get_detection_confidence()))
        ttk.Entry(general_frame, textvariable=confidence_var).grid(
            row=1, column=1, padx=10, pady=5)
        
        # Alert settings tab
        alert_frame = ttk.Frame(notebook)
        notebook.add(alert_frame, text="Alerts")
        
        alerts_enabled_var = tk.BooleanVar(value=self.tracker.config.is_alert_enabled())
        ttk.Checkbutton(alert_frame, text="Enable Alerts", 
                       variable=alerts_enabled_var).grid(
                           row=0, column=0, sticky=tk.W, padx=10, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(settings_window)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="Apply", 
                  command=lambda: self.apply_settings(
                      scan_interval_var.get(),
                      confidence_var.get(),
                      alerts_enabled_var.get(),
                      settings_window
                  )).pack(side=tk.RIGHT, padx=(5, 0))
        
        ttk.Button(button_frame, text="Cancel",
                  command=settings_window.destroy).pack(side=tk.RIGHT)
    
    def apply_settings(self, scan_interval: str, confidence: str, 
                      alerts_enabled: bool, window: tk.Toplevel):
        """Apply settings changes."""
        try:
            # Validate and update settings
            interval = int(scan_interval)
            conf = float(confidence)
            
            if interval < 1:
                raise ValueError("Scan interval must be at least 1 second")
            if not 0 < conf <= 1:
                raise ValueError("Detection confidence must be between 0 and 1")
            
            # Update configuration
            self.tracker.config.set('system.scan_interval', interval)
            self.tracker.config.set('detection.confidence', conf)
            self.tracker.config.set('alerts.enabled', alerts_enabled)
            
            # Save configuration
            self.tracker.config.save()
            
            messagebox.showinfo("Settings", "Settings updated successfully")
            window.destroy()
            
            self.add_log_message("Settings updated", "INFO")
            
        except ValueError as e:
            messagebox.showerror("Invalid Input", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update settings: {str(e)}")
    
    def test_alerts(self):
        """Test the alert system."""
        try:
            success = self.tracker.alert_system.test_alert_system()
            if success:
                messagebox.showinfo("Alert Test", "Alert system test completed successfully")
                self.add_log_message("Alert system tested", "INFO")
            else:
                messagebox.showerror("Alert Test", "Alert system test failed")
        except Exception as e:
            messagebox.showerror("Error", f"Alert test failed: {str(e)}")
    
    def show_database_stats(self):
        """Show database statistics."""
        try:
            stats = self.tracker.data_manager.get_statistics()
            
            stats_window = tk.Toplevel(self.root)
            stats_window.title("Database Statistics")
            stats_window.geometry("400x300")
            
            # Display stats
            frame = ttk.Frame(stats_window, padding="20")
            frame.pack(fill=tk.BOTH, expand=True)
            
            ttk.Label(frame, text="Database Statistics", 
                     style='Header.TLabel').pack(pady=(0, 20))
            
            stats_text = f"""
Detections: {stats.get('detections_count', 0):,}
Product History: {stats.get('product_history_count', 0):,}
Active Alerts: {stats.get('active_alerts_count', 0):,}
System Events: {stats.get('system_events_count', 0):,}

Database Size: {stats.get('database_size', 0) / 1024 / 1024:.2f} MB

Data Range:
From: {stats.get('data_date_range', {}).get('start', 'N/A')}
To: {stats.get('data_date_range', {}).get('end', 'N/A')}
"""
            
            ttk.Label(frame, text=stats_text, justify=tk.LEFT).pack()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get database stats: {str(e)}")
    
    def show_about(self):
        """Show about dialog."""
        messagebox.showinfo(
            "About",
            "Smart Shelf Inventory Tracker v1.0\n\n"
            "Real-time camera-based inventory monitoring system\n"
            "Built with Python, OpenCV, and Computer Vision\n\n"
            "Features:\n"
            "• Real-time product detection\n"
            "• Automated stock counting\n"
            "• Low stock alerts\n"
            "• Comprehensive reporting\n"
            "• Data export capabilities"
        )
    
    def update_product_display(self):
        """Update the product display with current data."""
        try:
            # Clear existing items
            for item in self.product_tree.get_children():
                self.product_tree.delete(item)
            
            # Get products from tracker
            products = self.tracker.get_all_products()
            
            # Add products to tree
            for product in products:
                status = self.get_product_status(product)
                values = (
                    product['name'],
                    product['category'],
                    product['shelf_location'],
                    product['current_count'],
                    product['min_stock'],
                    product['max_stock'],
                    status
                )
                
                # Color code based on status
                item_id = self.product_tree.insert('', tk.END, values=values)
                if status == 'MISSING':
                    self.product_tree.set(item_id, 'Status', '❌ MISSING')
                elif status == 'LOW':
                    self.product_tree.set(item_id, 'Status', '⚠️ LOW')
                elif status == 'GOOD':
                    self.product_tree.set(item_id, 'Status', '✅ GOOD')
                else:
                    self.product_tree.set(item_id, 'Status', '📦 FULL')
                    
        except Exception as e:
            self.logger.error(f"Error updating product display: {e}")
    
    def get_product_status(self, product: Dict[str, Any]) -> str:
        """Get status string for a product."""
        current = product.get('current_count', 0)
        minimum = product.get('min_stock', 0)
        maximum = product.get('max_stock', 0)
        
        if current == 0:
            return 'MISSING'
        elif current < minimum:
            return 'LOW'
        elif current >= maximum:
            return 'FULL'
        else:
            return 'GOOD'
    
    def update_status_display(self):
        """Update the status display with current information."""
        try:
            status = self.tracker.get_status()
            
            # Update status variables
            self.status_var.set(status['status'].title())
            self.stats_vars['total_products'].set(str(status['total_products']))
            self.stats_vars['low_stock'].set(str(status['low_stock_count']))
            self.stats_vars['missing'].set(str(status['missing_count']))
            
            # Format last scan time
            last_scan = status['last_scan']
            if last_scan != 'Never':
                try:
                    dt = datetime.fromisoformat(last_scan.replace('Z', '+00:00'))
                    formatted_time = dt.strftime('%H:%M:%S')
                    self.stats_vars['last_scan'].set(formatted_time)
                except:
                    self.stats_vars['last_scan'].set(last_scan)
            else:
                self.stats_vars['last_scan'].set('Never')
                
        except Exception as e:
            self.logger.error(f"Error updating status display: {e}")
    
    def add_log_message(self, message: str, level: str = "INFO"):
        """Add a message to the log display."""
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {level}: {message}\n"
        
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        
        # Limit log size
        lines = self.log_text.get('1.0', tk.END).split('\n')
        if len(lines) > 100:
            self.log_text.delete('1.0', '10.0')
    
    def start_update_loop(self):
        """Start the GUI update loop."""
        self.should_update = True
        self.update_thread = threading.Thread(target=self.update_loop, daemon=True)
        self.update_thread.start()
    
    def update_loop(self):
        """Main update loop running in separate thread."""
        while self.should_update:
            try:
                # Schedule GUI updates on the main thread
                self.root.after_idle(self.update_status_display)
                self.root.after_idle(self.update_product_display)
                
                # Sleep for a bit
                threading.Event().wait(2)  # Update every 2 seconds
                
            except Exception as e:
                self.logger.error(f"Error in update loop: {e}")
    
    def on_closing(self):
        """Handle application closing."""
        if self.is_monitoring:
            if messagebox.askokcancel("Quit", "Stop monitoring and quit?"):
                self.tracker.stop_monitoring()
                self.should_update = False
                self.root.destroy()
        else:
            self.should_update = False
            self.root.destroy()
    
    def run(self):
        """Run the GUI application."""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()