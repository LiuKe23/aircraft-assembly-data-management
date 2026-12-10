from __future__ import annotations


STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS assembly_objects (
      object_id VARCHAR(96) PRIMARY KEY,
      product_id VARCHAR(64) NOT NULL,
      object_code VARCHAR(128) NOT NULL,
      object_name VARCHAR(255) NOT NULL,
      object_type VARCHAR(32) NOT NULL,
      parent_object_id VARCHAR(96) NULL,
      description VARCHAR(500) NULL,
      source_system VARCHAR(64) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      updated_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_assembly_object_code (product_id, object_code),
      KEY idx_assembly_object_parent (parent_object_id),
      KEY idx_assembly_object_type (product_id, object_type),
      CONSTRAINT fk_assembly_object_product FOREIGN KEY (product_id) REFERENCES product(product_id),
      CONSTRAINT fk_assembly_object_parent FOREIGN KEY (parent_object_id) REFERENCES assembly_objects(object_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS assembly_object_relations (
      relation_id VARCHAR(96) PRIMARY KEY,
      source_object_id VARCHAR(96) NOT NULL,
      target_object_id VARCHAR(96) NOT NULL,
      relation_type VARCHAR(64) NOT NULL,
      description VARCHAR(500) NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_assembly_relation (source_object_id, target_object_id, relation_type),
      KEY idx_assembly_relation_target (target_object_id, relation_type),
      CONSTRAINT fk_assembly_relation_source FOREIGN KEY (source_object_id) REFERENCES assembly_objects(object_id),
      CONSTRAINT fk_assembly_relation_target FOREIGN KEY (target_object_id) REFERENCES assembly_objects(object_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS process_operations (
      operation_id VARCHAR(96) PRIMARY KEY,
      product_id VARCHAR(64) NOT NULL,
      operation_code VARCHAR(128) NOT NULL,
      operation_name VARCHAR(255) NOT NULL,
      operation_type VARCHAR(64) NOT NULL,
      sequence_no INT NULL,
      description VARCHAR(500) NULL,
      source_system VARCHAR(64) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      updated_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_process_operation_code (product_id, operation_code),
      KEY idx_process_operation_product (product_id, sequence_no),
      CONSTRAINT fk_process_operation_product FOREIGN KEY (product_id) REFERENCES product(product_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS operation_targets (
      target_id VARCHAR(128) PRIMARY KEY,
      operation_id VARCHAR(96) NOT NULL,
      object_id VARCHAR(96) NOT NULL,
      target_role VARCHAR(64) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_operation_target (operation_id, object_id, target_role),
      KEY idx_operation_target_object (object_id, operation_id),
      CONSTRAINT fk_operation_target_operation FOREIGN KEY (operation_id) REFERENCES process_operations(operation_id),
      CONSTRAINT fk_operation_target_object FOREIGN KEY (object_id) REFERENCES assembly_objects(object_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS operation_dependencies (
      dependency_id VARCHAR(128) PRIMARY KEY,
      predecessor_operation_id VARCHAR(96) NOT NULL,
      successor_operation_id VARCHAR(96) NOT NULL,
      dependency_type VARCHAR(64) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_operation_dependency (predecessor_operation_id, successor_operation_id, dependency_type),
      KEY idx_operation_dependency_successor (successor_operation_id),
      CONSTRAINT fk_operation_dependency_predecessor FOREIGN KEY (predecessor_operation_id) REFERENCES process_operations(operation_id),
      CONSTRAINT fk_operation_dependency_successor FOREIGN KEY (successor_operation_id) REFERENCES process_operations(operation_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS source_identities (
      identity_id BIGINT AUTO_INCREMENT PRIMARY KEY,
      entity_kind VARCHAR(64) NOT NULL,
      entity_id VARCHAR(128) NOT NULL,
      source_system VARCHAR(64) NOT NULL,
      source_record_id VARCHAR(128) NOT NULL,
      source_version VARCHAR(64) NOT NULL DEFAULT '',
      source_locator VARCHAR(768) NULL,
      batch_id VARCHAR(96) NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_source_identity (source_system, source_record_id, source_version),
      KEY idx_source_identity_entity (entity_kind, entity_id),
      KEY idx_source_identity_batch (batch_id),
      CONSTRAINT fk_source_identity_batch FOREIGN KEY (batch_id) REFERENCES ingest_batches(batch_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS engineering_assets (
      asset_id VARCHAR(96) PRIMARY KEY,
      asset_type VARCHAR(64) NOT NULL,
      asset_name VARCHAR(255) NOT NULL,
      source_system VARCHAR(64) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      KEY idx_engineering_asset_type (asset_type)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS engineering_asset_versions (
      asset_version_id VARCHAR(128) PRIMARY KEY,
      asset_id VARCHAR(96) NOT NULL,
      version_code VARCHAR(64) NOT NULL,
      file_object_id VARCHAR(64) NOT NULL,
      sha256 CHAR(64) NOT NULL,
      source_system VARCHAR(64) NOT NULL,
      source_record_id VARCHAR(128) NOT NULL,
      effective_from TIMESTAMP(3) NULL,
      effective_to TIMESTAMP(3) NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_asset_business_version (asset_id, version_code),
      UNIQUE KEY uq_asset_version_file (file_object_id),
      KEY idx_asset_version_asset (asset_id, created_at),
      CONSTRAINT fk_asset_version_asset FOREIGN KEY (asset_id) REFERENCES engineering_assets(asset_id),
      CONSTRAINT fk_asset_version_file FOREIGN KEY (file_object_id) REFERENCES minio_objects(object_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS asset_version_applicability (
      applicability_id VARCHAR(128) PRIMARY KEY,
      asset_version_id VARCHAR(128) NOT NULL,
      object_id VARCHAR(96) NOT NULL,
      scope_note VARCHAR(255) NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_asset_version_applicability (asset_version_id, object_id),
      KEY idx_asset_applicability_object (object_id, asset_version_id),
      CONSTRAINT fk_asset_applicability_version FOREIGN KEY (asset_version_id) REFERENCES engineering_asset_versions(asset_version_id),
      CONSTRAINT fk_asset_applicability_object FOREIGN KEY (object_id) REFERENCES assembly_objects(object_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS process_parameter_sets (
      parameter_set_id VARCHAR(128) PRIMARY KEY,
      parameter_code VARCHAR(128) NOT NULL,
      version_code VARCHAR(64) NOT NULL,
      values_json JSON NOT NULL,
      sha256 CHAR(64) NOT NULL,
      source_system VARCHAR(64) NOT NULL,
      source_record_id VARCHAR(128) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_parameter_business_version (parameter_code, version_code),
      KEY idx_parameter_set_code (parameter_code, created_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS operation_parameter_bindings (
      binding_id VARCHAR(128) PRIMARY KEY,
      operation_id VARCHAR(96) NOT NULL,
      parameter_set_id VARCHAR(128) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_operation_parameter_binding (operation_id, parameter_set_id),
      KEY idx_parameter_binding_set (parameter_set_id, operation_id),
      CONSTRAINT fk_parameter_binding_operation FOREIGN KEY (operation_id) REFERENCES process_operations(operation_id),
      CONSTRAINT fk_parameter_binding_set FOREIGN KEY (parameter_set_id) REFERENCES process_parameter_sets(parameter_set_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS operation_resource_bindings (
      binding_id VARCHAR(128) PRIMARY KEY,
      operation_id VARCHAR(96) NOT NULL,
      equipment_id VARCHAR(64) NOT NULL,
      requirement_json JSON NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_operation_resource (operation_id, equipment_id),
      KEY idx_resource_binding_equipment (equipment_id, operation_id),
      CONSTRAINT fk_resource_binding_operation FOREIGN KEY (operation_id) REFERENCES process_operations(operation_id),
      CONSTRAINT fk_resource_binding_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(equipment_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS resource_capabilities (
      capability_id VARCHAR(128) PRIMARY KEY,
      equipment_id VARCHAR(64) NOT NULL,
      capability_type VARCHAR(64) NOT NULL,
      version_code VARCHAR(64) NOT NULL,
      values_json JSON NOT NULL,
      source_system VARCHAR(64) NOT NULL,
      source_record_id VARCHAR(128) NOT NULL,
      valid_from TIMESTAMP(3) NULL,
      valid_to TIMESTAMP(3) NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_resource_capability (equipment_id, capability_type, version_code),
      KEY idx_resource_capability_equipment (equipment_id, capability_type),
      CONSTRAINT fk_resource_capability_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(equipment_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS resource_status_snapshots (
      snapshot_id VARCHAR(128) PRIMARY KEY,
      equipment_id VARCHAR(64) NOT NULL,
      status VARCHAR(64) NULL,
      observed_at TIMESTAMP(3) NOT NULL,
      expires_at TIMESTAMP(3) NOT NULL,
      fetch_status VARCHAR(32) NOT NULL,
      error_message TEXT NULL,
      source_system VARCHAR(64) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      KEY idx_resource_status_current (equipment_id, fetch_status, observed_at),
      KEY idx_resource_status_expiry (expires_at),
      CONSTRAINT fk_resource_status_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(equipment_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS extracted_facts (
      fact_id VARCHAR(128) PRIMARY KEY,
      fact_type VARCHAR(64) NOT NULL,
      subject_object_id VARCHAR(96) NOT NULL,
      predicate VARCHAR(128) NOT NULL,
      value_json JSON NOT NULL,
      source_asset_version_id VARCHAR(128) NULL,
      source_locator VARCHAR(768) NULL,
      confidence DECIMAL(5,4) NULL,
      applicability_json JSON NULL,
      review_status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
      reviewed_value_json JSON NULL,
      reviewer VARCHAR(128) NULL,
      reviewed_at TIMESTAMP(3) NULL,
      rejection_reason VARCHAR(500) NULL,
      batch_id VARCHAR(96) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      updated_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
      KEY idx_extracted_fact_review (subject_object_id, review_status),
      KEY idx_extracted_fact_asset (source_asset_version_id),
      CONSTRAINT fk_extracted_fact_object FOREIGN KEY (subject_object_id) REFERENCES assembly_objects(object_id),
      CONSTRAINT fk_extracted_fact_asset FOREIGN KEY (source_asset_version_id) REFERENCES engineering_asset_versions(asset_version_id),
      CONSTRAINT fk_extracted_fact_batch FOREIGN KEY (batch_id) REFERENCES ingest_batches(batch_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS planning_snapshots (
      snapshot_id VARCHAR(128) PRIMARY KEY,
      snapshot_code VARCHAR(128) NOT NULL,
      object_id VARCHAR(96) NOT NULL,
      ontology_version_id VARCHAR(64) NOT NULL,
      mapping_fingerprint CHAR(64) NOT NULL,
      snapshot_json JSON NOT NULL,
      confirmed_by VARCHAR(128) NOT NULL,
      confirmed_at TIMESTAMP(3) NOT NULL,
      note VARCHAR(500) NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_planning_snapshot_code (snapshot_code),
      KEY idx_planning_snapshot_object (object_id, confirmed_at),
      CONSTRAINT fk_planning_snapshot_object FOREIGN KEY (object_id) REFERENCES assembly_objects(object_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS planning_snapshot_items (
      item_id BIGINT AUTO_INCREMENT PRIMARY KEY,
      snapshot_id VARCHAR(128) NOT NULL,
      item_type VARCHAR(64) NOT NULL,
      item_ref_id VARCHAR(128) NOT NULL,
      captured_json JSON NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      UNIQUE KEY uq_planning_snapshot_item (snapshot_id, item_type, item_ref_id),
      KEY idx_planning_snapshot_item_ref (item_type, item_ref_id),
      CONSTRAINT fk_planning_snapshot_item FOREIGN KEY (snapshot_id) REFERENCES planning_snapshots(snapshot_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
]


def upgrade(cursor) -> None:
    for statement in STATEMENTS:
        cursor.execute(statement)
