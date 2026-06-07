from __future__ import annotations

import math
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from app.services.legacy.data_access import jsonable, mysql_connection, mysql_rows


def _execute(cursor, sql: str, params: tuple[Any, ...] | None = None) -> None:
    cursor.execute(sql, params or ())


def _table_count(table: str) -> int:
    rows = mysql_rows(f"SELECT COUNT(*) AS count FROM `{table}`")
    return int(rows[0]["count"]) if rows else 0


def _column_exists(table: str, column: str) -> bool:
    rows = mysql_rows(
        """
        SELECT COUNT(*) AS count
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s
        """,
        (table, column),
    )
    return bool(rows and rows[0]["count"])


def _add_column_if_missing(cursor, table: str, column: str, ddl: str) -> None:
    if not _column_exists(table, column):
        _execute(cursor, f"ALTER TABLE `{table}` ADD COLUMN {ddl}")


CATALOG_ROWS: list[tuple[str, str, str, str, str, str, str]] = [
    ("制孔设备", "基坐标系", "X", "equipment_process_samples", "coord_x", "line", "设备末端基坐标 X"),
    ("制孔设备", "基坐标系", "Y", "equipment_process_samples", "coord_y", "line", "设备末端基坐标 Y"),
    ("制孔设备", "基坐标系", "Z", "equipment_process_samples", "coord_z", "line", "设备末端基坐标 Z"),
    ("制孔设备", "基坐标系", "A", "equipment_process_samples", "axis_a", "line", "姿态轴 A"),
    ("制孔设备", "基坐标系", "B", "equipment_process_samples", "axis_b", "line", "姿态轴 B"),
    ("制孔设备", "基坐标系", "C", "equipment_process_samples", "axis_c", "line", "姿态轴 C"),
    ("制孔设备", "目标位置", "目标X", "equipment_process_samples", "target_x", "line", "目标位置 X"),
    ("制孔设备", "目标位置", "目标Y", "equipment_process_samples", "target_y", "line", "目标位置 Y"),
    ("制孔设备", "目标位置", "目标Z", "equipment_process_samples", "target_z", "line", "目标位置 Z"),
    ("制孔设备", "余程", "余程X", "equipment_process_samples", "remaining_x", "line", "剩余行程 X"),
    ("制孔设备", "余程", "余程Y", "equipment_process_samples", "remaining_y", "line", "剩余行程 Y"),
    ("制孔设备", "余程", "余程Z", "equipment_process_samples", "remaining_z", "line", "剩余行程 Z"),
    ("制孔设备", "关节坐标", "地轨X1", "equipment_process_samples", "rail_x1", "line", "地轨坐标"),
    ("制孔设备", "关节坐标", "A1", "equipment_process_samples", "joint_a1", "line", "关节 A1"),
    ("制孔设备", "关节坐标", "A2", "equipment_process_samples", "joint_a2", "line", "关节 A2"),
    ("制孔设备", "关节坐标", "A3", "equipment_process_samples", "joint_a3", "line", "关节 A3"),
    ("制孔设备", "关节坐标", "A4", "equipment_process_samples", "joint_a4", "line", "关节 A4"),
    ("制孔设备", "关节坐标", "A5", "equipment_process_samples", "joint_a5", "line", "关节 A5"),
    ("制孔设备", "关节坐标", "A6", "equipment_process_samples", "joint_a6", "line", "关节 A6"),
    ("制孔设备", "主轴信息", "主轴转速", "equipment_process_samples", "spindle_speed", "line", "主轴实时转速"),
    ("制孔设备", "主轴信息", "进给速度", "equipment_process_samples", "feed_speed", "line", "实时进给速度"),
    ("制孔设备", "主轴信息", "温度", "equipment_process_samples", "temperature", "line", "主轴温度"),
    ("制孔设备", "主轴信息", "负载", "equipment_process_samples", "load_value", "line", "主轴负载"),
    ("制孔设备", "主轴信息", "电流", "equipment_process_samples", "current_value", "line", "主轴电流"),
    ("制孔设备", "主轴信息", "主轴扭矩", "equipment_process_samples", "spindle_torque", "line", "主轴扭矩"),
    ("制孔设备", "主轴信息", "切削功率", "equipment_process_samples", "cutting_power", "line", "切削功率"),
    ("制孔设备", "主轴信息", "主轴长度计", "equipment_process_samples", "spindle_length_meter", "line", "长度计读数"),
    ("制孔设备", "压脚信息", "压力设定值", "equipment_process_samples", "foot_pressure_set", "line", "压脚压力设定"),
    ("制孔设备", "压脚信息", "伸出距离", "equipment_process_samples", "foot_extend_distance", "line", "压脚伸出距离"),
    ("制孔设备", "压脚信息", "Beta", "equipment_process_samples", "beta", "line", "压脚姿态 Beta"),
    ("制孔设备", "压脚信息", "Gamma", "equipment_process_samples", "gamma", "line", "压脚姿态 Gamma"),
    ("制孔设备", "压脚信息", "Theata", "equipment_process_samples", "theata", "line", "压脚姿态 Theata"),
    ("制孔设备", "压脚信息", "1#", "equipment_process_samples", "foot_1", "line", "压脚通道 1"),
    ("制孔设备", "压脚信息", "2#", "equipment_process_samples", "foot_2", "line", "压脚通道 2"),
    ("制孔设备", "压脚信息", "3#", "equipment_process_samples", "foot_3", "line", "压脚通道 3"),
    ("制孔设备", "压脚信息", "4#", "equipment_process_samples", "foot_4", "line", "压脚通道 4"),
    ("制孔设备", "压脚信息", "当前参数ID", "equipment_process_samples", "current_param_id", "line", "当前工艺参数 ID"),
    ("加工工艺参数", "基础参数", "ID", "process_parameters", "param_id", "table", "工艺参数主键"),
    ("加工工艺参数", "基础参数", "刀具编号", "process_parameters", "tool_id", "table", "关联刀具"),
    ("加工工艺参数", "基础参数", "公称孔径", "process_parameters", "nominal_diameter", "table", "公称孔径"),
    ("加工工艺参数", "基础参数", "制孔压紧力", "process_parameters", "press_force", "table", "压紧力"),
    ("加工工艺参数", "基础参数", "锪窝转速", "process_parameters", "countersink_speed", "table", "锪窝转速"),
    ("加工工艺参数", "基础参数", "锪窝进给", "process_parameters", "countersink_feed", "table", "锪窝进给"),
    ("加工工艺参数", "基础参数", "锪窝深度", "process_parameters", "countersink_depth", "table", "锪窝深度"),
    ("加工工艺参数", "基础参数", "喷油开关", "process_parameters", "oil_enabled", "table", "喷油开关"),
    ("加工工艺参数", "基础参数", "喷油时间", "process_parameters", "oil_time", "table", "喷油时间"),
    ("加工工艺参数", "基础参数", "提前量", "process_parameters", "advance_distance", "table", "提前量"),
    ("加工工艺参数", "基础参数", "快进", "process_parameters", "fast_feed", "table", "快进"),
    ("加工工艺参数", "基础参数", "快退", "process_parameters", "fast_return", "table", "快退"),
    ("加工工艺参数", "基础参数", "慢退速度", "process_parameters", "slow_return_speed", "table", "慢退速度"),
    ("加工工艺参数", "层参数", "层主轴转速/进给/厚度/材料/钻透量/啄钻参数", "process_layer_parameters", "layer_no", "table", "第一到第四层参数"),
    ("刀具信息", "刀具属性", "刀具编号/直径/刃长/寿命/阈值", "tools", "tool_id", "table", "刀具台账"),
    ("工装信息", "工装属性", "坐标/速度/建站基准点/定位器坐标/压脚压力/吸盘压力", "fixtures", "fixture_id", "table", "工装台账"),
    ("工件信息", "孔特征", "三维数模/孔编号/孔坐标/孔法向/孔径/基准孔/原始孔/修正孔/建站孔/偏差/工艺编号", "hole", "hole_id", "table", "工件孔特征"),
]


