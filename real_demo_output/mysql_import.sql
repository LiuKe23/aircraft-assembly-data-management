CREATE DATABASE IF NOT EXISTS data_integration_demo DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE data_integration_demo;
SET NAMES utf8mb4;

DROP TABLE IF EXISTS `data_type_inventory`;
CREATE TABLE `data_type_inventory` (
  `category` TEXT,
  `data_item` TEXT,
  `source_file` TEXT,
  `fields` TEXT,
  `sample` TEXT,
  `project_indicator` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('加工前数据', '基准孔测量结果', '加工数据文件.xml / bindata', 'MeasureHoleID, X,Y,Z,Nx,Ny,Nz', '点.35814, 点.35835', '加工前测量基准孔及法向结果');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('加工前数据', '法向测量结果', '加工数据文件.xml / 点位信息文件.xml', 'Nx,Ny,Nz', '点.35834: 0.0021,0.0634,-0.9980', '加工前测量基准孔及法向结果');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('加工中数据', '孔位编号', '加工数据文件.xml / holeschedule', 'Name, Index, HoleID', '点.35834 / Index 113', '记录孔位编号');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('加工中数据', '压脚压力', '工艺参数文件.xml / footpressinfo', '压脚压力, FootPress', 'Process2=20', '记录压脚压力');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('加工中数据', '转速/进给速度', '工艺参数文件.xml / drillprocess', '转轴转速, 进给速度, RotVel*, Vel*', 'Process2: 2500 / 600', '记录转速、进给速度');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('加工中数据', '力/力矩/电流/功率', 'axisinfo SQL表结构', 'CURRENT*, TORQUE*, POWER*', 'axisinfo包含多轴电流/力矩/功率字段', '记录力、力矩、电流、主轴功率');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('加工后数据', '孔径/窝深', 'holesmeas / holediameas', 'DiamMeasResult, CounterSink, Diameter', 'SQL表结构可承载测量结果', '记录孔径、窝深');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('辅助数据', '设备/工艺/任务基础数据', 'product/task/route/process/equipment/param.csv', 'productID, taskID, processID, equipmentID, paramName', 'P001 -> T001 -> PROC-DRILL -> E-DRILL-01', '产品-工艺-任务-设备关系建模');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('对象数据', '点云/图像/模型/程序文件', '点云结果.txt / 缺陷图片.png / CATPart / bindata', 'path, size, object_type', '缺陷图片.png；CATPart模型集合', '非结构化/对象数据统一管理');
INSERT INTO `data_type_inventory` (`category`, `data_item`, `source_file`, `fields`, `sample`, `project_indicator`) VALUES ('图谱关系', '本体关系属性', 'F:\\demo\\本体.txt', '关系属性名称, Domain->Range', 'requiresProcess, allocatedTo, operatesOn', '本体模型覆盖产品、工艺、设备、资源');

DROP TABLE IF EXISTS `equipment`;
CREATE TABLE `equipment` (
  `equipmentID` TEXT,
  `equipmentName` TEXT,
  `type` TEXT,
  `station` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `equipment` (`equipmentID`, `equipmentName`, `type`, `station`) VALUES ('E-DOT-01', 'DotRobot', 'Robot', 'ST-A');
INSERT INTO `equipment` (`equipmentID`, `equipmentName`, `type`, `station`) VALUES ('E-DRILL-01', 'DrillUnit', 'DrillingMachine', 'ST-B');
INSERT INTO `equipment` (`equipmentID`, `equipmentName`, `type`, `station`) VALUES ('E-MEAS-01', 'OpticalGauge', 'Measuring_Equipment', 'ST-C');

DROP TABLE IF EXISTS `graph_edges`;
CREATE TABLE `graph_edges` (
  `source_node` TEXT,
  `relation` TEXT,
  `target_node` TEXT,
  `source` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T001', 'operatesOn', 'P001', 'task.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T002', 'operatesOn', 'P002', 'task.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-DOT', 'allocatedTo', 'E-DOT-01', 'process.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-DRILL', 'allocatedTo', 'E-DRILL-01', 'process.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-MEAS', 'allocatedTo', 'E-MEAS-01', 'process.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T001', 'requiresProcess', 'PROC-DOT', 'route.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T001', 'precedes_task', 'PROC-DRILL', 'route.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T001', 'precedes_task', 'PROC-MEAS', 'route.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T002', 'requiresProcess', 'PROC-DOT', 'route.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T002', 'precedes_task', 'PROC-DRILL', 'route.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('T002', 'precedes_task', 'PROC-MEAS', 'route.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-DOT', 'requiresResource', 'PAR-DOT-1', 'param.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-DOT', 'requiresResource', 'PAR-DOT-2', 'param.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-DRILL', 'requiresResource', 'PAR-DRILL-1', 'param.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-DRILL', 'requiresResource', 'PAR-DRILL-2', 'param.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-DRILL', 'requiresResource', 'PAR-DRILL-3', 'param.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('PROC-MEAS', 'requiresResource', 'PAR-MEAS-1', 'param.csv');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('Process2', 'constrainedBy', '点.35834', '加工数据文件.xml');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('点.35834', 'requiresProcess', '2孔修正1', '加工数据文件.xml');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', '点云结果.txt', 'D:\\Projects\\data\\点云结果.txt');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', '缺陷图片.png', 'D:\\Projects\\data\\缺陷图片.png');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', '活动翼面机器人数据表.docx', 'D:\\Projects\\data\\活动翼面机器人数据表.docx');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', 'XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx', 'D:\\Projects\\data\\XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', 'CATPart模型文件集合', 'D:\\Projects\\data\\西飞离线活动翼面仿真');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', 'ame_hdym1.sql', 'D:\\Projects\\data\\ame_hdym1.sql');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', 'ame_hdym.sql', 'D:\\Projects\\data\\ame_hdym.sql');
INSERT INTO `graph_edges` (`source_node`, `relation`, `target_node`, `source`) VALUES ('P001', 'hasModel', 'amezmj1.sql', 'D:\\Projects\\data\\amezmj1.sql');

DROP TABLE IF EXISTS `graph_nodes`;
CREATE TABLE `graph_nodes` (
  `node_id` TEXT,
  `node_type` TEXT,
  `label` TEXT,
  `source` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('P001', 'Product', 'BigPanel-1', 'product.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('P002', 'Product', 'BigPanel-2', 'product.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('T001', 'Task', 'TK-1031-A', 'task.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('T002', 'Task', 'TK-1031-B', 'task.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PROC-DOT', 'Process', 'DottingStep', 'process.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('E-DOT-01', 'Equipment', 'E-DOT-01', 'process.csv/equipment.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PROC-DRILL', 'Process', 'DrillingStep', 'process.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('E-DRILL-01', 'Equipment', 'E-DRILL-01', 'process.csv/equipment.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PROC-MEAS', 'Process', 'HolesMeasStep', 'process.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('E-MEAS-01', 'Equipment', 'E-MEAS-01', 'process.csv/equipment.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PAR-DOT-1', 'Parameter', 'Vel=800mm/min', 'param.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PAR-DOT-2', 'Parameter', 'Press=0.3MPa', 'param.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PAR-DRILL-1', 'Parameter', 'RotVel=9000rpm', 'param.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PAR-DRILL-2', 'Parameter', 'FastVel=15000mm/min', 'param.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PAR-DRILL-3', 'Parameter', 'Deep=0.55mm', 'param.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('PAR-MEAS-1', 'Parameter', 'Accuracy=±0.01mm', 'param.csv');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('Process2', 'XMLProcess', 'Process2', '加工数据文件.xml/工艺参数文件.xml');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('点.35834', 'Feature/Hole', '点.35834 Index 113', '加工数据文件.xml');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('2孔修正1', 'Correction', '2孔修正1', '加工数据文件.xml');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('点云结果.txt', 'DigitalModel/Object', '点云结果.txt', 'D:\\Projects\\data\\点云结果.txt');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('缺陷图片.png', 'DigitalModel/Object', '缺陷图片.png', 'D:\\Projects\\data\\缺陷图片.png');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('活动翼面机器人数据表.docx', 'DigitalModel/Object', '活动翼面机器人数据表.docx', 'D:\\Projects\\data\\活动翼面机器人数据表.docx');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx', 'DigitalModel/Object', 'XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx', 'D:\\Projects\\data\\XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('CATPart模型文件集合', 'DigitalModel/Object', 'CATPart模型文件集合', 'D:\\Projects\\data\\西飞离线活动翼面仿真');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('ame_hdym1.sql', 'DigitalModel/Object', 'ame_hdym1.sql', 'D:\\Projects\\data\\ame_hdym1.sql');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('ame_hdym.sql', 'DigitalModel/Object', 'ame_hdym.sql', 'D:\\Projects\\data\\ame_hdym.sql');
INSERT INTO `graph_nodes` (`node_id`, `node_type`, `label`, `source`) VALUES ('amezmj1.sql', 'DigitalModel/Object', 'amezmj1.sql', 'D:\\Projects\\data\\amezmj1.sql');

DROP TABLE IF EXISTS `hole_corrections`;
CREATE TABLE `hole_corrections` (
  `source_file` TEXT,
  `modify_name` TEXT,
  `process` TEXT,
  `task` TEXT,
  `measure_hole_count` TEXT,
  `measure_hole_id` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `hole_corrections` (`source_file`, `modify_name`, `process`, `task`, `measure_hole_count`, `measure_hole_id`) VALUES ('加工数据文件.xml', '2孔修正1', 'Process2', '钻铆', '', '');
INSERT INTO `hole_corrections` (`source_file`, `modify_name`, `process`, `task`, `measure_hole_count`, `measure_hole_id`) VALUES ('加工数据文件.xml', '2孔修正1', 'Process2', '钻铆', '2', '点.35814,点.35835');
INSERT INTO `hole_corrections` (`source_file`, `modify_name`, `process`, `task`, `measure_hole_count`, `measure_hole_id`) VALUES ('加工数据文件.xml', '1孔修正1', 'Process2', '钻铆', '1', '点.36656');

DROP TABLE IF EXISTS `holes`;
CREATE TABLE `holes` (
  `source_file` TEXT,
  `hole_name` TEXT,
  `hole_index` TEXT,
  `task` TEXT,
  `process` TEXT,
  `x` TEXT,
  `y` TEXT,
  `z` TEXT,
  `nx` TEXT,
  `ny` TEXT,
  `nz` TEXT,
  `material` TEXT,
  `cycle_code` TEXT,
  `modify_node` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `holes` (`source_file`, `hole_name`, `hole_index`, `task`, `process`, `x`, `y`, `z`, `nx`, `ny`, `nz`, `material`, `cycle_code`, `modify_node`) VALUES ('加工数据文件.xml', '点.35834', '113', '钻铆', 'Process2', '24168.237', '-10702.010', '2382.016', '0.0021', '0.0634', '-0.9980', 'NoMaterial', 'Drill1', '2孔修正1');

DROP TABLE IF EXISTS `index_catalog`;
CREATE TABLE `index_catalog` (
  `index_name` TEXT,
  `sql` TEXT,
  `purpose` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_holes_name', 'CREATE INDEX IF NOT EXISTS idx_holes_name ON holes(hole_name)', '按孔位编号快速定位目标孔');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_holes_process', 'CREATE INDEX IF NOT EXISTS idx_holes_process ON holes(process)', '按工艺查关联孔位');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_corrections_modify', 'CREATE INDEX IF NOT EXISTS idx_corrections_modify ON hole_corrections(modify_name, measure_hole_id)', '按修正节点查参考孔');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_xml_params_process', 'CREATE INDEX IF NOT EXISTS idx_xml_params_process ON xml_process_params(process)', '按工艺查加工参数');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_xml_mapping_process', 'CREATE INDEX IF NOT EXISTS idx_xml_mapping_process ON xml_process_mapping(process)', '按工艺查材料与紧固件');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_tasks_product', 'CREATE INDEX IF NOT EXISTS idx_tasks_product ON tasks(productID)', '产品到任务关联');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_routes_task', 'CREATE INDEX IF NOT EXISTS idx_routes_task ON routes(taskID, stepNo)', '任务到工艺路线排序');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_routes_process', 'CREATE INDEX IF NOT EXISTS idx_routes_process ON routes(processID)', '工艺到路线反查');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_processes_equipment', 'CREATE INDEX IF NOT EXISTS idx_processes_equipment ON processes(processID, equipmentID)', '工艺到设备关联');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_params_process', 'CREATE INDEX IF NOT EXISTS idx_params_process ON params(processID)', '工艺到参数关联');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_graph_nodes_id', 'CREATE INDEX IF NOT EXISTS idx_graph_nodes_id ON graph_nodes(node_id)', '图谱节点定位');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_graph_edges_source_relation', 'CREATE INDEX IF NOT EXISTS idx_graph_edges_source_relation ON graph_edges(source_node, relation)', '图谱正向多跳遍历');
INSERT INTO `index_catalog` (`index_name`, `sql`, `purpose`) VALUES ('idx_graph_edges_target_relation', 'CREATE INDEX IF NOT EXISTS idx_graph_edges_target_relation ON graph_edges(target_node, relation)', '图谱反向追溯');

DROP TABLE IF EXISTS `object_catalog`;
CREATE TABLE `object_catalog` (
  `object_name` TEXT,
  `object_type` TEXT,
  `path` TEXT,
  `size_bytes` TEXT,
  `storage_mapping` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('点云结果.txt', '.txt', 'D:\\Projects\\data\\点云结果.txt', '897926555', 'MinIO对象存储');
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('缺陷图片.png', '.png', 'D:\\Projects\\data\\缺陷图片.png', '324283', 'MinIO对象存储');
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('活动翼面机器人数据表.docx', '.docx', 'D:\\Projects\\data\\活动翼面机器人数据表.docx', '67685', 'MinIO对象存储');
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx', '.pptx', 'D:\\Projects\\data\\XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx', '23266151', 'MinIO对象存储');
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('CATPart模型文件集合', '.CATPart', 'D:\\Projects\\data\\西飞离线活动翼面仿真', '244874680', 'MinIO对象存储；文件数 700');
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('ame_hdym1.sql', '.sql', 'D:\\Projects\\data\\ame_hdym1.sql', '25965', '关系库备份/导入源');
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('ame_hdym.sql', '.sql', 'D:\\Projects\\data\\ame_hdym.sql', '50813664', '关系库备份/导入源');
INSERT INTO `object_catalog` (`object_name`, `object_type`, `path`, `size_bytes`, `storage_mapping`) VALUES ('amezmj1.sql', '.sql', 'D:\\Projects\\data\\amezmj1.sql', '175434147', '关系库备份/导入源');

DROP TABLE IF EXISTS `ontology_relations`;
CREATE TABLE `ontology_relations` (
  `No.` TEXT,
  `关系属性名称` TEXT,
  `概念描述(Domain->Range)` TEXT,
  `领域意义与寻优作用` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('1', 'hasComponent', 'Product/Assembly->Assembly/Part', '表达飞机BOM的层级拆解与物理包容关系。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('2', 'hasIndividual', 'Product/Resource->Instance', '虚实映射桥梁，将设计图纸类映射到车间携带编号的物理实物。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('3', 'hasModel', 'Product/Resource->DigitalModel', '替代臃肿文件，作为指向MinIO对象存储的轻量级地址指针。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('6', 'requiresProcess', 'Part/Assembly->Process', '建立物理结构与标准工艺规程的硬映射。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('7', 'requiresResource', 'Process->Capability/Resource', '表达标准工艺对资源大类或能力的需求（含所需站位类型）。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('10', 'precedes_task', 'Task->Task', 'GA初始化时根据TBox模板复刻的动态任务时序链。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('11', 'parallel_task', 'Task->Task', '针对具体实例化工单生效的同步排程约束。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('12', 'operatesOn', 'Task->Instance', '建立具体调度工单与单架次物理实体的直接作用映射。');
INSERT INTO `ontology_relations` (`No.`, `关系属性名称`, `概念描述(Domain->Range)`, `领域意义与寻优作用`) VALUES ('13', 'allocatedTo', 'Task->Equipment/Station', 'GA求解输出的最优资源分配结果（含具体设备与站位占用）。');

DROP TABLE IF EXISTS `params`;
CREATE TABLE `params` (
  `paramID` TEXT,
  `processID` TEXT,
  `paramName` TEXT,
  `paramValue` TEXT,
  `unit` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `params` (`paramID`, `processID`, `paramName`, `paramValue`, `unit`) VALUES ('PAR-DOT-1', 'PROC-DOT', 'Vel', '800', 'mm/min');
INSERT INTO `params` (`paramID`, `processID`, `paramName`, `paramValue`, `unit`) VALUES ('PAR-DOT-2', 'PROC-DOT', 'Press', '0.3', 'MPa');
INSERT INTO `params` (`paramID`, `processID`, `paramName`, `paramValue`, `unit`) VALUES ('PAR-DRILL-1', 'PROC-DRILL', 'RotVel', '9000', 'rpm');
INSERT INTO `params` (`paramID`, `processID`, `paramName`, `paramValue`, `unit`) VALUES ('PAR-DRILL-2', 'PROC-DRILL', 'FastVel', '15000', 'mm/min');
INSERT INTO `params` (`paramID`, `processID`, `paramName`, `paramValue`, `unit`) VALUES ('PAR-DRILL-3', 'PROC-DRILL', 'Deep', '0.55', 'mm');
INSERT INTO `params` (`paramID`, `processID`, `paramName`, `paramValue`, `unit`) VALUES ('PAR-MEAS-1', 'PROC-MEAS', 'Accuracy', '±0.01', 'mm');

DROP TABLE IF EXISTS `point_info`;
CREATE TABLE `point_info` (
  `source_file` TEXT,
  `node_name` TEXT,
  `index` TEXT,
  `part_number` TEXT,
  `x` TEXT,
  `y` TEXT,
  `z` TEXT,
  `nx` TEXT,
  `ny` TEXT,
  `nz` TEXT,
  `material1` TEXT,
  `t1` TEXT,
  `material2` TEXT,
  `t2` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `point_info` (`source_file`, `node_name`, `index`, `part_number`, `x`, `y`, `z`, `nx`, `ny`, `nz`, `material1`, `t1`, `material2`, `t2`) VALUES ('点位信息文件.xml', '点.9980', '0', 'part11', '340.000', '20.000', '0.000', '0.0000', '0.0000', '-1.0000', 'CFRTP', '49.000', 'Al', '20.000');

DROP TABLE IF EXISTS `processes`;
CREATE TABLE `processes` (
  `processID` TEXT,
  `processName` TEXT,
  `equipmentID` TEXT,
  `desc` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `processes` (`processID`, `processName`, `equipmentID`, `desc`) VALUES ('PROC-DOT', 'DottingStep', 'E-DOT-01', 'Mark hole center');
INSERT INTO `processes` (`processID`, `processName`, `equipmentID`, `desc`) VALUES ('PROC-DRILL', 'DrillingStep', 'E-DRILL-01', 'Drill fastener holes');
INSERT INTO `processes` (`processID`, `processName`, `equipmentID`, `desc`) VALUES ('PROC-MEAS', 'HolesMeasStep', 'E-MEAS-01', 'Measure hole dia');

DROP TABLE IF EXISTS `product_task_process_equipment`;
CREATE TABLE `product_task_process_equipment` (
  `productID` TEXT,
  `productName` TEXT,
  `taskID` TEXT,
  `taskCode` TEXT,
  `stepNo` TEXT,
  `processID` TEXT,
  `processName` TEXT,
  `equipmentID` TEXT,
  `equipmentName` TEXT,
  `type` TEXT,
  `station` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `product_task_process_equipment` (`productID`, `productName`, `taskID`, `taskCode`, `stepNo`, `processID`, `processName`, `equipmentID`, `equipmentName`, `type`, `station`) VALUES ('P001', 'BigPanel-1', 'T001', 'TK-1031-A', '10', 'PROC-DOT', 'DottingStep', 'E-DOT-01', 'DotRobot', 'Robot', 'ST-A');
INSERT INTO `product_task_process_equipment` (`productID`, `productName`, `taskID`, `taskCode`, `stepNo`, `processID`, `processName`, `equipmentID`, `equipmentName`, `type`, `station`) VALUES ('P001', 'BigPanel-1', 'T001', 'TK-1031-A', '20', 'PROC-DRILL', 'DrillingStep', 'E-DRILL-01', 'DrillUnit', 'DrillingMachine', 'ST-B');
INSERT INTO `product_task_process_equipment` (`productID`, `productName`, `taskID`, `taskCode`, `stepNo`, `processID`, `processName`, `equipmentID`, `equipmentName`, `type`, `station`) VALUES ('P001', 'BigPanel-1', 'T001', 'TK-1031-A', '30', 'PROC-MEAS', 'HolesMeasStep', 'E-MEAS-01', 'OpticalGauge', 'Measuring_Equipment', 'ST-C');
INSERT INTO `product_task_process_equipment` (`productID`, `productName`, `taskID`, `taskCode`, `stepNo`, `processID`, `processName`, `equipmentID`, `equipmentName`, `type`, `station`) VALUES ('P002', 'BigPanel-2', 'T002', 'TK-1031-B', '10', 'PROC-DOT', 'DottingStep', 'E-DOT-01', 'DotRobot', 'Robot', 'ST-A');
INSERT INTO `product_task_process_equipment` (`productID`, `productName`, `taskID`, `taskCode`, `stepNo`, `processID`, `processName`, `equipmentID`, `equipmentName`, `type`, `station`) VALUES ('P002', 'BigPanel-2', 'T002', 'TK-1031-B', '20', 'PROC-DRILL', 'DrillingStep', 'E-DRILL-01', 'DrillUnit', 'DrillingMachine', 'ST-B');
INSERT INTO `product_task_process_equipment` (`productID`, `productName`, `taskID`, `taskCode`, `stepNo`, `processID`, `processName`, `equipmentID`, `equipmentName`, `type`, `station`) VALUES ('P002', 'BigPanel-2', 'T002', 'TK-1031-B', '30', 'PROC-MEAS', 'HolesMeasStep', 'E-MEAS-01', 'OpticalGauge', 'Measuring_Equipment', 'ST-C');

DROP TABLE IF EXISTS `products`;
CREATE TABLE `products` (
  `productID` TEXT,
  `productName` TEXT,
  `material` TEXT,
  `size` TEXT,
  `mass` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `products` (`productID`, `productName`, `material`, `size`, `mass`) VALUES ('P001', 'BigPanel-1', 'AL7075', '2000x1500x2', '12.3');
INSERT INTO `products` (`productID`, `productName`, `material`, `size`, `mass`) VALUES ('P002', 'BigPanel-2', 'CFRP', '1800x1200x1.5', '8.7');

DROP TABLE IF EXISTS `routes`;
CREATE TABLE `routes` (
  `routeID` TEXT,
  `taskID` TEXT,
  `processID` TEXT,
  `stepNo` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `routes` (`routeID`, `taskID`, `processID`, `stepNo`) VALUES ('R1', 'T001', 'PROC-DOT', '10');
INSERT INTO `routes` (`routeID`, `taskID`, `processID`, `stepNo`) VALUES ('R2', 'T001', 'PROC-DRILL', '20');
INSERT INTO `routes` (`routeID`, `taskID`, `processID`, `stepNo`) VALUES ('R3', 'T001', 'PROC-MEAS', '30');
INSERT INTO `routes` (`routeID`, `taskID`, `processID`, `stepNo`) VALUES ('R4', 'T002', 'PROC-DOT', '10');
INSERT INTO `routes` (`routeID`, `taskID`, `processID`, `stepNo`) VALUES ('R5', 'T002', 'PROC-DRILL', '20');
INSERT INTO `routes` (`routeID`, `taskID`, `processID`, `stepNo`) VALUES ('R6', 'T002', 'PROC-MEAS', '30');

DROP TABLE IF EXISTS `sql_table_catalog`;
CREATE TABLE `sql_table_catalog` (
  `source_file` TEXT,
  `table_name` TEXT,
  `column_count` TEXT,
  `columns` TEXT,
  `insert_rows_in_file` TEXT,
  `note` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'axisinfo', '30', 'ID, VEL1, VEL2, VEL3, VEL4, VEL5, VEL6, VELX1, CURRENT1, CURRENT2, CURRENT3, CURRENT4, CURRENT5, CURRENT6', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'drillprocess', '19', 'ID, Diameter, RotVel1, Vel1, RotVel2, Vel2, RotVel3, Vel3, SocketRotVel, SocketVel, FastVel, ReturnVel, Deep, FastenType', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'footpressinfo', '12', 'ID, FootPress, FootOut, FootLength, NormalBeta, NormalTheata, NormalGamma, Normal1, Normal2, Normal3, Normal4, Time', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'holediameas', '8', 'ID, Diameter, OriVol, OriPos, Advance, Deep, Vel, Time', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'holeschedule', '9', 'ID, fixtureID, SortieCode, HoleID, TaskId, HoleOKCounts, Hole_Schedule, HoleCounts, Time', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'holesmeas', '7', 'ID, fixtureID, SortieCode, HoleID, DiamMeasResult, CounterSink, Time', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'loginfo', '7', 'ID, TYPE, CONTENT, USERCODE, SORTIECODE, REMARK, TIME', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'posinfo', '16', 'ID, X, Y, Z, X1, X11, Z11, V2, V3, A1, A2, A3, A4, A5', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('ame_hdym1.sql', 'statusinfo', '22', 'ID, FootOpenStatus, FootCloseStatus, CameraCoverOpenStatus, CameraCoverCloseStatus, ToolCoverOpenStatus, ToolCoverCloseStatus, ToolSOpenStatus, ToolSCloseStatus, HoleMeaOpenStatus, HoleMeaCloseStatus, SPOpenStatus, SPCloseStatus, OilOpenStatus', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'axisinfo', '30', 'ID, VEL1, VEL2, VEL3, VEL4, VEL5, VEL6, VELX1, CURRENT1, CURRENT2, CURRENT3, CURRENT4, CURRENT5, CURRENT6', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'bindata', '4', 'ID, NAME, DATA, Time', '7', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'drillprocess', '31', 'ID, DrillMode, Diameter, RotVel1, Vel1, RotVel2, Vel2, RotVel3, Vel3, SocketRotVel, SocketVel, FastVel, ReturnVel, Deep', '17', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'footpressinfo', '13', 'ID, FootOut, FootLength, Normal1, Normal2, Normal3, Normal4, Normal5, Normal6, NormalBeta, NormalTheata, NormalGamma, Time', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'holediameas', '8', 'ID, Diameter, OriVol, OriPos, Advance, Deep, Vel, Time', '1', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'holeschedule', '9', 'ID, fixtureID, SortieCode, HoleID, TaskId, HoleOKCounts, Hole_Schedule, HoleCounts, Time', '210064', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'holesmeas', '7', 'ID, fixtureID, SortieCode, HoleID, DiamMeasResult, CounterSink, Time', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'loginfo', '7', 'ID, TYPE, CONTENT, USERCODE, SORTIECODE, REMARK, TIME', '7439', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'posinfo', '16', 'ID, X1, Y1, Z1, A1, B1, X2, Y2, Z2, A2, B2, X11, Z11, X12', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
INSERT INTO `sql_table_catalog` (`source_file`, `table_name`, `column_count`, `columns`, `insert_rows_in_file`, `note`) VALUES ('amezmj1.sql', 'statusinfo', '23', 'ID, ToolStatus, FootOpenStatus, FootCloseStatus, CameraCoverOpenStatus, CameraCoverCloseStatus, ToolCoverOpenStatus, ToolCoverCloseStatus, ToolSOpenStatus, ToolSCloseStatus, HoleMeaOpenStatus, HoleMeaCloseStatus, SPOpenStatus, SPCloseStatus', '0', 'SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');

DROP TABLE IF EXISTS `tasks`;
CREATE TABLE `tasks` (
  `taskID` TEXT,
  `taskCode` TEXT,
  `productID` TEXT,
  `planStart` TEXT,
  `planEnd` TEXT,
  `factStart` TEXT,
  `factEnd` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `tasks` (`taskID`, `taskCode`, `productID`, `planStart`, `planEnd`, `factStart`, `factEnd`) VALUES ('T001', 'TK-1031-A', 'P001', '2025-06-01', '2025-06-03', '2025-06-01', '2025-06-02');
INSERT INTO `tasks` (`taskID`, `taskCode`, `productID`, `planStart`, `planEnd`, `factStart`, `factEnd`) VALUES ('T002', 'TK-1031-B', 'P002', '2025-06-04', '2025-06-06', '2025-06-04', '2025-06-05');

DROP TABLE IF EXISTS `xml_process_mapping`;
CREATE TABLE `xml_process_mapping` (
  `source_file` TEXT,
  `process` TEXT,
  `紧固件编号` TEXT,
  `叠层层数` TEXT,
  `材料类型` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `xml_process_mapping` (`source_file`, `process`, `紧固件编号`, `叠层层数`, `材料类型`) VALUES ('工艺映射文件.xml', 'Process1', 'YSA731-05-03EE', '2', 'CFRTP A1');
INSERT INTO `xml_process_mapping` (`source_file`, `process`, `紧固件编号`, `叠层层数`, `材料类型`) VALUES ('工艺映射文件.xml', 'Process2', 'YSA731-05-04EE', '2', 'CFRTP A1');
INSERT INTO `xml_process_mapping` (`source_file`, `process`, `紧固件编号`, `叠层层数`, `材料类型`) VALUES ('工艺映射文件.xml', 'Process3', 'YSA731-05-05EE', '2', 'CFRTP A1');

DROP TABLE IF EXISTS `xml_process_params`;
CREATE TABLE `xml_process_params` (
  `source_file` TEXT,
  `process` TEXT,
  `孔径` TEXT,
  `转轴转速` TEXT,
  `进给速度` TEXT,
  `压脚压力` TEXT,
  `加工起始位置` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT INTO `xml_process_params` (`source_file`, `process`, `孔径`, `转轴转速`, `进给速度`, `压脚压力`, `加工起始位置`) VALUES ('工艺参数文件.xml', 'Process1', '10', '3000', '500', '20', '-15');
INSERT INTO `xml_process_params` (`source_file`, `process`, `孔径`, `转轴转速`, `进给速度`, `压脚压力`, `加工起始位置`) VALUES ('工艺参数文件.xml', 'Process2', '10', '2500', '600', '20', '-15');
INSERT INTO `xml_process_params` (`source_file`, `process`, `孔径`, `转轴转速`, `进给速度`, `压脚压力`, `加工起始位置`) VALUES ('工艺参数文件.xml', 'Process3', '10', '2000', '500', '20', '-15');
