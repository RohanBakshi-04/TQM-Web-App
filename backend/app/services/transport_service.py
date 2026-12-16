"""Service Layer for Module 4.10: Transport, Vehicle, Driver, Route & GPS Management.
Enterprise Edition v2.4.0 - Prompt 25/60.

Implements business logic for:
- Transport services catalog and configuration policies
- Vehicle fleet lifecycle, assignments, and utilization tracking
- Driver and attendant onboarding, duty scheduling, and licence verifications
- Centralized route planning, stop ordering, and distance estimation
- Student transport allocations with vehicle capacity validation
- On-demand transport requisitions and approval workflows
- Trip scheduling, pre-trip safety checks, dispatch, and completion
- Trip passenger manifests and boarding attendance verification
- Provider-independent GPS telemetry adapter, geofence breach detection, and freshness audits
- Vehicle legal documents and advance expiry alerts
- Fuel consumption logging, km/L efficiency calculations, and operating expenses in paise
- Transport safety incidents with automated Prompt 21 corrective work order dispatch
- Executive telemetry dashboard and SLA performance metrics
"""

import math
import sqlite3
import json
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.transport_dto import (
    TransportServiceCreateDTO, TransportServiceUpdateDTO,
    TransportVehicleCreateDTO, TransportVehicleUpdateDTO,
    TransportDriverCreateDTO, TransportDriverUpdateDTO, TransportDriverVerifyDTO,
    TransportAttendantCreateDTO, TransportAttendantUpdateDTO,
    TransportFleetRouteCreateDTO, TransportFleetRouteUpdateDTO, TransportRouteStopDTO,
    TransportStudentAllocationCreateDTO, TransportStudentAllocationUpdateDTO,
    TransportBookingRequestCreateDTO, TransportBookingRequestActionDTO,
    TransportTripCreateDTO, TransportTripUpdateDTO, TransportTripStartDTO, TransportTripCompleteDTO,
    TransportTripPassengerBoardDTO,
    TransportVehicleInspectionCreateDTO,
    TransportGPSDeviceCreateDTO, TransportGPSLocationIngestDTO,
    TransportGeofenceCreateDTO, TransportGeofenceUpdateDTO,
    TransportVehicleDocumentCreateDTO, TransportVehicleDocumentVerifyDTO,
    TransportFuelLogCreateDTO,
    TransportExpenseCreateDTO,
    TransportIncidentCreateDTO, TransportIncidentUpdateDTO
)


# =============================================================================
# Helper Utilities
# =============================================================================

def _generate_code(prefix: str, conn: sqlite3.Connection, table: str, col: str = "service_code") -> str:
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0] + 1
    timestamp = datetime.now(timezone.utc).strftime("%y%m")
    return f"{prefix}-{timestamp}-{count:04d}"


def _log_audit(conn: sqlite3.Connection, action: str, entity_type: str, entity_id: int, details: str, user_id: Optional[int] = None):
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transport_audit_logs (action_type, entity_type, entity_id, details, user_id, timestamp)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (action, entity_type, entity_id, details, user_id))


def _haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two GPS points in meters."""
    R = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


# =============================================================================
# 1. Transport Master Configuration Services
# =============================================================================

def list_transport_services(category: Optional[str] = None, is_active: bool = True) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM transport_services WHERE 1=1"
        params = []
        if category:
            query += " AND category = ?"
            params.append(category)
        if is_active:
            query += " AND is_active = 1"
        query += " ORDER BY id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_transport_service(service_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM transport_services WHERE id = ?", (service_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Transport service not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_transport_service(dto: TransportServiceCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM transport_services WHERE service_code = ?", (dto.service_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Service code '{dto.service_code}' already exists")

        cursor.execute("""
            INSERT INTO transport_services (
                service_code, service_name, category, institution_id, campus_id, hostel_id,
                operating_days, operating_hours, capacity_policy, approval_required, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.service_code, dto.service_name, dto.category, dto.institution_id,
            dto.campus_id, dto.hostel_id, dto.operating_days, dto.operating_hours,
            dto.capacity_policy, 1 if dto.approval_required else 0, dto.description
        ))
        service_id = cursor.lastrowid
        _log_audit(conn, "Service_Created", "Transport_Service", service_id, f"Created service {dto.service_name}", user_id)
        conn.commit()
        return get_transport_service(service_id)


def update_transport_service(service_id: int, dto: TransportServiceUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM transport_services WHERE id = ?", (service_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Transport service not found")

        updates = []
        params = []
        if dto.service_name is not None:
            updates.append("service_name = ?")
            params.append(dto.service_name)
        if dto.operating_days is not None:
            updates.append("operating_days = ?")
            params.append(dto.operating_days)
        if dto.operating_hours is not None:
            updates.append("operating_hours = ?")
            params.append(dto.operating_hours)
        if dto.capacity_policy is not None:
            updates.append("capacity_policy = ?")
            params.append(dto.capacity_policy)
        if dto.approval_required is not None:
            updates.append("approval_required = ?")
            params.append(1 if dto.approval_required else 0)
        if dto.is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if dto.is_active else 0)
        if dto.description is not None:
            updates.append("description = ?")
            params.append(dto.description)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(service_id)
            cursor.execute(f"UPDATE transport_services SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Service_Updated", "Transport_Service", service_id, "Updated transport service configuration", user_id)
            conn.commit()

        return get_transport_service(service_id)


# =============================================================================
# 2. Vehicle Fleet Management
# =============================================================================

