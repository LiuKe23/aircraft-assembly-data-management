from __future__ import annotations

from app.db.migrations.versions.v002_pipeline_stability import (
    _add_foreign_key,
    _add_index,
)


def upgrade(cursor) -> None:
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS process (
          process_id VARCHAR(64) PRIMARY KEY,
          process_code VARCHAR(64) NOT NULL,
          process_name VARCHAR(128) NOT NULL,
          description VARCHAR(255) NULL,
          status VARCHAR(32) NOT NULL DEFAULT 'ACTIVE',
          source VARCHAR(64) NOT NULL DEFAULT 'simulator',
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          UNIQUE KEY uq_process_code (process_code)
        ) DEFAULT CHARSET=utf8mb4
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS hole_normal_correction (
          correction_id VARCHAR(96) PRIMARY KEY,
          hole_id VARCHAR(96) NOT NULL,
          domain_id VARCHAR(64) NOT NULL,
          theory_a DECIMAL(12,6) NULL,
          theory_b DECIMAL(12,6) NULL,
          theory_c DECIMAL(12,6) NULL,
          actual_a DECIMAL(12,6) NULL,
          actual_b DECIMAL(12,6) NULL,
          actual_c DECIMAL(12,6) NULL,
          corrected_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
          KEY idx_hole_normal_hole (hole_id),
          KEY idx_hole_normal_domain (domain_id)
        ) DEFAULT CHARSET=utf8mb4
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS process_parameters (
          param_id VARCHAR(64) PRIMARY KEY,
          domain_id VARCHAR(64) NOT NULL,
          process_id VARCHAR(64) NOT NULL,
          tool_id VARCHAR(64) NOT NULL DEFAULT 'TOOL-DRILL-6',
          nominal_diameter DECIMAL(10,3) NULL,
          press_force DECIMAL(10,3) NULL,
          countersink_speed DECIMAL(10,3) NULL,
          countersink_feed DECIMAL(10,3) NULL,
          countersink_depth DECIMAL(10,3) NULL,
          oil_enabled TINYINT NOT NULL DEFAULT 0,
          oil_time DECIMAL(10,3) NULL,
          advance_distance DECIMAL(10,3) NULL,
          fast_feed DECIMAL(10,3) NULL,
          fast_return DECIMAL(10,3) NULL,
          slow_return_speed DECIMAL(10,3) NULL,
          safe_value_layer_2 DECIMAL(10,3) NULL,
          safe_value_layer_3 DECIMAL(10,3) NULL,
          safe_value_layer_4 DECIMAL(10,3) NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          KEY idx_process_parameters_domain (domain_id),
          KEY idx_process_parameters_process (process_id)
        ) DEFAULT CHARSET=utf8mb4
        """
    )

    cursor.execute(
        """
        INSERT INTO process(process_id, process_code, process_name, description, status, source)
        VALUES('PROC-DRILL', 'PROC-DRILL', 'Drilling Process',
               'Default drilling process used by the simulator', 'ACTIVE', 'simulator')
        ON DUPLICATE KEY UPDATE
          process_code=VALUES(process_code),
          process_name=COALESCE(NULLIF(process.process_name, ''), VALUES(process_name)),
          description=COALESCE(process.description, VALUES(description)),
          status=COALESCE(process.status, VALUES(status)),
          source=COALESCE(process.source, VALUES(source))
        """
    )
    cursor.execute(
        """
        INSERT INTO process(process_id, process_code, process_name, description, status, source)
        SELECT refs.process_id, refs.process_id, refs.process_id,
               'Backfilled from existing business data', 'ACTIVE', 'migration'
        FROM (
          SELECT process_id FROM task_domain WHERE process_id IS NOT NULL AND process_id <> ''
          UNION
          SELECT process_id FROM process_parameters WHERE process_id IS NOT NULL AND process_id <> ''
        ) refs
        ON DUPLICATE KEY UPDATE process_id=VALUES(process_id)
        """
    )

    _add_index(cursor, "task_domain", "idx_task_domain_process", "KEY idx_task_domain_process (process_id)")
    _add_index(
        cursor,
        "process_parameters",
        "idx_process_parameters_process",
        "KEY idx_process_parameters_process (process_id)",
    )
    _add_foreign_key(
        cursor,
        "task_domain",
        "fk_task_domain_process",
        "FOREIGN KEY (process_id) REFERENCES process(process_id) ON UPDATE CASCADE ON DELETE RESTRICT",
        """
        SELECT COUNT(*) AS n FROM task_domain d
        LEFT JOIN process p ON p.process_id=d.process_id
        WHERE p.process_id IS NULL
        """,
    )
    _add_foreign_key(
        cursor,
        "process_parameters",
        "fk_process_parameter_process",
        "FOREIGN KEY (process_id) REFERENCES process(process_id) ON UPDATE CASCADE ON DELETE RESTRICT",
        """
        SELECT COUNT(*) AS n FROM process_parameters pp
        LEFT JOIN process p ON p.process_id=pp.process_id
        WHERE p.process_id IS NULL
        """,
    )
    _add_foreign_key(
        cursor,
        "process_parameters",
        "fk_process_parameter_domain",
        "FOREIGN KEY (domain_id) REFERENCES task_domain(domain_id) ON UPDATE CASCADE ON DELETE CASCADE",
        """
        SELECT COUNT(*) AS n FROM process_parameters pp
        LEFT JOIN task_domain d ON d.domain_id=pp.domain_id
        WHERE d.domain_id IS NULL
        """,
    )
