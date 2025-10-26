"""
Work Order Management Module
Handles creation, assignment, tracking, and completion of work orders.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from .models import WorkOrder, Asset, MaintenanceSchedule
from .database import get_database


class WorkOrderManager:
    """High-level work order management interface"""

    @staticmethod
    def create_work_order(
        asset_id: int,
        title: str,
        work_type: str = 'Corrective',
        priority: str = 'Medium',
        description: Optional[str] = None,
        **kwargs
    ) -> WorkOrder:
        """
        Create a new work order.

        Args:
            asset_id: ID of asset
            title: Work order title
            work_type: Type (Preventive, Corrective, Predictive, Emergency, Inspection)
            priority: Priority level (Low, Medium, High, Critical)
            description: Detailed description
            **kwargs: Additional work order attributes

        Returns:
            Created WorkOrder object
        """
        # Generate work order number
        db = get_database()
        count_result = db.execute_query("SELECT COUNT(*) as count FROM work_orders")
        count = count_result[0]['count'] + 1
        work_order_number = f"WO-{datetime.now().strftime('%Y%m%d')}-{count:04d}"

        work_order = WorkOrder(
            work_order_number=work_order_number,
            asset_id=asset_id,
            title=title,
            work_type=work_type,
            priority=priority,
            description=description,
            status='Open',
            **kwargs
        )
        work_order.save()

        return work_order

    @staticmethod
    def create_predictive_work_order(
        asset_id: int,
        prediction_id: int,
        priority: str = 'High'
    ) -> WorkOrder:
        """
        Create a work order from a predictive maintenance prediction.

        Args:
            asset_id: ID of asset
            prediction_id: ID of prediction
            priority: Priority level

        Returns:
            Created WorkOrder object
        """
        from .models import PredictiveMaintenance

        prediction = PredictiveMaintenance.get_by_id(prediction_id)
        if not prediction:
            raise ValueError("Prediction not found")

        asset = Asset.get_by_id(asset_id)

        work_order = WorkOrderManager.create_work_order(
            asset_id=asset_id,
            title=f"Predictive Maintenance: {asset.name if asset else 'Asset'}",
            work_type='Predictive',
            priority=priority,
            description=f"Based on prediction: {prediction.prediction_type}\n"
                       f"Failure probability: {prediction.failure_probability}\n"
                       f"Recommended action: {prediction.recommended_action}"
        )

        # Update prediction with work order reference
        prediction.work_order_created = work_order.id
        prediction.save()

        return work_order

    @staticmethod
    def assign_work_order(
        work_order_id: int,
        assigned_to: str,
        scheduled_start: Optional[datetime] = None,
        scheduled_end: Optional[datetime] = None
    ) -> Optional[WorkOrder]:
        """
        Assign a work order to a technician.

        Args:
            work_order_id: ID of work order
            assigned_to: Name/ID of assignee
            scheduled_start: Scheduled start time
            scheduled_end: Scheduled end time

        Returns:
            Updated WorkOrder object or None
        """
        work_order = WorkOrder.get_by_id(work_order_id)
        if not work_order:
            return None

        work_order.assigned_to = assigned_to
        work_order.status = 'Assigned'
        work_order.scheduled_start = scheduled_start
        work_order.scheduled_end = scheduled_end

        work_order.save()
        return work_order

    @staticmethod
    def start_work_order(work_order_id: int) -> Optional[WorkOrder]:
        """
        Mark a work order as started.

        Args:
            work_order_id: ID of work order

        Returns:
            Updated WorkOrder object or None
        """
        work_order = WorkOrder.get_by_id(work_order_id)
        if not work_order:
            return None

        work_order.status = 'In Progress'
        work_order.actual_start = datetime.now()

        # Update asset status
        asset = Asset.get_by_id(work_order.asset_id)
        if asset and work_order.work_type != 'Inspection':
            asset.status = 'Under Maintenance'
            asset.save()

        work_order.save()
        return work_order

    @staticmethod
    def complete_work_order(
        work_order_id: int,
        completion_notes: str,
        actual_hours: float,
        actual_cost: float,
        parts_used: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[WorkOrder]:
        """
        Complete a work order.

        Args:
            work_order_id: ID of work order
            completion_notes: Notes about completion
            actual_hours: Actual hours spent
            actual_cost: Actual cost incurred
            parts_used: List of parts used

        Returns:
            Updated WorkOrder object or None
        """
        work_order = WorkOrder.get_by_id(work_order_id)
        if not work_order:
            return None

        work_order.complete(completion_notes, actual_hours, actual_cost)

        # Update asset status back to Active
        asset = Asset.get_by_id(work_order.asset_id)
        if asset and asset.status == 'Under Maintenance':
            asset.status = 'Active'
            asset.save()

        # Record parts usage if provided
        if parts_used:
            db = get_database()
            for part in parts_used:
                query = """
                    INSERT INTO parts_usage (
                        spare_part_id, work_order_id, asset_id, quantity_used, unit_cost, total_cost
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """
                db.execute_update(query, (
                    part.get('spare_part_id'),
                    work_order_id,
                    work_order.asset_id,
                    part.get('quantity', 1),
                    part.get('unit_cost', 0),
                    part.get('total_cost', 0)
                ))

        return work_order

    @staticmethod
    def cancel_work_order(work_order_id: int, reason: str) -> Optional[WorkOrder]:
        """
        Cancel a work order.

        Args:
            work_order_id: ID of work order
            reason: Reason for cancellation

        Returns:
            Updated WorkOrder object or None
        """
        work_order = WorkOrder.get_by_id(work_order_id)
        if not work_order:
            return None

        work_order.status = 'Cancelled'
        work_order.completion_notes = f"Cancelled: {reason}"
        work_order.save()

        # Update asset status if needed
        asset = Asset.get_by_id(work_order.asset_id)
        if asset and asset.status == 'Under Maintenance':
            asset.status = 'Active'
            asset.save()

        return work_order

    @staticmethod
    def get_open_work_orders() -> List[WorkOrder]:
        """Get all open work orders."""
        return WorkOrder.get_all(status='Open')

    @staticmethod
    def get_in_progress_work_orders() -> List[WorkOrder]:
        """Get all work orders in progress."""
        return WorkOrder.get_all(status='In Progress')

    @staticmethod
    def get_overdue_work_orders() -> List[WorkOrder]:
        """Get work orders past their scheduled end time."""
        db = get_database()
        now = datetime.now()

        results = db.execute_query("""
            SELECT * FROM work_orders
            WHERE status IN ('Open', 'Assigned', 'In Progress')
            AND scheduled_end < ?
            ORDER BY scheduled_end
        """, (now,))

        return [WorkOrder._from_dict(row) for row in results]

    @staticmethod
    def get_critical_work_orders() -> List[WorkOrder]:
        """Get all critical priority work orders."""
        return WorkOrder.get_open_critical()

    @staticmethod
    def get_work_orders_by_asset(asset_id: int) -> List[WorkOrder]:
        """Get all work orders for a specific asset."""
        return WorkOrder.get_all(asset_id=asset_id)

    @staticmethod
    def get_work_order_statistics() -> Dict[str, Any]:
        """Get overall work order statistics."""
        db = get_database()

        # Total work orders
        total = db.execute_query("SELECT COUNT(*) as count FROM work_orders")[0]['count']

        # By status
        status_counts = db.execute_query("""
            SELECT status, COUNT(*) as count
            FROM work_orders
            GROUP BY status
        """)

        # By priority
        priority_counts = db.execute_query("""
            SELECT priority, COUNT(*) as count
            FROM work_orders
            WHERE status NOT IN ('Completed', 'Cancelled')
            GROUP BY priority
        """)

        # By work type
        type_counts = db.execute_query("""
            SELECT work_type, COUNT(*) as count
            FROM work_orders
            GROUP BY work_type
        """)

        # Average completion time
        avg_time = db.execute_query("""
            SELECT AVG(
                JULIANDAY(actual_end) - JULIANDAY(actual_start)
            ) * 24 as avg_hours
            FROM work_orders
            WHERE actual_start IS NOT NULL AND actual_end IS NOT NULL
        """)[0]['avg_hours'] or 0

        # Total costs
        total_cost = db.execute_query("""
            SELECT SUM(actual_cost) as total
            FROM work_orders
            WHERE actual_cost IS NOT NULL
        """)[0]['total'] or 0

        return {
            'total_work_orders': total,
            'by_status': {row['status']: row['count'] for row in status_counts},
            'by_priority': {row['priority']: row['count'] for row in priority_counts},
            'by_type': {row['work_type']: row['count'] for row in type_counts},
            'average_completion_hours': round(avg_time, 2),
            'total_cost': total_cost
        }

    @staticmethod
    def update_work_order_priority(work_order_id: int, priority: str) -> Optional[WorkOrder]:
        """Update work order priority."""
        work_order = WorkOrder.get_by_id(work_order_id)
        if work_order:
            work_order.priority = priority
            work_order.save()
        return work_order

    @staticmethod
    def add_work_order_note(work_order_id: int, note: str) -> Optional[WorkOrder]:
        """Add a note to work order description."""
        work_order = WorkOrder.get_by_id(work_order_id)
        if work_order:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            note_with_timestamp = f"\n[{timestamp}] {note}"
            work_order.description = (work_order.description or '') + note_with_timestamp
            work_order.save()
        return work_order
