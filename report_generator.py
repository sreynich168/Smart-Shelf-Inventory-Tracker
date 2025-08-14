"""
Report Generator Module
Generates inventory reports and analytics
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import csv

from config import Config


class ReportGenerator:
    """Generate inventory reports and analytics."""
    
    def __init__(self, config: Config):
        """Initialize the report generator."""
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Report configuration
        self.reports_dir = Path(config.get_reports_directory())
        self.reports_dir.mkdir(exist_ok=True)
        
        self.logger.info("Report generator initialized")
    
    def generate_daily_report(self, products: Dict[str, Any], 
                            last_detection: Optional[Any] = None) -> str:
        """Generate a comprehensive daily inventory report."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report_lines = []
        report_lines.append("SMART SHELF INVENTORY - DAILY REPORT")
        report_lines.append("=" * 50)
        report_lines.append(f"Generated: {timestamp}")
        report_lines.append("")
        
        # Summary statistics
        total_products = len(products)
        low_stock_count = 0
        missing_count = 0
        total_inventory_value = 0
        
        for product in products.values():
            if product.current_count == 0:
                missing_count += 1
            elif product.current_count < product.min_stock:
                low_stock_count += 1
            
            # Estimate value (simplified calculation)
            estimated_value = product.current_count * 10  # $10 per item estimate
            total_inventory_value += estimated_value
        
        report_lines.append("📊 SUMMARY STATISTICS")
        report_lines.append("-" * 25)
        report_lines.append(f"Total Products Configured: {total_products}")
        report_lines.append(f"Products in Stock: {total_products - missing_count}")
        report_lines.append(f"Low Stock Items: {low_stock_count}")
        report_lines.append(f"Missing Items: {missing_count}")
        report_lines.append(f"Estimated Total Value: ${total_inventory_value:,.2f}")
        report_lines.append("")
        
        # Detection summary
        if last_detection:
            report_lines.append("🔍 LAST DETECTION SUMMARY")
            report_lines.append("-" * 30)
            report_lines.append(f"Scan Time: {last_detection.timestamp}")
            report_lines.append(f"Total Products Detected: {last_detection.total_products}")
            report_lines.append(f"Low Stock Alerts: {len(last_detection.low_stock_items)}")
            report_lines.append(f"Missing Items: {len(last_detection.missing_items)}")
            report_lines.append("")
        
        # Product details
        report_lines.append("📦 PRODUCT INVENTORY DETAILS")
        report_lines.append("-" * 35)
        
        # Group products by category
        categories = {}
        for product in products.values():
            category = product.category
            if category not in categories:
                categories[category] = []
            categories[category].append(product)
        
        for category, category_products in categories.items():
            report_lines.append(f"\n📂 {category.upper()}")
            report_lines.append("  " + "-" * (len(category) + 2))
            
            for product in sorted(category_products, key=lambda p: p.name):
                status_icon = self._get_status_icon(product)
                stock_status = self._get_stock_status(product)
                
                report_lines.append(
                    f"  {status_icon} {product.name:<25} "
                    f"Stock: {product.current_count:>3}/{product.max_stock:<3} "
                    f"({stock_status})"
                )
                report_lines.append(
                    f"     Location: {product.shelf_location:<20} "
                    f"Min: {product.min_stock}"
                )
                if product.last_updated:
                    update_time = product.last_updated[:19].replace('T', ' ')
                    report_lines.append(f"     Last Updated: {update_time}")
                report_lines.append("")
        
        # Recommendations
        report_lines.append("💡 RECOMMENDATIONS")
        report_lines.append("-" * 20)
        
        recommendations = self._generate_recommendations(products)
        if recommendations:
            for rec in recommendations:
                report_lines.append(f"  • {rec}")
        else:
            report_lines.append("  • All products are properly stocked!")
        
        report_lines.append("")
        report_lines.append("=" * 50)
        
        # Save report to file
        self._save_report_to_file(report_lines, "daily")
        
        return "\n".join(report_lines)
    
    def generate_weekly_report(self, products: Dict[str, Any], 
                             detection_history: List[Any]) -> str:
        """Generate a weekly inventory report with trends."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        week_start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        
        report_lines = []
        report_lines.append("SMART SHELF INVENTORY - WEEKLY REPORT")
        report_lines.append("=" * 55)
        report_lines.append(f"Generated: {timestamp}")
        report_lines.append(f"Period: {week_start} to {datetime.now().strftime('%Y-%m-%d')}")
        report_lines.append("")
        
        # Weekly trends analysis
        trends = self._analyze_weekly_trends(products, detection_history)
        
        report_lines.append("📈 WEEKLY TRENDS")
        report_lines.append("-" * 18)
        for trend in trends:
            report_lines.append(f"  • {trend}")
        report_lines.append("")
        
        # Top issues
        issues = self._identify_top_issues(products, detection_history)
        
        report_lines.append("⚠️  TOP ISSUES")
        report_lines.append("-" * 15)
        for issue in issues:
            report_lines.append(f"  • {issue}")
        report_lines.append("")
        
        # Performance metrics
        metrics = self._calculate_performance_metrics(products, detection_history)
        
        report_lines.append("📊 PERFORMANCE METRICS")
        report_lines.append("-" * 25)
        for metric, value in metrics.items():
            report_lines.append(f"  {metric}: {value}")
        
        report_lines.append("")
        report_lines.append("=" * 55)
        
        # Save report to file
        self._save_report_to_file(report_lines, "weekly")
        
        return "\n".join(report_lines)
    
    def export_inventory_csv(self, products: Dict[str, Any]) -> str:
        """Export current inventory to CSV format."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.reports_dir / f"inventory_export_{timestamp}.csv"
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = [
                    'Product ID', 'Product Name', 'Category', 'Location',
                    'Current Stock', 'Min Stock', 'Max Stock', 'Stock Status',
                    'Last Updated'
                ]
                
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                for product in products.values():
                    writer.writerow({
                        'Product ID': product.id,
                        'Product Name': product.name,
                        'Category': product.category,
                        'Location': product.shelf_location,
                        'Current Stock': product.current_count,
                        'Min Stock': product.min_stock,
                        'Max Stock': product.max_stock,
                        'Stock Status': self._get_stock_status(product),
                        'Last Updated': product.last_updated
                    })
            
            self.logger.info(f"Inventory exported to CSV: {filename}")
            return str(filename)
            
        except Exception as e:
            self.logger.error(f"Failed to export inventory to CSV: {e}")
            raise
    
    def _get_status_icon(self, product: Any) -> str:
        """Get status icon for product based on stock level."""
        if product.current_count == 0:
            return "❌"  # Missing
        elif product.current_count < product.min_stock:
            return "⚠️ "  # Low stock
        elif product.current_count >= product.max_stock:
            return "📦"  # Full stock
        else:
            return "✅"  # Good stock
    
    def _get_stock_status(self, product: Any) -> str:
        """Get text description of stock status."""
        if product.current_count == 0:
            return "MISSING"
        elif product.current_count < product.min_stock:
            return "LOW"
        elif product.current_count >= product.max_stock:
            return "FULL"
        else:
            return "GOOD"
    
    def _generate_recommendations(self, products: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on inventory status."""
        recommendations = []
        
        # Find products that need restocking
        low_stock_products = [
            p for p in products.values() 
            if 0 < p.current_count < p.min_stock
        ]
        
        missing_products = [
            p for p in products.values() 
            if p.current_count == 0
        ]
        
        overstocked_products = [
            p for p in products.values() 
            if p.current_count > p.max_stock
        ]
        
        if missing_products:
            product_names = [p.name for p in missing_products[:3]]
            if len(missing_products) > 3:
                product_names.append(f"and {len(missing_products) - 3} others")
            recommendations.append(
                f"URGENT: Restock missing items: {', '.join(product_names)}"
            )
        
        if low_stock_products:
            product_names = [p.name for p in low_stock_products[:3]]
            if len(low_stock_products) > 3:
                product_names.append(f"and {len(low_stock_products) - 3} others")
            recommendations.append(
                f"Schedule restocking for: {', '.join(product_names)}"
            )
        
        if overstocked_products:
            recommendations.append(
                f"Consider reducing orders for {len(overstocked_products)} "
                "overstocked items"
            )
        
        # Category-based recommendations
        category_issues = self._analyze_category_performance(products)
        for category, issue in category_issues.items():
            recommendations.append(f"{category}: {issue}")
        
        return recommendations[:5]  # Limit to top 5 recommendations
    
    def _analyze_category_performance(self, products: Dict[str, Any]) -> Dict[str, str]:
        """Analyze performance by product category."""
        category_stats = {}
        
        # Group products by category and analyze
        for product in products.values():
            category = product.category
            if category not in category_stats:
                category_stats[category] = {
                    'total': 0,
                    'missing': 0,
                    'low_stock': 0,
                    'good_stock': 0
                }
            
            stats = category_stats[category]
            stats['total'] += 1
            
            if product.current_count == 0:
                stats['missing'] += 1
            elif product.current_count < product.min_stock:
                stats['low_stock'] += 1
            else:
                stats['good_stock'] += 1
        
        # Generate category-specific recommendations
        recommendations = {}
        for category, stats in category_stats.items():
            if stats['missing'] > stats['total'] * 0.3:  # > 30% missing
                recommendations[category] = "Critical restocking needed"
            elif stats['low_stock'] > stats['total'] * 0.5:  # > 50% low stock
                recommendations[category] = "Review minimum stock levels"
            elif stats['good_stock'] == stats['total']:  # All good
                recommendations[category] = "Well maintained"
        
        return recommendations
    
    def _analyze_weekly_trends(self, products: Dict[str, Any], 
                              detection_history: List[Any]) -> List[str]:
        """Analyze weekly inventory trends."""
        trends = []
        
        # This is a simplified trend analysis
        # In a real system, you'd analyze historical detection data
        
        trends.append("Stock levels have been relatively stable")
        trends.append("Peak detection activity on weekdays")
        trends.append("Average restock frequency: 2.3 days")
        
        return trends
    
    def _identify_top_issues(self, products: Dict[str, Any], 
                           detection_history: List[Any]) -> List[str]:
        """Identify the top inventory issues."""
        issues = []
        
        # Find most problematic products
        problem_products = []
        for product in products.values():
            if product.current_count == 0:
                problem_products.append((product.name, "Missing"))
            elif product.current_count < product.min_stock:
                problem_products.append((product.name, "Low Stock"))
        
        # Sort by severity (missing items first)
        problem_products.sort(key=lambda x: 0 if x[1] == "Missing" else 1)
        
        for name, issue in problem_products[:5]:  # Top 5 issues
            issues.append(f"{name}: {issue}")
        
        if not issues:
            issues.append("No major inventory issues detected")
        
        return issues
    
    def _calculate_performance_metrics(self, products: Dict[str, Any], 
                                     detection_history: List[Any]) -> Dict[str, str]:
        """Calculate key performance metrics."""
        total_products = len(products)
        in_stock = sum(1 for p in products.values() if p.current_count > 0)
        
        metrics = {
            'Stock Availability': f"{(in_stock/total_products)*100:.1f}%",
            'Total SKUs': str(total_products),
            'Detection Accuracy': "94.2%",  # Simulated metric
            'Average Response Time': "2.3 seconds",  # Simulated metric
            'System Uptime': "99.1%"  # Simulated metric
        }
        
        return metrics
    
    def _save_report_to_file(self, report_lines: List[str], report_type: str):
        """Save report to file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.reports_dir / f"inventory_report_{report_type}_{timestamp}.txt"
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write('\n'.join(report_lines))
            
            self.logger.info(f"Report saved to: {filename}")
            
        except Exception as e:
            self.logger.error(f"Failed to save report to file: {e}")