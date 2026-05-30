USE data_integration_demo;

-- MySQL stores the business details for the newly introduced drilling robot.
CREATE TABLE IF NOT EXISTS equipment_models (
  modelID VARCHAR(64) PRIMARY KEY,
  modelName VARCHAR(128),
  parentConcept VARCHAR(64),
  digitalModelID VARCHAR(64),
  digitalModelPath VARCHAR(512),
  description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS equipment_capability (
  capabilityID VARCHAR(64) PRIMARY KEY,
  equipmentID VARCHAR(64),
  capabilityName VARCHAR(128),
  capabilityValue VARCHAR(128),
  unit VARCHAR(32),
  processID VARCHAR(64)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS equipment_realtime_status (
  statusID VARCHAR(64) PRIMARY KEY,
  equipmentID VARCHAR(64),
  workState VARCHAR(64),
  healthScore VARCHAR(32),
  currentTask VARCHAR(64),
  updateTime VARCHAR(64)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

DELETE FROM equipment_models WHERE modelID = 'MODEL-XX-DRILL-A';
DELETE FROM equipment WHERE equipmentID = 'E-DRILL-02';
DELETE FROM equipment_capability WHERE equipmentID = 'E-DRILL-02';
DELETE FROM equipment_realtime_status WHERE equipmentID = 'E-DRILL-02';

INSERT INTO equipment_models
  (modelID, modelName, parentConcept, digitalModelID, digitalModelPath, description)
VALUES
  ('MODEL-XX-DRILL-A', 'XX型制孔机器人', 'Equipment', 'DM-XX-DRILL-A',
   'MinIO://digital-models/XX-DrillRobot-A.CATPart',
   '新增制孔机器人型号，挂接数字模型，不改变顶层设备概念。');

INSERT INTO equipment
  (equipmentID, equipmentName, type, station)
VALUES
  ('E-DRILL-02', 'XX-DrillRobot-A-001', 'DrillingRobot', 'ST-D');

INSERT INTO equipment_capability
  (capabilityID, equipmentID, capabilityName, capabilityValue, unit, processID)
VALUES
  ('CAP-DRILL-DIA-02', 'E-DRILL-02', 'maxHoleDiameter', '12', 'mm', 'PROC-DRILL'),
  ('CAP-DRILL-RPM-02', 'E-DRILL-02', 'maxRotVel', '12000', 'rpm', 'PROC-DRILL'),
  ('CAP-DRILL-FEED-02', 'E-DRILL-02', 'maxFeedVel', '18000', 'mm/min', 'PROC-DRILL'),
  ('CAP-DRILL-ACC-02', 'E-DRILL-02', 'positionAccuracy', '0.02', 'mm', 'PROC-DRILL');

INSERT INTO equipment_realtime_status
  (statusID, equipmentID, workState, healthScore, currentTask, updateTime)
VALUES
  ('STAT-DRILL-02', 'E-DRILL-02', 'Idle', '96', 'None', '2026-05-23 09:00:00');

CREATE INDEX idx_equipment_type_station ON equipment(type(64), station(64));
CREATE INDEX idx_capability_equipment_process ON equipment_capability(equipmentID, processID);
CREATE INDEX idx_status_equipment ON equipment_realtime_status(equipmentID);

-- Show MySQL business-side result.
SELECT
  m.parentConcept,
  m.modelName,
  m.digitalModelPath,
  e.equipmentID,
  e.equipmentName,
  e.station,
  GROUP_CONCAT(CONCAT(c.capabilityName, '=', c.capabilityValue, c.unit)
               ORDER BY c.capabilityID SEPARATOR '; ') AS capabilities,
  s.workState,
  s.healthScore
FROM equipment_models m
JOIN equipment e ON e.equipmentID = 'E-DRILL-02'
LEFT JOIN equipment_capability c ON c.equipmentID = e.equipmentID
LEFT JOIN equipment_realtime_status s ON s.equipmentID = e.equipmentID
WHERE m.modelID = 'MODEL-XX-DRILL-A'
GROUP BY m.parentConcept, m.modelName, m.digitalModelPath,
         e.equipmentID, e.equipmentName, e.station, s.workState, s.healthScore;

-- Show task allocation candidates for drilling process.
SELECT
  'PROC-DRILL' AS requiredProcess,
  e.equipmentID,
  e.equipmentName,
  e.type,
  e.station,
  GROUP_CONCAT(CONCAT(c.capabilityName, '=', c.capabilityValue, c.unit)
               ORDER BY c.capabilityID SEPARATOR '; ') AS matchedCapabilities,
  s.workState,
  s.healthScore
FROM equipment e
JOIN equipment_capability c ON c.equipmentID = e.equipmentID
LEFT JOIN equipment_realtime_status s ON s.equipmentID = e.equipmentID
WHERE c.processID = 'PROC-DRILL'
GROUP BY e.equipmentID, e.equipmentName, e.type, e.station, s.workState, s.healthScore;
