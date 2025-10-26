"""
Core data models for CMMS system.
Provides object-oriented interface for database operations.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta
from dataclasses import dataclass, field, asdict
from .database import get_database


@dataclass
class Asset:
    """Asset/Equipment model"""
    asset_code: str
    name: str
    id: Optional[int] = None
    description: Optional[str] = None
    asset_type: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    serial_number: Optional[str] = None
    location: Optional[str] = None
    department: Optional[str] = None
    installation_date: Optional[date] = None
    purchase_date: Optional[date] = None
    purchase_cost: Optional[float] = None
    current_value: Optional[float] = None
    warranty_expiry: Optional[date] = None
    expected_lifetime_years: Optional[int] = None
    criticality: str = 'Medium'  # Low, Medium, High, Critical
    status: str = 'Active'  # Active, Inactive, Under Maintenance, Decommissioned, Failed
    parent_asset_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def save(self) -> int:
        """Save asset to database."""
        db = get_database()

        if self.id is None:
            # Insert new asset
            query = """
                INSERT INTO assets (
                    asset_code, name, description, asset_type, manufacturer, model,
                    serial_number, location, department, installation_date, purchase_date,
                    purchase_cost, current_value, warranty_expiry, expected_lifetime_years,
                    criticality, status, parent_asset_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                self.asset_code, self.name, self.description, self.asset_type,
                self.manufacturer, self.model, self.serial_number, self.location,
                self.department, self.installation_date, self.purchase_date,
                self.purchase_cost, self.current_value, self.warranty_expiry,
                self.expected_lifetime_years, self.criticality, self.status,
                self.parent_asset_id
            )
            self.id = db.execute_update(query, params)
        else:
            # Update existing asset
            query = """
                UPDATE assets SET
                    asset_code=?, name=?, description=?, asset_type=?, manufacturer=?,
                    model=?, serial_number=?, location=?, department=?, installation_date=?,
                    purchase_date=?, purchase_cost=?, current_value=?, warranty_expiry=?,
                    expected_lifetime_years=?, criticality=?, status=?, parent_asset_id=?,
                    updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (
                self.asset_code, self.name, self.description, self.asset_type,
                self.manufacturer, self.model, self.serial_number, self.location,
                self.department, self.installation_date, self.purchase_date,
                self.purchase_cost, self.current_value, self.warranty_expiry,
                self.expected_lifetime_years, self.criticality, self.status,
                self.parent_asset_id, self.id
            )
            db.execute_update(query, params)

        return self.id

    @classmethod
    def get_by_id(cls, asset_id: int) -> Optional['Asset']:
        """Retrieve asset by ID."""
        db = get_database()
        results = db.execute_query("SELECT * FROM assets WHERE id=?", (asset_id,))

        if results:
            return cls._from_dict(results[0])
        return None

    @classmethod
    def get_by_code(cls, asset_code: str) -> Optional['Asset']:
        """Retrieve asset by asset code."""
        db = get_database()
        results = db.execute_query("SELECT * FROM assets WHERE asset_code=?", (asset_code,))

        if results:
            return cls._from_dict(results[0])
        return None

    @classmethod
    def get_all(cls, status: Optional[str] = None) -> List['Asset']:
        """Retrieve all assets, optionally filtered by status."""
        db = get_database()

        if status:
            results = db.execute_query("SELECT * FROM assets WHERE status=? ORDER BY name", (status,))
        else:
            results = db.execute_query("SELECT * FROM assets ORDER BY name")

        return [cls._from_dict(row) for row in results]

    @classmethod
    def search(cls, search_term: str) -> List['Asset']:
        """Search assets by name, code, or description."""
        db = get_database()
        query = """
            SELECT * FROM assets
            WHERE name LIKE ? OR asset_code LIKE ? OR description LIKE ?
            ORDER BY name
        """
        pattern = f"%{search_term}%"
        results = db.execute_query(query, (pattern, pattern, pattern))

        return [cls._from_dict(row) for row in results]

    def delete(self) -> bool:
        """Delete asset from database."""
        if self.id is None:
            return False

        db = get_database()
        db.execute_update("DELETE FROM assets WHERE id=?", (self.id,))
        return True

    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'Asset':
        """Create Asset instance from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class WorkOrder:
    """Work Order model"""
    work_order_number: str
    asset_id: int
    title: str
    id: Optional[int] = None
    description: Optional[str] = None
    work_type: str = 'Corrective'  # Preventive, Corrective, Predictive, Emergency, Inspection
    priority: str = 'Medium'  # Low, Medium, High, Critical
    status: str = 'Open'  # Open, Assigned, In Progress, On Hold, Completed, Cancelled
    assigned_to: Optional[str] = None
    requested_by: Optional[str] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    actual_start: Optional[datetime] = None
    actual_end: Optional[datetime] = None
    estimated_hours: Optional[float] = None
    actual_hours: Optional[float] = None
    estimated_cost: Optional[float] = None
    actual_cost: Optional[float] = None
    downtime_hours: Optional[float] = None
    completion_notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def save(self) -> int:
        """Save work order to database."""
        db = get_database()

        if self.id is None:
            # Insert new work order
            query = """
                INSERT INTO work_orders (
                    work_order_number, asset_id, title, description, work_type, priority,
                    status, assigned_to, requested_by, scheduled_start, scheduled_end,
                    actual_start, actual_end, estimated_hours, actual_hours, estimated_cost,
                    actual_cost, downtime_hours, completion_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                self.work_order_number, self.asset_id, self.title, self.description,
                self.work_type, self.priority, self.status, self.assigned_to,
                self.requested_by, self.scheduled_start, self.scheduled_end,
                self.actual_start, self.actual_end, self.estimated_hours,
                self.actual_hours, self.estimated_cost, self.actual_cost,
                self.downtime_hours, self.completion_notes
            )
            self.id = db.execute_update(query, params)
        else:
            # Update existing work order
            query = """
                UPDATE work_orders SET
                    work_order_number=?, asset_id=?, title=?, description=?, work_type=?,
                    priority=?, status=?, assigned_to=?, requested_by=?, scheduled_start=?,
                    scheduled_end=?, actual_start=?, actual_end=?, estimated_hours=?,
                    actual_hours=?, estimated_cost=?, actual_cost=?, downtime_hours=?,
                    completion_notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (
                self.work_order_number, self.asset_id, self.title, self.description,
                self.work_type, self.priority, self.status, self.assigned_to,
                self.requested_by, self.scheduled_start, self.scheduled_end,
                self.actual_start, self.actual_end, self.estimated_hours,
                self.actual_hours, self.estimated_cost, self.actual_cost,
                self.downtime_hours, self.completion_notes, self.id
            )
            db.execute_update(query, params)

        return self.id

    @classmethod
    def get_by_id(cls, work_order_id: int) -> Optional['WorkOrder']:
        """Retrieve work order by ID."""
        db = get_database()
        results = db.execute_query("SELECT * FROM work_orders WHERE id=?", (work_order_id,))

        if results:
            return cls._from_dict(results[0])
        return None

    @classmethod
    def get_by_number(cls, work_order_number: str) -> Optional['WorkOrder']:
        """Retrieve work order by work order number."""
        db = get_database()
        results = db.execute_query(
            "SELECT * FROM work_orders WHERE work_order_number=?",
            (work_order_number,)
        )

        if results:
            return cls._from_dict(results[0])
        return None

    @classmethod
    def get_all(cls, status: Optional[str] = None, asset_id: Optional[int] = None) -> List['WorkOrder']:
        """Retrieve all work orders, optionally filtered."""
        db = get_database()

        if status and asset_id:
            results = db.execute_query(
                "SELECT * FROM work_orders WHERE status=? AND asset_id=? ORDER BY created_at DESC",
                (status, asset_id)
            )
        elif status:
            results = db.execute_query(
                "SELECT * FROM work_orders WHERE status=? ORDER BY created_at DESC",
                (status,)
            )
        elif asset_id:
            results = db.execute_query(
                "SELECT * FROM work_orders WHERE asset_id=? ORDER BY created_at DESC",
                (asset_id,)
            )
        else:
            results = db.execute_query("SELECT * FROM work_orders ORDER BY created_at DESC")

        return [cls._from_dict(row) for row in results]

    @classmethod
    def get_open_critical(cls) -> List['WorkOrder']:
        """Get all open work orders with critical priority."""
        db = get_database()
        results = db.execute_query(
            """SELECT * FROM work_orders
               WHERE status IN ('Open', 'Assigned', 'In Progress') AND priority='Critical'
               ORDER BY created_at""")

        return [cls._from_dict(row) for row in results]

    def complete(self, completion_notes: str, actual_hours: float, actual_cost: float):
        """Mark work order as completed."""
        self.status = 'Completed'
        self.actual_end = datetime.now()
        self.completion_notes = completion_notes
        self.actual_hours = actual_hours
        self.actual_cost = actual_cost

        if self.actual_start:
            self.downtime_hours = (self.actual_end - self.actual_start).total_seconds() / 3600

        self.save()

    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'WorkOrder':
        """Create WorkOrder instance from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class MaintenanceSchedule:
    """Maintenance Schedule model"""
    schedule_name: str
    asset_id: int
    maintenance_type: str  # Time-Based, Usage-Based, Condition-Based, Predictive
    frequency_type: str  # Daily, Weekly, Monthly, Quarterly, Yearly, Custom
    id: Optional[int] = None
    frequency_value: Optional[int] = None
    frequency_unit: Optional[str] = None
    last_performed: Optional[datetime] = None
    next_due: Optional[datetime] = None
    estimated_duration: Optional[float] = None
    estimated_cost: Optional[float] = None
    assigned_to: Optional[str] = None
    instructions: Optional[str] = None
    checklist: Optional[str] = None
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def save(self) -> int:
        """Save maintenance schedule to database."""
        db = get_database()

        if self.id is None:
            query = """
                INSERT INTO maintenance_schedules (
                    schedule_name, asset_id, maintenance_type, frequency_type, frequency_value,
                    frequency_unit, last_performed, next_due, estimated_duration, estimated_cost,
                    assigned_to, instructions, checklist, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                self.schedule_name, self.asset_id, self.maintenance_type,
                self.frequency_type, self.frequency_value, self.frequency_unit,
                self.last_performed, self.next_due, self.estimated_duration,
                self.estimated_cost, self.assigned_to, self.instructions,
                self.checklist, self.is_active
            )
            self.id = db.execute_update(query, params)
        else:
            query = """
                UPDATE maintenance_schedules SET
                    schedule_name=?, asset_id=?, maintenance_type=?, frequency_type=?,
                    frequency_value=?, frequency_unit=?, last_performed=?, next_due=?,
                    estimated_duration=?, estimated_cost=?, assigned_to=?, instructions=?,
                    checklist=?, is_active=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (
                self.schedule_name, self.asset_id, self.maintenance_type,
                self.frequency_type, self.frequency_value, self.frequency_unit,
                self.last_performed, self.next_due, self.estimated_duration,
                self.estimated_cost, self.assigned_to, self.instructions,
                self.checklist, self.is_active, self.id
            )
            db.execute_update(query, params)

        return self.id

    @classmethod
    def get_by_id(cls, schedule_id: int) -> Optional['MaintenanceSchedule']:
        """Retrieve maintenance schedule by ID."""
        db = get_database()
        results = db.execute_query("SELECT * FROM maintenance_schedules WHERE id=?", (schedule_id,))

        if results:
            return cls._from_dict(results[0])
        return None

    @classmethod
    def get_by_asset(cls, asset_id: int) -> List['MaintenanceSchedule']:
        """Get all schedules for a specific asset."""
        db = get_database()
        results = db.execute_query(
            "SELECT * FROM maintenance_schedules WHERE asset_id=? AND is_active=1",
            (asset_id,)
        )

        return [cls._from_dict(row) for row in results]

    @classmethod
    def get_due_schedules(cls, days_ahead: int = 7) -> List['MaintenanceSchedule']:
        """Get schedules due within specified days."""
        db = get_database()
        future_date = datetime.now() + timedelta(days=days_ahead)

        results = db.execute_query(
            """SELECT * FROM maintenance_schedules
               WHERE is_active=1 AND next_due <= ? AND next_due IS NOT NULL
               ORDER BY next_due""",
            (future_date,)
        )

        return [cls._from_dict(row) for row in results]

    def calculate_next_due(self):
        """Calculate next due date based on frequency."""
        if not self.last_performed:
            self.next_due = datetime.now()
            return

        if self.frequency_type == 'Daily':
            self.next_due = self.last_performed + timedelta(days=self.frequency_value or 1)
        elif self.frequency_type == 'Weekly':
            self.next_due = self.last_performed + timedelta(weeks=self.frequency_value or 1)
        elif self.frequency_type == 'Monthly':
            days = (self.frequency_value or 1) * 30
            self.next_due = self.last_performed + timedelta(days=days)
        elif self.frequency_type == 'Quarterly':
            days = (self.frequency_value or 1) * 90
            self.next_due = self.last_performed + timedelta(days=days)
        elif self.frequency_type == 'Yearly':
            days = (self.frequency_value or 1) * 365
            self.next_due = self.last_performed + timedelta(days=days)

    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'MaintenanceSchedule':
        """Create MaintenanceSchedule instance from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class SensorData:
    """Sensor Data model for monitoring and predictive analysis"""
    asset_id: int
    sensor_type: str
    measurement_type: str
    measurement_value: float
    id: Optional[int] = None
    sensor_location: Optional[str] = None
    measurement_unit: Optional[str] = None
    threshold_min: Optional[float] = None
    threshold_max: Optional[float] = None
    is_anomaly: bool = False
    recorded_at: Optional[datetime] = None

    def save(self) -> int:
        """Save sensor data to database."""
        db = get_database()

        # Check if value is outside thresholds
        if self.threshold_min is not None and self.measurement_value < self.threshold_min:
            self.is_anomaly = True
        if self.threshold_max is not None and self.measurement_value > self.threshold_max:
            self.is_anomaly = True

        query = """
            INSERT INTO sensor_data (
                asset_id, sensor_type, sensor_location, measurement_type, measurement_value,
                measurement_unit, threshold_min, threshold_max, is_anomaly
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            self.asset_id, self.sensor_type, self.sensor_location, self.measurement_type,
            self.measurement_value, self.measurement_unit, self.threshold_min,
            self.threshold_max, self.is_anomaly
        )
        self.id = db.execute_update(query, params)

        return self.id

    @classmethod
    def get_recent(cls, asset_id: int, hours: int = 24) -> List['SensorData']:
        """Get recent sensor data for an asset."""
        db = get_database()
        past_time = datetime.now() - timedelta(hours=hours)

        results = db.execute_query(
            """SELECT * FROM sensor_data
               WHERE asset_id=? AND recorded_at >= ?
               ORDER BY recorded_at DESC""",
            (asset_id, past_time)
        )

        return [cls._from_dict(row) for row in results]

    @classmethod
    def get_anomalies(cls, asset_id: Optional[int] = None) -> List['SensorData']:
        """Get anomalous sensor readings."""
        db = get_database()

        if asset_id:
            results = db.execute_query(
                """SELECT * FROM sensor_data
                   WHERE asset_id=? AND is_anomaly=1
                   ORDER BY recorded_at DESC""",
                (asset_id,)
            )
        else:
            results = db.execute_query(
                "SELECT * FROM sensor_data WHERE is_anomaly=1 ORDER BY recorded_at DESC"
            )

        return [cls._from_dict(row) for row in results]

    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'SensorData':
        """Create SensorData instance from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class PredictiveMaintenance:
    """Predictive Maintenance Prediction model"""
    asset_id: int
    prediction_type: str
    id: Optional[int] = None
    prediction_model: Optional[str] = None
    failure_probability: Optional[float] = None
    remaining_useful_life_days: Optional[int] = None
    confidence_score: Optional[float] = None
    recommended_action: Optional[str] = None
    prediction_details: Optional[str] = None
    factors_contributing: Optional[str] = None
    predicted_failure_date: Optional[datetime] = None
    prediction_made_at: Optional[datetime] = None
    is_acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    work_order_created: Optional[int] = None

    def save(self) -> int:
        """Save prediction to database."""
        db = get_database()

        if self.id is None:
            query = """
                INSERT INTO predictive_maintenance (
                    asset_id, prediction_type, prediction_model, failure_probability,
                    remaining_useful_life_days, confidence_score, recommended_action,
                    prediction_details, factors_contributing, predicted_failure_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                self.asset_id, self.prediction_type, self.prediction_model,
                self.failure_probability, self.remaining_useful_life_days,
                self.confidence_score, self.recommended_action, self.prediction_details,
                self.factors_contributing, self.predicted_failure_date
            )
            self.id = db.execute_update(query, params)
        else:
            query = """
                UPDATE predictive_maintenance SET
                    is_acknowledged=?, acknowledged_by=?, acknowledged_at=?, work_order_created=?
                WHERE id=?
            """
            params = (
                self.is_acknowledged, self.acknowledged_by, self.acknowledged_at,
                self.work_order_created, self.id
            )
            db.execute_update(query, params)

        return self.id

    @classmethod
    def get_high_risk(cls, threshold: float = 0.7) -> List['PredictiveMaintenance']:
        """Get high-risk predictions."""
        db = get_database()
        results = db.execute_query(
            """SELECT * FROM predictive_maintenance
               WHERE failure_probability >= ? AND is_acknowledged=0
               ORDER BY failure_probability DESC""",
            (threshold,)
        )

        return [cls._from_dict(row) for row in results]

    @classmethod
    def get_by_asset(cls, asset_id: int) -> List['PredictiveMaintenance']:
        """Get predictions for a specific asset."""
        db = get_database()
        results = db.execute_query(
            """SELECT * FROM predictive_maintenance
               WHERE asset_id=?
               ORDER BY prediction_made_at DESC""",
            (asset_id,)
        )

        return [cls._from_dict(row) for row in results]

    def acknowledge(self, acknowledged_by: str, work_order_id: Optional[int] = None):
        """Acknowledge a prediction."""
        self.is_acknowledged = True
        self.acknowledged_by = acknowledged_by
        self.acknowledged_at = datetime.now()
        self.work_order_created = work_order_id
        self.save()

    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'PredictiveMaintenance':
        """Create PredictiveMaintenance instance from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
