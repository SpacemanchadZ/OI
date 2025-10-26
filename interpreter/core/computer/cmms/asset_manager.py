"""
Asset Management Module
Provides high-level API for managing assets in the CMMS system.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, date
from .models import Asset, WorkOrder, MaintenanceSchedule, SensorData
from .database import get_database


class AssetManager:
    """High-level asset management interface"""

    @staticmethod
    def create_asset(
        asset_code: str,
        name: str,
        asset_type: Optional[str] = None,
        manufacturer: Optional[str] = None,
        model: Optional[str] = None,
        serial_number: Optional[str] = None,
        location: Optional[str] = None,
        department: Optional[str] = None,
        criticality: str = 'Medium',
        **kwargs
    ) -> Asset:
        """
        Create a new asset in the system.

        Args:
            asset_code: Unique asset code
            name: Asset name
            asset_type: Type of asset (e.g., 'Pump', 'Motor', 'HVAC')
            manufacturer: Manufacturer name
            model: Model number
            serial_number: Serial number
            location: Physical location
            department: Department responsible
            criticality: Criticality level (Low, Medium, High, Critical)
            **kwargs: Additional asset attributes

        Returns:
            Created Asset object
        """
        asset = Asset(
            asset_code=asset_code,
            name=name,
            asset_type=asset_type,
            manufacturer=manufacturer,
            model=model,
            serial_number=serial_number,
            location=location,
            department=department,
            criticality=criticality,
            **kwargs
        )
        asset.save()
        return asset

    @staticmethod
    def update_asset(asset_id: int, **kwargs) -> Optional[Asset]:
        """
        Update an existing asset.

        Args:
            asset_id: ID of asset to update
            **kwargs: Attributes to update

        Returns:
            Updated Asset object or None if not found
        """
        asset = Asset.get_by_id(asset_id)
        if not asset:
            return None

        # Update attributes
        for key, value in kwargs.items():
            if hasattr(asset, key):
                setattr(asset, key, value)

        asset.save()
        return asset

    @staticmethod
    def delete_asset(asset_id: int) -> bool:
        """
        Delete an asset from the system.

        Args:
            asset_id: ID of asset to delete

        Returns:
            True if deleted, False otherwise
        """
        asset = Asset.get_by_id(asset_id)
        if asset:
            return asset.delete()
        return False

    @staticmethod
    def get_asset(asset_id: int) -> Optional[Asset]:
        """Get asset by ID."""
        return Asset.get_by_id(asset_id)

    @staticmethod
    def get_asset_by_code(asset_code: str) -> Optional[Asset]:
        """Get asset by asset code."""
        return Asset.get_by_code(asset_code)

    @staticmethod
    def list_assets(
        status: Optional[str] = None,
        asset_type: Optional[str] = None,
        criticality: Optional[str] = None
    ) -> List[Asset]:
        """
        List assets with optional filters.

        Args:
            status: Filter by status
            asset_type: Filter by asset type
            criticality: Filter by criticality level

        Returns:
            List of Asset objects
        """
        assets = Asset.get_all(status=status)

        # Apply additional filters
        if asset_type:
            assets = [a for a in assets if a.asset_type == asset_type]
        if criticality:
            assets = [a for a in assets if a.criticality == criticality]

        return assets

    @staticmethod
    def search_assets(search_term: str) -> List[Asset]:
        """
        Search assets by name, code, or description.

        Args:
            search_term: Search term

        Returns:
            List of matching Asset objects
        """
        return Asset.search(search_term)

    @staticmethod
    def get_asset_hierarchy(asset_id: int) -> Dict[str, Any]:
        """
        Get asset hierarchy (parent and children).

        Args:
            asset_id: ID of asset

        Returns:
            Dictionary with parent and children assets
        """
        asset = Asset.get_by_id(asset_id)
        if not asset:
            return {}

        # Get parent
        parent = None
        if asset.parent_asset_id:
            parent = Asset.get_by_id(asset.parent_asset_id)

        # Get children
        db = get_database()
        children_data = db.execute_query(
            "SELECT * FROM assets WHERE parent_asset_id=?",
            (asset_id,)
        )
        children = [Asset._from_dict(row) for row in children_data]

        return {
            'asset': asset,
            'parent': parent,
            'children': children
        }

    @staticmethod
    def get_asset_work_orders(asset_id: int, status: Optional[str] = None) -> List[WorkOrder]:
        """
        Get all work orders for an asset.

        Args:
            asset_id: ID of asset
            status: Optional status filter

        Returns:
            List of WorkOrder objects
        """
        return WorkOrder.get_all(status=status, asset_id=asset_id)

    @staticmethod
    def get_asset_maintenance_schedules(asset_id: int) -> List[MaintenanceSchedule]:
        """
        Get all maintenance schedules for an asset.

        Args:
            asset_id: ID of asset

        Returns:
            List of MaintenanceSchedule objects
        """
        return MaintenanceSchedule.get_by_asset(asset_id)

    @staticmethod
    def get_asset_sensor_data(asset_id: int, hours: int = 24) -> List[SensorData]:
        """
        Get recent sensor data for an asset.

        Args:
            asset_id: ID of asset
            hours: Number of hours to look back

        Returns:
            List of SensorData objects
        """
        return SensorData.get_recent(asset_id, hours=hours)

    @staticmethod
    def mark_asset_under_maintenance(asset_id: int) -> Optional[Asset]:
        """
        Mark an asset as under maintenance.

        Args:
            asset_id: ID of asset

        Returns:
            Updated Asset object or None
        """
        return AssetManager.update_asset(asset_id, status='Under Maintenance')

    @staticmethod
    def mark_asset_active(asset_id: int) -> Optional[Asset]:
        """
        Mark an asset as active.

        Args:
            asset_id: ID of asset

        Returns:
            Updated Asset object or None
        """
        return AssetManager.update_asset(asset_id, status='Active')

    @staticmethod
    def mark_asset_failed(asset_id: int) -> Optional[Asset]:
        """
        Mark an asset as failed.

        Args:
            asset_id: ID of asset

        Returns:
            Updated Asset object or None
        """
        return AssetManager.update_asset(asset_id, status='Failed')

    @staticmethod
    def get_critical_assets() -> List[Asset]:
        """
        Get all assets marked as critical.

        Returns:
            List of critical Asset objects
        """
        return AssetManager.list_assets(criticality='Critical')

    @staticmethod
    def get_assets_by_location(location: str) -> List[Asset]:
        """
        Get all assets in a specific location.

        Args:
            location: Location name

        Returns:
            List of Asset objects
        """
        db = get_database()
        results = db.execute_query(
            "SELECT * FROM assets WHERE location=? ORDER BY name",
            (location,)
        )
        return [Asset._from_dict(row) for row in results]

    @staticmethod
    def get_asset_statistics() -> Dict[str, Any]:
        """
        Get overall asset statistics.

        Returns:
            Dictionary with various statistics
        """
        db = get_database()

        # Total assets
        total_assets = db.execute_query("SELECT COUNT(*) as count FROM assets")[0]['count']

        # Assets by status
        status_counts = db.execute_query("""
            SELECT status, COUNT(*) as count
            FROM assets
            GROUP BY status
        """)

        # Assets by criticality
        criticality_counts = db.execute_query("""
            SELECT criticality, COUNT(*) as count
            FROM assets
            GROUP BY criticality
        """)

        # Assets by type
        type_counts = db.execute_query("""
            SELECT asset_type, COUNT(*) as count
            FROM assets
            WHERE asset_type IS NOT NULL
            GROUP BY asset_type
            ORDER BY count DESC
        """)

        # Total asset value
        total_value = db.execute_query("""
            SELECT SUM(current_value) as total
            FROM assets
            WHERE current_value IS NOT NULL
        """)[0]['total'] or 0

        return {
            'total_assets': total_assets,
            'total_value': total_value,
            'by_status': {row['status']: row['count'] for row in status_counts},
            'by_criticality': {row['criticality']: row['count'] for row in criticality_counts},
            'by_type': {row['asset_type']: row['count'] for row in type_counts}
        }

    @staticmethod
    def get_assets_needing_attention() -> Dict[str, List[Asset]]:
        """
        Get assets that need attention (failed, under maintenance, critical issues).

        Returns:
            Dictionary with categorized assets
        """
        failed_assets = Asset.get_all(status='Failed')
        under_maintenance = Asset.get_all(status='Under Maintenance')

        # Get assets with anomalous sensor readings
        db = get_database()
        anomaly_asset_ids = db.execute_query("""
            SELECT DISTINCT asset_id
            FROM sensor_data
            WHERE is_anomaly=1 AND recorded_at >= datetime('now', '-24 hours')
        """)

        assets_with_anomalies = []
        for row in anomaly_asset_ids:
            asset = Asset.get_by_id(row['asset_id'])
            if asset and asset.status == 'Active':
                assets_with_anomalies.append(asset)

        return {
            'failed': failed_assets,
            'under_maintenance': under_maintenance,
            'with_anomalies': assets_with_anomalies
        }
