USE data_integration_demo;

-- MySQL: process/equipment/parameter details for node ids returned by Neo4j.
SELECT
  pr.processID,
  pr.processName,
  e.equipmentID,
  e.equipmentName,
  e.type,
  e.station,
  GROUP_CONCAT(CONCAT(pa.paramName, '=', pa.paramValue, pa.unit) ORDER BY pa.paramID SEPARATOR '; ') AS params
FROM processes pr
JOIN equipment e ON e.equipmentID = pr.equipmentID
LEFT JOIN params pa ON pa.processID = pr.processID
WHERE pr.processID IN ('PROC-DOT', 'PROC-DRILL', 'PROC-MEAS')
GROUP BY pr.processID, pr.processName, e.equipmentID, e.equipmentName, e.type, e.station
ORDER BY pr.processID;

-- MySQL: hole/process detail for the hole id returned by Neo4j.
SELECT
  h.hole_name,
  h.hole_index,
  h.task,
  h.process,
  h.cycle_code,
  h.x,
  h.y,
  h.z,
  CONCAT(h.nx, ',', h.ny, ',', h.nz) AS normal_vector,
  xp.`孔径`,
  xp.`转轴转速`,
  xp.`进给速度`,
  xp.`压脚压力`,
  xm.`紧固件编号`,
  xm.`叠层层数`,
  xm.`材料类型`,
  h.modify_node,
  hc.measure_hole_id
FROM holes h
LEFT JOIN xml_process_params xp ON xp.process = h.process
LEFT JOIN xml_process_mapping xm ON xm.process = h.process
LEFT JOIN hole_corrections hc
  ON hc.modify_name = h.modify_node
 AND hc.measure_hole_id <> ''
WHERE h.hole_name = '点.35834';

-- MySQL: relational indexes used by detail queries.
SELECT
  TABLE_NAME,
  INDEX_NAME,
  GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX SEPARATOR ', ') AS columns_in_index,
  GROUP_CONCAT(COALESCE(SUB_PART, '') ORDER BY SEQ_IN_INDEX SEPARATOR ', ') AS prefix_lengths
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'data_integration_demo'
  AND INDEX_NAME <> 'PRIMARY'
GROUP BY TABLE_NAME, INDEX_NAME
ORDER BY TABLE_NAME, INDEX_NAME;
