from __future__ import annotations

from app.db.migrations.versions.v002_pipeline_stability import _add_column, _add_index


CATALOG_ROWS = [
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


def upgrade(cursor) -> None:
    cursor.execute(
        """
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
        """
    )
    cursor.execute(
        """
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
          UNIQUE KEY uq_layer_param (param_id, layer_no),
          KEY idx_layer_param_param (param_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )
    cursor.execute(
        """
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
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS fixtures (
          fixture_id VARCHAR(64) PRIMARY KEY,
          coordinate VARCHAR(255),
          speed DECIMAL(10,3),
          station_reference_points VARCHAR(255),
          locator_coordinates VARCHAR(255),
          foot_pressure DECIMAL(10,3),
          vacuum_pressure DECIMAL(10,3)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )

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
        _add_column(cursor, "hole", column, ddl)

    for column, ddl in [
        ("axis_a", "axis_a DECIMAL(12,3) NULL"),
        ("axis_b", "axis_b DECIMAL(12,3) NULL"),
        ("axis_c", "axis_c DECIMAL(12,3) NULL"),
        ("target_x", "target_x DECIMAL(12,3) NULL"),
        ("target_y", "target_y DECIMAL(12,3) NULL"),
        ("target_z", "target_z DECIMAL(12,3) NULL"),
        ("remaining_x", "remaining_x DECIMAL(12,3) NULL"),
        ("remaining_y", "remaining_y DECIMAL(12,3) NULL"),
        ("remaining_z", "remaining_z DECIMAL(12,3) NULL"),
        ("rail_x1", "rail_x1 DECIMAL(12,3) NULL"),
        ("joint_a1", "joint_a1 DECIMAL(12,3) NULL"),
        ("joint_a2", "joint_a2 DECIMAL(12,3) NULL"),
        ("joint_a3", "joint_a3 DECIMAL(12,3) NULL"),
        ("joint_a4", "joint_a4 DECIMAL(12,3) NULL"),
        ("joint_a5", "joint_a5 DECIMAL(12,3) NULL"),
        ("joint_a6", "joint_a6 DECIMAL(12,3) NULL"),
        ("spindle_length_meter", "spindle_length_meter DECIMAL(12,3) NULL"),
        ("foot_pressure_set", "foot_pressure_set DECIMAL(12,3) NULL"),
        ("foot_extend_distance", "foot_extend_distance DECIMAL(12,3) NULL"),
        ("beta", "beta DECIMAL(12,3) NULL"),
        ("gamma", "gamma DECIMAL(12,3) NULL"),
        ("theata", "theata DECIMAL(12,3) NULL"),
        ("foot_1", "foot_1 DECIMAL(12,3) NULL"),
        ("foot_2", "foot_2 DECIMAL(12,3) NULL"),
        ("foot_3", "foot_3 DECIMAL(12,3) NULL"),
        ("foot_4", "foot_4 DECIMAL(12,3) NULL"),
    ]:
        _add_column(cursor, "equipment_process_samples", column, ddl)

    _add_index(cursor, "equipment_process_samples", "idx_hole_time", "KEY idx_hole_time (hole_id, sample_time)")
    cursor.executemany(
        """
        INSERT IGNORE INTO data_collection_catalog
        (category, subgroup, item_name, storage_table, storage_field, display_mode, source_note)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        CATALOG_ROWS,
    )
