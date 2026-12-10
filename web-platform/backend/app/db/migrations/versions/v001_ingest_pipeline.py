from __future__ import annotations


STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS ingest_batches (
      batch_id VARCHAR(96) PRIMARY KEY,
      source VARCHAR(64) NOT NULL,
      status VARCHAR(32) NOT NULL,
      accepted INT NOT NULL DEFAULT 0,
      rejected INT NOT NULL DEFAULT 0,
      mysql_written INT NOT NULL DEFAULT 0,
      minio_written INT NOT NULL DEFAULT 0,
      outbox_events INT NOT NULL DEFAULT 0,
      error_message TEXT NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS ingest_records (
      record_id VARCHAR(128) PRIMARY KEY,
      batch_id VARCHAR(96) NOT NULL,
      record_type VARCHAR(64) NOT NULL,
      entity_type VARCHAR(64) NULL,
      entity_id VARCHAR(128) NULL,
      status VARCHAR(32) NOT NULL,
      error_message TEXT NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      KEY idx_ingest_records_batch (batch_id),
      KEY idx_ingest_records_entity (entity_type, entity_id)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS product (
      product_id VARCHAR(64) PRIMARY KEY,
      product_batch VARCHAR(64) NOT NULL,
      product_label VARCHAR(128) NOT NULL,
      fixture_id VARCHAR(64) NULL,
      material_profile VARCHAR(255) NULL,
      generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS task (
      taskID VARCHAR(64) PRIMARY KEY,
      taskCode VARCHAR(128) NULL,
      productID VARCHAR(64) NULL,
      planStart DATE NULL,
      planEnd DATE NULL,
      progress INT NULL,
      status VARCHAR(32) NULL,
      parentTaskID VARCHAR(64) NULL,
      taskType VARCHAR(32) NULL,
      target_id VARCHAR(64) NULL,
      updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      KEY idx_task_product (productID),
      KEY idx_task_target (target_id)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS equipment (
      equipment_id VARCHAR(64) PRIMARY KEY,
      equipment_name VARCHAR(128) NULL,
      status VARCHAR(32) NULL,
      capability VARCHAR(255) NULL,
      updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS task_domain (
      domain_id VARCHAR(64) PRIMARY KEY,
      domain_code VARCHAR(64) NOT NULL,
      domain_name VARCHAR(128) NOT NULL,
      product_id VARCHAR(64) NOT NULL,
      task_id VARCHAR(64) NOT NULL,
      process_id VARCHAR(64) NOT NULL,
      equipment_id VARCHAR(64) NULL,
      domain_seq INT NOT NULL DEFAULT 1,
      hole_count INT NOT NULL DEFAULT 0,
      generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      KEY idx_task_domain_product (product_id),
      KEY idx_task_domain_task (task_id),
      KEY idx_task_domain_process (process_id),
      KEY idx_task_domain_equipment (equipment_id)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS hole (
      hole_id VARCHAR(64) NOT NULL,
      domain_id VARCHAR(64) NOT NULL,
      diameter_mm DECIMAL(10,3) NULL,
      x DECIMAL(12,3) NULL,
      y DECIMAL(12,3) NULL,
      z DECIMAL(12,3) NULL,
      generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (domain_id, hole_id),
      KEY idx_hole_domain (domain_id)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS hole_measurement (
      measurement_id VARCHAR(96) PRIMARY KEY,
      hole_id VARCHAR(96) NOT NULL,
      domain_id VARCHAR(64) NOT NULL,
      diameter_measured DECIMAL(10,3) NULL,
      countersink_depth DECIMAL(10,3) NULL,
      quality_status VARCHAR(32) NULL,
      measured_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
      KEY idx_hole_measurement_hole (hole_id),
      KEY idx_hole_measurement_domain (domain_id)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS equipment_process_samples (
      sample_id BIGINT AUTO_INCREMENT PRIMARY KEY,
      record_id VARCHAR(128) NULL,
      equipment_id VARCHAR(64) NOT NULL,
      task_id VARCHAR(64) NULL,
      domain_id VARCHAR(64) NULL,
      hole_id VARCHAR(96) NULL,
      sample_time TIMESTAMP(3) NOT NULL,
      coord_x DECIMAL(12,3), coord_y DECIMAL(12,3), coord_z DECIMAL(12,3),
      spindle_speed DECIMAL(12,3), feed_speed DECIMAL(12,3), temperature DECIMAL(12,3),
      load_value DECIMAL(12,3), current_value DECIMAL(12,3), spindle_torque DECIMAL(12,3),
      cutting_power DECIMAL(12,3), current_param_id VARCHAR(64),
      UNIQUE KEY uq_equipment_sample_record (record_id),
      KEY idx_equipment_time (equipment_id, sample_time),
      KEY idx_domain_time (domain_id, sample_time),
      KEY idx_hole_time (hole_id, sample_time)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS minio_objects (
      object_id VARCHAR(64) PRIMARY KEY,
      bucket VARCHAR(128) NOT NULL,
      object_key VARCHAR(512) NOT NULL,
      etag VARCHAR(128) NULL,
      content_type VARCHAR(128) NULL,
      source_path VARCHAR(512) NULL,
      size_bytes BIGINT NULL,
      storage_url VARCHAR(768) NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      UNIQUE KEY uq_minio_bucket_key (bucket, object_key)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS object_bindings (
      binding_id VARCHAR(96) PRIMARY KEY,
      business_object_id VARCHAR(96) NOT NULL,
      business_object_kind VARCHAR(64) NOT NULL,
      file_object_id VARCHAR(64) NOT NULL,
      file_usage VARCHAR(64) NOT NULL,
      description VARCHAR(255) NULL,
      KEY idx_object_binding_owner (business_object_id),
      KEY idx_object_binding_kind (business_object_kind),
      KEY idx_object_binding_usage (file_usage),
      KEY idx_object_binding_owner_kind (business_object_id, business_object_kind)
    ) DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS sync_outbox (
      event_id BIGINT AUTO_INCREMENT PRIMARY KEY,
      entity_type VARCHAR(64) NOT NULL,
      entity_id VARCHAR(128) NOT NULL,
      operation VARCHAR(32) NOT NULL,
      payload_json JSON NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      synced_at TIMESTAMP NULL,
      sync_status VARCHAR(32) DEFAULT 'PENDING',
      retry_count INT DEFAULT 0,
      error_message TEXT NULL,
      KEY idx_sync_status_event (sync_status, event_id),
      KEY idx_sync_entity_created (entity_type, entity_id, created_at)
    ) DEFAULT CHARSET=utf8mb4
    """,
]


def upgrade(cursor) -> None:
    for statement in STATEMENTS:
        cursor.execute(statement)
