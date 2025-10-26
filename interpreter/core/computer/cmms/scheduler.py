"""
Maintenance Scheduling Engine
Handles preventive maintenance scheduling, automatic work order generation,
and schedule optimization.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from .models import MaintenanceSchedule, Asset, WorkOrder
from .work_order_manager import WorkOrderManager
from .database import get_database


class MaintenanceScheduler:
    """Maintenance scheduling and automation engine"""

    @staticmethod
    def create_schedule(
        asset_id: int,
        schedule_name: str,
        maintenance_type: str,
        frequency_type: str,
        frequency_value: int = 1,
        **kwargs
    ) -> MaintenanceSchedule:
        """
        Create a new maintenance schedule.

        Args:
            asset_id: ID of asset
            schedule_name: Name of schedule
            maintenance_type: Type (Time-Based, Usage-Based, Condition-Based, Predictive)
            frequency_type: Frequency (Daily, Weekly, Monthly, Quarterly, Yearly, Custom)
            frequency_value: Frequency value (e.g., 2 for every 2 weeks)
            **kwargs: Additional schedule attributes

        Returns:
            Created MaintenanceSchedule object
        """
        schedule = MaintenanceSchedule(
            schedule_name=schedule_name,
            asset_id=asset_id,
            maintenance_type=maintenance_type,
            frequency_type=frequency_type,
            frequency_value=frequency_value,
            **kwargs
        )

        # Calculate initial next_due date
        schedule.last_performed = datetime.now()
        schedule.calculate_next_due()
        schedule.save()

        return schedule

    @staticmethod
    def update_schedule(schedule_id: int, **kwargs) -> Optional[MaintenanceSchedule]:
        """Update a maintenance schedule."""
        schedule = MaintenanceSchedule.get_by_id(schedule_id)
        if not schedule:
            return None

        for key, value in kwargs.items():
            if hasattr(schedule, key):
                setattr(schedule, key, value)

        # Recalculate next due if frequency changed
        if any(k in kwargs for k in ['frequency_type', 'frequency_value', 'last_performed']):
            schedule.calculate_next_due()

        schedule.save()
        return schedule

    @staticmethod
    def deactivate_schedule(schedule_id: int) -> Optional[MaintenanceSchedule]:
        """Deactivate a maintenance schedule."""
        schedule = MaintenanceSchedule.get_by_id(schedule_id)
        if schedule:
            schedule.is_active = False
            schedule.save()
        return schedule

    @staticmethod
    def activate_schedule(schedule_id: int) -> Optional[MaintenanceSchedule]:
        """Activate a maintenance schedule."""
        schedule = MaintenanceSchedule.get_by_id(schedule_id)
        if schedule:
            schedule.is_active = True
            schedule.save()
        return schedule

    @staticmethod
    def get_due_schedules(days_ahead: int = 7) -> List[MaintenanceSchedule]:
        """
        Get schedules due within specified days.

        Args:
            days_ahead: Number of days to look ahead

        Returns:
            List of due MaintenanceSchedule objects
        """
        return MaintenanceSchedule.get_due_schedules(days_ahead)

    @staticmethod
    def get_overdue_schedules() -> List[MaintenanceSchedule]:
        """Get schedules that are overdue."""
        return MaintenanceSchedule.get_due_schedules(days_ahead=0)

    @staticmethod
    def generate_work_orders_from_schedules(
        days_ahead: int = 7,
        auto_assign: bool = False
    ) -> List[WorkOrder]:
        """
        Automatically generate work orders from due schedules.

        Args:
            days_ahead: Days ahead to check for due schedules
            auto_assign: Whether to auto-assign to scheduled personnel

        Returns:
            List of created WorkOrder objects
        """
        due_schedules = MaintenanceScheduler.get_due_schedules(days_ahead)
        created_work_orders = []

        for schedule in due_schedules:
            # Check if work order already exists for this schedule
            db = get_database()
            existing = db.execute_query("""
                SELECT id FROM work_orders
                WHERE asset_id=? AND work_type='Preventive'
                AND status NOT IN ('Completed', 'Cancelled')
                AND title LIKE ?
            """, (schedule.asset_id, f"%{schedule.schedule_name}%"))

            if existing:
                continue  # Skip if work order already exists

            # Create work order
            asset = Asset.get_by_id(schedule.asset_id)
            work_order = WorkOrderManager.create_work_order(
                asset_id=schedule.asset_id,
                title=f"Preventive Maintenance: {schedule.schedule_name}",
                work_type='Preventive',
                priority='Medium',
                description=f"Scheduled maintenance for {asset.name if asset else 'asset'}\n"
                           f"Schedule: {schedule.schedule_name}\n"
                           f"Instructions: {schedule.instructions or 'N/A'}",
                estimated_hours=schedule.estimated_duration,
                estimated_cost=schedule.estimated_cost,
                scheduled_start=schedule.next_due
            )

            # Auto-assign if specified
            if auto_assign and schedule.assigned_to:
                WorkOrderManager.assign_work_order(
                    work_order.id,
                    schedule.assigned_to,
                    scheduled_start=schedule.next_due,
                    scheduled_end=schedule.next_due + timedelta(hours=schedule.estimated_duration or 2)
                )

            created_work_orders.append(work_order)

        return created_work_orders

    @staticmethod
    def mark_schedule_performed(
        schedule_id: int,
        work_order_id: Optional[int] = None
    ) -> Optional[MaintenanceSchedule]:
        """
        Mark a schedule as performed and calculate next due date.

        Args:
            schedule_id: ID of schedule
            work_order_id: Optional ID of associated work order

        Returns:
            Updated MaintenanceSchedule object or None
        """
        schedule = MaintenanceSchedule.get_by_id(schedule_id)
        if not schedule:
            return None

        schedule.last_performed = datetime.now()
        schedule.calculate_next_due()
        schedule.save()

        return schedule

    @staticmethod
    def get_schedule_compliance_report() -> Dict[str, Any]:
        """
        Generate a report on maintenance schedule compliance.

        Returns:
            Dictionary with compliance statistics
        """
        db = get_database()

        # Total active schedules
        total_active = db.execute_query("""
            SELECT COUNT(*) as count
            FROM maintenance_schedules
            WHERE is_active=1
        """)[0]['count']

        # Overdue schedules
        now = datetime.now()
        overdue = db.execute_query("""
            SELECT COUNT(*) as count
            FROM maintenance_schedules
            WHERE is_active=1 AND next_due < ?
        """, (now,))[0]['count']

        # Due within 7 days
        future = now + timedelta(days=7)
        due_soon = db.execute_query("""
            SELECT COUNT(*) as count
            FROM maintenance_schedules
            WHERE is_active=1 AND next_due BETWEEN ? AND ?
        """, (now, future))[0]['count']

        # Schedules by type
        by_type = db.execute_query("""
            SELECT maintenance_type, COUNT(*) as count
            FROM maintenance_schedules
            WHERE is_active=1
            GROUP BY maintenance_type
        """)

        # Compliance rate (schedules performed on time)
        total_schedules_performed = db.execute_query("""
            SELECT COUNT(*) as count
            FROM work_orders
            WHERE work_type='Preventive' AND status='Completed'
            AND actual_end <= scheduled_end
        """)[0]['count']

        total_completed = db.execute_query("""
            SELECT COUNT(*) as count
            FROM work_orders
            WHERE work_type='Preventive' AND status='Completed'
        """)[0]['count']

        compliance_rate = (
            (total_schedules_performed / total_completed * 100)
            if total_completed > 0 else 0
        )

        return {
            'total_active_schedules': total_active,
            'overdue_schedules': overdue,
            'due_within_7_days': due_soon,
            'on_track': total_active - overdue - due_soon,
            'by_type': {row['maintenance_type']: row['count'] for row in by_type},
            'compliance_rate_percentage': round(compliance_rate, 2)
        }

    @staticmethod
    def optimize_schedule_assignments(max_hours_per_tech: int = 40) -> Dict[str, Any]:
        """
        Optimize schedule assignments across personnel.

        Args:
            max_hours_per_tech: Maximum hours per technician per week

        Returns:
            Dictionary with optimization suggestions
        """
        # Get all active schedules
        db = get_database()
        schedules = db.execute_query("""
            SELECT * FROM maintenance_schedules
            WHERE is_active=1
        """)

        # Group by assigned personnel
        assignments = {}
        unassigned = []

        for sched_data in schedules:
            sched = MaintenanceSchedule._from_dict(sched_data)
            if sched.assigned_to:
                if sched.assigned_to not in assignments:
                    assignments[sched.assigned_to] = []
                assignments[sched.assigned_to].append(sched)
            else:
                unassigned.append(sched)

        # Calculate workload
        workload = {}
        for tech, scheds in assignments.items():
            total_hours = sum(s.estimated_duration or 2 for s in scheds)
            workload[tech] = {
                'total_schedules': len(scheds),
                'total_hours_per_cycle': total_hours,
                'schedules': scheds
            }

        # Identify overloaded and underutilized
        overloaded = {
            tech: data for tech, data in workload.items()
            if data['total_hours_per_cycle'] > max_hours_per_tech
        }

        underutilized = {
            tech: data for tech, data in workload.items()
            if data['total_hours_per_cycle'] < max_hours_per_tech * 0.5
        }

        return {
            'total_schedules': len(schedules),
            'assigned_schedules': len(schedules) - len(unassigned),
            'unassigned_schedules': len(unassigned),
            'personnel_count': len(assignments),
            'workload': workload,
            'overloaded_personnel': list(overloaded.keys()),
            'underutilized_personnel': list(underutilized.keys()),
            'recommendations': MaintenanceScheduler._generate_optimization_recommendations(
                workload, unassigned, max_hours_per_tech
            )
        }

    @staticmethod
    def _generate_optimization_recommendations(
        workload: Dict[str, Any],
        unassigned: List[MaintenanceSchedule],
        max_hours: int
    ) -> List[str]:
        """Generate optimization recommendations."""
        recommendations = []

        if unassigned:
            recommendations.append(
                f"Assign {len(unassigned)} unassigned schedules to available personnel"
            )

        overloaded = [
            tech for tech, data in workload.items()
            if data['total_hours_per_cycle'] > max_hours
        ]
        if overloaded:
            recommendations.append(
                f"Rebalance workload for overloaded personnel: {', '.join(overloaded)}"
            )

        underutilized = [
            tech for tech, data in workload.items()
            if data['total_hours_per_cycle'] < max_hours * 0.5
        ]
        if underutilized:
            recommendations.append(
                f"Consider assigning more schedules to underutilized personnel: {', '.join(underutilized)}"
            )

        return recommendations

    @staticmethod
    def forecast_maintenance_load(days_ahead: int = 30) -> Dict[str, Any]:
        """
        Forecast maintenance workload for upcoming period.

        Args:
            days_ahead: Days to forecast

        Returns:
            Dictionary with forecasted workload
        """
        db = get_database()
        now = datetime.now()
        future = now + timedelta(days=days_ahead)

        # Get scheduled work orders
        scheduled_wo = db.execute_query("""
            SELECT scheduled_start, estimated_hours
            FROM work_orders
            WHERE status IN ('Open', 'Assigned')
            AND scheduled_start BETWEEN ? AND ?
            ORDER BY scheduled_start
        """, (now, future))

        # Get due maintenance schedules
        due_schedules = db.execute_query("""
            SELECT next_due, estimated_duration
            FROM maintenance_schedules
            WHERE is_active=1 AND next_due BETWEEN ? AND ?
            ORDER BY next_due
        """, (now, future))

        # Calculate daily workload
        daily_load = {}
        for wo in scheduled_wo:
            if wo['scheduled_start']:
                date = wo['scheduled_start'][:10]  # Get date part
                daily_load[date] = daily_load.get(date, 0) + (wo['estimated_hours'] or 2)

        for sched in due_schedules:
            if sched['next_due']:
                date = sched['next_due'][:10]
                daily_load[date] = daily_load.get(date, 0) + (sched['estimated_duration'] or 2)

        # Find peak days
        sorted_days = sorted(daily_load.items(), key=lambda x: x[1], reverse=True)

        return {
            'forecast_period_days': days_ahead,
            'total_scheduled_hours': sum(daily_load.values()),
            'average_daily_hours': sum(daily_load.values()) / days_ahead if days_ahead > 0 else 0,
            'peak_days': sorted_days[:5] if len(sorted_days) >= 5 else sorted_days,
            'daily_breakdown': daily_load
        }
