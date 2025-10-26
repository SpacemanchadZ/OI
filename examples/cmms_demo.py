#!/usr/bin/env python3
"""
CMMS System Demo
Demonstrates the complete functionality of the CMMS system with predictive maintenance.
"""

import sys
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from interpreter.core.computer.cmms import CMMS


def print_section(title):
    """Print a section header"""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}\n")


def demo_asset_management(cmms):
    """Demonstrate asset management features"""
    print_section("ASSET MANAGEMENT")

    # Create assets
    print("Creating assets...")
    asset1 = cmms.create_asset(
        asset_code="PUMP-001",
        name="Main Water Pump",
        asset_type="Pump",
        manufacturer="Grundfos",
        model="CR-150",
        location="Building A - Basement",
        department="Facilities",
        criticality="High",
        status="Active"
    )
    print(f"✓ Created asset: {asset1.name} (ID: {asset1.id})")

    asset2 = cmms.create_asset(
        asset_code="HVAC-001",
        name="Rooftop HVAC Unit",
        asset_type="HVAC",
        manufacturer="Carrier",
        model="50TCQ",
        location="Building A - Roof",
        department="Facilities",
        criticality="Critical",
        status="Active"
    )
    print(f"✓ Created asset: {asset2.name} (ID: {asset2.id})")

    asset3 = cmms.create_asset(
        asset_code="MOTOR-001",
        name="Conveyor Motor",
        asset_type="Motor",
        manufacturer="Siemens",
        model="1LE0001",
        location="Production Floor",
        department="Manufacturing",
        criticality="Medium",
        status="Active"
    )
    print(f"✓ Created asset: {asset3.name} (ID: {asset3.id})")

    # List assets
    print("\nAll assets:")
    assets = cmms.list_assets()
    for asset in assets:
        print(f"  - {asset.asset_code}: {asset.name} ({asset.criticality} criticality)")

    # Get statistics
    print("\nAsset Statistics:")
    stats = cmms.get_asset_statistics()
    print(f"  Total Assets: {stats['total_assets']}")
    print(f"  By Status: {stats['by_status']}")
    print(f"  By Criticality: {stats['by_criticality']}")

    return [asset1, asset2, asset3]


def demo_sensor_data(cmms, assets):
    """Demonstrate sensor data collection"""
    print_section("SENSOR DATA COLLECTION")

    asset = assets[0]  # Use first asset
    print(f"Simulating sensor data for: {asset.name}")

    # Simulate temperature sensor data
    print("\nGenerating temperature sensor readings...")
    readings = cmms.simulate_sensor_data(
        asset_id=asset.id,
        sensor_type="Temperature",
        measurement_type="Temperature",
        base_value=75.0,
        variation=5.0,
        count=100
    )
    print(f"✓ Generated {len(readings)} temperature readings")
    anomalies = sum(1 for r in readings if r.is_anomaly)
    print(f"  Anomalies detected: {anomalies}")

    # Simulate vibration sensor data
    print("\nGenerating vibration sensor readings...")
    readings = cmms.simulate_sensor_data(
        asset_id=asset.id,
        sensor_type="Vibration",
        measurement_type="Amplitude",
        base_value=2.0,
        variation=0.5,
        count=100
    )
    print(f"✓ Generated {len(readings)} vibration readings")

    # Check sensor health
    print(f"\nSensor Health for {asset.name}:")
    health = cmms.check_sensor_health(asset.id)
    print(f"  Status: {health['status']}")
    print(f"  Message: {health['message']}")
    print(f"  Total Readings: {health['total_readings']}")
    print(f"  Anomaly Rate: {health['anomaly_percentage']}%")

    # Add sensor data for other assets
    for asset in assets[1:]:
        cmms.simulate_sensor_data(
            asset_id=asset.id,
            sensor_type="Temperature",
            measurement_type="Temperature",
            base_value=70.0,
            variation=3.0,
            count=50
        )
        print(f"✓ Generated sensor data for {asset.name}")

    return readings


