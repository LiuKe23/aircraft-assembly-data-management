from __future__ import annotations


STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS semantic_jobs (
      job_id VARCHAR(64) PRIMARY KEY,
      status VARCHAR(32) NOT NULL,
      parent_version_id VARCHAR(64) NOT NULL,
      parent_fingerprint CHAR(64) NOT NULL,
      parent_json JSON NOT NULL,
      input_sha256 CHAR(64) NOT NULL,
      request_json JSON NOT NULL,
      model_config_json JSON NOT NULL,
      prompt_version VARCHAR(64) NOT NULL,
      calls_json JSON NULL,
      candidate_id VARCHAR(64) NULL,
      error_message TEXT NULL,
      worker_owner VARCHAR(64) NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      updated_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
      KEY idx_semantic_job_queue(status,created_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
    """CREATE TABLE IF NOT EXISTS ontology_candidates (
      candidate_id VARCHAR(64) PRIMARY KEY,
      job_id VARCHAR(64) NOT NULL UNIQUE,
      status VARCHAR(32) NOT NULL,
      parent_version_id VARCHAR(64) NOT NULL,
      parent_fingerprint CHAR(64) NOT NULL,
      content_sha256 CHAR(64) NOT NULL,
      proposal_json JSON NOT NULL,
      evidence_json JSON NOT NULL,
      diff_json JSON NOT NULL,
      validation_json JSON NOT NULL,
      artifacts_json JSON NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      CONSTRAINT fk_candidate_job FOREIGN KEY(job_id) REFERENCES semantic_jobs(job_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
    """CREATE TABLE IF NOT EXISTS ontology_candidate_reviews (
      review_id BIGINT AUTO_INCREMENT PRIMARY KEY,
      candidate_id VARCHAR(64) NOT NULL UNIQUE,
      decision VARCHAR(32) NOT NULL,
      reviewer VARCHAR(128) NOT NULL,
      reason TEXT NULL,
      parent_fingerprint CHAR(64) NOT NULL,
      created_at TIMESTAMP(3) DEFAULT CURRENT_TIMESTAMP(3),
      CONSTRAINT fk_review_candidate FOREIGN KEY(candidate_id) REFERENCES ontology_candidates(candidate_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
]


def upgrade(cursor) -> None:
    for statement in STATEMENTS:
        cursor.execute(statement)