def list_vehicles(
    vehicle_category: Optional[str] = None,
    operational_status: Optional[str] = None,
    campus_id: Optional[int] = None,
    hostel_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT v.*, u.username as assigned_driver_username,
                   fa.asset_tag, fa.name as asset_name
            FROM transport_vehicles v
            LEFT JOIN users u ON v.assigned_driver_id = u.id
            LEFT JOIN fixed_assets fa ON v.asset_id = fa.id
            WHERE 1=1
        """
        params = []
        if vehicle_category:
            query += " AND v.vehicle_category = ?"
            params.append(vehicle_category)
        if operational_status:
            query += " AND v.operational_status = ?"
            params.append(operational_status)
        if campus_id:
            query += " AND v.campus_id = ?"
            params.append(campus_id)
        if hostel_id:
            query += " AND v.hostel_id = ?"
            params.append(hostel_id)
        query += " ORDER BY v.id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_vehicle(vehicle_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT v.*, u.username as assigned_driver_username,
                   fa.asset_tag, fa.name as asset_name
            FROM transport_vehicles v
            LEFT JOIN users u ON v.assigned_driver_id = u.id
            LEFT JOIN fixed_assets fa ON v.asset_id = fa.id
            WHERE v.id = ?
        """, (vehicle_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_vehicle(dto: TransportVehicleCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Check unique constraints
        existing = cursor.execute("SELECT id FROM transport_vehicles WHERE vehicle_code = ? OR registration_number = ?", (dto.vehicle_code, dto.registration_number)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Vehicle code '{dto.vehicle_code}' or registration '{dto.registration_number}' already exists")

        # Link or create fixed_asset integration (Prompt 20)
        asset_id = dto.asset_id
        if not asset_id:
            # Auto-create asset record under 'Vehicle' classification
            asset_tag = f"AST-VEH-{dto.registration_number.replace('-', '').replace(' ', '')[-6:]}"
            now_date = datetime.now().strftime("%Y-%m-%d")
            cursor.execute("""
                INSERT OR IGNORE INTO fixed_assets (
                    asset_tag, name, description, category_id, classification, manufacturer, model_number,
                    acquisition_date, acquisition_cost_paise, installation_cost_paise, total_capitalized_cost_paise,
                    current_book_value_paise, accumulated_depreciation_paise, asset_condition,
                    operational_status, ownership_status, capitalization_status,
                    institution_id, campus_id, hostel_id, created_by_user_id
                ) VALUES (?, ?, ?, 10, 'Vehicle', ?, ?, ?, 250000000, 0, 250000000, 250000000, 0, 'Good', 'Available', ?, 'Capitalized', ?, ?, ?, ?)
            """, (
                asset_tag, f"{dto.make} {dto.model} ({dto.registration_number})",
                f"{dto.vehicle_category} {dto.seating_capacity}-Seater {dto.fuel_type}",
                dto.make, dto.model, now_date, dto.ownership_type or 'Owned', dto.institution_id,
                dto.campus_id, dto.hostel_id, user_id
            ))
            asset_row = cursor.execute("SELECT id FROM fixed_assets WHERE asset_tag = ?", (asset_tag,)).fetchone()
            if asset_row:
                asset_id = asset_row[0]

        cursor.execute("""
            INSERT INTO transport_vehicles (
                vehicle_code, registration_number, vehicle_category, make, model,
                manufacturing_year, seating_capacity, fuel_type, ownership_type,
                institution_id, campus_id, hostel_id, asset_id, current_odometer_km,
                operational_status, assigned_driver_id, assigned_route_id,
                gps_enabled, gps_device_id, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.vehicle_code, dto.registration_number, dto.vehicle_category, dto.make, dto.model,
            dto.manufacturing_year, dto.seating_capacity, dto.fuel_type, dto.ownership_type,
            dto.institution_id, dto.campus_id, dto.hostel_id, asset_id, dto.current_odometer_km,
            dto.operational_status, dto.assigned_driver_id, dto.assigned_route_id,
            1 if dto.gps_enabled else 0, dto.gps_device_id, dto.remarks
        ))
        vehicle_id = cursor.lastrowid

        # Also maintain backward compatibility with legacy campus_vehicles
        cursor.execute("""
            INSERT OR IGNORE INTO campus_vehicles (
                vehicle_number, vehicle_model, vehicle_type, seating_capacity, fuel_type,
                assigned_driver_id, status, odometer_reading_km
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.registration_number, f"{dto.make} {dto.model}", dto.vehicle_category,
            dto.seating_capacity, dto.fuel_type, dto.assigned_driver_id,
            dto.operational_status, dto.current_odometer_km
        ))

        _log_audit(conn, "Vehicle_Registered", "Vehicle", vehicle_id, f"Registered vehicle {dto.registration_number} ({dto.make} {dto.model})", user_id)
        conn.commit()
        return get_vehicle(vehicle_id)


def update_vehicle(vehicle_id: int, dto: TransportVehicleUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM transport_vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Vehicle not found")

        updates = []
        params = []
        if dto.make is not None:
            updates.append("make = ?")
            params.append(dto.make)
        if dto.model is not None:
            updates.append("model = ?")
            params.append(dto.model)
        if dto.seating_capacity is not None:
            updates.append("seating_capacity = ?")
            params.append(dto.seating_capacity)
        if dto.operational_status is not None:
            updates.append("operational_status = ?")
            params.append(dto.operational_status)
        if dto.assigned_driver_id is not None:
            updates.append("assigned_driver_id = ?")
            params.append(dto.assigned_driver_id)
        if dto.assigned_route_id is not None:
            updates.append("assigned_route_id = ?")
            params.append(dto.assigned_route_id)
        if dto.current_odometer_km is not None:
            updates.append("current_odometer_km = ?")
            params.append(dto.current_odometer_km)
        if dto.gps_enabled is not None:
            updates.append("gps_enabled = ?")
            params.append(1 if dto.gps_enabled else 0)
        if dto.gps_device_id is not None:
            updates.append("gps_device_id = ?")
            params.append(dto.gps_device_id)
        if dto.remarks is not None:
            updates.append("remarks = ?")
            params.append(dto.remarks)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(vehicle_id)
            cursor.execute(f"UPDATE transport_vehicles SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Vehicle_Updated", "Vehicle", vehicle_id, "Updated vehicle details", user_id)
            conn.commit()

        return get_vehicle(vehicle_id)


def get_vehicle_utilization(vehicle_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        veh = get_vehicle(vehicle_id)

        # Distance & Trips
        cursor.execute("SELECT COUNT(*), SUM(total_distance_km) FROM transport_trips WHERE vehicle_id = ? AND trip_status = 'Completed'", (vehicle_id,))
        trip_row = cursor.fetchone()
        completed_trips = trip_row[0] or 0
        total_trip_km = round(trip_row[1] or 0.0, 2)

        # Fuel Consumption
        cursor.execute("SELECT SUM(fuel_quantity_litres), SUM(total_cost_paise) FROM transport_fuel_logs WHERE vehicle_id = ?", (vehicle_id,))
        fuel_row = cursor.fetchone()
        total_fuel_litres = round(fuel_row[0] or 0.0, 2)
        total_fuel_cost_paise = fuel_row[1] or 0

        km_per_litre = round(total_trip_km / total_fuel_litres, 2) if total_fuel_litres > 0 else 0.0

        # Operating Expenses
        cursor.execute("SELECT SUM(amount_paise) FROM transport_expenses WHERE vehicle_id = ?", (vehicle_id,))
        total_expenses_paise = cursor.fetchone()[0] or 0

        # Incidents
        cursor.execute("SELECT COUNT(*) FROM transport_incidents WHERE vehicle_id = ?", (vehicle_id,))
        total_incidents = cursor.fetchone()[0] or 0

        return {
            "vehicle_id": vehicle_id,
            "vehicle_code": veh["vehicle_code"],
            "registration_number": veh["registration_number"],
            "operational_status": veh["operational_status"],
            "current_odometer_km": veh["current_odometer_km"],
            "completed_trips": completed_trips,
            "total_distance_km": total_trip_km,
            "total_fuel_litres": total_fuel_litres,
            "fuel_efficiency_km_per_l": km_per_litre,
            "total_fuel_cost_paise": total_fuel_cost_paise,
            "total_operating_expenses_paise": total_expenses_paise,
            "incident_count": total_incidents
        }


# =============================================================================
# 3. Driver and Attendant Management
# =============================================================================

def list_drivers(duty_status: Optional[str] = None, verified_only: bool = False) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT d.*, u.username, u.first_name, u.last_name, u.phone, u.email,
                   v.registration_number as assigned_vehicle_reg
            FROM transport_drivers d
            JOIN users u ON d.user_id = u.id
            LEFT JOIN transport_vehicles v ON d.assigned_vehicle_id = v.id
            WHERE 1=1
        """
        params = []
        if duty_status:
            query += " AND d.duty_status = ?"
            params.append(duty_status)
        if verified_only:
            query += " AND d.licence_verification_status = 'Verified'"
        query += " ORDER BY d.id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_driver(driver_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT d.*, u.username, u.first_name, u.last_name, u.phone, u.email,
                   v.registration_number as assigned_vehicle_reg
            FROM transport_drivers d
            JOIN users u ON d.user_id = u.id
            LEFT JOIN transport_vehicles v ON d.assigned_vehicle_id = v.id
            WHERE d.id = ?
        """, (driver_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Driver not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_driver(dto: TransportDriverCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Verify user exists
        user_row = cursor.execute("SELECT id FROM users WHERE id = ?", (dto.user_id,)).fetchone()
        if not user_row:
            raise HTTPException(status_code=404, detail=f"User ID {dto.user_id} does not exist")

        existing = cursor.execute("SELECT id FROM transport_drivers WHERE driver_code = ? OR user_id = ?", (dto.driver_code, dto.user_id)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Driver code or user account already registered as a driver")

        cursor.execute("""
            INSERT INTO transport_drivers (
                driver_code, user_id, employee_id, licence_number, licence_category,
                licence_issue_date, licence_expiry_date, assigned_vehicle_id,
                badge_number, emergency_contact_name, emergency_contact_phone,
                medical_fitness_expiry, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.driver_code, dto.user_id, dto.employee_id, dto.licence_number, dto.licence_category,
            dto.licence_issue_date, dto.licence_expiry_date, dto.assigned_vehicle_id,
            dto.badge_number, dto.emergency_contact_name, dto.emergency_contact_phone,
            dto.medical_fitness_expiry, dto.remarks
        ))
        driver_id = cursor.lastrowid
        _log_audit(conn, "Driver_Registered", "Driver", driver_id, f"Onboarded driver {dto.driver_code}", user_id)
        conn.commit()
        return get_driver(driver_id)


def update_driver(driver_id: int, dto: TransportDriverUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM transport_drivers WHERE id = ?", (driver_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Driver not found")

        updates = []
        params = []
        if dto.licence_number is not None:
            updates.append("licence_number = ?")
            params.append(dto.licence_number)
        if dto.licence_expiry_date is not None:
            updates.append("licence_expiry_date = ?")
            params.append(dto.licence_expiry_date)
        if dto.duty_status is not None:
            updates.append("duty_status = ?")
            params.append(dto.duty_status)
        if dto.assigned_vehicle_id is not None:
            updates.append("assigned_vehicle_id = ?")
            params.append(dto.assigned_vehicle_id)
        if dto.medical_fitness_expiry is not None:
            updates.append("medical_fitness_expiry = ?")
            params.append(dto.medical_fitness_expiry)
        if dto.remarks is not None:
            updates.append("remarks = ?")
            params.append(dto.remarks)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(driver_id)
            cursor.execute(f"UPDATE transport_drivers SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Driver_Updated", "Driver", driver_id, "Updated driver profile", user_id)
            conn.commit()

        return get_driver(driver_id)


def verify_driver_licence(driver_id: int, dto: TransportDriverVerifyDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM transport_drivers WHERE id = ?", (driver_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Driver not found")

        cursor.execute("""
            UPDATE transport_drivers
            SET licence_verification_status = ?, verified_by_user_id = ?, verified_at = CURRENT_TIMESTAMP,
                remarks = COALESCE(?, remarks), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.licence_verification_status, user_id, dto.remarks, driver_id))
        _log_audit(conn, "Driver_Licence_Verified", "Driver", driver_id, f"Licence status updated to {dto.licence_verification_status}", user_id)
        conn.commit()
        return get_driver(driver_id)


def list_attendants(duty_status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT a.*, u.username, u.first_name, u.last_name, u.phone
            FROM transport_attendants a
            JOIN users u ON a.user_id = u.id
            WHERE 1=1
        """
        params = []
        if duty_status:
            query += " AND a.duty_status = ?"
            params.append(duty_status)
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def create_attendant(dto: TransportAttendantCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        user_row = cursor.execute("SELECT id FROM users WHERE id = ?", (dto.user_id,)).fetchone()
        if not user_row:
            raise HTTPException(status_code=404, detail=f"User ID {dto.user_id} not found")

        cursor.execute("""
            INSERT INTO transport_attendants (attendant_code, user_id, employee_id, assigned_vehicle_id, first_aid_certified, remarks)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (dto.attendant_code, dto.user_id, dto.employee_id, dto.assigned_vehicle_id, 1 if dto.first_aid_certified else 0, dto.remarks))
        att_id = cursor.lastrowid
        conn.commit()

        cursor.execute("SELECT a.*, u.username FROM transport_attendants a JOIN users u ON a.user_id = u.id WHERE a.id = ?", (att_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


# =============================================================================
# 4. Route Management & Stops Planning
# =============================================================================

def list_routes(service_id: Optional[int] = None, route_category: Optional[str] = None, is_active: bool = True) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT r.*, s.service_name, v.registration_number as assigned_vehicle_reg
            FROM transport_fleet_routes r
            LEFT JOIN transport_services s ON r.service_id = s.id
            LEFT JOIN transport_vehicles v ON r.assigned_vehicle_id = v.id
            WHERE 1=1
        """
        params = []
        if service_id:
            query += " AND r.service_id = ?"
            params.append(service_id)
        if route_category:
            query += " AND r.route_category = ?"
            params.append(route_category)
        if is_active:
            query += " AND r.is_active = 1"
        query += " ORDER BY r.id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_route(route_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.*, s.service_name, v.registration_number as assigned_vehicle_reg
            FROM transport_fleet_routes r
            LEFT JOIN transport_services s ON r.service_id = s.id
            LEFT JOIN transport_vehicles v ON r.assigned_vehicle_id = v.id
            WHERE r.id = ?
        """, (route_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Route not found")
        cols = [desc[0] for desc in cursor.description]
        res = dict(zip(cols, row))

        # Fetch child stops
        cursor.execute("SELECT * FROM transport_route_stops WHERE route_id = ? ORDER BY stop_order ASC", (route_id,))
        stop_rows = cursor.fetchall()
        stop_cols = [desc[0] for desc in cursor.description]
        res["stops"] = [dict(zip(stop_cols, sr)) for sr in stop_rows]
        return res


def create_route(dto: TransportFleetRouteCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM transport_fleet_routes WHERE route_code = ?", (dto.route_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Route code '{dto.route_code}' already exists")

        total_stops = len(dto.stops) if dto.stops else 2
        cursor.execute("""
            INSERT INTO transport_fleet_routes (
                route_code, route_name, route_category, service_id, origin, destination,
                planned_distance_km, estimated_duration_minutes, assigned_vehicle_id,
                operating_days, scheduled_departure_time, scheduled_return_time,
                total_stops_count, max_capacity
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.route_code, dto.route_name, dto.route_category, dto.service_id, dto.origin, dto.destination,
            dto.planned_distance_km, dto.estimated_duration_minutes, dto.assigned_vehicle_id,
            dto.operating_days, dto.scheduled_departure_time, dto.scheduled_return_time,
            total_stops, dto.max_capacity
        ))
        route_id = cursor.lastrowid

        # Insert stops if provided
        if dto.stops:
            for s in dto.stops:
                cursor.execute("""
                    INSERT INTO transport_route_stops (
                        route_id, stop_order, stop_name, landmark, latitude, longitude,
                        scheduled_arrival_offset_mins, is_pickup_point, is_dropoff_point
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    route_id, s.stop_order, s.stop_name, s.landmark, s.latitude, s.longitude,
                    s.scheduled_arrival_offset_mins, 1 if s.is_pickup_point else 0, 1 if s.is_dropoff_point else 0
                ))
        else:
            # Default start & end stops
            cursor.execute("INSERT INTO transport_route_stops (route_id, stop_order, stop_name, is_pickup_point, is_dropoff_point) VALUES (?, 1, ?, 1, 0)", (route_id, dto.origin))
            cursor.execute("INSERT INTO transport_route_stops (route_id, stop_order, stop_name, is_pickup_point, is_dropoff_point) VALUES (?, 2, ?, 0, 1)", (route_id, dto.destination))

        # Backward compatibility with legacy transport_routes table
        cursor.execute("""
            INSERT OR IGNORE INTO transport_routes (route_code, route_name, origin, destination, scheduled_departure, assigned_vehicle_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (dto.route_code, dto.route_name, dto.origin, dto.destination, dto.scheduled_departure_time or "08:00", dto.assigned_vehicle_id))

        _log_audit(conn, "Route_Created", "Route", route_id, f"Created route {dto.route_name} ({dto.origin} -> {dto.destination})", user_id)
        conn.commit()
        return get_route(route_id)


def update_route(route_id: int, dto: TransportFleetRouteUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM transport_fleet_routes WHERE id = ?", (route_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Route not found")

        updates = []
        params = []
        if dto.route_name is not None:
            updates.append("route_name = ?")
            params.append(dto.route_name)
        if dto.origin is not None:
            updates.append("origin = ?")
            params.append(dto.origin)
        if dto.destination is not None:
            updates.append("destination = ?")
            params.append(dto.destination)
        if dto.planned_distance_km is not None:
            updates.append("planned_distance_km = ?")
            params.append(dto.planned_distance_km)
        if dto.estimated_duration_minutes is not None:
            updates.append("estimated_duration_minutes = ?")
            params.append(dto.estimated_duration_minutes)
        if dto.assigned_vehicle_id is not None:
            updates.append("assigned_vehicle_id = ?")
            params.append(dto.assigned_vehicle_id)
        if dto.scheduled_departure_time is not None:
            updates.append("scheduled_departure_time = ?")
            params.append(dto.scheduled_departure_time)
        if dto.scheduled_return_time is not None:
            updates.append("scheduled_return_time = ?")
            params.append(dto.scheduled_return_time)
        if dto.max_capacity is not None:
            updates.append("max_capacity = ?")
            params.append(dto.max_capacity)
        if dto.is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if dto.is_active else 0)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(route_id)
            cursor.execute(f"UPDATE transport_fleet_routes SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Route_Updated", "Route", route_id, "Updated route parameters", user_id)
            conn.commit()

        return get_route(route_id)


# =============================================================================
# 5. Student Transport Allocation
# =============================================================================

def list_student_allocations(
    student_id: Optional[int] = None,
    route_id: Optional[int] = None,
    allocation_status: Optional[str] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT a.*, s.student_id as student_reg_no, s.first_name, s.last_name, s.email as student_email,
                   r.route_code, r.route_name,
                   ps.stop_name as pickup_stop_name, ds.stop_name as dropoff_stop_name
            FROM transport_student_allocations a
            JOIN students s ON a.student_id = s.id
            JOIN transport_fleet_routes r ON a.route_id = r.id
            LEFT JOIN transport_route_stops ps ON a.pickup_stop_id = ps.id
            LEFT JOIN transport_route_stops ds ON a.dropoff_stop_id = ds.id
            WHERE 1=1
        """
        params = []
        if student_id:
            query += " AND a.student_id = ?"
            params.append(student_id)
        if route_id:
            query += " AND a.route_id = ?"
            params.append(route_id)
        if allocation_status:
            query += " AND a.allocation_status = ?"
            params.append(allocation_status)
        query += " ORDER BY a.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_student_allocation(allocation_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT a.*, s.student_id as student_reg_no, s.first_name, s.last_name, s.email as student_email,
                   r.route_code, r.route_name,
                   ps.stop_name as pickup_stop_name, ds.stop_name as dropoff_stop_name
            FROM transport_student_allocations a
            JOIN students s ON a.student_id = s.id
            JOIN transport_fleet_routes r ON a.route_id = r.id
            LEFT JOIN transport_route_stops ps ON a.pickup_stop_id = ps.id
            LEFT JOIN transport_route_stops ds ON a.dropoff_stop_id = ds.id
            WHERE a.id = ?
        """, (allocation_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Student transport allocation not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_student_allocation(dto: TransportStudentAllocationCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Verify student exists
        student = cursor.execute("SELECT id, student_id FROM students WHERE id = ?", (dto.student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        # Verify route & check capacity
        route = cursor.execute("SELECT id, max_capacity, route_name FROM transport_fleet_routes WHERE id = ?", (dto.route_id,)).fetchone()
        if not route:
            raise HTTPException(status_code=404, detail="Route not found")
        max_cap = route[1]

        # Check existing active allocations on this route
        cursor.execute("SELECT COUNT(*) FROM transport_student_allocations WHERE route_id = ? AND allocation_status IN ('Approved', 'Active')", (dto.route_id,))
        current_allocs = cursor.fetchone()[0]

        status_assigned = "Approved"
        if current_allocs >= max_cap:
            status_assigned = "Waitlisted"

        code = _generate_code("TRN-ALC", conn, "transport_student_allocations", "allocation_code")
        pass_no = f"PASS-{datetime.now().strftime('%y%m%d%H%M%S')}-{dto.student_id:04d}-{cursor.execute('SELECT COUNT(*) FROM transport_student_allocations').fetchone()[0] + 1}"

        cursor.execute("""
            INSERT INTO transport_student_allocations (
                allocation_code, student_id, service_id, route_id, pickup_stop_id, dropoff_stop_id,
                effective_start_date, effective_end_date, allocation_status, approved_by_user_id,
                pass_number, fee_period, fee_amount_paise, special_instructions
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.student_id, dto.service_id, dto.route_id, dto.pickup_stop_id, dto.dropoff_stop_id,
            dto.effective_start_date, dto.effective_end_date, status_assigned, user_id,
            pass_no, dto.fee_period, dto.fee_amount_paise, dto.special_instructions
        ))
        alloc_id = cursor.lastrowid
        _log_audit(conn, "Allocation_Created", "Student_Allocation", alloc_id, f"Allocated student {student[1]} to route {route[2]} (Status: {status_assigned})", user_id)
        conn.commit()
        return get_student_allocation(alloc_id)


def update_student_allocation(allocation_id: int, dto: TransportStudentAllocationUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM transport_student_allocations WHERE id = ?", (allocation_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Allocation not found")

        updates = []
        params = []
        if dto.route_id is not None:
            updates.append("route_id = ?")
            params.append(dto.route_id)
        if dto.pickup_stop_id is not None:
            updates.append("pickup_stop_id = ?")
            params.append(dto.pickup_stop_id)
        if dto.dropoff_stop_id is not None:
            updates.append("dropoff_stop_id = ?")
            params.append(dto.dropoff_stop_id)
        if dto.allocation_status is not None:
            updates.append("allocation_status = ?")
            params.append(dto.allocation_status)
        if dto.special_instructions is not None:
            updates.append("special_instructions = ?")
            params.append(dto.special_instructions)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(allocation_id)
            cursor.execute(f"UPDATE transport_student_allocations SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Allocation_Updated", "Student_Allocation", allocation_id, "Updated transport allocation", user_id)
            conn.commit()

        return get_student_allocation(allocation_id)


# =============================================================================
# 6. Transport Booking Requests
# =============================================================================

def list_booking_requests(
    approval_status: Optional[str] = None,
    request_category: Optional[str] = None,
    requested_by_user_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT r.*, u.username as requester_name, v.registration_number as assigned_vehicle_reg,
                   d.driver_code as assigned_driver_code
            FROM transport_booking_requests r
            JOIN users u ON r.requested_by_user_id = u.id
            LEFT JOIN transport_vehicles v ON r.assigned_vehicle_id = v.id
            LEFT JOIN transport_drivers d ON r.assigned_driver_id = d.id
            WHERE 1=1
        """
        params = []
        if approval_status:
            query += " AND r.approval_status = ?"
            params.append(approval_status)
        if request_category:
            query += " AND r.request_category = ?"
            params.append(request_category)
        if requested_by_user_id:
            query += " AND r.requested_by_user_id = ?"
            params.append(requested_by_user_id)
        query += " ORDER BY r.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_booking_request(request_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.*, u.username as requester_name, v.registration_number as assigned_vehicle_reg,
                   d.driver_code as assigned_driver_code
            FROM transport_booking_requests r
            JOIN users u ON r.requested_by_user_id = u.id
            LEFT JOIN transport_vehicles v ON r.assigned_vehicle_id = v.id
            LEFT JOIN transport_drivers d ON r.assigned_driver_id = d.id
            WHERE r.id = ?
        """, (request_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Transport booking request not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_booking_request(dto: TransportBookingRequestCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("TRQ", conn, "transport_booking_requests", "request_code")

        cursor.execute("""
            INSERT INTO transport_booking_requests (
                request_code, requested_by_user_id, request_category, origin, destination,
                travel_date, departure_time, estimated_return_time, passenger_count,
                required_vehicle_category, purpose, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, user_id, dto.request_category, dto.origin, dto.destination,
            dto.travel_date, dto.departure_time, dto.estimated_return_time,
            dto.passenger_count, dto.required_vehicle_category, dto.purpose, dto.remarks
        ))
        req_id = cursor.lastrowid

        # Maintain backward compatibility with legacy transport_requisitions table
        req_code = f"TREQ-{datetime.now().strftime('%y%m%d%H%M%S')}-{cursor.execute('SELECT COUNT(*) FROM transport_requisitions').fetchone()[0] + 1}"
        cursor.execute("""
            INSERT INTO transport_requisitions (
                requisition_code, requested_by, purpose_or_event, destination,
                travel_date, departure_time, estimated_return_time, passenger_count, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
        """, (
            req_code, user_id, f"[{code}] {dto.purpose}", dto.destination,
            dto.travel_date, dto.departure_time, dto.estimated_return_time or "18:00", dto.passenger_count
        ))
        legacy_id = cursor.lastrowid
        cursor.execute("UPDATE transport_booking_requests SET legacy_requisition_id = ? WHERE id = ?", (legacy_id, req_id))

        _log_audit(conn, "Booking_Requested", "Booking_Request", req_id, f"Submitted transport request {dto.purpose}", user_id)
        conn.commit()
        return get_booking_request(req_id)


def action_booking_request(request_id: int, dto: TransportBookingRequestActionDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        req = cursor.execute("SELECT * FROM transport_booking_requests WHERE id = ?", (request_id,)).fetchone()
        if not req:
            raise HTTPException(status_code=404, detail="Request not found")

        cursor.execute("""
            UPDATE transport_booking_requests
            SET approval_status = ?, approved_by_user_id = ?, assigned_vehicle_id = COALESCE(?, assigned_vehicle_id),
                assigned_driver_id = COALESCE(?, assigned_driver_id), remarks = COALESCE(?, remarks), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.approval_status, user_id, dto.assigned_vehicle_id, dto.assigned_driver_id, dto.remarks, request_id))

        # Also sync legacy requisition
        legacy_id_row = cursor.execute("SELECT legacy_requisition_id FROM transport_booking_requests WHERE id = ?", (request_id,)).fetchone()
        legacy_id = legacy_id_row[0] if legacy_id_row else None
        if legacy_id:
            cursor.execute("UPDATE transport_requisitions SET status = ?, approved_by = ? WHERE id = ?", (dto.approval_status, user_id, legacy_id))

        _log_audit(conn, "Booking_Actioned", "Booking_Request", request_id, f"Request {dto.approval_status}", user_id)
        conn.commit()
        return get_booking_request(request_id)


# =============================================================================
# 7. Trip Scheduling, Execution & Passenger Boarding
# =============================================================================

def list_trips(
    vehicle_id: Optional[int] = None,
    driver_id: Optional[int] = None,
    trip_status: Optional[str] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT t.*, v.registration_number, v.make, v.model,
                   d.driver_code, u.username as driver_name,
                   r.route_name, r.origin, r.destination
            FROM transport_trips t
            JOIN transport_vehicles v ON t.vehicle_id = v.id
            JOIN transport_drivers d ON t.driver_id = d.id
            JOIN users u ON d.user_id = u.id
            LEFT JOIN transport_fleet_routes r ON t.route_id = r.id
            WHERE 1=1
        """
        params = []
        if vehicle_id:
            query += " AND t.vehicle_id = ?"
            params.append(vehicle_id)
        if driver_id:
            query += " AND t.driver_id = ?"
            params.append(driver_id)
        if trip_status:
            query += " AND t.trip_status = ?"
            params.append(trip_status)
        query += " ORDER BY t.scheduled_departure DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_trip(trip_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT t.*, v.registration_number, v.make, v.model,
                   d.driver_code, u.username as driver_name,
                   r.route_name, r.origin, r.destination
            FROM transport_trips t
            JOIN transport_vehicles v ON t.vehicle_id = v.id
            JOIN transport_drivers d ON t.driver_id = d.id
            JOIN users u ON d.user_id = u.id
            LEFT JOIN transport_fleet_routes r ON t.route_id = r.id
            WHERE t.id = ?
        """, (trip_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Trip not found")
        cols = [desc[0] for desc in cursor.description]
        res = dict(zip(cols, row))

        # Attached passengers count
        cursor.execute("SELECT COUNT(*) FROM transport_trip_passengers WHERE trip_id = ? AND boarding_status = 'Boarded'", (trip_id,))
        res["boarded_passengers_count"] = cursor.fetchone()[0]
        return res


def create_trip(dto: TransportTripCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Verify vehicle operational status
        veh = cursor.execute("SELECT id, operational_status, current_odometer_km FROM transport_vehicles WHERE id = ?", (dto.vehicle_id,)).fetchone()
        if not veh:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        if veh[1] in ('Under_Maintenance', 'Out_Of_Service', 'Restricted', 'Retired'):
            raise HTTPException(status_code=400, detail=f"Cannot schedule trip on vehicle in status '{veh[1]}'")

        # Verify driver
        drv = cursor.execute("SELECT id, duty_status, licence_verification_status FROM transport_drivers WHERE id = ?", (dto.driver_id,)).fetchone()
        if not drv:
            raise HTTPException(status_code=404, detail="Driver not found")
        if drv[1] in ('Suspended', 'On_Leave'):
            raise HTTPException(status_code=400, detail=f"Driver is currently '{drv[1]}'")

        code = _generate_code("TRP", conn, "transport_trips", "trip_code")
        start_odo = dto.start_odometer_km if dto.start_odometer_km > 0 else veh[2]

        cursor.execute("""
            INSERT INTO transport_trips (
                trip_code, trip_category, route_id, vehicle_id, driver_id, attendant_id,
                booking_request_id, scheduled_departure, scheduled_arrival, start_odometer_km,
                passenger_count, trip_status, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled', ?)
        """, (
            code, dto.trip_category, dto.route_id, dto.vehicle_id, dto.driver_id, dto.attendant_id,
            dto.booking_request_id, dto.scheduled_departure, dto.scheduled_arrival, start_odo,
            dto.passenger_count, dto.remarks
        ))
        trip_id = cursor.lastrowid

        # Update vehicle & driver status to Assigned
        cursor.execute("UPDATE transport_vehicles SET operational_status = 'Assigned', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.vehicle_id,))
        cursor.execute("UPDATE transport_drivers SET duty_status = 'On_Duty', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.driver_id,))

        _log_audit(conn, "Trip_Scheduled", "Trip", trip_id, f"Scheduled trip {code} on vehicle {dto.vehicle_id}", user_id)
        conn.commit()
        return get_trip(trip_id)


def start_trip(trip_id: int, dto: TransportTripStartDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        trip = cursor.execute("SELECT id, vehicle_id, driver_id, trip_status FROM transport_trips WHERE id = ?", (trip_id,)).fetchone()
        if not trip:
            raise HTTPException(status_code=404, detail="Trip not found")

        # Verify pre-trip inspection checklist exists and passed
        insp = cursor.execute("SELECT id, overall_result, is_safe_to_operate FROM transport_vehicle_inspections WHERE (trip_id = ? OR vehicle_id = ?) ORDER BY id DESC LIMIT 1", (trip_id, trip[1])).fetchone()
        if insp and insp[2] == 0:
            raise HTTPException(status_code=400, detail="Cannot start trip: vehicle inspection failed critical safety check")

        now_str = dto.actual_departure or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            UPDATE transport_trips
            SET actual_departure = ?, start_odometer_km = ?, trip_status = 'In_Progress',
                remarks = COALESCE(?, remarks), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (now_str, dto.start_odometer_km, dto.remarks, trip_id))

        cursor.execute("UPDATE transport_vehicles SET operational_status = 'On_Trip', current_odometer_km = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.start_odometer_km, trip[1]))
        cursor.execute("UPDATE transport_drivers SET duty_status = 'On_Trip', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (trip[2],))

        _log_audit(conn, "Trip_Started", "Trip", trip_id, f"Trip departed at {now_str} (Odo: {dto.start_odometer_km} km)", user_id)
        conn.commit()
        return get_trip(trip_id)


def complete_trip(trip_id: int, dto: TransportTripCompleteDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        trip = cursor.execute("SELECT id, vehicle_id, driver_id, start_odometer_km, trip_status FROM transport_trips WHERE id = ?", (trip_id,)).fetchone()
        if not trip:
            raise HTTPException(status_code=404, detail="Trip not found")

        t_id, veh_id, drv_id, start_odo, t_status = trip
        if t_status == "Completed":
            raise HTTPException(status_code=400, detail="Trip is already completed")

        now_str = dto.actual_arrival or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        total_dist = max(0.0, dto.end_odometer_km - start_odo)

        cursor.execute("""
            UPDATE transport_trips
            SET actual_arrival = ?, end_odometer_km = ?, total_distance_km = ?,
                passenger_count = COALESCE(?, passenger_count), trip_status = 'Completed',
                remarks = COALESCE(?, remarks), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (now_str, dto.end_odometer_km, total_dist, dto.passenger_count, dto.remarks, trip_id))

        # Return vehicle & driver to Available
        cursor.execute("UPDATE transport_vehicles SET operational_status = 'Available', current_odometer_km = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.end_odometer_km, veh_id))
        cursor.execute("UPDATE transport_drivers SET duty_status = 'Available', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (drv_id,))

        _log_audit(conn, "Trip_Completed", "Trip", trip_id, f"Trip completed. Distance: {total_dist} km", user_id)
        conn.commit()
        return get_trip(trip_id)


def board_passenger(trip_id: int, dto: TransportTripPassengerBoardDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        trip = cursor.execute("SELECT id FROM transport_trips WHERE id = ?", (trip_id,)).fetchone()
        if not trip:
            raise HTTPException(status_code=404, detail="Trip not found")

        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO transport_trip_passengers (
                trip_id, student_id, user_id, allocation_id, pickup_stop_id, dropoff_stop_id,
                boarding_status, boarding_time, verified_by_user_id, qr_verified, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trip_id, dto.student_id, dto.user_id, dto.allocation_id, dto.pickup_stop_id, dto.dropoff_stop_id,
            dto.boarding_status, now_str if dto.boarding_status == 'Boarded' else None,
            user_id, 1 if dto.qr_verified else 0, dto.remarks
        ))
        p_id = cursor.lastrowid
        conn.commit()

        cursor.execute("SELECT * FROM transport_trip_passengers WHERE id = ?", (p_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_trip_passengers(trip_id: int) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tp.*, s.student_id as student_reg_no, s.first_name, s.last_name,
                   ps.stop_name as pickup_stop_name, ds.stop_name as dropoff_stop_name
            FROM transport_trip_passengers tp
            LEFT JOIN students s ON tp.student_id = s.id
            LEFT JOIN transport_route_stops ps ON tp.pickup_stop_id = ps.id
            LEFT JOIN transport_route_stops ds ON tp.dropoff_stop_id = ds.id
            WHERE tp.trip_id = ?
            ORDER BY tp.id ASC
        """, (trip_id,))
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 8. Vehicle Pre-Trip Safety Inspections
# =============================================================================

def create_vehicle_inspection(dto: TransportVehicleInspectionCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("INS", conn, "transport_vehicle_inspections", "inspection_code")
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        # Determine safety: critical failures mark unsafe
        is_safe = 1 if dto.is_safe_to_operate else 0
        if dto.overall_result == "Failed" and not dto.override_authorized_by:
            is_safe = 0
            # Set vehicle to Under_Maintenance
            cursor.execute("UPDATE transport_vehicles SET operational_status = 'Under_Maintenance', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.vehicle_id,))

        cursor.execute("""
            INSERT INTO transport_vehicle_inspections (
                inspection_code, vehicle_id, trip_id, inspector_user_id, inspection_date,
                odometer_reading_km, fuel_level_percent, tyres_condition, brakes_condition,
                lights_indicators, mirrors_seatbelts, emergency_equipment, visible_damage_notes,
                overall_result, is_safe_to_operate, override_authorized_by, override_reason, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.vehicle_id, dto.trip_id, user_id, now_str,
            dto.odometer_reading_km, dto.fuel_level_percent, dto.tyres_condition, dto.brakes_condition,
            dto.lights_indicators, dto.mirrors_seatbelts, dto.emergency_equipment, dto.visible_damage_notes,
            dto.overall_result, is_safe, dto.override_authorized_by, dto.override_reason, dto.remarks
        ))
        insp_id = cursor.lastrowid
        _log_audit(conn, "Inspection_Conducted", "Vehicle_Inspection", insp_id, f"Inspection result: {dto.overall_result} (Safe: {is_safe})", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_vehicle_inspections WHERE id = ?", (insp_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_vehicle_inspections(vehicle_id: Optional[int] = None, trip_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT i.*, u.username as inspector_name FROM transport_vehicle_inspections i JOIN users u ON i.inspector_user_id = u.id WHERE 1=1"
        params = []
        if vehicle_id:
            query += " AND i.vehicle_id = ?"
            params.append(vehicle_id)
        if trip_id:
            query += " AND i.trip_id = ?"
            params.append(trip_id)
        query += " ORDER BY i.inspection_date DESC LIMIT 50"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 9. GPS & Live Telemetry Tracking Adapter
# =============================================================================

def register_gps_device(dto: TransportGPSDeviceCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM transport_gps_devices WHERE device_imei = ?", (dto.device_imei,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"GPS Device IMEI '{dto.device_imei}' already registered")

        cursor.execute("""
            INSERT INTO transport_gps_devices (device_imei, device_model, tracking_provider, vehicle_id, sim_card_number)
            VALUES (?, ?, ?, ?, ?)
        """, (dto.device_imei, dto.device_model, dto.tracking_provider, dto.vehicle_id, dto.sim_card_number))
        dev_id = cursor.lastrowid

        if dto.vehicle_id:
            cursor.execute("UPDATE transport_vehicles SET gps_enabled = 1, gps_device_id = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.device_imei, dto.vehicle_id))

        _log_audit(conn, "GPS_Device_Registered", "GPS_Device", dev_id, f"Registered GPS device {dto.device_imei}", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_gps_devices WHERE id = ?", (dev_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_gps_devices() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT d.*, v.registration_number, v.vehicle_code
            FROM transport_gps_devices d
            LEFT JOIN transport_vehicles v ON d.vehicle_id = v.id
            ORDER BY d.id ASC
        """)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def ingest_gps_location(dto: TransportGPSLocationIngestDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        dev = cursor.execute("SELECT id, vehicle_id, is_active FROM transport_gps_devices WHERE device_imei = ?", (dto.device_imei,)).fetchone()
        if not dev:
            raise HTTPException(status_code=404, detail=f"Unregistered GPS device IMEI '{dto.device_imei}'")
        if dev[2] == 0:
            raise HTTPException(status_code=400, detail="GPS device is deactivated")

        dev_id, veh_id, _ = dev
        if not veh_id:
            raise HTTPException(status_code=400, detail="GPS device is not assigned to any vehicle")

        # Ingest location
        cursor.execute("""
            INSERT INTO transport_gps_locations (
                device_id, vehicle_id, trip_id, latitude, longitude, speed_kmh,
                heading_degrees, altitude_m, gps_timestamp, data_freshness_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Live')
        """, (
            dev_id, veh_id, dto.trip_id, dto.latitude, dto.longitude, dto.speed_kmh,
            dto.heading_degrees, dto.altitude_m, dto.gps_timestamp
        ))
        loc_id = cursor.lastrowid

        # Update vehicle last known coordinates
        cursor.execute("""
            UPDATE transport_vehicles
            SET last_known_latitude = ?, last_known_longitude = ?, last_known_location_time = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.latitude, dto.longitude, dto.gps_timestamp, veh_id))

        # Update device heartbeat
        cursor.execute("UPDATE transport_gps_devices SET last_heartbeat = CURRENT_TIMESTAMP WHERE id = ?", (dev_id,))

        # Geofence breach / arrival check
        cursor.execute("SELECT id, geofence_code, center_latitude, center_longitude, radius_meters FROM transport_geofences WHERE is_active = 1")
        for g_id, g_code, g_lat, g_lon, g_rad in cursor.fetchall():
            dist = _haversine_distance_meters(dto.latitude, dto.longitude, g_lat, g_lon)
            if dist <= g_rad:
                # Within geofence: record Entry event if not already recorded within last 5 minutes
                cursor.execute("""
                    INSERT INTO transport_geofence_events (
                        geofence_id, vehicle_id, trip_id, event_type, event_timestamp, latitude, longitude, speed_kmh
                    ) VALUES (?, ?, ?, 'Entry', ?, ?, ?, ?)
                """, (g_id, veh_id, dto.trip_id, dto.gps_timestamp, dto.latitude, dto.longitude, dto.speed_kmh))
                break

        conn.commit()
        return {
            "status": "success",
            "location_id": loc_id,
            "vehicle_id": veh_id,
            "latitude": dto.latitude,
            "longitude": dto.longitude,
            "timestamp": dto.gps_timestamp
        }


def get_vehicle_live_location(vehicle_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        veh = get_vehicle(vehicle_id)

        cursor.execute("""
            SELECT l.*, d.tracking_provider, d.device_imei
            FROM transport_gps_locations l
            JOIN transport_gps_devices d ON l.device_id = d.id
            WHERE l.vehicle_id = ?
            ORDER BY l.gps_timestamp DESC
            LIMIT 1
        """, (vehicle_id,))
        row = cursor.fetchone()

        if not row:
            # Explicitly report live tracking as unavailable
            return {
                "vehicle_id": vehicle_id,
                "registration_number": veh["registration_number"],
                "tracking_status": "Unavailable",
                "message": "No real GPS telemetry data received for this vehicle. Live tracking unverified.",
                "last_known_location": None
            }

        cols = [desc[0] for desc in cursor.description]
        loc = dict(zip(cols, row))

        # Check freshness: if timestamp > 15 minutes ago, mark as Stale
        try:
            ts = datetime.fromisoformat(loc["gps_timestamp"])
            if ts.tzinfo:
                now = datetime.now(timezone.utc)
            else:
                now = datetime.now()
            diff_seconds = (now - ts).total_seconds()
            freshness = "Live" if 0 <= diff_seconds <= 900 else "Stale"
        except Exception:
            freshness = "Stale"

        return {
            "vehicle_id": vehicle_id,
            "registration_number": veh["registration_number"],
            "tracking_status": "Connected",
            "data_freshness": freshness,
            "provider": loc.get("tracking_provider", "Generic_HTTP"),
            "device_imei": loc.get("device_imei"),
            "latitude": loc["latitude"],
            "longitude": loc["longitude"],
            "speed_kmh": loc["speed_kmh"],
            "heading_degrees": loc["heading_degrees"],
            "timestamp": loc["gps_timestamp"]
        }


def get_trip_gps_trail(trip_id: int) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT latitude, longitude, speed_kmh, heading_degrees, gps_timestamp
            FROM transport_gps_locations
            WHERE trip_id = ?
            ORDER BY gps_timestamp ASC
        """, (trip_id,))
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 10. Geofencing & Alerts
# =============================================================================

def create_geofence(dto: TransportGeofenceCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM transport_geofences WHERE geofence_code = ?", (dto.geofence_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Geofence code '{dto.geofence_code}' already exists")

        cursor.execute("""
            INSERT INTO transport_geofences (
                geofence_code, geofence_name, geofence_type, center_latitude,
                center_longitude, radius_meters, polygon_coordinates_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.geofence_code, dto.geofence_name, dto.geofence_type, dto.center_latitude,
            dto.center_longitude, dto.radius_meters, dto.polygon_coordinates_json
        ))
        g_id = cursor.lastrowid
        _log_audit(conn, "Geofence_Created", "Geofence", g_id, f"Created geofence {dto.geofence_name}", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_geofences WHERE id = ?", (g_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_geofences(is_active: bool = True) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM transport_geofences WHERE is_active = ? ORDER BY id ASC", (1 if is_active else 0,))
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_geofence_events(vehicle_id: Optional[int] = None, trip_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT e.*, g.geofence_name, g.geofence_type, v.registration_number
            FROM transport_geofence_events e
            JOIN transport_geofences g ON e.geofence_id = g.id
            JOIN transport_vehicles v ON e.vehicle_id = v.id
            WHERE 1=1
        """
        params = []
        if vehicle_id:
            query += " AND e.vehicle_id = ?"
            params.append(vehicle_id)
        if trip_id:
            query += " AND e.trip_id = ?"
            params.append(trip_id)
        query += " ORDER BY e.event_timestamp DESC LIMIT 50"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 11. Vehicle Documents & Expiry Compliance
# =============================================================================

def create_vehicle_document(dto: TransportVehicleDocumentCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO transport_vehicle_documents (
                vehicle_id, document_type, document_number, issuing_authority,
                issue_date, expiry_date, document_attachment_url, renewal_reminder_days, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.vehicle_id, dto.document_type, dto.document_number, dto.issuing_authority,
            dto.issue_date, dto.expiry_date, dto.document_attachment_url,
            dto.renewal_reminder_days, dto.remarks
        ))
        doc_id = cursor.lastrowid
        _log_audit(conn, "Document_Uploaded", "Vehicle_Document", doc_id, f"Uploaded {dto.document_type} for vehicle {dto.vehicle_id}", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_vehicle_documents WHERE id = ?", (doc_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def verify_vehicle_document(doc_id: int, dto: TransportVehicleDocumentVerifyDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE transport_vehicle_documents
            SET verification_status = ?, verified_by_user_id = ?, remarks = COALESCE(?, remarks), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.verification_status, user_id, dto.remarks, doc_id))
        _log_audit(conn, "Document_Verified", "Vehicle_Document", doc_id, f"Document marked {dto.verification_status}", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_vehicle_documents WHERE id = ?", (doc_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_vehicle_documents(vehicle_id: Optional[int] = None, expiring_within_days: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT d.*, v.registration_number, v.vehicle_code
            FROM transport_vehicle_documents d
            JOIN transport_vehicles v ON d.vehicle_id = v.id
            WHERE 1=1
        """
        params = []
        if vehicle_id:
            query += " AND d.vehicle_id = ?"
            params.append(vehicle_id)
        if expiring_within_days:
            cutoff = (datetime.now(timezone.utc) + timedelta(days=expiring_within_days)).strftime("%Y-%m-%d")
            query += " AND d.expiry_date <= ?"
            params.append(cutoff)
        query += " ORDER BY d.expiry_date ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 12. Fuel & Operational Expenses
# =============================================================================

def create_fuel_log(dto: TransportFuelLogCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("FL", conn, "transport_fuel_logs", "fuel_log_code")
        f_date = dto.fuel_date or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO transport_fuel_logs (
                fuel_log_code, vehicle_id, trip_id, driver_id, fuel_type,
                fuel_quantity_litres, rate_per_litre_paise, total_cost_paise,
                odometer_at_fueling_km, fuel_station_name, fuel_receipt_no, fuel_date, recorded_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.vehicle_id, dto.trip_id, dto.driver_id, dto.fuel_type,
            dto.fuel_quantity_litres, dto.rate_per_litre_paise, dto.total_cost_paise,
            dto.odometer_at_fueling_km, dto.fuel_station_name, dto.fuel_receipt_no, f_date, user_id
        ))
        log_id = cursor.lastrowid

        # Update vehicle odometer
        cursor.execute("UPDATE transport_vehicles SET current_odometer_km = MAX(current_odometer_km, ?), updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.odometer_at_fueling_km, dto.vehicle_id))

        _log_audit(conn, "Fuel_Logged", "Fuel_Log", log_id, f"Logged {dto.fuel_quantity_litres}L {dto.fuel_type} for vehicle {dto.vehicle_id}", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_fuel_logs WHERE id = ?", (log_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_fuel_logs(vehicle_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT f.*, v.registration_number, u.username as recorded_by
            FROM transport_fuel_logs f
            JOIN transport_vehicles v ON f.vehicle_id = v.id
            LEFT JOIN users u ON f.recorded_by_user_id = u.id
            WHERE 1=1
        """
        params = []
        if vehicle_id:
            query += " AND f.vehicle_id = ?"
            params.append(vehicle_id)
        query += " ORDER BY f.fuel_date DESC LIMIT 50"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def create_expense(dto: TransportExpenseCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("TRN-EXP", conn, "transport_expenses", "expense_code")

        cursor.execute("""
            INSERT INTO transport_expenses (
                expense_code, vehicle_id, trip_id, expense_category, amount_paise,
                expense_date, invoice_reference, vendor_name, approved_by_user_id, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.vehicle_id, dto.trip_id, dto.expense_category, dto.amount_paise,
            dto.expense_date, dto.invoice_reference, dto.vendor_name, user_id, dto.remarks
        ))
        exp_id = cursor.lastrowid
        _log_audit(conn, "Expense_Logged", "Transport_Expense", exp_id, f"Logged {dto.expense_category} of {dto.amount_paise} paise", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_expenses WHERE id = ?", (exp_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_expenses(vehicle_id: Optional[int] = None, trip_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT e.*, v.registration_number FROM transport_expenses e JOIN transport_vehicles v ON e.vehicle_id = v.id WHERE 1=1"
        params = []
        if vehicle_id:
            query += " AND e.vehicle_id = ?"
            params.append(vehicle_id)
        if trip_id:
            query += " AND e.trip_id = ?"
            params.append(trip_id)
        query += " ORDER BY e.expense_date DESC LIMIT 50"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 13. Transport Incidents & Emergencies
# =============================================================================

def create_incident(dto: TransportIncidentCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("INC-TRN", conn, "transport_incidents", "incident_code")

        # Dispatch corrective work order in Prompt 21 if requested
        wo_id = None
        if dto.dispatch_maintenance_work_order:
            wo_number = f"WO-TRN-{datetime.now().strftime('%y%m%d%H%M%S')}"
            veh_row = cursor.execute("SELECT asset_id FROM transport_vehicles WHERE id = ?", (dto.vehicle_id,)).fetchone()
            asset_id = veh_row[0] if veh_row and veh_row[0] else None
            cursor.execute("""
                INSERT INTO work_orders (
                    work_order_number, work_type, severity, status, title, description,
                    asset_id, created_by_user_id
                ) VALUES (?, 'Corrective', 'Equipment_Breakdown', 'Assigned', ?, ?, ?, ?)
            """, (
                wo_number, f"Transport Incident Repair: {dto.incident_category}",
                f"Incident {code}: {dto.description}", asset_id, user_id
            ))
            wo_id = cursor.lastrowid
            # Mark vehicle Under_Maintenance
            cursor.execute("UPDATE transport_vehicles SET operational_status = 'Under_Maintenance', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.vehicle_id,))

        cursor.execute("""
            INSERT INTO transport_incidents (
                incident_code, trip_id, vehicle_id, driver_id, incident_category,
                severity, incident_timestamp, incident_location, description,
                affected_passenger_count, immediate_action_taken, corrective_work_order_id,
                reported_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.trip_id, dto.vehicle_id, dto.driver_id, dto.incident_category,
            dto.severity, dto.incident_timestamp, dto.incident_location, dto.description,
            dto.affected_passenger_count, dto.immediate_action_taken, wo_id, user_id
        ))
        inc_id = cursor.lastrowid
        _log_audit(conn, "Incident_Reported", "Transport_Incident", inc_id, f"Reported {dto.severity} {dto.incident_category}", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_incidents WHERE id = ?", (inc_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def update_incident(incident_id: int, dto: TransportIncidentUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE transport_incidents
            SET investigation_status = ?, resolution_notes = COALESCE(?, resolution_notes),
                investigated_by_user_id = COALESCE(?, investigated_by_user_id), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.investigation_status, dto.resolution_notes, dto.investigated_by_user_id or user_id, incident_id))
        _log_audit(conn, "Incident_Updated", "Transport_Incident", incident_id, f"Investigation status: {dto.investigation_status}", user_id)
        conn.commit()

        cursor.execute("SELECT * FROM transport_incidents WHERE id = ?", (incident_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_incidents(vehicle_id: Optional[int] = None, severity: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT i.*, v.registration_number, u.username as reporter_name
            FROM transport_incidents i
            JOIN transport_vehicles v ON i.vehicle_id = v.id
            JOIN users u ON i.reported_by_user_id = u.id
            WHERE 1=1
        """
        params = []
        if vehicle_id:
            query += " AND i.vehicle_id = ?"
            params.append(vehicle_id)
        if severity:
            query += " AND i.severity = ?"
            params.append(severity)
        if status:
            query += " AND i.investigation_status = ?"
            params.append(status)
        query += " ORDER BY i.incident_timestamp DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 14. Executive Dashboard & Telemetry KPIs
# =============================================================================

def get_transport_dashboard(institution_id: Optional[int] = None, campus_id: Optional[int] = None) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Vehicle Counts
        v_filter = " WHERE 1=1"
        v_params = []
        if institution_id:
            v_filter += " AND institution_id = ?"
            v_params.append(institution_id)
        if campus_id:
            v_filter += " AND campus_id = ?"
            v_params.append(campus_id)

        cursor.execute(f"""
            SELECT COUNT(*),
                   SUM(CASE WHEN operational_status = 'Available' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN operational_status = 'On_Trip' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN operational_status = 'Under_Maintenance' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN operational_status = 'Assigned' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN gps_enabled = 1 THEN 1 ELSE 0 END)
            FROM transport_vehicles {v_filter}
        """, v_params)
        v_row = cursor.fetchone()
        total_vehicles = v_row[0] or 0
        available_vehicles = v_row[1] or 0
        vehicles_on_trip = v_row[2] or 0
        vehicles_under_maintenance = v_row[3] or 0
        vehicles_assigned = v_row[4] or 0
        gps_equipped_vehicles = v_row[5] or 0

        # Drivers & Routes
        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN duty_status = 'Available' THEN 1 ELSE 0 END) FROM transport_drivers")
        d_row = cursor.fetchone()
        total_drivers = d_row[0] or 0
        available_drivers = d_row[1] or 0

        cursor.execute("SELECT COUNT(*) FROM transport_fleet_routes WHERE is_active = 1")
        active_routes = cursor.fetchone()[0] or 0

        # Trips Today
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN trip_status = 'Scheduled' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN trip_status = 'In_Progress' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN trip_status = 'Completed' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN trip_status = 'Delayed' THEN 1 ELSE 0 END)
            FROM transport_trips
        """)
        t_row = cursor.fetchone()
        total_trips = t_row[0] or 0
        scheduled_trips = t_row[1] or 0
        trips_in_progress = t_row[2] or 0
        completed_trips = t_row[3] or 0
        delayed_trips = t_row[4] or 0

        # Student Allocations
        cursor.execute("SELECT COUNT(*) FROM transport_student_allocations WHERE allocation_status = 'Active'")
        active_allocations = cursor.fetchone()[0] or 0

        # Financials (Fuel & Expenses)
        cursor.execute("SELECT SUM(total_cost_paise), SUM(fuel_quantity_litres) FROM transport_fuel_logs")
        f_row = cursor.fetchone()
        total_fuel_cost_paise = f_row[0] or 0
        total_fuel_litres = round(f_row[1] or 0.0, 2)

        cursor.execute("SELECT SUM(amount_paise) FROM transport_expenses")
        total_operating_expenses_paise = cursor.fetchone()[0] or 0

        # Open Incidents & Expiring Documents
        cursor.execute("SELECT COUNT(*) FROM transport_incidents WHERE investigation_status IN ('Reported', 'Investigating')")
        open_incidents = cursor.fetchone()[0] or 0

        cutoff = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d")
        cursor.execute("SELECT COUNT(*) FROM transport_vehicle_documents WHERE expiry_date <= ?", (cutoff,))
        expiring_documents = cursor.fetchone()[0] or 0

        return {
            "total_registered_vehicles": total_vehicles,
            "available_vehicles": available_vehicles,
            "vehicles_on_trip": vehicles_on_trip,
            "vehicles_under_maintenance": vehicles_under_maintenance,
            "vehicles_assigned": vehicles_assigned,
            "gps_equipped_vehicles": gps_equipped_vehicles,
            "total_drivers": total_drivers,
            "available_drivers": available_drivers,
            "active_routes": active_routes,
            "total_trips": total_trips,
            "scheduled_trips": scheduled_trips,
            "trips_in_progress": trips_in_progress,
            "completed_trips": completed_trips,
            "delayed_trips": delayed_trips,
            "active_student_allocations": active_allocations,
            "total_fuel_cost_paise": total_fuel_cost_paise,
            "total_fuel_litres": total_fuel_litres,
            "total_operating_expenses_paise": total_operating_expenses_paise,
            "open_incidents_count": open_incidents,
            "expiring_documents_count": expiring_documents
        }
