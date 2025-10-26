"""
Basic tests for CMMS system functionality.
"""

import pytest
import os
import tempfile
from datetime import datetime

from interpreter.core.computer.cmms import (
    CMMS,
    Asset,
    WorkOrder,
    MaintenanceSchedule,
    SensorData,
    reset_database
)


@pytest.fixture
def cmms():
    """Create a temporary CMMS instance for testing"""
    # Use temporary database
    temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
    temp_db.close()

    cmms_instance = CMMS(db_path=temp_db.name)

    yield cmms_instance

    # Cleanup
    cmms_instance.db.close()
    os.unlink(temp_db.name)
    reset_database()


class TestAssetManagement:
    """Test asset management functionality"""

    def test_create_asset(self, cmms):
        """Test creating an asset"""
        asset = cmms.create_asset(
            asset_code="TEST-001",
            name="Test Asset",
            asset_type="Test",
            criticality="Medium"
        )

        assert asset is not None
        assert asset.id is not None
        assert asset.asset_code == "TEST-001"
        assert asset.name == "Test Asset"

    def test_get_asset(self, cmms):
        """Test retrieving an asset"""
        asset = cmms.create_asset(
            asset_code="TEST-002",
            name="Test Asset 2"
        )

        retrieved = cmms.get_asset(asset.id)
        assert retrieved is not None
        assert retrieved.id == asset.id
        assert retrieved.name == asset.name

    def test_list_assets(self, cmms):
        """Test listing assets"""
        cmms.create_asset(asset_code="TEST-003", name="Asset 3")
        cmms.create_asset(asset_code="TEST-004", name="Asset 4")

        assets = cmms.list_assets()
        assert len(assets) >= 2

    def test_update_asset(self, cmms):
        """Test updating an asset"""
        asset = cmms.create_asset(
            asset_code="TEST-005",
            name="Asset 5",
            status="Active"
        )

        updated = cmms.update_asset(asset.id, status="Under Maintenance")
        assert updated.status == "Under Maintenance"

    def test_search_assets(self, cmms):
        """Test searching assets"""
        cmms.create_asset(asset_code="PUMP-001", name="Water Pump")
        cmms.create_asset(asset_code="MOTOR-001", name="Electric Motor")

        results = cmms.search_assets("Pump")
        assert len(results) >= 1
        assert any("Pump" in a.name for a in results)


class TestWorkOrders:
    """Test work order functionality"""

    def test_create_work_order(self, cmms):
        """Test creating a work order"""
        asset = cmms.create_asset(asset_code="TEST-WO-001", name="Test Asset")

        wo = cmms.create_work_order(
            asset_id=asset.id,
            title="Test Maintenance",
            work_type="Preventive"
        )

        assert wo is not None
        assert wo.id is not None
        assert wo.asset_id == asset.id
        assert wo.status == "Open"

    def test_work_order_lifecycle(self, cmms):
        """Test complete work order lifecycle"""
        asset = cmms.create_asset(asset_code="TEST-WO-002", name="Test Asset 2")
        wo = cmms.create_work_order(asset_id=asset.id, title="Test WO")

        # Assign
        assigned = cmms.assign_work_order(wo.id, "John Doe")
        assert assigned.assigned_to == "John Doe"
        assert assigned.status == "Assigned"

        # Start
        started = cmms.start_work_order(wo.id)
        assert started.status == "In Progress"
        assert started.actual_start is not None

        # Complete
        completed = cmms.complete_work_order(
            wo.id,
            notes="Work completed successfully",
            hours=2.5,
            cost=150.0
        )
        assert completed.status == "Completed"
        assert completed.actual_hours == 2.5
        assert completed.actual_cost == 150.0


class TestMaintenanceScheduling:
    """Test maintenance scheduling"""

    def test_create_schedule(self, cmms):
        """Test creating a maintenance schedule"""
        asset = cmms.create_asset(asset_code="TEST-SCH-001", name="Test Asset")

        schedule = cmms.create_schedule(
            asset_id=asset.id,
            schedule_name="Monthly Inspection",
            maintenance_type="Time-Based",
            frequency_type="Monthly",
            frequency_value=1
        )

        assert schedule is not None
        assert schedule.id is not None
        assert schedule.is_active is True
        assert schedule.next_due is not None

    def test_get_due_schedules(self, cmms):
        """Test getting due schedules"""
        asset = cmms.create_asset(asset_code="TEST-SCH-002", name="Test Asset 2")

        cmms.create_schedule(
            asset_id=asset.id,
            schedule_name="Weekly Check",
            maintenance_type="Time-Based",
            frequency_type="Weekly",
            frequency_value=1
        )

        due_schedules = cmms.get_due_schedules(days_ahead=30)
        assert len(due_schedules) >= 1