def demo_predictive_maintenance(cmms, assets):
    """Demonstrate predictive maintenance features"""
    print_section("PREDICTIVE MAINTENANCE")

    asset = assets[0]  # Use first asset
    print(f"Running predictive analysis for: {asset.name}")

    # Predict failure probability
    print("\n1. Failure Probability Prediction:")
    prediction = cmms.predict_failure(asset.id)
    if prediction['success']:
        print(f"   Failure Probability: {prediction['failure_probability']:.2%}")
        print(f"   Risk Level: {prediction['risk_level']}")
        print(f"   Remaining Useful Life: {prediction['remaining_useful_life_days']} days")
        print(f"   Recommendations:")
        for rec in prediction['recommendations']:
            print(f"     - {rec}")

    # Anomaly detection
    print("\n2. Anomaly Detection:")
    anomaly_result = cmms.detect_anomalies(asset.id, "Temperature")
    if anomaly_result['success']:
        print(f"   Mean Temperature: {anomaly_result['statistics']['mean']:.2f}")
        print(f"   Current Temperature: {anomaly_result['statistics']['current']:.2f}")
        print(f"   Anomaly Rate: {anomaly_result['anomalies']['percentage']:.2f}%")
        print(f"   Currently Anomalous: {anomaly_result['is_currently_anomalous']}")

    # Health score
    print("\n3. Asset Health Score:")
    health = cmms.calculate_health_score(asset.id)
    if health['success']:
        print(f"   Health Score: {health['health_score']:.2f}/100")
        print(f"   Health Category: {health['health_category']}")
        print(f"   Penalty Factors: {health['factors']}")

    # Generate comprehensive predictions
    print(f"\n4. Generating Comprehensive Predictions:")
    predictions = cmms.generate_predictions(asset.id)
    print(f"   Generated {len(predictions)} predictions")
    for pred in predictions:
        print(f"   - {pred.prediction_type}: {pred.recommended_action}")

    return predictions


def demo_work_orders(cmms, assets):
    """Demonstrate work order management"""
    print_section("WORK ORDER MANAGEMENT")

    asset = assets[0]
    print(f"Creating work orders for: {asset.name}")

    # Create preventive work order
    print("\n1. Creating Preventive Maintenance Work Order:")
    wo1 = cmms.create_work_order(
        asset_id=asset.id,
        title="Quarterly Preventive Maintenance",
        work_type="Preventive",
        priority="Medium",
        description="Scheduled quarterly maintenance including oil change and filter replacement"
    )
    print(f"   ✓ Work Order Created: {wo1.work_order_number}")

    # Create corrective work order
    print("\n2. Creating Corrective Work Order:")
    wo2 = cmms.create_work_order(
        asset_id=assets[1].id,
        title="Fix Unusual Noise",
        work_type="Corrective",
        priority="High",
        description="Asset making unusual grinding noise during operation"
    )
    print(f"   ✓ Work Order Created: {wo2.work_order_number}")

    # Assign work order
    print("\n3. Assigning Work Order:")
    assigned_wo = cmms.assign_work_order(wo1.id, "John Smith")
    print(f"   ✓ Assigned {assigned_wo.work_order_number} to {assigned_wo.assigned_to}")

    # Start work order
    print("\n4. Starting Work Order:")
    started_wo = cmms.start_work_order(wo1.id)
    print(f"   ✓ Started {started_wo.work_order_number} (Status: {started_wo.status})")

    # Simulate some work time
    print("   Simulating work in progress...")
    time.sleep(1)

    # Complete work order
    print("\n5. Completing Work Order:")
    completed_wo = cmms.complete_work_order(
        wo1.id,
        notes="Completed all maintenance tasks. Replaced oil and filters. Asset operating normally.",
        hours=2.5,
        cost=150.00
    )
    print(f"   ✓ Completed {completed_wo.work_order_number}")
    print(f"   Hours: {completed_wo.actual_hours}, Cost: ${completed_wo.actual_cost}")

    # Get work order statistics
    print("\nWork Order Statistics:")
    stats = cmms.get_work_order_statistics()
    print(f"   Total Work Orders: {stats['total_work_orders']}")
    print(f"   By Status: {stats['by_status']}")
    print(f"   Average Completion Time: {stats['average_completion_hours']:.2f} hours")

    return [wo1, wo2]


