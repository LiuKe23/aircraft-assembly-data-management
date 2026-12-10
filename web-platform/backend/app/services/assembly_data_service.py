from __future__ import annotations

from typing import Any

from app.services.legacy.data_access import jsonable, mysql_rows


def _table_count(table: str) -> int:
    rows = mysql_rows(f"SELECT COUNT(*) AS count FROM `{table}`")
    return int(rows[0]["count"]) if rows else 0


def _series(rows: list[dict[str, Any]], fields: list[str]) -> list[dict[str, Any]]:
    return [
        {
            "name": field,
            "data": [float(row[field]) if row.get(field) is not None else None for row in rows],
        }
        for field in fields
    ]


def get_assembly_dashboard() -> dict[str, Any]:
    """Return the read-only assembly data view.

    The tables used here are created by migration 009. This service deliberately
    does not create tables, seed demo rows, or append process samples.
    """
    coverage = mysql_rows(
        """
        SELECT category, subgroup, display_mode, COUNT(*) AS item_count,
               GROUP_CONCAT(item_name ORDER BY item_id SEPARATOR '、') AS items,
               MIN(storage_table) AS storage_table
        FROM data_collection_catalog
        GROUP BY category, subgroup, display_mode
        ORDER BY MIN(item_id)
        """
    )
    sample_counts = {
        "catalog_items": _table_count("data_collection_catalog"),
        "process_samples": _table_count("equipment_process_samples"),
        "process_parameters": _table_count("process_parameters"),
        "layer_parameters": _table_count("process_layer_parameters"),
        "tools": _table_count("tools"),
        "fixtures": _table_count("fixtures"),
    }
    latest = mysql_rows(
        """
        SELECT *
        FROM equipment_process_samples
        ORDER BY sample_time DESC, sample_id DESC
        LIMIT 1
        """
    )
    samples = mysql_rows(
        """
        SELECT sample_time, coord_x, coord_y, coord_z, rail_x1,
               joint_a1, joint_a2, joint_a3, joint_a4, joint_a5, joint_a6,
               spindle_speed, feed_speed, temperature, load_value, current_value,
               spindle_torque, cutting_power, spindle_length_meter,
               foot_pressure_set, foot_extend_distance, beta, gamma, theata,
               foot_1, foot_2, foot_3, foot_4
        FROM equipment_process_samples
        ORDER BY sample_time ASC, sample_id ASC
        LIMIT 120
        """
    )
    return jsonable(
        {
            "summary": sample_counts,
            "latest_sample": latest[0] if latest else {},
            "coverage": coverage,
            "series": {
                "time": [row["sample_time"] for row in samples],
                "coordinate": _series(samples, ["coord_x", "coord_y", "coord_z"]),
                "joint": _series(samples, ["rail_x1", "joint_a1", "joint_a2", "joint_a3", "joint_a4", "joint_a5", "joint_a6"]),
                "spindle": _series(samples, ["spindle_speed", "feed_speed", "current_value", "spindle_torque", "cutting_power"]),
                "foot": _series(samples, ["foot_pressure_set", "foot_extend_distance", "foot_1", "foot_2", "foot_3", "foot_4"]),
            },
            "process_parameters": mysql_rows("SELECT * FROM process_parameters ORDER BY created_at DESC, param_id"),
            "layer_parameters": mysql_rows("SELECT * FROM process_layer_parameters ORDER BY param_id, layer_no"),
            "tools": mysql_rows("SELECT * FROM tools ORDER BY tool_id"),
            "fixtures": mysql_rows("SELECT * FROM fixtures ORDER BY fixture_id"),
            "holes": mysql_rows(
                """
                SELECT hole_id, domain_id, process_id, diameter_mm, x, y, z, nx, ny, nz,
                       is_reference_hole, is_original_hole, is_corrected_hole, is_station_hole,
                       start_point, end_point, offset_x, offset_y, offset_z
                FROM hole
                ORDER BY generated_at DESC, hole_id
                LIMIT 20
                """
            ),
        }
    )
