"""
Sensor Data Collection and Processing Pipeline
Handles ingestion, validation, and processing of sensor data for predictive maintenance.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
from .models import SensorData, Asset
from .database import get_database
from .predictive_maintenance import PredictiveMaintenanceEngine


class SensorDataProcessor:
    """Process and analyze sensor data for assets"""

    def __init__(self):
        self.db = get_database()
        self.prediction_engine = PredictiveMaintenanceEngine()

    def ingest_sensor_reading(
        self,
        asset_id: int,
        sensor_type: str,
        measurement_type: str,
        measurement_value: float,
        measurement_unit: str = '',
        sensor_location: Optional[str] = None,
        threshold_min: Optional[float] = None,
        threshold_max: Optional[float] = None
    ) -> SensorData:
        """
        Ingest a single sensor reading.

        Args:
            asset_id: ID of asset
            sensor_type: Type of sensor (e.g., 'Temperature', 'Vibration', 'Pressure')
            measurement_type: What is being measured
            measurement_value: The measured value
            measurement_unit: Unit of measurement
            sensor_location: Location of sensor on asset
            threshold_min: Minimum normal threshold
            threshold_max: Maximum normal threshold

        Returns:
            Created SensorData object
        """
        sensor_data = SensorData(
            asset_id=asset_id,
            sensor_type=sensor_type,
            sensor_location=sensor_location,
            measurement_type=measurement_type,
            measurement_value=measurement_value,
            measurement_unit=measurement_unit,
            threshold_min=threshold_min,
            threshold_max=threshold_max
        )
        sensor_data.save()

        # Trigger anomaly detection if anomaly detected
        if sensor_data.is_anomaly:
            self._handle_anomaly(sensor_data)

        return sensor_data

    def ingest_batch_readings(
        self,
        readings: List[Dict[str, Any]]
    ) -> List[SensorData]:
        """
        Ingest multiple sensor readings at once.

        Args:
            readings: List of reading dictionaries

        Returns:
            List of created SensorData objects
        """
        results = []
        for reading in readings:
            try:
                sensor_data = self.ingest_sensor_reading(**reading)
                results.append(sensor_data)
            except Exception as e:
                print(f"Error ingesting reading: {e}")
                continue

        return results

    def _handle_anomaly(self, sensor_data: SensorData):
        """
        Handle detected anomaly by triggering alerts and predictions.

        Args:
            sensor_data: SensorData with anomaly
        """
        # Log anomaly
        print(f"ANOMALY DETECTED: Asset {sensor_data.asset_id}, "
              f"{sensor_data.sensor_type} - {sensor_data.measurement_type}: "
              f"{sensor_data.measurement_value} {sensor_data.measurement_unit}")

        # Check if we should trigger predictive maintenance
        recent_anomalies = len(SensorData.get_anomalies(sensor_data.asset_id))

        if recent_anomalies >= 3:
            # Multiple anomalies - trigger prediction
            self.prediction_engine.generate_predictions_for_asset(sensor_data.asset_id)

    def get_sensor_statistics(
        self,
        asset_id: int,
        sensor_type: str,
        hours: int = 168
    ) -> Dict[str, Any]:
        """
        Get statistical summary of sensor data.

        Args:
            asset_id: ID of asset
            sensor_type: Type of sensor
            hours: Hours of data to analyze

        Returns:
            Dictionary with statistics
        """
        past_time = datetime.now() - timedelta(hours=hours)
        query = """
            SELECT
                measurement_type,
                COUNT(*) as reading_count,
                AVG(measurement_value) as avg_value,
                MIN(measurement_value) as min_value,
                MAX(measurement_value) as max_value,
                SUM(CASE WHEN is_anomaly=1 THEN 1 ELSE 0 END) as anomaly_count
            FROM sensor_data
            WHERE asset_id=? AND sensor_type=? AND recorded_at >= ?
            GROUP BY measurement_type
        """
        results = self.db.execute_query(query, (asset_id, sensor_type, past_time))

        return {
            'asset_id': asset_id,
            'sensor_type': sensor_type,
            'period_hours': hours,
            'measurements': results
        }

    def get_sensor_trends(
        self,
        asset_id: int,
        measurement_type: str,
        hours: int = 168
    ) -> Dict[str, Any]:
        """
        Get trend analysis for a specific measurement.

        Args:
            asset_id: ID of asset
            measurement_type: Type of measurement
            hours: Hours of data to analyze

        Returns:
            Dictionary with trend information
        """
        return self.prediction_engine.detect_anomalies_trend(
            asset_id=asset_id,
            measurement_type=measurement_type,
            lookback_hours=hours
        )

    def check_sensor_health(self, asset_id: int) -> Dict[str, Any]:
        """
        Check overall sensor health for an asset.

        Args:
            asset_id: ID of asset

        Returns:
            Dictionary with sensor health assessment
        """
        # Get recent sensor data
        recent_data = SensorData.get_recent(asset_id, hours=24)

        if not recent_data:
            return {
                'asset_id': asset_id,
                'status': 'No Data',
                'message': 'No sensor data received in last 24 hours'
            }

        # Count anomalies
        anomaly_count = sum(1 for d in recent_data if d.is_anomaly)
        anomaly_percentage = (anomaly_count / len(recent_data)) * 100

        # Determine health status
        if anomaly_percentage >= 50:
            status = 'Critical'
            message = 'High percentage of anomalous readings detected'
        elif anomaly_percentage >= 25:
            status = 'Warning'
            message = 'Elevated anomaly rate detected'
        elif anomaly_percentage >= 10:
            status = 'Caution'
            message = 'Some anomalies detected'
        else:
            status = 'Healthy'
            message = 'Sensor readings within normal parameters'

        # Get unique sensor types
        sensor_types = list(set(d.sensor_type for d in recent_data))

        return {
            'asset_id': asset_id,
            'status': status,
            'message': message,
            'total_readings': len(recent_data),
            'anomaly_count': anomaly_count,
            'anomaly_percentage': round(anomaly_percentage, 2),
            'sensor_types_active': sensor_types,
            'last_reading': recent_data[0].recorded_at if recent_data else None
        }

    def simulate_sensor_data(
        self,
        asset_id: int,
        sensor_type: str,
        measurement_type: str,
        base_value: float,
        variation: float,
        count: int = 100,
        anomaly_probability: float = 0.05
    ) -> List[SensorData]:
        """
        Simulate sensor data for testing (useful for demo purposes).

        Args:
            asset_id: ID of asset
            sensor_type: Type of sensor
            measurement_type: Type of measurement
            base_value: Base value around which to generate data
            variation: Amount of random variation
            count: Number of readings to generate
            anomaly_probability: Probability of generating an anomaly

        Returns:
            List of created SensorData objects
        """
        import random

        readings = []
        for i in range(count):
            # Generate value with some random variation
            value = base_value + random.uniform(-variation, variation)

            # Occasionally add an anomaly
            if random.random() < anomaly_probability:
                value += random.choice([-1, 1]) * variation * 3

            reading = self.ingest_sensor_reading(
                asset_id=asset_id,
                sensor_type=sensor_type,
                measurement_type=measurement_type,
                measurement_value=value,
                threshold_min=base_value - variation * 2,
                threshold_max=base_value + variation * 2
            )
            readings.append(reading)

        return readings

    def get_assets_with_sensor_issues(self) -> List[Dict[str, Any]]:
        """
        Get list of assets with sensor data issues.

        Returns:
            List of assets with sensor problems
        """
        # Get all active assets
        assets = Asset.get_all(status='Active')

        issues = []
        for asset in assets:
            health = self.check_sensor_health(asset.id)

            if health['status'] in ['Critical', 'Warning']:
                issues.append({
                    'asset_id': asset.id,
                    'asset_name': asset.name,
                    'asset_code': asset.asset_code,
                    'sensor_status': health['status'],
                    'message': health['message'],
                    'anomaly_count': health['anomaly_count'],
                    'anomaly_percentage': health['anomaly_percentage']
                })

        return sorted(issues, key=lambda x: x['anomaly_percentage'], reverse=True)

    def get_sensor_data_coverage(self) -> Dict[str, Any]:
        """
        Get overview of sensor data coverage across assets.

        Returns:
            Dictionary with coverage statistics
        """
        # Total assets
        total_assets = len(Asset.get_all(status='Active'))

        # Assets with recent sensor data
        query = """
            SELECT COUNT(DISTINCT asset_id) as count
            FROM sensor_data
            WHERE recorded_at >= datetime('now', '-24 hours')
        """
        assets_with_data = self.db.execute_query(query)[0]['count']

        # Total sensors by type
        query = """
            SELECT sensor_type, COUNT(DISTINCT asset_id) as asset_count
            FROM sensor_data
            WHERE recorded_at >= datetime('now', '-24 hours')
            GROUP BY sensor_type
        """
        sensors_by_type = self.db.execute_query(query)

        # Coverage percentage
        coverage_percentage = (
            (assets_with_data / total_assets * 100)
            if total_assets > 0 else 0
        )

        return {
            'total_active_assets': total_assets,
            'assets_with_sensor_data': assets_with_data,
            'assets_without_data': total_assets - assets_with_data,
            'coverage_percentage': round(coverage_percentage, 2),
            'sensors_by_type': {row['sensor_type']: row['asset_count'] for row in sensors_by_type}
        }
