"""Enterprise Utility Management and Facility Consumption Service (Module 4.9 / Phase 24).
Provides business logic for utility categories, tariffs, electricity/water meters,
meter readings, consumption calculations, rollover detection, anomaly investigations,
water tanker deliveries, generator fuel logs, rooftop solar generation, utility bills,
cost distributions, conservation targets, and executive dashboards.
"""

import sqlite3
import json
import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.utility_dto import (
    UtilityTypeCreateDTO, UtilityTypeUpdateDTO,
    UtilityTariffCreateDTO, UtilityTariffUpdateDTO,
    UtilityMeterCreateDTO, UtilityMeterUpdateDTO, UtilityMeterReplacementDTO,
    UtilityReadingCreateDTO, UtilityReadingVerifyDTO, UtilityReadingCorrectionDTO,
    UtilityAnomalyCreateDTO, UtilityAnomalyUpdateDTO,
    UtilityWaterDeliveryCreateDTO,
    UtilityGeneratorLogCreateDTO,
    UtilitySolarLogCreateDTO,
    UtilityBillCreateDTO, UtilityBillUpdateDTO, UtilityBillPaymentDTO,
    UtilityCostAllocationCreateDTO,
    UtilityConservationTargetCreateDTO, UtilityConservationTargetUpdateDTO
)


# =============================================================================
# Helper Utilities
# =============================================================================

def _generate_code(prefix: str, conn: sqlite3.Connection, table: str, col: str = "meter_code") -> str:
    """Generates a sequential or timestamped unique business identifier."""
    cursor = conn.cursor()
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} LIKE ?", (f"{prefix}-{today_str}%",))
    count = cursor.fetchone()[0] + 1
    return f"{prefix}-{today_str}-{count:04d}"


