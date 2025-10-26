"""
Predictive Maintenance Module
Advanced ML-based failure prediction and anomaly detection for CMMS.
"""

import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import json

from .models import (
    Asset, SensorData, PredictiveMaintenance,
    WorkOrder, MaintenanceSchedule
)
from .database import get_database


class PredictiveMaintenanceEngine:
    """
    Predictive maintenance engine with multiple analysis algorithms.
    """

    def __init__(self):
        self.db = get_database()

    # ==================== ANOMALY DETECTION ====================

    def detect_anomalies_statistical(
        self,
        asset_id: int,
        measurement_type: str,
        lookback_hours: int = 168,  # 7 days
        std_threshold: float = 3.0
    ) -> Dict[str, Any]:
        """
        Detect anomalies using statistical methods (Z-score).

        Args:
            asset_id: ID of asset to analyze
            measurement_type: Type of measurement to analyze
            lookback_hours: Hours of historical data to analyze
            std_threshold: Number of standard deviations for anomaly threshold

        Returns:
            Dictionary with anomaly detection results
        """
        # Get historical sensor data
        past_time = datetime.now() - timedelta(hours=lookback_hours)
        query = """
            SELECT measurement_value, recorded_at
            FROM sensor_data
            WHERE asset_id=? AND measurement_type=? AND recorded_at >= ?
            ORDER BY recorded_at
        """
        data = self.db.execute_query(query, (asset_id, measurement_type, past_time))

        if len(data) < 10:
            return {
                'success': False,
                'error': 'Insufficient data for analysis',
                'data_points': len(data)
            }

        # Extract values
        values = np.array([row['measurement_value'] for row in data])
        timestamps = [row['recorded_at'] for row in data]

        # Calculate statistics
        mean = np.mean(values)
        std = np.std(values)

        # Detect anomalies (Z-score method)
        z_scores = np.abs((values - mean) / std) if std > 0 else np.zeros_like(values)
        anomalies = z_scores > std_threshold

        # Get recent anomalies (last 24 hours)
        recent_cutoff = datetime.now() - timedelta(hours=24)
        recent_anomaly_count = sum(
            1 for i, ts in enumerate(timestamps)
            if anomalies[i] and ts >= str(recent_cutoff)
        )

        return {
            'success': True,
            'asset_id': asset_id,
            'measurement_type': measurement_type,
            'statistics': {
                'mean': float(mean),
                'std': float(std),
                'min': float(np.min(values)),
                'max': float(np.max(values)),
                'current': float(values[-1]) if len(values) > 0 else None
            },
            'anomalies': {
                'total_count': int(np.sum(anomalies)),
                'recent_count': recent_anomaly_count,
                'percentage': float(np.sum(anomalies) / len(anomalies) * 100)
            },
            'is_currently_anomalous': bool(anomalies[-1]) if len(anomalies) > 0 else False,
            'data_points_analyzed': len(data)
        }

    def detect_anomalies_trend(
        self,
        asset_id: int,
        measurement_type: str,
        lookback_hours: int = 168
    ) -> Dict[str, Any]:
        """
        Detect anomalies based on trend analysis.

        Args:
            asset_id: ID of asset
            measurement_type: Type of measurement
            lookback_hours: Hours of historical data

        Returns:
            Dictionary with trend analysis results
        """
        past_time = datetime.now() - timedelta(hours=lookback_hours)
        query = """
            SELECT measurement_value, recorded_at
            FROM sensor_data
            WHERE asset_id=? AND measurement_type=? AND recorded_at >= ?
            ORDER BY recorded_at
        """
        data = self.db.execute_query(query, (asset_id, measurement_type, past_time))

        if len(data) < 20:
            return {
                'success': False,
                'error': 'Insufficient data for trend analysis',
                'data_points': len(data)
            }

        # Extract values
        values = np.array([row['measurement_value'] for row in data])
        x = np.arange(len(values))

        # Linear regression for trend
        coeffs = np.polyfit(x, values, 1)
        trend_line = np.poly1d(coeffs)
        slope = coeffs[0]

        # Calculate residuals
        residuals = values - trend_line(x)
        residual_std = np.std(residuals)

        # Detect significant deviations from trend
        anomalous_deviations = np.abs(residuals) > (2.5 * residual_std)

        # Predict future values
        future_points = 24  # Predict 24 time points ahead
        future_x = np.arange(len(values), len(values) + future_points)
        future_predictions = trend_line(future_x)

        return {
            'success': True,
            'asset_id': asset_id,
            'measurement_type': measurement_type,
            'trend': {
                'slope': float(slope),
                'direction': 'increasing' if slope > 0 else 'decreasing' if slope < 0 else 'stable',
                'rate_of_change_per_hour': float(slope)
            },
            'anomalies': {
                'count': int(np.sum(anomalous_deviations)),
                'percentage': float(np.sum(anomalous_deviations) / len(anomalous_deviations) * 100)
            },
            'predictions': {
                'next_24_values': [float(v) for v in future_predictions],
                'average_predicted': float(np.mean(future_predictions))
            },
            'data_points_analyzed': len(data)
        }

    # ==================== FAILURE PREDICTION ====================

    def predict_failure_probability(
        self,
        asset_id: int,
        lookback_days: int = 30
    ) -> Dict[str, Any]:
        """
        Calculate failure probability based on multiple factors.

        Args:
            asset_id: ID of asset
            lookback_days: Days of historical data to consider

        Returns:
            Dictionary with failure probability and contributing factors
        """
        asset = Asset.get_by_id(asset_id)
        if not asset:
            return {'success': False, 'error': 'Asset not found'}

        # Get historical failure data
        past_time = datetime.now() - timedelta(days=lookback_days * 4)
        failure_query = """
            SELECT COUNT(*) as failure_count
            FROM failure_history
            WHERE asset_id=? AND failure_date >= ?
        """
        failure_data = self.db.execute_query(
            failure_query,
            (asset_id, past_time)
        )
        failure_count = failure_data[0]['failure_count'] if failure_data else 0

        # Get recent work orders
        recent_work_orders = WorkOrder.get_all(asset_id=asset_id)
        emergency_wo_count = sum(
            1 for wo in recent_work_orders
            if wo.work_type == 'Emergency' and wo.created_at
            and datetime.fromisoformat(wo.created_at) >= datetime.now() - timedelta(days=lookback_days)
        )

        # Get sensor anomalies
        anomaly_query = """
            SELECT COUNT(*) as anomaly_count
            FROM sensor_data
            WHERE asset_id=? AND is_anomaly=1
            AND recorded_at >= datetime('now', '-7 days')
        """
        anomaly_data = self.db.execute_query(anomaly_query, (asset_id,))
        anomaly_count = anomaly_data[0]['anomaly_count'] if anomaly_data else 0

        # Calculate age factor
        age_factor = 0.0
        if asset.installation_date:
            age_years = (datetime.now().date() - asset.installation_date).days / 365.25
            if asset.expected_lifetime_years:
                age_factor = min(age_years / asset.expected_lifetime_years, 1.0)
            else:
                age_factor = min(age_years / 15.0, 1.0)  # Default 15 years lifetime

        # Calculate failure probability (weighted combination)
        failure_rate_factor = min(failure_count / 5.0, 0.3)  # Max 30% contribution
        emergency_factor = min(emergency_wo_count / 3.0, 0.2)  # Max 20% contribution
        anomaly_factor = min(anomaly_count / 10.0, 0.3)  # Max 30% contribution
        age_contribution = age_factor * 0.2  # Max 20% contribution

        failure_probability = min(
            failure_rate_factor + emergency_factor + anomaly_factor + age_contribution,
            1.0
        )

        # Determine risk level
        if failure_probability >= 0.8:
            risk_level = 'Critical'
        elif failure_probability >= 0.6:
            risk_level = 'High'
        elif failure_probability >= 0.4:
            risk_level = 'Medium'
        else:
            risk_level = 'Low'

        # Calculate remaining useful life estimate
        if asset.expected_lifetime_years and asset.installation_date:
            total_expected_days = asset.expected_lifetime_years * 365.25
            days_in_service = (datetime.now().date() - asset.installation_date).days
            # Adjust RUL based on failure probability
            base_rul = max(total_expected_days - days_in_service, 0)
            adjusted_rul = base_rul * (1 - failure_probability)
            remaining_useful_life_days = int(adjusted_rul)
        else:
            # Estimate based on failure probability
            remaining_useful_life_days = int(365 * (1 - failure_probability))

        factors = {
            'historical_failures': {
                'count': failure_count,
                'contribution': failure_rate_factor
            },
            'emergency_work_orders': {
                'count': emergency_wo_count,
                'contribution': emergency_factor
            },
            'sensor_anomalies': {
                'count': anomaly_count,
                'contribution': anomaly_factor
            },
            'asset_age': {
                'age_years': round(age_years, 2) if asset.installation_date else None,
                'contribution': age_contribution
            }
        }

        # Generate recommendations
        recommendations = []
        if failure_probability >= 0.7:
            recommendations.append("Schedule immediate inspection")
            recommendations.append("Prepare replacement parts")
            recommendations.append("Plan for potential downtime")
        elif failure_probability >= 0.5:
            recommendations.append("Schedule preventive maintenance within 2 weeks")
            recommendations.append("Monitor sensor data closely")
        elif failure_probability >= 0.3:
            recommendations.append("Continue regular monitoring")
            recommendations.append("Review maintenance schedule")

        if anomaly_count > 5:
            recommendations.append("Investigate sensor anomalies")

        return {
            'success': True,
            'asset_id': asset_id,
            'asset_name': asset.name,
            'failure_probability': round(failure_probability, 4),
            'risk_level': risk_level,
            'remaining_useful_life_days': remaining_useful_life_days,
            'confidence_score': 0.75,  # Could be made more sophisticated
            'contributing_factors': factors,
            'recommendations': recommendations
        }

    def calculate_remaining_useful_life(
        self,
        asset_id: int,
        sensor_type: str,
        degradation_threshold: float = 0.8
    ) -> Dict[str, Any]:
        """
        Calculate Remaining Useful Life (RUL) based on degradation patterns.

        Args:
            asset_id: ID of asset
            sensor_type: Type of sensor monitoring degradation
            degradation_threshold: Threshold for critical degradation (0-1)

        Returns:
            Dictionary with RUL estimation
        """
        # Get sensor data trends
        trend_result = self.detect_anomalies_trend(
            asset_id=asset_id,
            measurement_type=sensor_type,
            lookback_hours=720  # 30 days
        )

        if not trend_result['success']:
            return {
                'success': False,
                'error': trend_result.get('error', 'Unable to calculate RUL')
            }

        slope = trend_result['trend']['slope']

        # If no degradation, return optimistic estimate
        if abs(slope) < 0.001:
            return {
                'success': True,
                'asset_id': asset_id,
                'remaining_useful_life_days': 365,
                'confidence': 'low',
                'note': 'No significant degradation detected'
            }

        # Estimate time until threshold
        current_value = trend_result['predictions']['average_predicted']
        critical_value = current_value * degradation_threshold

        if slope != 0:
            hours_to_failure = abs((critical_value - current_value) / slope)
            days_to_failure = int(hours_to_failure / 24)
        else:
            days_to_failure = 365

        # Cap at reasonable values
        days_to_failure = max(1, min(days_to_failure, 3650))  # Between 1 day and 10 years

        return {
            'success': True,
            'asset_id': asset_id,
            'remaining_useful_life_days': days_to_failure,
            'predicted_failure_date': (datetime.now() + timedelta(days=days_to_failure)).isoformat(),
            'degradation_rate': abs(slope),
            'current_value': current_value,
            'critical_threshold': critical_value,
            'confidence': 'medium'
        }

    # ==================== PREDICTION MANAGEMENT ====================

    def generate_predictions_for_asset(self, asset_id: int) -> List[PredictiveMaintenance]:
        """
        Generate comprehensive predictions for an asset.

        Args:
            asset_id: ID of asset

        Returns:
            List of PredictiveMaintenance predictions
        """
        predictions = []

        # Generate failure probability prediction
        failure_pred = self.predict_failure_probability(asset_id)

        if failure_pred['success'] and failure_pred['failure_probability'] > 0.3:
            pred = PredictiveMaintenance(
                asset_id=asset_id,
                prediction_type='Failure Probability',
                prediction_model='Multi-Factor Analysis',
                failure_probability=failure_pred['failure_probability'],
                remaining_useful_life_days=failure_pred['remaining_useful_life_days'],
                confidence_score=failure_pred['confidence_score'],
                recommended_action='; '.join(failure_pred['recommendations']),
                prediction_details=json.dumps(failure_pred),
                factors_contributing=json.dumps(failure_pred['contributing_factors']),
                predicted_failure_date=(
                    datetime.now() + timedelta(days=failure_pred['remaining_useful_life_days'])
                )
            )
            pred.save()
            predictions.append(pred)

        # Check for sensor anomalies
        recent_sensors = SensorData.get_recent(asset_id, hours=24)
        sensor_types = set(s.measurement_type for s in recent_sensors)

        for sensor_type in sensor_types:
            anomaly_result = self.detect_anomalies_statistical(asset_id, sensor_type)

            if anomaly_result['success'] and anomaly_result['is_currently_anomalous']:
                pred = PredictiveMaintenance(
                    asset_id=asset_id,
                    prediction_type='Anomaly Detection',
                    prediction_model='Statistical Z-Score',
                    failure_probability=min(0.5 + (anomaly_result['anomalies']['percentage'] / 100), 0.95),
                    confidence_score=0.80,
                    recommended_action=f"Investigate {sensor_type} readings immediately",
                    prediction_details=json.dumps(anomaly_result),
                    factors_contributing=f"Anomalous {sensor_type} detected"
                )
                pred.save()
                predictions.append(pred)

        return predictions

    def generate_predictions_for_all_critical_assets(self) -> Dict[str, List[PredictiveMaintenance]]:
        """
        Generate predictions for all critical assets.

        Returns:
            Dictionary mapping asset IDs to predictions
        """
        critical_assets = Asset.get_all()
        critical_assets = [a for a in critical_assets if a.criticality in ['High', 'Critical']]

        results = {}
        for asset in critical_assets:
            predictions = self.generate_predictions_for_asset(asset.id)
            if predictions:
                results[f"asset_{asset.id}"] = predictions

        return results

    # ==================== HEALTH SCORING ====================

    def calculate_asset_health_score(self, asset_id: int) -> Dict[str, Any]:
        """
        Calculate overall health score for an asset (0-100).

        Args:
            asset_id: ID of asset

        Returns:
            Dictionary with health score and breakdown
        """
        asset = Asset.get_by_id(asset_id)
        if not asset:
            return {'success': False, 'error': 'Asset not found'}

        # Base health score
        health_score = 100.0

        # Factor 1: Asset status
        status_penalties = {
            'Failed': 60,
            'Under Maintenance': 30,
            'Inactive': 20,
            'Decommissioned': 100,
            'Active': 0
        }
        health_score -= status_penalties.get(asset.status, 0)

        # Factor 2: Recent failures
        failure_query = """
            SELECT COUNT(*) as count
            FROM failure_history
            WHERE asset_id=? AND failure_date >= datetime('now', '-90 days')
        """
        failure_count = self.db.execute_query(failure_query, (asset_id,))[0]['count']
        health_score -= min(failure_count * 5, 25)

        # Factor 3: Sensor anomalies
        anomaly_count = len(SensorData.get_anomalies(asset_id))
        health_score -= min(anomaly_count * 2, 20)

        # Factor 4: Overdue maintenance
        schedules = MaintenanceSchedule.get_by_asset(asset_id)
        overdue_count = sum(
            1 for s in schedules
            if s.next_due and datetime.fromisoformat(s.next_due) < datetime.now()
        )
        health_score -= min(overdue_count * 10, 20)

        # Factor 5: Age
        if asset.installation_date and asset.expected_lifetime_years:
            age_years = (datetime.now().date() - asset.installation_date).days / 365.25
            age_ratio = age_years / asset.expected_lifetime_years
            if age_ratio > 0.8:
                health_score -= min((age_ratio - 0.8) * 50, 15)

        # Ensure score is between 0 and 100
        health_score = max(0, min(100, health_score))

        # Determine health category
        if health_score >= 80:
            health_category = 'Excellent'
        elif health_score >= 60:
            health_category = 'Good'
        elif health_score >= 40:
            health_category = 'Fair'
        elif health_score >= 20:
            health_category = 'Poor'
        else:
            health_category = 'Critical'

        return {
            'success': True,
            'asset_id': asset_id,
            'asset_name': asset.name,
            'health_score': round(health_score, 2),
            'health_category': health_category,
            'factors': {
                'status_penalty': status_penalties.get(asset.status, 0),
                'failure_penalty': min(failure_count * 5, 25),
                'anomaly_penalty': min(anomaly_count * 2, 20),
                'maintenance_penalty': min(overdue_count * 10, 20)
            }
        }
