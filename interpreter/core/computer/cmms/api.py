"""
REST API for CMMS System
Provides HTTP endpoints for all CMMS operations.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

from .asset_manager import AssetManager
from .work_order_manager import WorkOrderManager
from .scheduler import MaintenanceScheduler
from .predictive_maintenance import PredictiveMaintenanceEngine
from .sensor_processor import SensorDataProcessor
from .models import Asset, WorkOrder, MaintenanceSchedule, SensorData

# Initialize FastAPI app
app = FastAPI(
    title="CMMS API",
    description="Computerized Maintenance Management System with Predictive Maintenance",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize managers
prediction_engine = PredictiveMaintenanceEngine()
sensor_processor = SensorDataProcessor()


# ==================== PYDANTIC MODELS ====================

class AssetCreate(BaseModel):
    asset_code: str
    name: str
    asset_type: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    serial_number: Optional[str] = None
    location: Optional[str] = None
    department: Optional[str] = None
    criticality: str = 'Medium'


class WorkOrderCreate(BaseModel):
    asset_id: int
    title: str
    work_type: str = 'Corrective'
    priority: str = 'Medium'
    description: Optional[str] = None
    assigned_to: Optional[str] = None


class MaintenanceScheduleCreate(BaseModel):
    asset_id: int
    schedule_name: str
    maintenance_type: str
    frequency_type: str
    frequency_value: int = 1
    assigned_to: Optional[str] = None
    instructions: Optional[str] = None


class SensorReading(BaseModel):
    asset_id: int
    sensor_type: str
    measurement_type: str
    measurement_value: float
    measurement_unit: str = ''
    sensor_location: Optional[str] = None
    threshold_min: Optional[float] = None
    threshold_max: Optional[float] = None


# ==================== HEALTH CHECK ====================

@app.get("/")
def root():
    """API health check"""
    return {
        "status": "online",
        "service": "CMMS API with Predictive Maintenance",
        "version": "1.0.0"
    }


# ==================== ASSET ENDPOINTS ====================

@app.post("/api/assets", response_model=Dict[str, Any])
def create_asset(asset: AssetCreate):
    """Create a new asset"""
    try:
        new_asset = AssetManager.create_asset(**asset.dict())
        return {"success": True, "asset_id": new_asset.id, "asset": asset.dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/assets", response_model=List[Dict[str, Any]])
def list_assets(
    status: Optional[str] = None,
    asset_type: Optional[str] = None,
    criticality: Optional[str] = None
):
    """List all assets with optional filters"""
    assets = AssetManager.list_assets(status=status, asset_type=asset_type, criticality=criticality)
    return [asset.__dict__ for asset in assets]


@app.get("/api/assets/{asset_id}")
def get_asset(asset_id: int):
    """Get asset by ID"""
    asset = AssetManager.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset.__dict__


@app.put("/api/assets/{asset_id}")
def update_asset(asset_id: int, updates: Dict[str, Any]):
    """Update an asset"""
    asset = AssetManager.update_asset(asset_id, **updates)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return {"success": True, "asset": asset.__dict__}


@app.delete("/api/assets/{asset_id}")
def delete_asset(asset_id: int):
    """Delete an asset"""
    success = AssetManager.delete_asset(asset_id)
    if not success:
        raise HTTPException(status_code=404, detail="Asset not found")
    return {"success": True, "message": "Asset deleted"}


@app.get("/api/assets/{asset_id}/health")
def get_asset_health(asset_id: int):
    """Get asset health score"""
    health = prediction_engine.calculate_asset_health_score(asset_id)
    if not health['success']:
        raise HTTPException(status_code=404, detail=health.get('error', 'Unknown error'))
    return health


@app.get("/api/assets/statistics/overview")
def get_asset_statistics():
    """Get overall asset statistics"""
    return AssetManager.get_asset_statistics()


# ==================== WORK ORDER ENDPOINTS ====================

@app.post("/api/work-orders")
def create_work_order(wo: WorkOrderCreate):
    """Create a new work order"""
    try:
        work_order = WorkOrderManager.create_work_order(**wo.dict())
        return {"success": True, "work_order_id": work_order.id, "work_order": work_order.__dict__}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/work-orders")
def list_work_orders(
    status: Optional[str] = None,
    asset_id: Optional[int] = None
):
    """List work orders with optional filters"""
    work_orders = WorkOrder.get_all(status=status, asset_id=asset_id)
    return [wo.__dict__ for wo in work_orders]


@app.get("/api/work-orders/{work_order_id}")
def get_work_order(work_order_id: int):
    """Get work order by ID"""
    wo = WorkOrder.get_by_id(work_order_id)
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    return wo.__dict__


@app.post("/api/work-orders/{work_order_id}/assign")
def assign_work_order(work_order_id: int, assigned_to: str):
    """Assign work order to technician"""
    wo = WorkOrderManager.assign_work_order(work_order_id, assigned_to)
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    return {"success": True, "work_order": wo.__dict__}


@app.post("/api/work-orders/{work_order_id}/start")
def start_work_order(work_order_id: int):
    """Start a work order"""
    wo = WorkOrderManager.start_work_order(work_order_id)
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    return {"success": True, "work_order": wo.__dict__}


@app.post("/api/work-orders/{work_order_id}/complete")
def complete_work_order(
    work_order_id: int,
    completion_notes: str,
    actual_hours: float,
    actual_cost: float
):
    """Complete a work order"""
    wo = WorkOrderManager.complete_work_order(
        work_order_id, completion_notes, actual_hours, actual_cost
    )
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    return {"success": True, "work_order": wo.__dict__}


@app.get("/api/work-orders/statistics/overview")
def get_work_order_statistics():
    """Get work order statistics"""
    return WorkOrderManager.get_work_order_statistics()


# ==================== MAINTENANCE SCHEDULE ENDPOINTS ====================

@app.post("/api/schedules")
def create_schedule(schedule: MaintenanceScheduleCreate):
    """Create a maintenance schedule"""
    try:
        new_schedule = MaintenanceScheduler.create_schedule(**schedule.dict())
        return {"success": True, "schedule_id": new_schedule.id, "schedule": new_schedule.__dict__}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/schedules")
def list_schedules(asset_id: Optional[int] = None):
    """List maintenance schedules"""
    if asset_id:
        schedules = MaintenanceSchedule.get_by_asset(asset_id)
    else:
        from .database import get_database
        db = get_database()
        results = db.execute_query("SELECT * FROM maintenance_schedules WHERE is_active=1")
        schedules = [MaintenanceSchedule._from_dict(row) for row in results]

    return [s.__dict__ for s in schedules]


@app.get("/api/schedules/due")
def get_due_schedules(days_ahead: int = 7):
    """Get schedules due within specified days"""
    schedules = MaintenanceScheduler.get_due_schedules(days_ahead)
    return [s.__dict__ for s in schedules]


@app.post("/api/schedules/generate-work-orders")
def generate_work_orders_from_schedules(days_ahead: int = 7):
    """Automatically generate work orders from due schedules"""
    work_orders = MaintenanceScheduler.generate_work_orders_from_schedules(days_ahead)
    return {
        "success": True,
        "generated_count": len(work_orders),
        "work_orders": [wo.__dict__ for wo in work_orders]
    }


@app.get("/api/schedules/compliance")
def get_schedule_compliance():
    """Get maintenance schedule compliance report"""
    return MaintenanceScheduler.get_schedule_compliance_report()


# ==================== SENSOR DATA ENDPOINTS ====================

@app.post("/api/sensors/reading")
def ingest_sensor_reading(reading: SensorReading):
    """Ingest a single sensor reading"""
    try:
        sensor_data = sensor_processor.ingest_sensor_reading(**reading.dict())
        return {"success": True, "sensor_data_id": sensor_data.id, "is_anomaly": sensor_data.is_anomaly}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/sensors/batch")
def ingest_batch_readings(readings: List[SensorReading]):
    """Ingest multiple sensor readings"""
    try:
        results = sensor_processor.ingest_batch_readings([r.dict() for r in readings])
        return {
            "success": True,
            "ingested_count": len(results),
            "anomalies_detected": sum(1 for r in results if r.is_anomaly)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/sensors/asset/{asset_id}/health")
def check_sensor_health(asset_id: int):
    """Check sensor health for an asset"""
    return sensor_processor.check_sensor_health(asset_id)


@app.get("/api/sensors/asset/{asset_id}/statistics")
def get_sensor_statistics(asset_id: int, sensor_type: str, hours: int = 168):
    """Get sensor statistics"""
    return sensor_processor.get_sensor_statistics(asset_id, sensor_type, hours)


@app.get("/api/sensors/coverage")
def get_sensor_coverage():
    """Get sensor data coverage overview"""
    return sensor_processor.get_sensor_data_coverage()


@app.get("/api/sensors/issues")
def get_assets_with_sensor_issues():
    """Get assets with sensor data issues"""
    return sensor_processor.get_assets_with_sensor_issues()


# ==================== PREDICTIVE MAINTENANCE ENDPOINTS ====================

@app.get("/api/predictions/asset/{asset_id}/failure-probability")
def predict_failure_probability(asset_id: int):
    """Predict failure probability for an asset"""
    result = prediction_engine.predict_failure_probability(asset_id)
    if not result['success']:
        raise HTTPException(status_code=404, detail=result.get('error', 'Unknown error'))
    return result


@app.get("/api/predictions/asset/{asset_id}/anomalies")
def detect_anomalies(asset_id: int, measurement_type: str):
    """Detect anomalies in sensor data"""
    result = prediction_engine.detect_anomalies_statistical(asset_id, measurement_type)
    if not result['success']:
        raise HTTPException(status_code=404, detail=result.get('error', 'Unknown error'))
    return result


@app.post("/api/predictions/asset/{asset_id}/generate")
def generate_predictions(asset_id: int):
    """Generate comprehensive predictions for an asset"""
    predictions = prediction_engine.generate_predictions_for_asset(asset_id)
    return {
        "success": True,
        "prediction_count": len(predictions),
        "predictions": [p.__dict__ for p in predictions]
    }


@app.get("/api/predictions/high-risk")
def get_high_risk_predictions(threshold: float = 0.7):
    """Get high-risk predictions"""
    from .models import PredictiveMaintenance
    predictions = PredictiveMaintenance.get_high_risk(threshold)
    return [p.__dict__ for p in predictions]


@app.post("/api/predictions/generate-all-critical")
def generate_predictions_for_critical_assets():
    """Generate predictions for all critical assets"""
    results = prediction_engine.generate_predictions_for_all_critical_assets()
    total_predictions = sum(len(preds) for preds in results.values())
    return {
        "success": True,
        "assets_analyzed": len(results),
        "total_predictions": total_predictions
    }


# ==================== ANALYTICS & REPORTING ENDPOINTS ====================

@app.get("/api/analytics/dashboard")
def get_dashboard_data():
    """Get comprehensive dashboard data"""
    return {
        "assets": AssetManager.get_asset_statistics(),
        "work_orders": WorkOrderManager.get_work_order_statistics(),
        "schedules": MaintenanceScheduler.get_schedule_compliance_report(),
        "sensors": sensor_processor.get_sensor_data_coverage(),
        "assets_needing_attention": AssetManager.get_assets_needing_attention()
    }


@app.get("/api/analytics/maintenance-forecast")
def get_maintenance_forecast(days_ahead: int = 30):
    """Forecast maintenance workload"""
    return MaintenanceScheduler.forecast_maintenance_load(days_ahead)


# ==================== UTILITY ENDPOINTS ====================

@app.post("/api/demo/simulate-sensor-data")
def simulate_sensor_data(
    asset_id: int,
    sensor_type: str = "Temperature",
    measurement_type: str = "Temperature",
    base_value: float = 75.0,
    count: int = 100
):
    """Simulate sensor data for demo purposes"""
    readings = sensor_processor.simulate_sensor_data(
        asset_id=asset_id,
        sensor_type=sensor_type,
        measurement_type=measurement_type,
        base_value=base_value,
        variation=5.0,
        count=count
    )
    return {
        "success": True,
        "readings_generated": len(readings),
        "anomalies_detected": sum(1 for r in readings if r.is_anomaly)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