def ensure_assembly_schema() -> None:
    with mysql_connection() as conn:
        cursor = conn.cursor()
        _execute(cursor, """
            CREATE TABLE IF NOT EXISTS data_collection_catalog (
                item_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                category VARCHAR(64) NOT NULL,
                subgroup VARCHAR(64) NOT NULL,
                item_name VARCHAR(128) NOT NULL,
                storage_table VARCHAR(64) NOT NULL,
                storage_field VARCHAR(64) NOT NULL,
                display_mode VARCHAR(32) NOT NULL,
                source_note VARCHAR(255) NULL,
                UNIQUE KEY uq_collection_item (category, subgroup, item_name, storage_table, storage_field)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        _execute(cursor, """
            CREATE TABLE IF NOT EXISTS equipment_process_samples (
                sample_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                equipment_id VARCHAR(64) NOT NULL,
                task_id VARCHAR(64) NULL,
                domain_id VARCHAR(64) NULL,
                hole_id VARCHAR(96) NULL,
                sample_time TIMESTAMP(3) NOT NULL,
                coord_x DECIMAL(12,3), coord_y DECIMAL(12,3), coord_z DECIMAL(12,3),
                axis_a DECIMAL(12,3), axis_b DECIMAL(12,3), axis_c DECIMAL(12,3),
                target_x DECIMAL(12,3), target_y DECIMAL(12,3), target_z DECIMAL(12,3),
                remaining_x DECIMAL(12,3), remaining_y DECIMAL(12,3), remaining_z DECIMAL(12,3),
                rail_x1 DECIMAL(12,3),
                joint_a1 DECIMAL(12,3), joint_a2 DECIMAL(12,3), joint_a3 DECIMAL(12,3),
                joint_a4 DECIMAL(12,3), joint_a5 DECIMAL(12,3), joint_a6 DECIMAL(12,3),
                spindle_speed DECIMAL(12,3), feed_speed DECIMAL(12,3), temperature DECIMAL(12,3),
                load_value DECIMAL(12,3), current_value DECIMAL(12,3), spindle_torque DECIMAL(12,3),
                cutting_power DECIMAL(12,3), spindle_length_meter DECIMAL(12,3),
                foot_pressure_set DECIMAL(12,3), foot_extend_distance DECIMAL(12,3),
                beta DECIMAL(12,3), gamma DECIMAL(12,3), theata DECIMAL(12,3),
                foot_1 DECIMAL(12,3), foot_2 DECIMAL(12,3), foot_3 DECIMAL(12,3), foot_4 DECIMAL(12,3),
                current_param_id VARCHAR(64),
                KEY idx_equipment_time (equipment_id, sample_time),
                KEY idx_domain_time (domain_id, sample_time),
                KEY idx_hole_time (hole_id, sample_time)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        _execute(cursor, """
            CREATE TABLE IF NOT EXISTS process_parameters (
                param_id VARCHAR(64) PRIMARY KEY,
                domain_id VARCHAR(64) NOT NULL,
                process_id VARCHAR(64) NOT NULL,
                tool_id VARCHAR(64) NOT NULL,
                nominal_diameter DECIMAL(10,3),
                press_force DECIMAL(10,3),
                countersink_speed DECIMAL(10,3),
                countersink_feed DECIMAL(10,3),
                countersink_depth DECIMAL(10,3),
                oil_enabled TINYINT NOT NULL DEFAULT 0,
                oil_time DECIMAL(10,3),
                advance_distance DECIMAL(10,3),
                fast_feed DECIMAL(10,3),
                fast_return DECIMAL(10,3),
                slow_return_speed DECIMAL(10,3),
                safe_value_layer_2 DECIMAL(10,3),
                safe_value_layer_3 DECIMAL(10,3),
                safe_value_layer_4 DECIMAL(10,3),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                KEY idx_process_param_domain (domain_id),
                KEY idx_process_param_process (process_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        _execute(cursor, """
            CREATE TABLE IF NOT EXISTS process_layer_parameters (
                layer_param_id VARCHAR(64) PRIMARY KEY,
                param_id VARCHAR(64) NOT NULL,
                layer_no INT NOT NULL,
                spindle_speed DECIMAL(10,3),
                spindle_feed DECIMAL(10,3),
                thickness DECIMAL(10,3),
                material_type VARCHAR(64),
                drill_through_amount DECIMAL(10,3),
                peck_return_speed DECIMAL(10,3),
                peck_feed_amount DECIMAL(10,3),
                peck_return_amount DECIMAL(10,3),
                UNIQUE KEY uq_layer_param (param_id, layer_no)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        _execute(cursor, """
            CREATE TABLE IF NOT EXISTS tools (
                tool_id VARCHAR(64) PRIMARY KEY,
                tool_code VARCHAR(64) NOT NULL,
                diameter DECIMAL(10,3),
                blade_length DECIMAL(10,3),
                tip_distance DECIMAL(10,3),
                spindle_length_reading DECIMAL(10,3),
                position VARCHAR(64),
                countersink_angle DECIMAL(10,3),
                life_value DECIMAL(10,3),
                length_threshold_ti DECIMAL(10,3),
                length_threshold_composite DECIMAL(10,3),
                edit_time TIMESTAMP NULL,
                operator_no VARCHAR(64)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        _execute(cursor, """
            CREATE TABLE IF NOT EXISTS fixtures (
                fixture_id VARCHAR(64) PRIMARY KEY,
                coordinate VARCHAR(255),
                speed DECIMAL(10,3),
                station_reference_points VARCHAR(255),
                locator_coordinates VARCHAR(255),
                foot_pressure DECIMAL(10,3),
                vacuum_pressure DECIMAL(10,3)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        for column, ddl in [
            ("process_id", "process_id VARCHAR(64) NULL"),
            ("nx", "nx DECIMAL(12,6) NULL"),
            ("ny", "ny DECIMAL(12,6) NULL"),
            ("nz", "nz DECIMAL(12,6) NULL"),
            ("is_reference_hole", "is_reference_hole TINYINT NOT NULL DEFAULT 0"),
            ("is_original_hole", "is_original_hole TINYINT NOT NULL DEFAULT 1"),
            ("is_corrected_hole", "is_corrected_hole TINYINT NOT NULL DEFAULT 0"),
            ("is_station_hole", "is_station_hole TINYINT NOT NULL DEFAULT 0"),
            ("start_point", "start_point VARCHAR(64) NULL"),
            ("end_point", "end_point VARCHAR(64) NULL"),
            ("offset_x", "offset_x DECIMAL(10,3) NULL"),
            ("offset_y", "offset_y DECIMAL(10,3) NULL"),
            ("offset_z", "offset_z DECIMAL(10,3) NULL"),
        ]:
            _add_column_if_missing(cursor, "hole", column, ddl)
        cursor.executemany(
            """
            INSERT IGNORE INTO data_collection_catalog
            (category, subgroup, item_name, storage_table, storage_field, display_mode, source_note)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            CATALOG_ROWS,
        )
        conn.commit()


def seed_assembly_demo_data() -> None:
    ensure_assembly_schema()
    if _table_count("equipment_process_samples") > 0:
        return
    context = mysql_rows(
        """
        SELECT td.domain_id, td.task_id, td.process_id, td.product_id,
               COALESCE(td.equipment_id, 'E-DRILL-02') AS equipment_id
        FROM task_domain td
        ORDER BY td.generated_at DESC, td.domain_id DESC
        LIMIT 1
        """
    )
    if context:
        ctx = context[0]
    else:
        ctx = {"domain_id": "DOMAIN-001", "task_id": "TASK-000000", "process_id": "PROC-DRILL", "product_id": "000000", "equipment_id": "E-DRILL-02"}
    holes = mysql_rows("SELECT hole_id FROM hole WHERE domain_id=%s ORDER BY hole_id LIMIT 3", (ctx["domain_id"],))
    hole_ids = [row["hole_id"] for row in holes] or ["HOLE-DEMO-001", "HOLE-DEMO-002", "HOLE-DEMO-003"]
    now = datetime.now().replace(microsecond=0)
    with mysql_connection() as conn:
        cursor = conn.cursor()
        _execute(cursor, """
            INSERT INTO tools
            (tool_id, tool_code, diameter, blade_length, tip_distance, spindle_length_reading, position,
             countersink_angle, life_value, length_threshold_ti, length_threshold_composite, edit_time, operator_no)
            VALUES ('TOOL-DRILL-6', 'DRILL-D6-001', 6.0, 42.5, 11.2, 128.6, 'MAG-01',
                    100.0, 86.5, 39.0, 37.0, NOW(), 'OP-001')
            ON DUPLICATE KEY UPDATE life_value=VALUES(life_value), spindle_length_reading=VALUES(spindle_length_reading)
        """)
        _execute(cursor, """
            INSERT INTO fixtures
            (fixture_id, coordinate, speed, station_reference_points, locator_coordinates, foot_pressure, vacuum_pressure)
            VALUES ('2', 'X=1200,Y=450,Z=860,A=0,B=0,C=0', 60.0, 'P0/P1/P2',
                    'L1=(120,35,8);L2=(560,35,8)', 20.0, 62.0)
            ON DUPLICATE KEY UPDATE coordinate=VALUES(coordinate), foot_pressure=VALUES(foot_pressure), vacuum_pressure=VALUES(vacuum_pressure)
        """)
        _execute(cursor, """
            INSERT INTO process_parameters
            (param_id, domain_id, process_id, tool_id, nominal_diameter, press_force, countersink_speed,
             countersink_feed, countersink_depth, oil_enabled, oil_time, advance_distance, fast_feed,
             fast_return, slow_return_speed, safe_value_layer_2, safe_value_layer_3, safe_value_layer_4)
            VALUES ('PARAM-DEMO-001', %s, %s, 'TOOL-DRILL-6', 6.0, 20.0, 1800.0,
                    220.0, 1.2, 1, 2.5, 0.8, 1200.0, 900.0, 180.0, 0.4, 0.6, 0.8)
            ON DUPLICATE KEY UPDATE domain_id=VALUES(domain_id), process_id=VALUES(process_id), press_force=VALUES(press_force)
        """, (ctx["domain_id"], ctx["process_id"]))
        layers = [
            ("LAYER-PARAM-001", 1, 2500, 600, 1.8, "AL7050", 0.18, 300, 0.35, 0.12),
            ("LAYER-PARAM-002", 2, 2300, 520, 2.2, "CFRP", 0.20, 280, 0.30, 0.15),
            ("LAYER-PARAM-003", 3, 2100, 480, 1.6, "TC4", 0.16, 260, 0.25, 0.10),
            ("LAYER-PARAM-004", 4, 1900, 420, 1.4, "AL-LAYER", 0.14, 240, 0.22, 0.08),
        ]
        cursor.executemany(
            """
            INSERT INTO process_layer_parameters
            (layer_param_id, param_id, layer_no, spindle_speed, spindle_feed, thickness, material_type,
             drill_through_amount, peck_return_speed, peck_feed_amount, peck_return_amount)
            VALUES (%s, 'PARAM-DEMO-001', %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE spindle_speed=VALUES(spindle_speed), spindle_feed=VALUES(spindle_feed),
                                    material_type=VALUES(material_type), thickness=VALUES(thickness)
            """,
            layers,
        )
        for idx, hole_id in enumerate(hole_ids):
            _execute(cursor, """
                UPDATE hole
                SET process_id=%s, nx=0.0, ny=0.0, nz=1.0,
                    is_reference_hole=%s, is_original_hole=1, is_corrected_hole=%s, is_station_hole=%s,
                    start_point=%s, end_point=%s, offset_x=%s, offset_y=%s, offset_z=%s
                WHERE hole_id=%s
            """, (ctx["process_id"], 1 if idx == 0 else 0, 1 if idx == 2 else 0, 1 if idx == 0 else 0,
                  f"SP-{idx+1:02d}", f"EP-{idx+1:02d}", Decimal("0.02") * idx, Decimal("-0.01") * idx, Decimal("0.015") * idx, hole_id))
        samples = []
        for i in range(80):
            t = now - timedelta(seconds=(79 - i) * 2)
            phase = i / 8.0
            hole_id = hole_ids[i % len(hole_ids)]
            samples.append((
                ctx["equipment_id"], ctx["task_id"], ctx["domain_id"], hole_id, t,
                1200 + i * 0.8, 450 + math.sin(phase) * 2.0, 860 + math.cos(phase) * 1.5,
                0.1 * math.sin(phase), 0.2 * math.cos(phase), 0.05 * math.sin(phase / 2),
                1260, 452, 858,
                max(0, 60 - i * 0.65), max(0, 12 - i * 0.12), max(0, 7 - i * 0.08),
                500 + i * 1.6,
                10 + math.sin(phase) * 1.2, 20 + math.cos(phase) * 0.8, 30 + math.sin(phase / 2) * 0.7,
                40 + math.cos(phase / 3) * 0.5, 50 + math.sin(phase / 4) * 0.4, 60 + math.cos(phase / 5) * 0.3,
                2450 + math.sin(phase) * 120, 580 + math.cos(phase) * 35, 42 + math.sin(phase / 2) * 3,
                65 + math.sin(phase / 2) * 8, 11 + math.cos(phase) * 1.5, 18 + math.sin(phase) * 2.2,
                1.8 + math.sin(phase) * 0.35, 128.0 + i * 0.02,
                20.0, 8.0 + math.sin(phase) * 0.25,
                0.2 + math.sin(phase) * 0.02, 0.3 + math.cos(phase) * 0.02, 0.4 + math.sin(phase / 2) * 0.02,
                19.5 + math.sin(phase) * 0.3, 20.1 + math.cos(phase) * 0.2, 19.8 + math.sin(phase / 2) * 0.25, 20.0 + math.cos(phase / 2) * 0.25,
                "PARAM-DEMO-001",
            ))
        cursor.executemany(
            """
            INSERT INTO equipment_process_samples
            (equipment_id, task_id, domain_id, hole_id, sample_time,
             coord_x, coord_y, coord_z, axis_a, axis_b, axis_c,
             target_x, target_y, target_z, remaining_x, remaining_y, remaining_z,
             rail_x1, joint_a1, joint_a2, joint_a3, joint_a4, joint_a5, joint_a6,
             spindle_speed, feed_speed, temperature, load_value, current_value, spindle_torque,
             cutting_power, spindle_length_meter, foot_pressure_set, foot_extend_distance,
             beta, gamma, theata, foot_1, foot_2, foot_3, foot_4, current_param_id)
            VALUES
            (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
             %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            samples,
        )
        conn.commit()


def append_equipment_process_samples(batch_size: int = 12) -> dict[str, Any]:
    seed_assembly_demo_data()
    context = mysql_rows(
        """
        SELECT equipment_id, task_id, domain_id, hole_id, sample_time,
               coord_x, coord_y, coord_z, rail_x1,
               spindle_speed, feed_speed, temperature, load_value, current_value,
               spindle_torque, cutting_power, foot_pressure_set, foot_extend_distance,
               foot_1, foot_2, foot_3, foot_4, current_param_id
        FROM equipment_process_samples
        ORDER BY sample_time DESC, sample_id DESC
        LIMIT 1
        """
    )[0]
    holes = mysql_rows(
        "SELECT hole_id FROM hole WHERE domain_id=%s ORDER BY hole_id LIMIT 5",
        (context["domain_id"],),
    )
    hole_ids = [row["hole_id"] for row in holes] or [context["hole_id"]]
    last_time = context["sample_time"]
    if isinstance(last_time, str):
        last_time = datetime.fromisoformat(last_time.replace("Z", ""))
    start = max(datetime.now().replace(microsecond=0), last_time.replace(microsecond=0) + timedelta(seconds=2))
    previous_count = _table_count("equipment_process_samples")
    records = []
    base = previous_count
    for i in range(batch_size):
        step = base + i + 1
        phase = step / 8.0
        sample_time = start + timedelta(seconds=i * 2)
        records.append(
            {
                "record_type": "equipment_process_sample",
                "data_form": "timeseries",
                "semantic_group": "EquipmentProcessSignal",
                "target_store": "MySQL",
                "target_table": "equipment_process_samples",
                "values": {
                    "equipment_id": context["equipment_id"],
                    "task_id": context["task_id"],
                    "domain_id": context["domain_id"],
                    "hole_id": hole_ids[step % len(hole_ids)],
                    "sample_time": sample_time,
                    "coord_x": 1200 + step * 0.8,
                    "coord_y": 450 + math.sin(phase) * 2.0,
                    "coord_z": 860 + math.cos(phase) * 1.5,
                    "axis_a": 0.1 * math.sin(phase),
                    "axis_b": 0.2 * math.cos(phase),
                    "axis_c": 0.05 * math.sin(phase / 2),
                    "target_x": 1260,
                    "target_y": 452,
                    "target_z": 858,
                    "remaining_x": max(0, 60 - (step % 100) * 0.48),
                    "remaining_y": max(0, 12 - (step % 100) * 0.08),
                    "remaining_z": max(0, 7 - (step % 100) * 0.05),
                    "rail_x1": 500 + step * 1.6,
                    "joint_a1": 10 + math.sin(phase) * 1.2,
                    "joint_a2": 20 + math.cos(phase) * 0.8,
                    "joint_a3": 30 + math.sin(phase / 2) * 0.7,
                    "joint_a4": 40 + math.cos(phase / 3) * 0.5,
                    "joint_a5": 50 + math.sin(phase / 4) * 0.4,
                    "joint_a6": 60 + math.cos(phase / 5) * 0.3,
                    "spindle_speed": 2450 + math.sin(phase) * 120,
                    "feed_speed": 580 + math.cos(phase) * 35,
                    "temperature": 42 + math.sin(phase / 2) * 3,
                    "load_value": 65 + math.sin(phase / 2) * 8,
                    "current_value": 11 + math.cos(phase) * 1.5,
                    "spindle_torque": 18 + math.sin(phase) * 2.2,
                    "cutting_power": 1.8 + math.sin(phase) * 0.35,
                    "spindle_length_meter": 128.0 + step * 0.02,
                    "foot_pressure_set": 20.0,
                    "foot_extend_distance": 8.0 + math.sin(phase) * 0.25,
                    "beta": 0.2 + math.sin(phase) * 0.02,
                    "gamma": 0.3 + math.cos(phase) * 0.02,
                    "theata": 0.4 + math.sin(phase / 2) * 0.02,
                    "foot_1": 19.5 + math.sin(phase) * 0.3,
                    "foot_2": 20.1 + math.cos(phase) * 0.2,
                    "foot_3": 19.8 + math.sin(phase / 2) * 0.25,
                    "foot_4": 20.0 + math.cos(phase / 2) * 0.25,
                    "current_param_id": context["current_param_id"],
                },
            }
        )
    routed = route_generated_records(records)
    return {"inserted": routed["inserted"], "before": previous_count, "after": previous_count + routed["inserted"], "routed": routed}


ALLOWED_ROUTING_TABLES = {"equipment_process_samples"}


def route_generated_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    inserted = 0
    route_stats: dict[str, int] = {}
    with mysql_connection() as conn:
        cursor = conn.cursor()
        for record in records:
            if record.get("target_store") != "MySQL":
                continue
            table = record.get("target_table")
            if table not in ALLOWED_ROUTING_TABLES:
                raise ValueError(f"Unsupported routing target table: {table}")
            values = record.get("values") or {}
            columns = list(values.keys())
            placeholders = ", ".join(["%s"] * len(columns))
            column_sql = ", ".join(f"`{column}`" for column in columns)
            cursor.execute(
                f"INSERT INTO `{table}` ({column_sql}) VALUES ({placeholders})",
                tuple(values[column] for column in columns),
            )
            inserted += 1
            key = f"{record.get('data_form')}->{record.get('target_store')}.{table}"
            route_stats[key] = route_stats.get(key, 0) + 1
        conn.commit()
    return {"inserted": inserted, "routes": route_stats, "record_count": len(records)}


def get_assembly_dashboard() -> dict[str, Any]:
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
        ORDER BY sample_time DESC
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
        ORDER BY sample_time ASC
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
            "process_parameters": mysql_rows("SELECT * FROM process_parameters ORDER BY created_at DESC"),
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


def _series(rows: list[dict[str, Any]], fields: list[str]) -> list[dict[str, Any]]:
    result = []
    for field in fields:
        result.append({"name": field, "data": [float(row[field]) if row.get(field) is not None else None for row in rows]})
    return result