def demo_maintenance_scheduling(cmms, assets):
    """Demonstrate maintenance scheduling"""
    print_section("MAINTENANCE SCHEDULING")

    asset = assets[0]
    print(f"Creating maintenance schedules for: {asset.name}")

    # Create monthly preventive schedule
    print("\n1. Creating Monthly Preventive Schedule:")
    schedule1 = cmms.create_schedule(
        asset_id=asset.id,
        schedule_name="Monthly Inspection",
        maintenance_type="Time-Based",
        frequency_type="Monthly",
        frequency_value=1,
        assigned_to="John Smith",
        estimated_duration=1.5,
        instructions="Visual inspection, check for leaks, verify pressure levels"
    )
    print(f"   ✓ Schedule Created: {schedule1.schedule_name}")
    print(f"   Next Due: {schedule1.next_due}")

    # Create quarterly maintenance schedule
    print("\n2. Creating Quarterly Maintenance Schedule:")
    schedule2 = cmms.create_schedule(
        asset_id=assets[1].id,
        schedule_name="Quarterly Filter Replacement",
        maintenance_type="Time-Based",
        frequency_type="Quarterly",
        frequency_value=1,
        assigned_to="Jane Doe",
        estimated_duration=2.0,
        instructions="Replace all filters, clean condenser coils, check refrigerant levels"
    )
    print(f"   ✓ Schedule Created: {schedule2.schedule_name}")
    print(f"   Next Due: {schedule2.next_due}")

    # Get due schedules
    print("\n3. Checking Due Schedules:")
    due_schedules = cmms.get_due_schedules(days_ahead=30)
    print(f"   Schedules due in next 30 days: {len(due_schedules)}")
    for sched in due_schedules:
        print(f"   - {sched.schedule_name} (Due: {sched.next_due})")

    # Generate work orders from schedules
    print("\n4. Auto-generating Work Orders from Schedules:")
    generated_wos = cmms.generate_work_orders_from_schedules(days_ahead=30)
    print(f"   ✓ Generated {len(generated_wos)} work orders from schedules")

    # Get compliance report
    print("\nSchedule Compliance Report:")
    compliance = cmms.scheduler.get_schedule_compliance_report()
    print(f"   Active Schedules: {compliance['total_active_schedules']}")
    print(f"   Overdue: {compliance['overdue_schedules']}")
    print(f"   Due Within 7 Days: {compliance['due_within_7_days']}")
    print(f"   Compliance Rate: {compliance['compliance_rate_percentage']}%")

    return [schedule1, schedule2]


def demo_analytics_dashboard(cmms):
    """Demonstrate analytics and reporting"""
    print_section("ANALYTICS & DASHBOARD")

    print("Generating comprehensive dashboard data...\n")

    dashboard = cmms.get_dashboard_data()

    print("1. Asset Overview:")
    print(f"   Total Assets: {dashboard['assets']['total_assets']}")
    print(f"   By Status: {dashboard['assets']['by_status']}")

    print("\n2. Work Order Overview:")
    print(f"   Total Work Orders: {dashboard['work_orders']['total_work_orders']}")
    print(f"   By Status: {dashboard['work_orders']['by_status']}")

    print("\n3. Maintenance Schedules:")
    print(f"   Active Schedules: {dashboard['schedules']['total_active_schedules']}")
    print(f"   Overdue: {dashboard['schedules']['overdue_schedules']}")

    print("\n4. Sensor Coverage:")
    print(f"   Assets with Sensors: {dashboard['sensors']['assets_with_sensor_data']}")
    print(f"   Coverage: {dashboard['sensors']['coverage_percentage']}%")

    print("\n5. Assets Needing Attention:")
    attention = dashboard['assets_needing_attention']
    print(f"   Failed: {len(attention['failed'])}")
    print(f"   Under Maintenance: {len(attention['under_maintenance'])}")
    print(f"   With Anomalies: {len(attention['with_anomalies'])}")

    # Forecast maintenance load
    print("\n6. Maintenance Load Forecast (30 days):")
    forecast = cmms.forecast_maintenance_load(days_ahead=30)
    print(f"   Total Scheduled Hours: {forecast['total_scheduled_hours']:.2f}")
    print(f"   Average Daily Hours: {forecast['average_daily_hours']:.2f}")


def main():
    """Run complete CMMS demo"""
    print("\n" + "=" * 70)
    print("  CMMS SYSTEM WITH PREDICTIVE MAINTENANCE - DEMO")
    print("=" * 70)

    # Initialize CMMS
    print("\nInitializing CMMS System...")
    cmms = CMMS()
    print("✓ CMMS System Initialized")

    try:
        # Run demos
        assets = demo_asset_management(cmms)
        demo_sensor_data(cmms, assets)
        predictions = demo_predictive_maintenance(cmms, assets)
        work_orders = demo_work_orders(cmms, assets)
        schedules = demo_maintenance_scheduling(cmms, assets)
        demo_analytics_dashboard(cmms)

        # Summary
        print_section("DEMO COMPLETE")
        print("Summary:")
        print(f"  ✓ Created {len(assets)} assets")
        print(f"  ✓ Generated sensor data with anomaly detection")
        print(f"  ✓ Generated {len(predictions)} predictive maintenance predictions")
        print(f"  ✓ Created {len(work_orders)} work orders")
        print(f"  ✓ Established {len(schedules)} maintenance schedules")
        print(f"  ✓ Demonstrated analytics dashboard")

        print("\nDatabase Location:")
        print(f"  {cmms.db.db_path}")

        print("\nNext Steps:")
        print("  1. Access the REST API by running: python interpreter/core/computer/cmms/api.py")
        print("  2. Open http://localhost:8080/docs for interactive API documentation")
        print("  3. Explore the CMMS Python API in your own scripts")

        print("\n" + "=" * 70)

    except Exception as e:
        print(f"\n❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