def _log_audit(
    conn: sqlite3.Connection,
    event_type: str,
    entity_type: str,
    entity_id: int,
    action: str,
    performed_by: Optional[int],
    old_val: Optional[Any] = None,
    new_val: Optional[Any] = None,
    justification: Optional[str] = None
):
    """Appends an immutable entry to utility_audit_logs."""
    cursor = conn.cursor()
    old_str = json.dumps(old_val) if old_val is not None else None
    new_str = json.dumps(new_val) if new_val is not None else None
    cursor.execute("""
        INSERT INTO utility_audit_logs (
            event_type, entity_type, entity_id, action, performed_by_user_id,
            old_values, new_values, justification
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (event_type, entity_type, entity_id, action, performed_by, old_str, new_str, justification))


# =============================================================================
# 1. Utility Types Master
# =============================================================================

def list_utility_types(category: Optional[str] = None, active_only: bool = True) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM utility_types WHERE 1=1"
        params = []
        if active_only:
            query += " AND is_active = 1"
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_utility_type(type_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM utility_types WHERE id = ?", (type_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Utility type not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_utility_type(dto: UtilityTypeCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM utility_types WHERE utility_code = ?", (dto.utility_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Utility code '{dto.utility_code}' already exists")

        cursor.execute("""
            INSERT INTO utility_types (
                utility_code, utility_name, category, default_unit,
                billing_method, default_rate_paise, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.utility_code, dto.utility_name, dto.category, dto.default_unit,
            dto.billing_method, dto.default_rate_paise, dto.description
        ))
        type_id = cursor.lastrowid
        _log_audit(conn, "Type_Created", "Utility_Type", type_id, "Created utility type", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_utility_type(type_id)


def update_utility_type(type_id: int, dto: UtilityTypeUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM utility_types WHERE id = ?", (type_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Utility type not found")

        updates = []
        params = []
        if dto.utility_name is not None:
            updates.append("utility_name = ?")
            params.append(dto.utility_name)
        if dto.default_unit is not None:
            updates.append("default_unit = ?")
            params.append(dto.default_unit)
        if dto.billing_method is not None:
            updates.append("billing_method = ?")
            params.append(dto.billing_method)
        if dto.default_rate_paise is not None:
            updates.append("default_rate_paise = ?")
            params.append(dto.default_rate_paise)
        if dto.description is not None:
            updates.append("description = ?")
            params.append(dto.description)
        if dto.is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if dto.is_active else 0)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(type_id)
            cursor.execute(f"UPDATE utility_types SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Type_Updated", "Utility_Type", type_id, "Updated utility type", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        return get_utility_type(type_id)


# =============================================================================
# 2. Utility Tariffs
# =============================================================================

def list_tariffs(utility_type_id: Optional[int] = None, active_only: bool = True) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT ut.*, t.utility_name FROM utility_tariffs ut JOIN utility_types t ON ut.utility_type_id = t.id WHERE 1=1"
        params = []
        if active_only:
            query += " AND ut.is_active = 1"
        if utility_type_id:
            query += " AND ut.utility_type_id = ?"
            params.append(utility_type_id)
        query += " ORDER BY ut.id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_tariff(tariff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT ut.*, t.utility_name FROM utility_tariffs ut JOIN utility_types t ON ut.utility_type_id = t.id WHERE ut.id = ?", (tariff_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Utility tariff not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_tariff(dto: UtilityTariffCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM utility_tariffs WHERE tariff_code = ?", (dto.tariff_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Tariff code '{dto.tariff_code}' already exists")

        cursor.execute("""
            INSERT INTO utility_tariffs (
                tariff_code, utility_type_id, tariff_name, rate_type,
                fixed_charge_paise, unit_rate_paise, slab_config, tax_percent,
                effective_from, effective_to
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.tariff_code, dto.utility_type_id, dto.tariff_name, dto.rate_type,
            dto.fixed_charge_paise, dto.unit_rate_paise, dto.slab_config, dto.tax_percent,
            dto.effective_from, dto.effective_to
        ))
        tariff_id = cursor.lastrowid
        _log_audit(conn, "Tariff_Created", "Utility_Tariff", tariff_id, "Created utility tariff", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_tariff(tariff_id)


def update_tariff(tariff_id: int, dto: UtilityTariffUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM utility_tariffs WHERE id = ?", (tariff_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Tariff not found")

        updates = []
        params = []
        if dto.tariff_name is not None:
            updates.append("tariff_name = ?")
            params.append(dto.tariff_name)
        if dto.fixed_charge_paise is not None:
            updates.append("fixed_charge_paise = ?")
            params.append(dto.fixed_charge_paise)
        if dto.unit_rate_paise is not None:
            updates.append("unit_rate_paise = ?")
            params.append(dto.unit_rate_paise)
        if dto.slab_config is not None:
            updates.append("slab_config = ?")
            params.append(dto.slab_config)
        if dto.tax_percent is not None:
            updates.append("tax_percent = ?")
            params.append(dto.tax_percent)
        if dto.effective_to is not None:
            updates.append("effective_to = ?")
            params.append(dto.effective_to)
        if dto.is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if dto.is_active else 0)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(tariff_id)
            cursor.execute(f"UPDATE utility_tariffs SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Tariff_Updated", "Utility_Tariff", tariff_id, "Updated utility tariff", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        return get_tariff(tariff_id)


def calculate_tariff_cost(tariff_id: int, units: float) -> Dict[str, Any]:
    """Calculates fixed charges, consumption charges, taxes, and total cost in integer paise."""
    tariff = get_tariff(tariff_id)
    rate_type = tariff["rate_type"]
    fixed_charge = tariff["fixed_charge_paise"]
    unit_rate = tariff["unit_rate_paise"]
    tax_percent = tariff["tax_percent"]

    consumption_cost = 0

    if rate_type == "Flat_Rate":
        consumption_cost = int(units * unit_rate)
    elif rate_type == "Slab_Based" and tariff.get("slab_config"):
        try:
            config = json.loads(tariff["slab_config"])
            if isinstance(config, list):
                slabs = config
            elif isinstance(config, dict):
                slabs = config.get("slabs", [])
            else:
                slabs = []
            remaining_units = units
            prev_tier_limit = 0.0

            for slab in slabs:
                tier_limit = slab.get("up_to")
                if tier_limit is None:
                    tier_limit = slab.get("to_unit")
                if tier_limit is None:
                    tier_limit = slab.get("max")

                tier_rate = slab.get("rate_paise")
                if tier_rate is None:
                    tier_rate = slab.get("rate", unit_rate)

                if tier_limit is None:
                    # Last open-ended slab
                    consumption_cost += int(remaining_units * tier_rate)
                    remaining_units = 0.0
                    break
                else:
                    slab_capacity = tier_limit - prev_tier_limit
                    units_in_slab = min(remaining_units, slab_capacity)
                    consumption_cost += int(units_in_slab * tier_rate)
                    remaining_units -= units_in_slab
                    prev_tier_limit = tier_limit

                if remaining_units <= 0:
                    break
        except Exception:
            consumption_cost = int(units * unit_rate)
    else:
        consumption_cost = int(units * unit_rate)

    subtotal = fixed_charge + consumption_cost
    tax_amount = int(subtotal * (tax_percent / 100.0))
    total_amount = subtotal + tax_amount

    return {
        "tariff_id": tariff_id,
        "tariff_name": tariff["tariff_name"],
        "rate_type": rate_type,
        "units": units,
        "fixed_charges_paise": fixed_charge,
        "fixed_charge_paise": fixed_charge,
        "consumption_charges_paise": consumption_cost,
        "base_cost_paise": consumption_cost,
        "tax_paise": tax_amount,
        "total_amount_paise": total_amount,
        "total_cost_paise": total_amount
    }


# =============================================================================
# 3. Utility Meters Master & Replacements
# =============================================================================

def list_meters(
    utility_type_id: Optional[int] = None,
    hostel_id: Optional[int] = None,
    building_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT m.*, ut.utility_name, ut.category, h.name as hostel_name, b.name as building_name FROM utility_meters m JOIN utility_types ut ON m.utility_type_id = ut.id LEFT JOIN hostels h ON m.hostel_id = h.id LEFT JOIN buildings b ON m.building_id = b.id WHERE 1=1"
        count_query = "SELECT COUNT(*) FROM utility_meters WHERE 1=1"
        params = []

        if utility_type_id:
            query += " AND m.utility_type_id = ?"
            count_query += " AND utility_type_id = ?"
            params.append(utility_type_id)
        if hostel_id:
            query += " AND m.hostel_id = ?"
            count_query += " AND hostel_id = ?"
            params.append(hostel_id)
        if building_id:
            query += " AND m.building_id = ?"
            count_query += " AND building_id = ?"
            params.append(building_id)
        if status:
            query += " AND m.status = ?"
            count_query += " AND status = ?"
            params.append(status)

        cursor.execute(count_query, params)
        total = cursor.fetchone()[0]

        query += " ORDER BY m.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "meters": [dict(zip(cols, r)) for r in rows]
        }


def get_meter(meter_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT m.*, ut.utility_name, ut.category, ut.default_unit,
                   h.name as hostel_name, b.name as building_name, r.room_number,
                   fa.name as asset_name
            FROM utility_meters m
            JOIN utility_types ut ON m.utility_type_id = ut.id
            LEFT JOIN hostels h ON m.hostel_id = h.id
            LEFT JOIN buildings b ON m.building_id = b.id
            LEFT JOIN rooms r ON m.room_id = r.id
            LEFT JOIN fixed_assets fa ON m.asset_id = fa.id
            WHERE m.id = ?
        """, (meter_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Utility meter not found")
        cols = [desc[0] for desc in cursor.description]
        meter = dict(zip(cols, row))

        # Fetch recent readings
        cursor.execute("SELECT * FROM utility_meter_readings WHERE meter_id = ? ORDER BY reading_date DESC LIMIT 5", (meter_id,))
        readings = cursor.fetchall()
        r_cols = [desc[0] for desc in cursor.description]
        meter["recent_readings"] = [dict(zip(r_cols, r)) for r in readings]

        return meter


def create_meter(dto: UtilityMeterCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM utility_meters WHERE meter_code = ?", (dto.meter_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Meter code '{dto.meter_code}' already exists")

        cursor.execute("""
            INSERT INTO utility_meters (
                meter_code, meter_serial, utility_type_id, meter_category,
                institution_id, campus_id, hostel_id, building_id, floor_id, room_id,
                facility_name, asset_id, parent_meter_id, meter_multiplier,
                initial_reading, current_reading, status, responsible_department, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?)
        """, (
            dto.meter_code, dto.meter_serial, dto.utility_type_id, dto.meter_category,
            dto.institution_id, dto.campus_id, dto.hostel_id, dto.building_id, dto.floor_id, dto.room_id,
            dto.facility_name, dto.asset_id, dto.parent_meter_id, dto.meter_multiplier,
            dto.initial_reading, dto.initial_reading, dto.responsible_department, dto.notes
        ))
        meter_id = cursor.lastrowid
        _log_audit(conn, "Meter_Registered", "Utility_Meter", meter_id, f"Registered meter {dto.meter_code}", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_meter(meter_id)


def update_meter(meter_id: int, dto: UtilityMeterUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT * FROM utility_meters WHERE id = ?", (meter_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Meter not found")

        updates = []
        params = []
        if dto.meter_serial is not None:
            updates.append("meter_serial = ?")
            params.append(dto.meter_serial)
        if dto.meter_category is not None:
            updates.append("meter_category = ?")
            params.append(dto.meter_category)
        if dto.hostel_id is not None:
            updates.append("hostel_id = ?")
            params.append(dto.hostel_id)
        if dto.building_id is not None:
            updates.append("building_id = ?")
            params.append(dto.building_id)
        if dto.floor_id is not None:
            updates.append("floor_id = ?")
            params.append(dto.floor_id)
        if dto.room_id is not None:
            updates.append("room_id = ?")
            params.append(dto.room_id)
        if dto.facility_name is not None:
            updates.append("facility_name = ?")
            params.append(dto.facility_name)
        if dto.asset_id is not None:
            updates.append("asset_id = ?")
            params.append(dto.asset_id)
        if dto.parent_meter_id is not None:
            updates.append("parent_meter_id = ?")
            params.append(dto.parent_meter_id)
        if dto.meter_multiplier is not None:
            updates.append("meter_multiplier = ?")
            params.append(dto.meter_multiplier)
        if dto.status is not None:
            updates.append("status = ?")
            params.append(dto.status)
        if dto.responsible_department is not None:
            updates.append("responsible_department = ?")
            params.append(dto.responsible_department)
        if dto.next_reading_date is not None:
            updates.append("next_reading_date = ?")
            params.append(dto.next_reading_date)
        if dto.notes is not None:
            updates.append("notes = ?")
            params.append(dto.notes)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(meter_id)
            cursor.execute(f"UPDATE utility_meters SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Meter_Updated", "Utility_Meter", meter_id, "Updated meter attributes", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        return get_meter(meter_id)


def replace_meter(old_meter_id: int, dto: UtilityMeterReplacementDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old_m = cursor.execute("SELECT id, meter_code, status FROM utility_meters WHERE id = ?", (old_meter_id,)).fetchone()
        new_m = cursor.execute("SELECT id, meter_code, status FROM utility_meters WHERE id = ?", (dto.new_meter_id,)).fetchone()
        if not old_m or not new_m:
            raise HTTPException(status_code=404, detail="Old or new meter not found")

        cursor.execute("""
            INSERT INTO utility_meter_replacements (
                old_meter_id, new_meter_id, old_meter_final_reading,
                new_meter_initial_reading, reason, replaced_by_user_id, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            old_meter_id, dto.new_meter_id, dto.old_meter_final_reading,
            dto.new_meter_initial_reading, dto.reason, user_id, dto.notes
        ))
        rep_id = cursor.lastrowid

        # Decommission old meter, activate new meter
        cursor.execute("UPDATE utility_meters SET status = 'Replaced', current_reading = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.old_meter_final_reading, old_meter_id))
        cursor.execute("UPDATE utility_meters SET status = 'Active', current_reading = ?, initial_reading = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.new_meter_initial_reading, dto.new_meter_initial_reading, dto.new_meter_id))

        _log_audit(conn, "Meter_Replaced", "Utility_Meter", old_meter_id, f"Meter {old_m[1]} replaced with {new_m[1]}", user_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM utility_meter_replacements WHERE id = ?", (rep_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


# =============================================================================
# 4. Meter Readings & Anomaly Detection
# =============================================================================

def record_meter_reading(dto: UtilityReadingCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        meter = cursor.execute("""
            SELECT m.id, m.meter_code, m.current_reading, m.meter_multiplier, m.status, ut.default_unit
            FROM utility_meters m
            JOIN utility_types ut ON m.utility_type_id = ut.id
            WHERE m.id = ?
        """, (dto.meter_id,)).fetchone()

        if not meter:
            raise HTTPException(status_code=404, detail="Meter not found")

        m_id, m_code, prev_val, multiplier, m_status, default_unit = meter
        if m_status in ('Decommissioned', 'Replaced'):
            raise HTTPException(status_code=400, detail=f"Cannot record reading on meter in status '{m_status}'")

        # Previous reading lookup
        prev_reading_row = cursor.execute("SELECT id, reading_value FROM utility_meter_readings WHERE meter_id = ? ORDER BY reading_date DESC LIMIT 1", (dto.meter_id,)).fetchone()
        prev_reading_id = prev_reading_row[0] if prev_reading_row else None
        prev_reading_value = prev_reading_row[1] if prev_reading_row else prev_val

        # Check negative consumption / unexpected drop
        consumption_raw = dto.reading_value - prev_reading_value
        is_negative = False
        if consumption_raw < 0:
            if not dto.is_rollover:
                is_negative = True
                # Reading dropped without rollover declared
                consumption_units = 0.0
            else:
                # Handle rollover (e.g. meter reached 99999 and rolled over to 00010)
                rollover_max = 100000.0  # standard 5-digit roll
                consumption_raw = (rollover_max - prev_reading_value) + dto.reading_value
                consumption_units = consumption_raw * multiplier
        else:
            consumption_units = consumption_raw * multiplier

        reading_code = _generate_code("RDG", conn, "utility_meter_readings", "reading_code")
        reading_date = dto.reading_date or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO utility_meter_readings (
                reading_code, meter_id, reading_value, reading_date,
                previous_reading_id, previous_reading_value, consumption_units,
                reading_unit, reading_method, is_rollover, recorded_by_user_id,
                verification_status, remarks, photo_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?)
        """, (
            reading_code, dto.meter_id, dto.reading_value, reading_date,
            prev_reading_id, prev_reading_value, consumption_units,
            default_unit, dto.reading_method, 1 if dto.is_rollover else 0,
            user_id, dto.remarks, dto.photo_url
        ))
        reading_id = cursor.lastrowid

        # Update meter's current reading
        cursor.execute("""
            UPDATE utility_meters
            SET current_reading = ?, last_reading_date = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.reading_value, reading_date, dto.meter_id))

        # Automated Anomaly Detection:
        # Check historical baseline
        cursor.execute("SELECT AVG(consumption_units) FROM utility_meter_readings WHERE meter_id = ? AND id != ?", (dto.meter_id, reading_id))
        avg_row = cursor.fetchone()
        historical_avg = avg_row[0] or 0.0

        if is_negative:
            _create_anomaly_internal(conn, dto.meter_id, reading_id, "Negative_Consumption", "High", prev_reading_value, dto.reading_value, -100.0, "Reading dropped below previous without rollover flag", user_id)
        elif historical_avg > 0 and consumption_units > (1.8 * historical_avg):
            dev = round(((consumption_units - historical_avg) / historical_avg) * 100, 1)
            _create_anomaly_internal(conn, dto.meter_id, reading_id, "Sudden_Spike", "High", historical_avg, consumption_units, dev, f"Consumption {consumption_units} is {dev}% above historical average {round(historical_avg, 1)}", user_id)

        _log_audit(conn, "Reading_Recorded", "Meter_Reading", reading_id, f"Recorded {consumption_units} {default_unit} on {m_code}", user_id, new_val=dto.model_dump())
        conn.commit()

        return get_reading(reading_id)


def _create_anomaly_internal(conn: sqlite3.Connection, meter_id: int, reading_id: int, a_type: str, severity: str, expected: float, actual: float, deviation: float, notes: str, user_id: int):
    cursor = conn.cursor()
    code = _generate_code("ANOM", conn, "utility_anomalies", "anomaly_code")
    cursor.execute("""
        INSERT INTO utility_anomalies (
            anomaly_code, meter_id, reading_id, anomaly_type, severity,
            expected_units, actual_units, deviation_percent, investigation_notes, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Detected')
    """, (code, meter_id, reading_id, a_type, severity, expected, actual, deviation, notes))


def list_meter_readings(meter_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT r.*, m.meter_code, u.username as recorded_by_user FROM utility_meter_readings r JOIN utility_meters m ON r.meter_id = m.id LEFT JOIN users u ON r.recorded_by_user_id = u.id WHERE 1=1"
        params = []
        if meter_id:
            query += " AND r.meter_id = ?"
            params.append(meter_id)
        query += " ORDER BY r.reading_date DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_reading(reading_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.*, m.meter_code, m.hostel_id, u.username as recorded_by_user
            FROM utility_meter_readings r
            JOIN utility_meters m ON r.meter_id = m.id
            LEFT JOIN users u ON r.recorded_by_user_id = u.id
            WHERE r.id = ?
        """, (reading_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Meter reading not found")
        cols = [desc[0] for desc in cursor.description]
        res = dict(zip(cols, row))
        res["consumption"] = res.get("consumption_units", 0.0)
        res["previous_reading"] = res.get("previous_reading_value", 0.0)
        res["cost_paise"] = int((res.get("consumption_units") or 0.0) * 600)  # estimate 6 INR/unit
        res["is_corrected"] = 1 if res.get("verification_status") == "Corrected" else 0
        return res


def verify_meter_reading(reading_id: int, dto: UtilityReadingVerifyDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM utility_meter_readings WHERE id = ?", (reading_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Reading not found")

        cursor.execute("""
            UPDATE utility_meter_readings
            SET verification_status = ?, verified_by_user_id = ?, verified_at = CURRENT_TIMESTAMP, remarks = COALESCE(?, remarks), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.verification_status, user_id, dto.remarks, reading_id))

        _log_audit(conn, "Reading_Verified", "Meter_Reading", reading_id, f"Verification status: {dto.verification_status}", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_reading(reading_id)


def correct_meter_reading(reading_id: int, dto: UtilityReadingCorrectionDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        reading = cursor.execute("SELECT meter_id, reading_value, previous_reading_value FROM utility_meter_readings WHERE id = ?", (reading_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Reading not found")

        meter_id, old_val, prev_val = row
        meter = cursor.execute("SELECT meter_multiplier FROM utility_meters WHERE id = ?", (meter_id,)).fetchone()
        multiplier = meter[0] if meter else 1.0

        new_consumption = max(0.0, (dto.corrected_value - prev_val) * multiplier)

        cursor.execute("""
            UPDATE utility_meter_readings
            SET reading_value = ?, consumption_units = ?, verification_status = 'Corrected', remarks = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.corrected_value, new_consumption, f"Corrected: {dto.reason_for_correction}", reading_id))

        # Update meter current reading if this was the latest
        cursor.execute("UPDATE utility_meters SET current_reading = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.corrected_value, meter_id))

        _log_audit(conn, "Reading_Corrected", "Meter_Reading", reading_id, f"Value corrected from {old_val} to {dto.corrected_value}: {dto.reason_for_correction}", user_id, old_val={"reading_value": old_val}, new_val=dto.model_dump())
        conn.commit()

        return get_reading(reading_id)


# =============================================================================
# 5. Anomalies & Utility Maintenance Integration
# =============================================================================

def list_anomalies(status: Optional[str] = None, meter_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT a.*, m.meter_code, h.name as hostel_name FROM utility_anomalies a JOIN utility_meters m ON a.meter_id = m.id LEFT JOIN hostels h ON m.hostel_id = h.id WHERE 1=1"
        params = []
        if status:
            query += " AND a.status = ?"
            params.append(status)
        if meter_id:
            query += " AND a.meter_id = ?"
            params.append(meter_id)
        query += " ORDER BY a.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_anomaly(anomaly_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT a.*, m.meter_code, m.hostel_id, h.name as hostel_name
            FROM utility_anomalies a
            JOIN utility_meters m ON a.meter_id = m.id
            LEFT JOIN hostels h ON m.hostel_id = h.id
            WHERE a.id = ?
        """, (anomaly_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Anomaly not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def create_anomaly(dto: UtilityAnomalyCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("ANOM", conn, "utility_anomalies", "anomaly_code")
        dev = round(((dto.actual_units - dto.expected_units) / (dto.expected_units or 1.0)) * 100, 1)

        cursor.execute("""
            INSERT INTO utility_anomalies (
                anomaly_code, meter_id, reading_id, anomaly_type, severity,
                expected_units, actual_units, deviation_percent, investigation_notes, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Detected')
        """, (
            code, dto.meter_id, dto.reading_id, dto.anomaly_type, dto.severity,
            dto.expected_units, dto.actual_units, dev, dto.investigation_notes
        ))
        anom_id = cursor.lastrowid
        _log_audit(conn, "Anomaly_Logged", "Utility_Anomaly", anom_id, f"Anomaly {code}: {dto.anomaly_type}", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_anomaly(anom_id)


def update_anomaly(anomaly_id: int, dto: UtilityAnomalyUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        anom = cursor.execute("SELECT a.meter_id, a.anomaly_code, m.meter_code, m.hostel_id FROM utility_anomalies a JOIN utility_meters m ON a.meter_id = m.id WHERE a.id = ?", (anomaly_id,)).fetchone()
        if not anom:
            raise HTTPException(status_code=404, detail="Anomaly not found")

        meter_id, anom_code, meter_code, hostel_id = anom
        wo_id = None

        if dto.dispatch_maintenance:
            # Create Prompt 21 corrective work order
            today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
            cursor.execute("SELECT COUNT(*) FROM work_orders WHERE work_order_number LIKE ?", (f"WO-{today_str}%",))
            wcount = cursor.fetchone()[0] + 1
            wo_number = f"WO-{today_str}-{wcount:04d}"

            cursor.execute("""
                INSERT INTO work_orders (
                    work_order_number, title, work_type, priority, severity,
                    description, status, hostel_id, assigned_technician_id, created_by_user_id
                ) VALUES (?, ?, 'Corrective', 'High', 'Equipment_Breakdown', ?, 'Assigned', ?, ?, ?)
            """, (
                wo_number, f"Utility Leak/Fault Investigation on {meter_code} ({anom_code})",
                dto.maintenance_description or f"Abnormal consumption anomaly dispatched for physical inspection",
                hostel_id, user_id, user_id
            ))
            wo_id = cursor.lastrowid

            # Also update meter status to Under_Maintenance
            cursor.execute("UPDATE utility_meters SET status = 'Under_Maintenance', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (meter_id,))

        resolved_clause = ", resolved_at = CURRENT_TIMESTAMP" if dto.status in ('Resolved', 'Closed', 'False_Alarm') else ""

        cursor.execute(f"""
            UPDATE utility_anomalies
            SET status = ?, assigned_user_id = COALESCE(?, assigned_user_id),
                investigation_notes = COALESCE(?, investigation_notes),
                maintenance_work_order_id = COALESCE(?, maintenance_work_order_id),
                updated_at = CURRENT_TIMESTAMP {resolved_clause}
            WHERE id = ?
        """, (dto.status, dto.assigned_user_id, dto.investigation_notes, wo_id, anomaly_id))

        _log_audit(conn, "Anomaly_Updated", "Utility_Anomaly", anomaly_id, f"Status updated to {dto.status}, work_order_id={wo_id}", user_id, new_val=dto.model_dump())
        conn.commit()

        return get_anomaly(anomaly_id)


# =============================================================================
# 6. Water Deliveries
# =============================================================================

def create_water_delivery(dto: UtilityWaterDeliveryCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("WTR", conn, "utility_water_deliveries", "delivery_code")

        cursor.execute("""
            INSERT INTO utility_water_deliveries (
                delivery_code, hostel_id, supplier_id, source_type,
                quantity_kilolitres, cost_paise, delivery_date, vehicle_number,
                delivery_challan_no, bill_reference, received_by_user_id, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?, ?, ?, ?, ?)
        """, (
            code, dto.hostel_id, dto.supplier_id, dto.source_type,
            dto.quantity_kilolitres, dto.cost_paise, dto.delivery_date,
            dto.vehicle_number, dto.delivery_challan_no, dto.bill_reference,
            user_id, dto.remarks
        ))
        deliv_id = cursor.lastrowid
        _log_audit(conn, "Water_Delivery", "Water_Delivery", deliv_id, f"Received {dto.quantity_kilolitres} kL {dto.source_type}", user_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT wd.*, h.name as hostel_name FROM utility_water_deliveries wd JOIN hostels h ON wd.hostel_id = h.id WHERE wd.id = ?", (deliv_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_water_deliveries(hostel_id: Optional[int] = None, quality_status: Optional[str] = None, source_type: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT wd.*, h.name as hostel_name FROM utility_water_deliveries wd JOIN hostels h ON wd.hostel_id = h.id WHERE 1=1"
        params = []
        if hostel_id:
            query += " AND wd.hostel_id = ?"
            params.append(hostel_id)
        if source_type:
            query += " AND wd.source_type = ?"
            params.append(source_type)
        query += " ORDER BY wd.delivery_date DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 7. Generator & Fuel Logs
# =============================================================================

def create_generator_log(dto: UtilityGeneratorLogCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("GEN", conn, "utility_generator_logs", "log_code")

        cursor.execute("""
            INSERT INTO utility_generator_logs (
                log_code, generator_asset_id, hostel_id, start_time, end_time,
                running_hours, fuel_consumed_litres, energy_generated_kwh,
                fuel_cost_paise, operator_user_id, maintenance_reference, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.generator_asset_id, dto.hostel_id, dto.start_time, dto.end_time,
            dto.running_hours, dto.fuel_consumed_litres, dto.energy_generated_kwh,
            dto.fuel_cost_paise, user_id, dto.maintenance_reference, dto.remarks
        ))
        log_id = cursor.lastrowid
        _log_audit(conn, "Generator_Logged", "Generator_Log", log_id, f"Gen log {code}: {dto.running_hours} hrs, {dto.fuel_consumed_litres} L", user_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT gl.*, fa.name as generator_name, h.name as hostel_name FROM utility_generator_logs gl JOIN fixed_assets fa ON gl.generator_asset_id = fa.id JOIN hostels h ON gl.hostel_id = h.id WHERE gl.id = ?", (log_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_generator_logs(generator_asset_id: Optional[int] = None, hostel_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT gl.*, fa.name as generator_name, h.name as hostel_name FROM utility_generator_logs gl JOIN fixed_assets fa ON gl.generator_asset_id = fa.id JOIN hostels h ON gl.hostel_id = h.id WHERE 1=1"
        params = []
        if generator_asset_id:
            query += " AND gl.generator_asset_id = ?"
            params.append(generator_asset_id)
        if hostel_id:
            query += " AND gl.hostel_id = ?"
            params.append(hostel_id)
        query += " ORDER BY gl.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 8. Solar Energy Generation
# =============================================================================

def create_solar_log(dto: UtilitySolarLogCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("SOLAR", conn, "utility_solar_generation_logs", "log_code")

        cursor.execute("""
            INSERT INTO utility_solar_generation_logs (
                log_code, solar_asset_id, hostel_id, generation_date,
                gross_generation_kwh, self_consumption_kwh, grid_export_kwh,
                grid_import_kwh, irradiance_peak_hours, remarks, recorded_by_user_id
            ) VALUES (?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.solar_asset_id, dto.hostel_id, dto.generation_date,
            dto.gross_generation_kwh, dto.self_consumption_kwh, dto.grid_export_kwh,
            dto.grid_import_kwh, dto.irradiance_peak_hours, dto.remarks, user_id
        ))
        log_id = cursor.lastrowid
        _log_audit(conn, "Solar_Logged", "Solar_Log", log_id, f"Solar log {code}: {dto.gross_generation_kwh} kWh", user_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT sl.*, fa.name as solar_plant_name, h.name as hostel_name FROM utility_solar_generation_logs sl JOIN fixed_assets fa ON sl.solar_asset_id = fa.id JOIN hostels h ON sl.hostel_id = h.id WHERE sl.id = ?", (log_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_solar_logs(solar_asset_id: Optional[int] = None, hostel_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT sl.*, fa.name as solar_plant_name, h.name as hostel_name FROM utility_solar_generation_logs sl JOIN fixed_assets fa ON sl.solar_asset_id = fa.id JOIN hostels h ON sl.hostel_id = h.id WHERE 1=1"
        params = []
        if solar_asset_id:
            query += " AND sl.solar_asset_id = ?"
            params.append(solar_asset_id)
        if hostel_id:
            query += " AND sl.hostel_id = ?"
            params.append(hostel_id)
        query += " ORDER BY sl.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 9. Utility Bills & Settlement
# =============================================================================

def create_utility_bill(dto: UtilityBillCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM utility_bills WHERE bill_number = ?", (dto.bill_number,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Bill number '{dto.bill_number}' already exists")

        cursor.execute("""
            INSERT INTO utility_bills (
                bill_number, utility_type_id, supplier_id, meter_id, hostel_id,
                billing_period_start, billing_period_end, billed_consumption, tariff_id,
                fixed_charges_paise, consumption_charges_paise, additional_charges_paise,
                taxes_paise, total_amount_paise, due_date, payment_status, verification_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', 'Pending')
        """, (
            dto.bill_number, dto.utility_type_id, dto.supplier_id, dto.meter_id, dto.hostel_id,
            dto.billing_period_start, dto.billing_period_end, dto.billed_consumption, dto.tariff_id,
            dto.fixed_charges_paise, dto.consumption_charges_paise, dto.additional_charges_paise,
            dto.taxes_paise, dto.total_amount_paise, dto.due_date
        ))
        bill_id = cursor.lastrowid
        _log_audit(conn, "Bill_Registered", "Utility_Bill", bill_id, f"Registered bill {dto.bill_number} for {dto.total_amount_paise} paise", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_utility_bill(bill_id)


def list_utility_bills(hostel_id: Optional[int] = None, payment_status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT ub.*, ut.utility_name, ut.category, h.name as hostel_name FROM utility_bills ub JOIN utility_types ut ON ub.utility_type_id = ut.id LEFT JOIN hostels h ON ub.hostel_id = h.id WHERE 1=1"
        params = []
        if hostel_id:
            query += " AND ub.hostel_id = ?"
            params.append(hostel_id)
        if payment_status:
            query += " AND ub.payment_status = ?"
            params.append(payment_status)
        query += " ORDER BY ub.due_date ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_utility_bill(bill_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ub.*, ut.utility_name, ut.category, h.name as hostel_name, m.meter_code
            FROM utility_bills ub
            JOIN utility_types ut ON ub.utility_type_id = ut.id
            LEFT JOIN hostels h ON ub.hostel_id = h.id
            LEFT JOIN utility_meters m ON ub.meter_id = m.id
            WHERE ub.id = ?
        """, (bill_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Utility bill not found")
        cols = [desc[0] for desc in cursor.description]
        bill = dict(zip(cols, row))

        # Fetch allocations if any
        cursor.execute("SELECT * FROM utility_cost_allocations WHERE bill_id = ?", (bill_id,))
        allocs = cursor.fetchall()
        a_cols = [desc[0] for desc in cursor.description]
        bill["allocations"] = [dict(zip(a_cols, a)) for a in allocs]

        return bill


def update_utility_bill(bill_id: int, dto: UtilityBillUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        bill = cursor.execute("SELECT id, bill_number FROM utility_bills WHERE id = ?", (bill_id,)).fetchone()
        if not bill:
            raise HTTPException(status_code=404, detail="Bill not found")

        updates = []
        params = []
        if dto.verification_status is not None:
            updates.append("verification_status = ?")
            params.append(dto.verification_status)
            if dto.verification_status == 'Approved':
                updates.append("approved_by_user_id = ?")
                params.append(user_id)
        if dto.payment_status is not None:
            updates.append("payment_status = ?")
            params.append(dto.payment_status)
        if dto.payment_reference is not None:
            updates.append("payment_reference = ?")
            params.append(dto.payment_reference)
        if dto.payment_date is not None:
            updates.append("payment_date = ?")
            params.append(dto.payment_date)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(bill_id)
            cursor.execute(f"UPDATE utility_bills SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Bill_Updated", "Utility_Bill", bill_id, "Updated bill status", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        return get_utility_bill(bill_id)


def record_bill_payment(bill_id: int, dto: UtilityBillPaymentDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        bill = cursor.execute("SELECT id, total_amount_paise FROM utility_bills WHERE id = ?", (bill_id,)).fetchone()
        if not bill:
            raise HTTPException(status_code=404, detail="Bill not found")

        pdate = dto.payment_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        cursor.execute("""
            UPDATE utility_bills
            SET payment_status = 'Paid',
                payment_reference = ?,
                payment_date = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.payment_reference, pdate, bill_id))

        _log_audit(conn, "Bill_Paid", "Utility_Bill", bill_id, f"Settled payment {dto.payment_reference}", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_utility_bill(bill_id)


# =============================================================================
# 10. Cost & Consumption Allocations
# =============================================================================

def create_cost_allocation(dto: UtilityCostAllocationCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        bill = cursor.execute("SELECT utility_type_id, total_amount_paise FROM utility_bills WHERE id = ?", (dto.bill_id,)).fetchone()
        if not bill:
            raise HTTPException(status_code=404, detail="Utility bill not found")

        code = _generate_code("ALLOC", conn, "utility_cost_allocations", "allocation_code")

        cursor.execute("""
            INSERT INTO utility_cost_allocations (
                allocation_code, bill_id, utility_type_id, target_entity_type,
                target_entity_id, allocation_method, allocation_basis_value,
                allocated_percentage, allocated_units, allocated_cost_paise,
                allocation_period, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, dto.bill_id, bill[0], dto.target_entity_type,
            dto.target_entity_id, dto.allocation_method, dto.allocation_basis_value,
            dto.allocated_percentage, dto.allocated_units, dto.allocated_cost_paise,
            dto.allocation_period, user_id
        ))
        alloc_id = cursor.lastrowid
        _log_audit(conn, "Cost_Allocated", "Cost_Allocation", alloc_id, f"Allocated {dto.allocated_cost_paise} paise to {dto.target_entity_type} #{dto.target_entity_id}", user_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM utility_cost_allocations WHERE id = ?", (alloc_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_cost_allocations(bill_id: Optional[int] = None, target_entity_type: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT ca.*, ub.bill_number, ut.utility_name FROM utility_cost_allocations ca JOIN utility_bills ub ON ca.bill_id = ub.id JOIN utility_types ut ON ca.utility_type_id = ut.id WHERE 1=1"
        params = []
        if bill_id:
            query += " AND ca.bill_id = ?"
            params.append(bill_id)
        if target_entity_type:
            query += " AND ca.target_entity_type = ?"
            params.append(target_entity_type)
        query += " ORDER BY ca.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 11. Conservation Targets
# =============================================================================

def create_conservation_target(dto: UtilityConservationTargetCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("TRG", conn, "utility_conservation_targets", "target_code")

        cursor.execute("""
            INSERT INTO utility_conservation_targets (
                target_code, utility_type_id, hostel_id, target_period,
                target_units, budget_limit_paise, remarks, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active')
        """, (
            code, dto.utility_type_id, dto.hostel_id, dto.target_period,
            dto.target_units, dto.budget_limit_paise, dto.remarks
        ))
        trg_id = cursor.lastrowid
        _log_audit(conn, "Target_Created", "Conservation_Target", trg_id, f"Created target {code}", user_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT ct.*, ut.utility_name, h.name as hostel_name FROM utility_conservation_targets ct JOIN utility_types ut ON ct.utility_type_id = ut.id JOIN hostels h ON ct.hostel_id = h.id WHERE ct.id = ?", (trg_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_conservation_targets(hostel_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT ct.*, ut.utility_name, h.name as hostel_name FROM utility_conservation_targets ct JOIN utility_types ut ON ct.utility_type_id = ut.id JOIN hostels h ON ct.hostel_id = h.id WHERE 1=1"
        params = []
        if hostel_id:
            query += " AND ct.hostel_id = ?"
            params.append(hostel_id)
        query += " ORDER BY ct.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def update_conservation_target(target_id: int, dto: UtilityConservationTargetUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old = cursor.execute("SELECT id FROM utility_conservation_targets WHERE id = ?", (target_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Conservation target not found")

        updates = []
        params = []
        if dto.target_units is not None:
            updates.append("target_units = ?")
            params.append(dto.target_units)
        if dto.budget_limit_paise is not None:
            updates.append("budget_limit_paise = ?")
            params.append(dto.budget_limit_paise)
        if dto.status is not None:
            updates.append("status = ?")
            params.append(dto.status)
        if dto.remarks is not None:
            updates.append("remarks = ?")
            params.append(dto.remarks)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(target_id)
            cursor.execute(f"UPDATE utility_conservation_targets SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Target_Updated", "Conservation_Target", target_id, "Updated target parameters", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        cursor.execute("SELECT ct.*, ut.utility_name, h.name as hostel_name FROM utility_conservation_targets ct JOIN utility_types ut ON ct.utility_type_id = ut.id JOIN hostels h ON ct.hostel_id = h.id WHERE ct.id = ?", (target_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


# =============================================================================
# 12. Executive Dashboard & Operational KPIs
# =============================================================================

def get_utility_dashboard(hostel_id: Optional[int] = None) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Meter Counts
        m_filter = " WHERE hostel_id = ?" if hostel_id else ""
        m_params = [hostel_id] if hostel_id else []
        cursor.execute(f"SELECT COUNT(*), SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END), SUM(CASE WHEN status IN ('Faulty', 'Under_Maintenance') THEN 1 ELSE 0 END) FROM utility_meters {m_filter}", m_params)
        m_row = cursor.fetchone()
        total_meters = m_row[0] or 0
        active_meters = m_row[1] or 0
        faulty_meters = m_row[2] or 0

        # Electricity & Water Consumption from readings
        e_filter = " JOIN utility_meters m ON r.meter_id = m.id JOIN utility_types ut ON m.utility_type_id = ut.id WHERE ut.category = 'Electricity'"
        if hostel_id:
            e_filter += " AND m.hostel_id = ?"
        cursor.execute(f"SELECT SUM(r.consumption_units) FROM utility_meter_readings r {e_filter}", m_params)
        total_electricity_kwh = round(cursor.fetchone()[0] or 0.0, 2)

        w_filter = " JOIN utility_meters m ON r.meter_id = m.id JOIN utility_types ut ON m.utility_type_id = ut.id WHERE ut.category = 'Water'"
        if hostel_id:
            w_filter += " AND m.hostel_id = ?"
        cursor.execute(f"SELECT SUM(r.consumption_units) FROM utility_meter_readings r {w_filter}", m_params)
        total_water_kl = round(cursor.fetchone()[0] or 0.0, 2)

        # Generator fuel & solar generation
        g_filter = " WHERE hostel_id = ?" if hostel_id else ""
        cursor.execute(f"SELECT SUM(fuel_consumed_litres), SUM(energy_generated_kwh) FROM utility_generator_logs {g_filter}", m_params)
        g_row = cursor.fetchone()
        gen_fuel_litres = round(g_row[0] or 0.0, 2)
        gen_energy_kwh = round(g_row[1] or 0.0, 2)

        s_filter = " WHERE hostel_id = ?" if hostel_id else ""
        cursor.execute(f"SELECT SUM(gross_generation_kwh), SUM(grid_export_kwh) FROM utility_solar_generation_logs {s_filter}", m_params)
        s_row = cursor.fetchone()
        solar_gen_kwh = round(s_row[0] or 0.0, 2)
        solar_export_kwh = round(s_row[1] or 0.0, 2)

        # Financials
        b_filter = " WHERE hostel_id = ?" if hostel_id else ""
        cursor.execute(f"SELECT SUM(total_amount_paise), SUM(CASE WHEN payment_status = 'Pending' THEN total_amount_paise ELSE 0 END), SUM(CASE WHEN payment_status = 'Paid' THEN total_amount_paise ELSE 0 END) FROM utility_bills {b_filter}", m_params)
        b_row = cursor.fetchone()
        total_bill_amount_paise = b_row[0] or 0
        pending_bill_paise = b_row[1] or 0
        paid_bill_paise = b_row[2] or 0

        # Anomalies
        a_filter = " JOIN utility_meters m ON a.meter_id = m.id WHERE a.status IN ('Detected', 'Investigating')"
        if hostel_id:
            a_filter += " AND m.hostel_id = ?"
        cursor.execute(f"SELECT COUNT(*) FROM utility_anomalies a {a_filter}", m_params)
        active_anomalies = cursor.fetchone()[0]

        # Monthly electricity consumption trend (last 6 months)
        cursor.execute("""
            SELECT strftime('%Y-%m', r.reading_date) as month, SUM(r.consumption_units)
            FROM utility_meter_readings r
            JOIN utility_meters m ON r.meter_id = m.id
            JOIN utility_types ut ON m.utility_type_id = ut.id
            WHERE ut.category = 'Electricity'
            GROUP BY month
            ORDER BY month DESC
            LIMIT 6
        """)
        monthly_trend = dict(cursor.fetchall())

        return {
            "total_meters": total_meters,
            "active_meters": active_meters,
            "total_active_meters": active_meters,
            "faulty_meters": faulty_meters,
            "total_electricity_kwh": total_electricity_kwh,
            "total_water_kl": total_water_kl,
            "total_water_delivered_kl": total_water_kl,
            "generator_fuel_consumed_litres": gen_fuel_litres,
            "generator_energy_kwh": gen_energy_kwh,
            "solar_generated_kwh": solar_gen_kwh,
            "total_solar_generated_kwh": solar_gen_kwh,
            "solar_exported_kwh": solar_export_kwh,
            "total_utility_bills_paise": total_bill_amount_paise,
            "total_billed_paise": total_bill_amount_paise,
            "pending_utility_bills_paise": pending_bill_paise,
            "paid_utility_bills_paise": paid_bill_paise,
            "active_anomalies_count": active_anomalies,
            "open_anomalies_count": active_anomalies,
            "monthly_electricity_trend": monthly_trend
        }
