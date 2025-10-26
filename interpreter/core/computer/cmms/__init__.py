"""
CMMS (Computerized Maintenance Management System) with Predictive Maintenance

A comprehensive maintenance management system with built-in ML-based predictive maintenance
capabilities. Integrates with Open Interpreter for AI-powered maintenance operations.

Features:
- Asset/Equipment Management
- Work Order Management
- Maintenance Scheduling
- Sensor Data Collection & Processing
- Predictive Maintenance Analysis
- Anomaly Detection
- Failure Prediction
- Health Scoring
- REST API

Usage:
    from interpreter.core.computer.cmms import CMMS

    # Initialize CMMS
    cmms = CMMS()

    # Create an asset
    asset = cmms.create_asset(
        asset_code="PUMP-001",
        name="Main Water Pump",
        asset_type="Pump",
        location="Building A",
        criticality="High"
    )

    # Create a work order
    wo = cmms.create_work_order(
        asset_id=asset.id,
        title="Preventive Maintenance",
        work_type="Preventive"
    )

    # Ingest sensor data
    cmms.ingest_sensor_reading(
        asset_id=asset.id,
        sensor_type="Vibration",
        measurement_type="Amplitude",
        measurement_value=2.5,
        threshold_max=3.0
    )

    # Get predictions
    prediction = cmms.predict_failure(asset.id)
"""

from .database import CMDatabase, get_database, reset_database
from .models import (
    Asset,
    WorkOrder,
    MaintenanceSchedule,
    SensorData,
    PredictiveMaintenance
)
from .asset_manager import AssetManager
from .work_order_manager import WorkOrderManager
from .scheduler import MaintenanceScheduler
from .predictive_maintenance import PredictiveMaintenanceEngine
from .sensor_processor import SensorDataProcessor

__version__ = "1.0.0"
__all__ = [
    'CMMS',
    'CMDatabase',
    'Asset',
    'WorkOrder',
    'MaintenanceSchedule',
    'SensorData',
    'PredictiveMaintenance',
    'AssetManager',
    'WorkOrderManager',
    'MaintenanceScheduler',
    'PredictiveMaintenanceEngine',
    'SensorDataProcessor'
]


class CMMS:
    """
    Main CMMS interface - provides unified access to all CMMS functionality.
    """

    def __init__(self, db_path=None):
        """
        Initialize CMMS system.

        Args:
            db_path: Optional path to database file
        """
        self.db = get_database(db_path)
        self.assets = AssetManager()
        self.work_orders = WorkOrderManager()
        self.scheduler = MaintenanceScheduler()
        self.predictions = PredictiveMaintenanceEngine()
        self.sensors = SensorDataProcessor()

    # ==================== ASSET OPERATIONS ====================

    def create_asset(self, asset_code: str, name: str, **kwargs):
        """Create a new asset."""
        return self.assets.create_asset(asset_code, name, **kwargs)

    def get_asset(self, asset_id: int):
        """Get asset by ID."""
        return self.assets.get_asset(asset_id)

    def update_asset(self, asset_id: int, **kwargs):
        """Update an asset."""
        return self.assets.update_asset(asset_id, **kwargs)

    def delete_asset(self, asset_id: int):
        """Delete an asset."""
        return self.assets.delete_asset(asset_id)

    def list_assets(self, **filters):
        """List assets with optional filters."""
        return self.assets.list_assets(**filters)

    def search_assets(self, search_term: str):
        """Search assets."""
        return self.assets.search_assets(search_term)

    # ==================== WORK ORDER OPERATIONS ====================

    def create_work_order(self, asset_id: int, title: str, **kwargs):
        """Create a new work order."""
        return self.work_orders.create_work_order(asset_id, title, **kwargs)

    def get_work_order(self, work_order_id: int):
        """Get work order by ID."""
        return WorkOrder.get_by_id(work_order_id)

    def assign_work_order(self, work_order_id: int, assigned_to: str, **kwargs):
        """Assign work order to technician."""
        return self.work_orders.assign_work_order(work_order_id, assigned_to, **kwargs)

    def start_work_order(self, work_order_id: int):
        """Start a work order."""
        return self.work_orders.start_work_order(work_order_id)

    def complete_work_order(self, work_order_id: int, notes: str, hours: float, cost: float):
        """Complete a work order."""
        return self.work_orders.complete_work_order(work_order_id, notes, hours, cost)

    # ==================== SCHEDULING OPERATIONS ====================

    def create_schedule(self, asset_id: int, schedule_name: str, **kwargs):
        """Create a maintenance schedule."""
        return self.scheduler.create_schedule(asset_id, schedule_name, **kwargs)

    def get_due_schedules(self, days_ahead: int = 7):
        """Get schedules due within specified days."""
        return self.scheduler.get_due_schedules(days_ahead)

    def generate_work_orders_from_schedules(self, days_ahead: int = 7):
        """Auto-generate work orders from due schedules."""
        return self.scheduler.generate_work_orders_from_schedules(days_ahead)

    # ==================== SENSOR OPERATIONS ====================

    def ingest_sensor_reading(self, asset_id: int, sensor_type: str, **kwargs):
        """Ingest a sensor reading."""
        return self.sensors.ingest_sensor_reading(asset_id, sensor_type, **kwargs)

    def check_sensor_health(self, asset_id: int):
        """Check sensor health for an asset."""
        return self.sensors.check_sensor_health(asset_id)

    def simulate_sensor_data(self, asset_id: int, **kwargs):
        """Simulate sensor data for testing."""
        return self.sensors.simulate_sensor_data(asset_id, **kwargs)

    # ==================== PREDICTIVE MAINTENANCE ====================

    def predict_failure(self, asset_id: int):
        """Predict failure probability for an asset."""
        return self.predictions.predict_failure_probability(asset_id)

    def detect_anomalies(self, asset_id: int, measurement_type: str):
        """Detect anomalies in sensor data."""
        return self.predictions.detect_anomalies_statistical(asset_id, measurement_type)

    def calculate_health_score(self, asset_id: int):
        """Calculate asset health score."""
        return self.predictions.calculate_asset_health_score(asset_id)

    def generate_predictions(self, asset_id: int):
        """Generate comprehensive predictions for an asset."""
        return self.predictions.generate_predictions_for_asset(asset_id)

    # ==================== ANALYTICS & REPORTING ====================

    def get_dashboard_data(self):
        """Get comprehensive dashboard data."""
        return {
            'assets': self.assets.get_asset_statistics(),
            'work_orders': self.work_orders.get_work_order_statistics(),
            'schedules': self.scheduler.get_schedule_compliance_report(),
            'sensors': self.sensors.get_sensor_data_coverage(),
            'assets_needing_attention': self.assets.get_assets_needing_attention()
        }

    def get_asset_statistics(self):
        """Get asset statistics."""
        return self.assets.get_asset_statistics()

    def get_work_order_statistics(self):
        """Get work order statistics."""
        return self.work_orders.get_work_order_statistics()

    def forecast_maintenance_load(self, days_ahead: int = 30):
        """Forecast maintenance workload."""
        return self.scheduler.forecast_maintenance_load(days_ahead)

    # ==================== UTILITY OPERATIONS ====================

    def backup_database(self, backup_path=None):
        """Backup the database."""
        return self.db.backup_database(backup_path)

    def __repr__(self):
        return f"<CMMS System v{__version__}>"