class TestSensorData:
    """Test sensor data processing"""

    def test_ingest_sensor_reading(self, cmms):
        """Test ingesting sensor data"""
        asset = cmms.create_asset(asset_code="TEST-SENSOR-001", name="Test Asset")

        sensor_data = cmms.ingest_sensor_reading(
            asset_id=asset.id,
            sensor_type="Temperature",
            measurement_type="Temperature",
            measurement_value=75.0,
            threshold_min=50.0,
            threshold_max=90.0
        )

        assert sensor_data is not None
        assert sensor_data.id is not None
        assert sensor_data.asset_id == asset.id
        assert sensor_data.is_anomaly is False

    def test_anomaly_detection(self, cmms):
        """Test anomaly detection in sensor data"""
        asset = cmms.create_asset(asset_code="TEST-SENSOR-002", name="Test Asset 2")

        # Normal reading
        cmms.ingest_sensor_reading(
            asset_id=asset.id,
            sensor_type="Vibration",
            measurement_type="Amplitude",
            measurement_value=2.0,
            threshold_max=3.0
        )

        # Anomalous reading
        anomaly = cmms.ingest_sensor_reading(
            asset_id=asset.id,
            sensor_type="Vibration",
            measurement_type="Amplitude",
            measurement_value=5.0,  # Above threshold
            threshold_max=3.0
        )

        assert anomaly.is_anomaly is True

    def test_sensor_health_check(self, cmms):
        """Test sensor health checking"""
        asset = cmms.create_asset(asset_code="TEST-SENSOR-003", name="Test Asset 3")

        # Add some sensor data
        for i in range(10):
            cmms.ingest_sensor_reading(
                asset_id=asset.id,
                sensor_type="Temperature",
                measurement_type="Temperature",
                measurement_value=70.0 + i,
                threshold_max=85.0
            )

        health = cmms.check_sensor_health(asset.id)
        assert health is not None
        assert 'status' in health
        assert 'total_readings' in health


class TestPredictiveMaintenance:
    """Test predictive maintenance features"""

    def test_failure_prediction(self, cmms):
        """Test failure probability prediction"""
        asset = cmms.create_asset(
            asset_code="TEST-PRED-001",
            name="Test Asset",
            criticality="High"
        )

        # Add some sensor data
        cmms.simulate_sensor_data(
            asset_id=asset.id,
            sensor_type="Temperature",
            measurement_type="Temperature",
            base_value=75.0,
            variation=5.0,
            count=50
        )

        prediction = cmms.predict_failure(asset.id)

        assert prediction is not None
        assert 'success' in prediction
        if prediction['success']:
            assert 'failure_probability' in prediction
            assert 'risk_level' in prediction
            assert 'remaining_useful_life_days' in prediction

    def test_health_score_calculation(self, cmms):
        """Test asset health score calculation"""
        asset = cmms.create_asset(
            asset_code="TEST-HEALTH-001",
            name="Test Asset",
            status="Active"
        )

        health = cmms.calculate_health_score(asset.id)

        assert health is not None
        assert 'success' in health
        if health['success']:
            assert 'health_score' in health
            assert 0 <= health['health_score'] <= 100
            assert 'health_category' in health


class TestAnalytics:
    """Test analytics and reporting"""

    def test_get_asset_statistics(self, cmms):
        """Test getting asset statistics"""
        cmms.create_asset(asset_code="STAT-001", name="Asset 1", status="Active")
        cmms.create_asset(asset_code="STAT-002", name="Asset 2", status="Active")

        stats = cmms.get_asset_statistics()

        assert stats is not None
        assert 'total_assets' in stats
        assert stats['total_assets'] >= 2
        assert 'by_status' in stats

    def test_get_work_order_statistics(self, cmms):
        """Test getting work order statistics"""
        asset = cmms.create_asset(asset_code="WO-STAT-001", name="Test Asset")
        cmms.create_work_order(asset_id=asset.id, title="Test WO 1")
        cmms.create_work_order(asset_id=asset.id, title="Test WO 2")

        stats = cmms.get_work_order_statistics()

        assert stats is not None
        assert 'total_work_orders' in stats
        assert stats['total_work_orders'] >= 2

    def test_get_dashboard_data(self, cmms):
        """Test getting dashboard data"""
        # Create some test data
        asset = cmms.create_asset(asset_code="DASH-001", name="Dashboard Test")
        cmms.create_work_order(asset_id=asset.id, title="Test WO")

        dashboard = cmms.get_dashboard_data()

        assert dashboard is not None
        assert 'assets' in dashboard
        assert 'work_orders' in dashboard
        assert 'schedules' in dashboard


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
