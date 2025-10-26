"""
CMMS Computer Module Integration
Integrates CMMS system with Open Interpreter's computer module system.
"""

from ..utils.recipient_utils import format_to_recipient
from . import CMMS as CMSystem


class CMMS:
    """
    CMMS computer module for Open Interpreter.
    Provides AI-powered maintenance management capabilities.
    """

    def __init__(self, computer):
        self.computer = computer
        self.cmms = CMSystem()
        self._setup_functions()

    def _setup_functions(self):
        """Setup available functions for the CMMS module"""
        self.functions = {
            # Asset management
            "create_asset": self.create_asset,
            "get_asset": self.get_asset,
            "list_assets": self.list_assets,
            "update_asset": self.update_asset,
            "search_assets": self.search_assets,

            # Work orders
            "create_work_order": self.create_work_order,
            "assign_work_order": self.assign_work_order,
            "start_work_order": self.start_work_order,
            "complete_work_order": self.complete_work_order,
            "list_work_orders": self.list_work_orders,

            # Maintenance scheduling
            "create_schedule": self.create_schedule,
            "get_due_schedules": self.get_due_schedules,
            "generate_work_orders_from_schedules": self.generate_work_orders_from_schedules,

            # Sensor data
            "ingest_sensor_reading": self.ingest_sensor_reading,
            "check_sensor_health": self.check_sensor_health,

            # Predictive maintenance
            "predict_failure": self.predict_failure,
            "detect_anomalies": self.detect_anomalies,
            "calculate_health_score": self.calculate_health_score,
            "generate_predictions": self.generate_predictions,

            # Analytics
            "get_dashboard": self.get_dashboard,
            "get_statistics": self.get_statistics,
        }

    # ==================== ASSET MANAGEMENT ====================

    def create_asset(self, asset_code, name, **kwargs):
        """
        Create a new asset in the CMMS system.

        Args:
            asset_code: Unique asset code
            name: Asset name
            **kwargs: Additional asset attributes

        Returns:
            Created asset object
        """
        asset = self.cmms.create_asset(asset_code, name, **kwargs)
        return format_to_recipient({
            "success": True,
            "message": f"Asset created: {asset.name}",
            "asset_id": asset.id,
            "asset_code": asset.asset_code
        })

    def get_asset(self, asset_id):
        """Get asset by ID."""
        asset = self.cmms.get_asset(asset_id)
        if not asset:
            return format_to_recipient({"success": False, "error": "Asset not found"})

        return format_to_recipient({
            "success": True,
            "asset": {
                "id": asset.id,
                "code": asset.asset_code,
                "name": asset.name,
                "type": asset.asset_type,
                "status": asset.status,
                "criticality": asset.criticality,
                "location": asset.location
            }
        })

    def list_assets(self, **filters):
        """List all assets with optional filters."""
        assets = self.cmms.list_assets(**filters)
        return format_to_recipient({
            "success": True,
            "count": len(assets),
            "assets": [
                {
                    "id": a.id,
                    "code": a.asset_code,
                    "name": a.name,
                    "type": a.asset_type,
                    "status": a.status,
                    "criticality": a.criticality
                }
                for a in assets
            ]
        })

    def update_asset(self, asset_id, **kwargs):
        """Update an asset."""
        asset = self.cmms.update_asset(asset_id, **kwargs)
        if not asset:
            return format_to_recipient({"success": False, "error": "Asset not found"})

        return format_to_recipient({
            "success": True,
            "message": f"Asset updated: {asset.name}",
            "asset_id": asset.id
        })

    def search_assets(self, search_term):
        """Search assets by name, code, or description."""
        assets = self.cmms.search_assets(search_term)
        return format_to_recipient({
            "success": True,
            "count": len(assets),
            "results": [
                {"id": a.id, "code": a.asset_code, "name": a.name}
                for a in assets
            ]
        })

    # ==================== WORK ORDERS ====================

    def create_work_order(self, asset_id, title, **kwargs):
        """Create a new work order."""
        wo = self.cmms.create_work_order(asset_id, title, **kwargs)
        return format_to_recipient({
            "success": True,
            "message": f"Work order created: {wo.work_order_number}",
            "work_order_id": wo.id,
            "work_order_number": wo.work_order_number
        })

    def assign_work_order(self, work_order_id, assigned_to):
        """Assign a work order to a technician."""
        wo = self.cmms.assign_work_order(work_order_id, assigned_to)
        if not wo:
            return format_to_recipient({"success": False, "error": "Work order not found"})

        return format_to_recipient({
            "success": True,
            "message": f"Work order {wo.work_order_number} assigned to {assigned_to}"
        })

    def start_work_order(self, work_order_id):
        """Start a work order."""
        wo = self.cmms.start_work_order(work_order_id)
        if not wo:
            return format_to_recipient({"success": False, "error": "Work order not found"})

        return format_to_recipient({
            "success": True,
            "message": f"Work order {wo.work_order_number} started",
            "status": wo.status
        })

    def complete_work_order(self, work_order_id, notes, hours, cost):
        """Complete a work order."""
        wo = self.cmms.complete_work_order(work_order_id, notes, hours, cost)
        if not wo:
            return format_to_recipient({"success": False, "error": "Work order not found"})

        return format_to_recipient({
            "success": True,
            "message": f"Work order {wo.work_order_number} completed",
            "hours": wo.actual_hours,
            "cost": wo.actual_cost
        })

    def list_work_orders(self, **filters):
        """List work orders with optional filters."""
        from .models import WorkOrder
        work_orders = WorkOrder.get_all(**filters)
        return format_to_recipient({
            "success": True,
            "count": len(work_orders),
            "work_orders": [
                {
                    "id": wo.id,
                    "number": wo.work_order_number,
                    "title": wo.title,
                    "status": wo.status,
                    "priority": wo.priority,
                    "type": wo.work_type
                }
                for wo in work_orders
            ]
        })

    # ==================== MAINTENANCE SCHEDULING ====================

    def create_schedule(self, asset_id, schedule_name, **kwargs):
        """Create a maintenance schedule."""
        schedule = self.cmms.create_schedule(asset_id, schedule_name, **kwargs)
        return format_to_recipient({
            "success": True,
            "message": f"Schedule created: {schedule.schedule_name}",
            "schedule_id": schedule.id,
            "next_due": str(schedule.next_due)
        })

    def get_due_schedules(self, days_ahead=7):
        """Get schedules due within specified days."""
        schedules = self.cmms.get_due_schedules(days_ahead)
        return format_to_recipient({
            "success": True,
            "count": len(schedules),
            "schedules": [
                {
                    "id": s.id,
                    "name": s.schedule_name,
                    "asset_id": s.asset_id,
                    "next_due": str(s.next_due)
                }
                for s in schedules
            ]
        })

    def generate_work_orders_from_schedules(self, days_ahead=7):
        """Auto-generate work orders from due schedules."""
        work_orders = self.cmms.generate_work_orders_from_schedules(days_ahead)
        return format_to_recipient({
            "success": True,
            "message": f"Generated {len(work_orders)} work orders from schedules",
            "count": len(work_orders)
        })

    # ==================== SENSOR DATA ====================

    def ingest_sensor_reading(self, asset_id, sensor_type, **kwargs):
        """Ingest a sensor reading."""
        sensor_data = self.cmms.ingest_sensor_reading(asset_id, sensor_type, **kwargs)
        return format_to_recipient({
            "success": True,
            "message": "Sensor reading ingested",
            "is_anomaly": sensor_data.is_anomaly
        })

    def check_sensor_health(self, asset_id):
        """Check sensor health for an asset."""
        health = self.cmms.check_sensor_health(asset_id)
        return format_to_recipient(health)

    # ==================== PREDICTIVE MAINTENANCE ====================

    def predict_failure(self, asset_id):
        """Predict failure probability for an asset."""
        prediction = self.cmms.predict_failure(asset_id)
        return format_to_recipient(prediction)

    def detect_anomalies(self, asset_id, measurement_type):
        """Detect anomalies in sensor data."""
        result = self.cmms.detect_anomalies(asset_id, measurement_type)
        return format_to_recipient(result)

    def calculate_health_score(self, asset_id):
        """Calculate asset health score."""
        health = self.cmms.calculate_health_score(asset_id)
        return format_to_recipient(health)

    def generate_predictions(self, asset_id):
        """Generate comprehensive predictions for an asset."""
        predictions = self.cmms.generate_predictions(asset_id)
        return format_to_recipient({
            "success": True,
            "prediction_count": len(predictions),
            "predictions": [
                {
                    "type": p.prediction_type,
                    "failure_probability": p.failure_probability,
                    "recommended_action": p.recommended_action
                }
                for p in predictions
            ]
        })

    # ==================== ANALYTICS ====================

    def get_dashboard(self):
        """Get comprehensive dashboard data."""
        dashboard = self.cmms.get_dashboard_data()
        return format_to_recipient({
            "success": True,
            "dashboard": dashboard
        })

    def get_statistics(self):
        """Get system statistics."""
        return format_to_recipient({
            "success": True,
            "assets": self.cmms.get_asset_statistics(),
            "work_orders": self.cmms.get_work_order_statistics()
        })
