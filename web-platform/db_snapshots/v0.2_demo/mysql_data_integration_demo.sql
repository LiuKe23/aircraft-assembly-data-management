-- MySQL dump 10.13  Distrib 8.0.26, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: data_integration_demo
-- ------------------------------------------------------
-- Server version	8.0.26

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `data_integration_demo`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `data_integration_demo` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `data_integration_demo`;

--
-- Table structure for table `data_type_inventory`
--

DROP TABLE IF EXISTS `data_type_inventory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `data_type_inventory` (
  `category` text,
  `data_item` text,
  `source_file` text,
  `fields` text,
  `sample` text,
  `project_indicator` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `data_type_inventory`
--

LOCK TABLES `data_type_inventory` WRITE;
/*!40000 ALTER TABLE `data_type_inventory` DISABLE KEYS */;
INSERT INTO `data_type_inventory` VALUES ('加工前数据','基准孔测量结果','加工数据文件.xml / bindata','MeasureHoleID, X,Y,Z,Nx,Ny,Nz','点.35814, 点.35835','加工前测量基准孔及法向结果'),('加工前数据','法向测量结果','加工数据文件.xml / 点位信息文件.xml','Nx,Ny,Nz','点.35834: 0.0021,0.0634,-0.9980','加工前测量基准孔及法向结果'),('加工中数据','孔位编号','加工数据文件.xml / holeschedule','Name, Index, HoleID','点.35834 / Index 113','记录孔位编号'),('加工中数据','压脚压力','工艺参数文件.xml / footpressinfo','压脚压力, FootPress','Process2=20','记录压脚压力'),('加工中数据','转速/进给速度','工艺参数文件.xml / drillprocess','转轴转速, 进给速度, RotVel*, Vel*','Process2: 2500 / 600','记录转速、进给速度'),('加工中数据','力/力矩/电流/功率','axisinfo SQL表结构','CURRENT*, TORQUE*, POWER*','axisinfo包含多轴电流/力矩/功率字段','记录力、力矩、电流、主轴功率'),('加工后数据','孔径/窝深','holesmeas / holediameas','DiamMeasResult, CounterSink, Diameter','SQL表结构可承载测量结果','记录孔径、窝深'),('辅助数据','设备/工艺/任务基础数据','product/task/route/process/equipment/param.csv','productID, taskID, processID, equipmentID, paramName','P001 -> T001 -> PROC-DRILL -> E-DRILL-01','产品-工艺-任务-设备关系建模'),('对象数据','点云/图像/模型/程序文件','点云结果.txt / 缺陷图片.png / CATPart / bindata','path, size, object_type','缺陷图片.png；CATPart模型集合','非结构化/对象数据统一管理'),('图谱关系','本体关系属性','F:\\demo\\本体.txt','关系属性名称, Domain->Range','requiresProcess, allocatedTo, operatesOn','本体模型覆盖产品、工艺、设备、资源');
/*!40000 ALTER TABLE `data_type_inventory` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `equipment`
--

DROP TABLE IF EXISTS `equipment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `equipment` (
  `equipmentID` text,
  `equipmentName` text,
  `type` text,
  `station` text,
  KEY `idx_equipment_type_station` (`type`(64),`station`(64))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `equipment`
--

LOCK TABLES `equipment` WRITE;
/*!40000 ALTER TABLE `equipment` DISABLE KEYS */;
INSERT INTO `equipment` VALUES ('E-DOT-01','DotRobot','Robot','ST-A'),('E-DRILL-01','DrillUnit','DrillingMachine','ST-B'),('E-MEAS-01','OpticalGauge','Measuring_Equipment','ST-C'),('E-DRILL-02','XX-DrillRobot-A-001','DrillingRobot','ST-D');
/*!40000 ALTER TABLE `equipment` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `equipment_capability`
--

DROP TABLE IF EXISTS `equipment_capability`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `equipment_capability` (
  `capabilityID` varchar(64) NOT NULL,
  `equipmentID` varchar(64) DEFAULT NULL,
  `capabilityName` varchar(128) DEFAULT NULL,
  `capabilityValue` varchar(128) DEFAULT NULL,
  `unit` varchar(32) DEFAULT NULL,
  `processID` varchar(64) DEFAULT NULL,
  PRIMARY KEY (`capabilityID`),
  KEY `idx_capability_equipment_process` (`equipmentID`,`processID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `equipment_capability`
--

LOCK TABLES `equipment_capability` WRITE;
/*!40000 ALTER TABLE `equipment_capability` DISABLE KEYS */;
INSERT INTO `equipment_capability` VALUES ('CAP-DRILL-ACC-02','E-DRILL-02','positionAccuracy','0.02','mm','PROC-DRILL'),('CAP-DRILL-DIA-02','E-DRILL-02','maxHoleDiameter','12','mm','PROC-DRILL'),('CAP-DRILL-FEED-02','E-DRILL-02','maxFeedVel','18000','mm/min','PROC-DRILL'),('CAP-DRILL-RPM-02','E-DRILL-02','maxRotVel','12000','rpm','PROC-DRILL');
/*!40000 ALTER TABLE `equipment_capability` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `equipment_catalog`
--

DROP TABLE IF EXISTS `equipment_catalog`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `equipment_catalog` (
  `equipment_id` varchar(64) NOT NULL,
  `equipment_name` varchar(128) NOT NULL,
  `status` varchar(32) NOT NULL DEFAULT 'IDLE',
  `capability` varchar(255) NOT NULL,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`equipment_id`),
  KEY `idx_equipment_status` (`status`,`equipment_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `equipment_catalog`
--

LOCK TABLES `equipment_catalog` WRITE;
/*!40000 ALTER TABLE `equipment_catalog` DISABLE KEYS */;
INSERT INTO `equipment_catalog` VALUES ('E-DRILL-01','Drilling Robot 01','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-02','Drilling Robot 02','BUSY','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-03','Drilling Robot 03','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-04','Drilling Robot 04','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-05','Drilling Robot 05','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-06','Drilling Robot 06','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-07','Drilling Robot 07','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-08','Drilling Robot 08','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-09','Drilling Robot 09','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58'),('E-DRILL-10','Drilling Robot 10','IDLE','drilling, pressure foot, spindle power collection','2026-06-03 14:03:58');
/*!40000 ALTER TABLE `equipment_catalog` ENABLE KEYS */;
UNLOCK TABLES;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/ /*!50003 TRIGGER `trg_equipment_au_sync` AFTER UPDATE ON `equipment_catalog` FOR EACH ROW INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Equipment',
              NEW.equipment_id,
              'UPDATE',
              JSON_OBJECT(
                'equipment_id', NEW.equipment_id,
                'equipment_name', NEW.equipment_name,
                'status', NEW.status,
                'capability', NEW.capability,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            ) */;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;

--
-- Table structure for table `equipment_models`
--

DROP TABLE IF EXISTS `equipment_models`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `equipment_models` (
  `modelID` varchar(64) NOT NULL,
  `modelName` varchar(128) DEFAULT NULL,
  `parentConcept` varchar(64) DEFAULT NULL,
  `digitalModelID` varchar(64) DEFAULT NULL,
  `digitalModelPath` varchar(512) DEFAULT NULL,
  `description` text,
  PRIMARY KEY (`modelID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `equipment_models`
--

LOCK TABLES `equipment_models` WRITE;
/*!40000 ALTER TABLE `equipment_models` DISABLE KEYS */;
INSERT INTO `equipment_models` VALUES ('MODEL-XX-DRILL-A','XX型制孔机器人','Equipment','DM-XX-DRILL-A','MinIO://digital-models/XX-DrillRobot-A.CATPart','新增制孔机器人型号，挂接数字模型，不改变顶层设备概念。');
/*!40000 ALTER TABLE `equipment_models` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `equipment_realtime_status`
--

DROP TABLE IF EXISTS `equipment_realtime_status`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `equipment_realtime_status` (
  `statusID` varchar(64) NOT NULL,
  `equipmentID` varchar(64) DEFAULT NULL,
  `workState` varchar(64) DEFAULT NULL,
  `healthScore` varchar(32) DEFAULT NULL,
  `currentTask` varchar(64) DEFAULT NULL,
  `updateTime` varchar(64) DEFAULT NULL,
  PRIMARY KEY (`statusID`),
  KEY `idx_status_equipment` (`equipmentID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `equipment_realtime_status`
--

LOCK TABLES `equipment_realtime_status` WRITE;
/*!40000 ALTER TABLE `equipment_realtime_status` DISABLE KEYS */;
INSERT INTO `equipment_realtime_status` VALUES ('STAT-DRILL-02','E-DRILL-02','Idle','96','None','2026-05-23 09:00:00');
/*!40000 ALTER TABLE `equipment_realtime_status` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `graph_templates`
--

DROP TABLE IF EXISTS `graph_templates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `graph_templates` (
  `template_id` varchar(64) NOT NULL,
  `template_name` varchar(128) NOT NULL,
  `root_type` varchar(64) NOT NULL,
  `description` text,
  `ontology_version_id` varchar(64) DEFAULT NULL,
  PRIMARY KEY (`template_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `graph_templates`
--

LOCK TABLES `graph_templates` WRITE;
/*!40000 ALTER TABLE `graph_templates` DISABLE KEYS */;
INSERT INTO `graph_templates` VALUES ('PANEL_TEMPLATE_A','活动翼面壁板-孔组任务模板','ProductInstance','产品 -> 壁板 -> 孔组 -> 孔；任务组作用壁板并包含孔组任务；孔组任务作用孔组并分配设备','DMO-V1');
/*!40000 ALTER TABLE `graph_templates` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `hole_corrections`
--

DROP TABLE IF EXISTS `hole_corrections`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `hole_corrections` (
  `source_file` text,
  `modify_name` text,
  `process` text,
  `task` text,
  `measure_hole_count` text,
  `measure_hole_id` text,
  KEY `idx_corrections_modify` (`modify_name`(128),`measure_hole_id`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `hole_corrections`
--

LOCK TABLES `hole_corrections` WRITE;
/*!40000 ALTER TABLE `hole_corrections` DISABLE KEYS */;
INSERT INTO `hole_corrections` VALUES ('加工数据文件.xml','2孔修正1','Process2','钻铆','',''),('加工数据文件.xml','2孔修正1','Process2','钻铆','2','点.35814,点.35835'),('加工数据文件.xml','1孔修正1','Process2','钻铆','1','点.36656');
/*!40000 ALTER TABLE `hole_corrections` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `hole_features`
--

DROP TABLE IF EXISTS `hole_features`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `hole_features` (
  `hole_id` varchar(96) NOT NULL,
  `source_hole_id` int NOT NULL,
  `domain_id` varchar(64) NOT NULL,
  `diameter_mm` decimal(10,3) NOT NULL,
  `x` decimal(12,3) NOT NULL,
  `y` decimal(12,3) NOT NULL,
  `z` decimal(12,3) NOT NULL,
  `generated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`hole_id`),
  KEY `idx_hole_features_domain` (`domain_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `hole_features`
--

LOCK TABLES `hole_features` WRITE;
/*!40000 ALTER TABLE `hole_features` DISABLE KEYS */;
INSERT INTO `hole_features` VALUES ('HOLE-1-000000-014048',14048,'DOMAIN-001',4.200,0.000,0.000,0.000,'2026-06-03 11:56:59'),('HOLE-1-000000-014052',14052,'DOMAIN-001',4.200,0.000,0.000,0.000,'2026-06-03 11:56:59'),('HOLE-1-000000-014053',14053,'DOMAIN-001',4.200,0.000,0.000,0.000,'2026-06-03 11:56:59'),('HOLE-1-10123L-000000',0,'DOMAIN-003',4.200,0.000,0.000,0.000,'2026-06-03 12:14:18'),('HOLE-1-10123L-006056',6056,'DOMAIN-003',4.200,0.000,0.000,0.000,'2026-06-03 12:14:18'),('HOLE-1-10123L-006058',6058,'DOMAIN-003',4.200,0.000,0.000,0.000,'2026-06-03 12:14:18'),('HOLE-2-10123L-011277',11277,'DOMAIN-005',4.870,0.000,0.000,0.000,'2026-06-03 13:22:23'),('HOLE-2-10123L-011278',11278,'DOMAIN-005',4.870,0.000,0.000,0.000,'2026-06-03 13:22:23'),('HOLE-2-10123L-011279',11279,'DOMAIN-005',4.870,0.000,0.000,0.000,'2026-06-03 13:22:23'),('HOLE-8-000000-014099',14099,'DOMAIN-002',4.730,0.000,0.000,0.000,'2026-06-03 11:57:35'),('HOLE-8-000000-014100',14100,'DOMAIN-002',4.730,0.000,0.000,0.000,'2026-06-03 11:57:35'),('HOLE-8-000000-014101',14101,'DOMAIN-002',4.730,0.000,0.000,0.000,'2026-06-03 11:57:35'),('HOLE-8-10123L-005815',5815,'DOMAIN-004',4.730,0.000,0.000,0.000,'2026-06-03 13:07:55'),('HOLE-8-10123L-005818',5818,'DOMAIN-004',4.730,0.000,0.000,0.000,'2026-06-03 13:07:55'),('HOLE-8-10123L-005819',5819,'DOMAIN-004',4.730,0.000,0.000,0.000,'2026-06-03 13:07:55');
/*!40000 ALTER TABLE `hole_features` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `holes`
--

DROP TABLE IF EXISTS `holes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `holes` (
  `source_file` text,
  `hole_name` text,
  `hole_index` text,
  `task` text,
  `process` text,
  `x` text,
  `y` text,
  `z` text,
  `nx` text,
  `ny` text,
  `nz` text,
  `material` text,
  `cycle_code` text,
  `modify_node` text,
  KEY `idx_holes_name` (`hole_name`(128)),
  KEY `idx_holes_process` (`process`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `holes`
--

LOCK TABLES `holes` WRITE;
/*!40000 ALTER TABLE `holes` DISABLE KEYS */;
INSERT INTO `holes` VALUES ('加工数据文件.xml','点.35834','113','钻铆','Process2','24168.237','-10702.010','2382.016','0.0021','0.0634','-0.9980','NoMaterial','Drill1','2孔修正1');
/*!40000 ALTER TABLE `holes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `index_catalog`
--

DROP TABLE IF EXISTS `index_catalog`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `index_catalog` (
  `index_name` text,
  `sql` text,
  `purpose` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `index_catalog`
--

LOCK TABLES `index_catalog` WRITE;
/*!40000 ALTER TABLE `index_catalog` DISABLE KEYS */;
INSERT INTO `index_catalog` VALUES ('idx_holes_name','CREATE INDEX IF NOT EXISTS idx_holes_name ON holes(hole_name)','按孔位编号快速定位目标孔'),('idx_holes_process','CREATE INDEX IF NOT EXISTS idx_holes_process ON holes(process)','按工艺查关联孔位'),('idx_corrections_modify','CREATE INDEX IF NOT EXISTS idx_corrections_modify ON hole_corrections(modify_name, measure_hole_id)','按修正节点查参考孔'),('idx_xml_params_process','CREATE INDEX IF NOT EXISTS idx_xml_params_process ON xml_process_params(process)','按工艺查加工参数'),('idx_xml_mapping_process','CREATE INDEX IF NOT EXISTS idx_xml_mapping_process ON xml_process_mapping(process)','按工艺查材料与紧固件'),('idx_tasks_product','CREATE INDEX IF NOT EXISTS idx_tasks_product ON tasks(productID)','产品到任务关联'),('idx_routes_task','CREATE INDEX IF NOT EXISTS idx_routes_task ON routes(taskID, stepNo)','任务到工艺路线排序'),('idx_routes_process','CREATE INDEX IF NOT EXISTS idx_routes_process ON routes(processID)','工艺到路线反查'),('idx_processes_equipment','CREATE INDEX IF NOT EXISTS idx_processes_equipment ON processes(processID, equipmentID)','工艺到设备关联'),('idx_params_process','CREATE INDEX IF NOT EXISTS idx_params_process ON params(processID)','工艺到参数关联'),('idx_graph_nodes_id','CREATE INDEX IF NOT EXISTS idx_graph_nodes_id ON graph_nodes(node_id)','图谱节点定位'),('idx_graph_edges_source_relation','CREATE INDEX IF NOT EXISTS idx_graph_edges_source_relation ON graph_edges(source_node, relation)','图谱正向多跳遍历'),('idx_graph_edges_target_relation','CREATE INDEX IF NOT EXISTS idx_graph_edges_target_relation ON graph_edges(target_node, relation)','图谱反向追溯');
/*!40000 ALTER TABLE `index_catalog` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `minio_objects`
--

DROP TABLE IF EXISTS `minio_objects`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `minio_objects` (
  `object_id` varchar(64) NOT NULL,
  `bucket` varchar(64) NOT NULL,
  `object_key` varchar(255) NOT NULL,
  `etag` varchar(64) NOT NULL,
  `content_type` varchar(128) NOT NULL,
  `source_path` varchar(512) NOT NULL,
  `size_bytes` bigint NOT NULL,
  `storage_url` varchar(512) NOT NULL,
  PRIMARY KEY (`object_id`),
  KEY `idx_minio_key` (`bucket`,`object_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `minio_objects`
--

LOCK TABLES `minio_objects` WRITE;
/*!40000 ALTER TABLE `minio_objects` DISABLE KEYS */;
INSERT INTO `minio_objects` VALUES ('OBJ-DOC-001','aero-docs','XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx','24cffc13224f32cb5739dea922c9ae98-5','application/octet-stream','minio://aero-docs/XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx',23266151,'minio://aero-docs/XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx'),('OBJ-GEOM-001','aero-geometry','qianyuan203.stp','193bc3e335ad67bc70522cb1fda479a9-6','application/octet-stream','minio://aero-geometry/qianyuan203.stp',30105169,'minio://aero-geometry/qianyuan203.stp'),('OBJ-IMG-001','aero-images','quality/defect-sample.png','c3fa05721b57fb0d3f2a0dcbba8305ea','image/png','minio://aero-images/quality/defect-sample.png',324283,'minio://aero-images/quality/defect-sample.png'),('OBJ-ONTO-DMO-V1','aero-ontology','data-management-demo-ontology-v1.owl','1035617c0fb3d3154ea55fb4827ea617','application/rdf+xml','C:\\Users\\LIUKE\\Documents\\New project 3\\data_management_demo_output\\data-management-demo-ontology-v1.owl',4059,'minio://aero-ontology/data-management-demo-ontology-v1.owl'),('OBJ-PROCESS-DOC-001','aero-docs','process/工艺参数文件.xml','473cba1d4f0b3914e62c6d0ae0a3aa80','application/octet-stream','minio://aero-docs/process/工艺参数文件.xml',645,'minio://aero-docs/process/工艺参数文件.xml'),('OBJ-PROCESS-DOC-MACHINING','aero-docs','process/加工数据文件.xml','70254af6ff6a5a87508fa962914082e2','application/octet-stream','minio://aero-docs/process/加工数据文件.xml',1305,'minio://aero-docs/process/加工数据文件.xml'),('OBJ-PROCESS-DOC-MAPPING','aero-docs','process/工艺映射文件.xml','9abda43467b6c3dfb570fab406884c28','application/octet-stream','minio://aero-docs/process/工艺映射文件.xml',492,'minio://aero-docs/process/工艺映射文件.xml'),('OBJ-PROCESS-DOC-PARAMS','aero-docs','process/process_params.xml','af8901b3e42aa6eddc75629047d53765','application/octet-stream','minio://aero-docs/process/process_params.xml',206,'minio://aero-docs/process/process_params.xml'),('OBJ-PROCESS-DOC-TASK','aero-docs','process/task.xml','e0acc299f68cde03325d6c6b2358612e','application/octet-stream','minio://aero-docs/process/task.xml',155,'minio://aero-docs/process/task.xml'),('OBJ-PROCESS-DOC-TECH','aero-docs','process/工艺参数文件.xml','473cba1d4f0b3914e62c6d0ae0a3aa80','application/octet-stream','minio://aero-docs/process/工艺参数文件.xml',645,'minio://aero-docs/process/工艺参数文件.xml');
/*!40000 ALTER TABLE `minio_objects` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `object_catalog`
--

DROP TABLE IF EXISTS `object_catalog`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `object_catalog` (
  `object_name` text,
  `object_type` text,
  `path` text,
  `size_bytes` text,
  `storage_mapping` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `object_catalog`
--

LOCK TABLES `object_catalog` WRITE;
/*!40000 ALTER TABLE `object_catalog` DISABLE KEYS */;
INSERT INTO `object_catalog` VALUES ('点云结果.txt','.txt','D:\\Projects\\data\\点云结果.txt','897926555','MinIO对象存储'),('缺陷图片.png','.png','D:\\Projects\\data\\缺陷图片.png','324283','MinIO对象存储'),('活动翼面机器人数据表.docx','.docx','D:\\Projects\\data\\活动翼面机器人数据表.docx','67685','MinIO对象存储'),('XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx','.pptx','D:\\Projects\\data\\XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx','23266151','MinIO对象存储'),('CATPart模型文件集合','.CATPart','D:\\Projects\\data\\西飞离线活动翼面仿真','244874680','MinIO对象存储；文件数 700'),('ame_hdym1.sql','.sql','D:\\Projects\\data\\ame_hdym1.sql','25965','关系库备份/导入源'),('ame_hdym.sql','.sql','D:\\Projects\\data\\ame_hdym.sql','50813664','关系库备份/导入源'),('amezmj1.sql','.sql','D:\\Projects\\data\\amezmj1.sql','175434147','关系库备份/导入源');
/*!40000 ALTER TABLE `object_catalog` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `object_semantic_bindings`
--

DROP TABLE IF EXISTS `object_semantic_bindings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `object_semantic_bindings` (
  `binding_id` varchar(64) NOT NULL,
  `owner_id` varchar(64) NOT NULL,
  `relation_name` varchar(64) NOT NULL,
  `object_id` varchar(64) NOT NULL,
  `semantic_class` varchar(64) NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`binding_id`),
  KEY `idx_object_semantic_class` (`semantic_class`),
  KEY `idx_object_semantic_owner` (`owner_id`,`relation_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `object_semantic_bindings`
--

LOCK TABLES `object_semantic_bindings` WRITE;
/*!40000 ALTER TABLE `object_semantic_bindings` DISABLE KEYS */;
INSERT INTO `object_semantic_bindings` VALUES ('OSB-001-DigitalModel','000000','hasModel','OBJ-GEOM-001','DigitalModel','source_id=1 generated DigitalModel binding'),('OSB-001-Image','HOLE-1-000000-014048','hasAttachment','OBJ-IMG-001','Image','source_id=1 generated Image binding'),('OSB-001-ProcessDocument','DOMAIN-001','hasAttachment','OBJ-PROCESS-DOC-PARAMS','ProcessDocument','source_id=1 process document binding'),('OSB-002-DigitalModel','000000','hasModel','OBJ-GEOM-001','DigitalModel','source_id=2 generated DigitalModel binding'),('OSB-002-Image','HOLE-8-000000-014099','hasAttachment','OBJ-IMG-001','Image','source_id=2 generated Image binding'),('OSB-002-ProcessDocument','DOMAIN-002','hasAttachment','OBJ-PROCESS-DOC-TASK','ProcessDocument','source_id=2 process document binding'),('OSB-003-DigitalModel','10123L','hasModel','OBJ-GEOM-001','DigitalModel','source_id=3 generated DigitalModel binding'),('OSB-003-Image','HOLE-1-10123L-000000','hasAttachment','OBJ-IMG-001','Image','source_id=3 generated Image binding'),('OSB-003-ProcessDocument','DOMAIN-003','hasAttachment','OBJ-PROCESS-DOC-MACHINING','ProcessDocument','source_id=3 process document binding'),('OSB-004-DigitalModel','10123L','hasModel','OBJ-GEOM-001','DigitalModel','source_id=4 generated DigitalModel binding'),('OSB-004-Image','HOLE-8-10123L-005815','hasAttachment','OBJ-IMG-001','Image','source_id=4 generated Image binding'),('OSB-004-ProcessDocument','DOMAIN-004','hasAttachment','OBJ-PROCESS-DOC-TECH','ProcessDocument','source_id=4 generated ProcessDocument binding'),('OSB-005-DigitalModel','10123L','hasModel','OBJ-GEOM-001','DigitalModel','source_id=5 generated DigitalModel binding'),('OSB-005-Image','HOLE-2-10123L-011277','hasAttachment','OBJ-IMG-001','Image','source_id=5 generated Image binding'),('OSB-005-ProcessDocument','DOMAIN-005','hasAttachment','OBJ-PROCESS-DOC-MAPPING','ProcessDocument','source_id=5 generated ProcessDocument binding');
/*!40000 ALTER TABLE `object_semantic_bindings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ontology_relation_rules`
--

DROP TABLE IF EXISTS `ontology_relation_rules`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ontology_relation_rules` (
  `rule_id` varchar(64) NOT NULL,
  `ontology_version_id` varchar(64) NOT NULL,
  `relation_name` varchar(64) NOT NULL,
  `source_desc` varchar(128) NOT NULL,
  `target_desc` varchar(128) NOT NULL,
  `cypher_statement` text NOT NULL,
  `is_active` tinyint NOT NULL DEFAULT '1',
  `sort_order` int NOT NULL,
  PRIMARY KEY (`rule_id`),
  KEY `idx_rule_active` (`ontology_version_id`,`is_active`,`sort_order`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ontology_relation_rules`
--

LOCK TABLES `ontology_relation_rules` WRITE;
/*!40000 ALTER TABLE `ontology_relation_rules` DISABLE KEYS */;
INSERT INTO `ontology_relation_rules` VALUES ('RULE-001','DMO-V1','hasComponent','ProductInstance','PanelInstance','MATCH (p:DemoEntity {node_id:\'PROD-DEMO-A\'})\n                MATCH (panel:DemoEntity {node_type:\'PanelInstance\', ontology_version_id:$ontology_version_id})\n                MERGE (p)-[:hasComponent {relation:\'hasComponent\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(panel)',1,1),('RULE-002','DMO-V1','hasFeature','PanelInstance','HoleFeature','MATCH (panel:DemoEntity {node_type:\'PanelInstance\', ontology_version_id:$ontology_version_id})\n                MATCH (hole:DemoEntity {node_type:\'HoleFeature\', ontology_version_id:$ontology_version_id})\n                WHERE hole.owner_instance_id = panel.node_id\n                MERGE (panel)-[:hasFeature {relation:\'hasFeature\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(hole)',1,2),('RULE-003','DMO-V1','contains','MajorTask','SubTask','MATCH (major:Task {node_type:\'MajorTask\', ontology_version_id:$ontology_version_id})\n                MATCH (sub:Task {node_type:\'SubTask\', ontology_version_id:$ontology_version_id})\n                WHERE sub.parentTaskID = major.node_id\n                MERGE (major)-[:contains {relation:\'contains\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(sub)',1,3),('RULE-004','DMO-V1','operatesOn','SubTask','PanelInstance','MATCH (sub:Task {node_type:\'SubTask\', ontology_version_id:$ontology_version_id})\n                MATCH (hole:DemoEntity {node_type:\'HoleFeature\', ontology_version_id:$ontology_version_id})\n                MATCH (panel:DemoEntity {node_type:\'PanelInstance\', ontology_version_id:$ontology_version_id})\n                WHERE hole.task_id = sub.node_id AND hole.owner_instance_id = panel.node_id\n                MERGE (sub)-[:operatesOn {relation:\'operatesOn\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(panel)',1,4),('RULE-005','DMO-V1','requiresProcess','HoleFeature','Process','MATCH (hole:DemoEntity {node_type:\'HoleFeature\', ontology_version_id:$ontology_version_id})\n                MATCH (proc:DemoEntity)\n                WHERE proc.node_id = hole.process_id\n                MERGE (hole)-[:requiresProcess {relation:\'requiresProcess\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(proc)',1,5),('RULE-006','DMO-V1','allocatedTo','SubTask','Equipment','MATCH (binding:DemoEntity {node_type:\'ResourceBinding\', ontology_version_id:$ontology_version_id})\n                MATCH (sub:Task {node_type:\'SubTask\', ontology_version_id:$ontology_version_id})\n                MATCH (eq:DemoEntity)\n                WHERE binding.task_id = sub.node_id AND binding.equipment_id = eq.node_id\n                MERGE (sub)-[:allocatedTo {relation:\'allocatedTo\', source:\'ontology_relation_rules\', reason:binding.binding_reason, ontology_version_id:$ontology_version_id}]->(eq)',1,6),('RULE-007','DMO-V1','hasModel','PanelInstance','DigitalModel','MATCH (panel:DemoEntity {node_type:\'PanelInstance\', ontology_version_id:$ontology_version_id})\n                MATCH (model:ObjectResource {node_id:\'OBJ-GEOM-001\'})\n                MERGE (panel)-[:hasModel {relation:\'hasModel\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(model)',1,7),('RULE-008','DMO-V1','hasAttachment','PanelInstance','ProcessDocument','MATCH (panel:DemoEntity {node_type:\'PanelInstance\', ontology_version_id:$ontology_version_id})\n                MATCH (doc:ObjectResource {node_id:\'OBJ-PROCESS-DOC-001\'})\n                MERGE (panel)-[:hasAttachment {relation:\'hasAttachment\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(doc)',1,8),('RULE-009','DMO-V1','hasAttachment','HoleFeature','Image','MATCH (hole:DemoEntity {node_type:\'HoleFeature\', ontology_version_id:$ontology_version_id})\n                MATCH (img:ObjectResource {node_id:\'OBJ-IMG-001\'})\n                MERGE (hole)-[:hasAttachment {relation:\'hasAttachment\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(img)',1,9),('RULE-010','DMO-V1','usesOntology','ProductInstance','OntologyFile','MATCH (p:DemoEntity {node_id:\'PROD-DEMO-A\'})\n                MATCH (onto:ObjectResource {node_id:\'OBJ-ONTO-DMO-V1\'})\n                MERGE (p)-[:usesOntology {relation:\'usesOntology\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(onto)',1,10),('RULE-011','DMO-V1','hasAttachment','ProductInstance','Document','MATCH (p:DemoEntity {node_id:\'PROD-DEMO-A\'})\n                MATCH (doc:ObjectResource {node_id:\'OBJ-DOC-001\'})\n                MERGE (p)-[:hasAttachment {relation:\'hasAttachment\', source:\'ontology_relation_rules\', ontology_version_id:$ontology_version_id}]->(doc)',1,11);
/*!40000 ALTER TABLE `ontology_relation_rules` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ontology_relations`
--

DROP TABLE IF EXISTS `ontology_relations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ontology_relations` (
  `No.` text,
  `关系属性名称` text,
  `概念描述(Domain->Range)` text,
  `领域意义与寻优作用` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ontology_relations`
--

LOCK TABLES `ontology_relations` WRITE;
/*!40000 ALTER TABLE `ontology_relations` DISABLE KEYS */;
INSERT INTO `ontology_relations` VALUES ('1','hasComponent','Product/Assembly->Assembly/Part','表达飞机BOM的层级拆解与物理包容关系。'),('2','hasIndividual','Product/Resource->Instance','虚实映射桥梁，将设计图纸类映射到车间携带编号的物理实物。'),('3','hasModel','Product/Resource->DigitalModel','替代臃肿文件，作为指向MinIO对象存储的轻量级地址指针。'),('6','requiresProcess','Part/Assembly->Process','建立物理结构与标准工艺规程的硬映射。'),('7','requiresResource','Process->Capability/Resource','表达标准工艺对资源大类或能力的需求（含所需站位类型）。'),('10','precedes_task','Task->Task','GA初始化时根据TBox模板复刻的动态任务时序链。'),('11','parallel_task','Task->Task','针对具体实例化工单生效的同步排程约束。'),('12','operatesOn','Task->Instance','建立具体调度工单与单架次物理实体的直接作用映射。'),('13','allocatedTo','Task->Equipment/Station','GA求解输出的最优资源分配结果（含具体设备与站位占用）。');
/*!40000 ALTER TABLE `ontology_relations` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ontology_versions`
--

DROP TABLE IF EXISTS `ontology_versions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ontology_versions` (
  `ontology_version_id` varchar(64) NOT NULL,
  `bucket` varchar(64) NOT NULL,
  `object_key` varchar(255) NOT NULL,
  `storage_url` varchar(512) NOT NULL,
  `file_hash` varchar(128) NOT NULL,
  `is_active` tinyint NOT NULL DEFAULT '1',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `description` text,
  PRIMARY KEY (`ontology_version_id`),
  KEY `idx_ontology_active` (`is_active`,`ontology_version_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ontology_versions`
--

LOCK TABLES `ontology_versions` WRITE;
/*!40000 ALTER TABLE `ontology_versions` DISABLE KEYS */;
INSERT INTO `ontology_versions` VALUES ('DMO-V1','aero-ontology','data-management-demo-ontology-v1.owl','minio://aero-ontology/data-management-demo-ontology-v1.owl','3fdfabafd3aa966df5a7948e5f05bca2e556a623e5ebebff5daa3a84c3917a3a',1,'2026-05-27 01:39:44','数据管理 Demo 专用本体和映射规则');
/*!40000 ALTER TABLE `ontology_versions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `panel_generation_source`
--

DROP TABLE IF EXISTS `panel_generation_source`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `panel_generation_source` (
  `source_id` int NOT NULL AUTO_INCREMENT,
  `source_schema` varchar(64) NOT NULL,
  `source_table` varchar(64) NOT NULL,
  `fixture_id` varchar(64) NOT NULL,
  `sortie_code` varchar(64) NOT NULL,
  `source_task_id` int NOT NULL,
  `hole_count` int NOT NULL,
  `first_hole_id` int NOT NULL,
  `last_hole_id` int NOT NULL,
  `generated_panel_id` varchar(64) DEFAULT NULL,
  `generated_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`source_id`),
  UNIQUE KEY `uk_panel_source` (`source_schema`,`source_table`,`fixture_id`,`sortie_code`,`source_task_id`)
) ENGINE=InnoDB AUTO_INCREMENT=67 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `panel_generation_source`
--

LOCK TABLES `panel_generation_source` WRITE;
/*!40000 ALTER TABLE `panel_generation_source` DISABLE KEYS */;
INSERT INTO `panel_generation_source` VALUES (1,'ame','holeschedule','2','000000',1,191,14048,15507,NULL,NULL),(2,'ame','holeschedule','2','000000',8,13,14099,15515,NULL,NULL),(3,'ame','holeschedule','2','10123L',1,759,0,36326,NULL,NULL),(4,'ame','holeschedule','2','10123L',8,1398,5815,36637,NULL,NULL),(5,'ame','holeschedule','2','10123L',2,122,11277,17431,NULL,NULL),(6,'ame','holeschedule','2','10123LE',2,18,9568,16473,NULL,NULL),(7,'ame','holeschedule','2','10123LE',1,110,9844,36873,NULL,NULL),(8,'ame','holeschedule','2','10123LE',8,18,10101,17177,NULL,NULL),(9,'ame','holeschedule','2','R023A',1,845,7308,19608,NULL,NULL),(10,'ame','holeschedule','2','R023A',8,392,7463,17415,NULL,NULL),(11,'ame','holeschedule','2','R023B1',1,64,9231,19658,NULL,NULL),(12,'ame','holeschedule','2','R023B1',8,9,9230,19641,NULL,NULL),(13,'ame','holeschedule','2','R023C1',8,224,11825,19942,NULL,NULL),(14,'ame','holeschedule','2','R023C1',1,76,11808,18131,NULL,NULL),(15,'ame','holeschedule','2','5',0,29,0,37547,NULL,NULL),(16,'ame','holeschedule','2','5',8,11,37530,37556,NULL,NULL),(17,'ame','holeschedule','2','6',0,14,37530,37556,NULL,NULL),(18,'ame','holeschedule','2','7',2,31,0,37500,NULL,NULL),(19,'ame','holeschedule','2','7',5,99,37462,37752,NULL,NULL),(20,'ame','holeschedule','2','7',8,110,38370,39245,NULL,NULL),(21,'ame','holeschedule','2','L031A',3,4,34573,34584,NULL,NULL),(22,'ame','holeschedule','2','L031A',0,894,0,36833,NULL,NULL),(23,'ame','holeschedule','2','L031A',8,482,0,36886,NULL,NULL),(24,'ame','holeschedule','2','L031B1',2,3,36858,36868,NULL,NULL),(25,'ame','holeschedule','2','L031B1',0,27,0,36872,NULL,NULL),(26,'ame','holeschedule','2','L031B1',8,68,0,36841,NULL,NULL),(27,'ame','holeschedule','2','L031B2',3,44,0,10872,NULL,NULL),(28,'ame','holeschedule','2','L031C',8,1036,0,36673,NULL,NULL),(29,'ame','holeschedule','2','L031C',0,97,10027,16337,NULL,NULL),(30,'ame','holeschedule','2','L031D',8,366,0,36612,NULL,NULL),(31,'ame','holeschedule','2','L031E1',3,144,0,35152,NULL,NULL),(32,'ame','holeschedule','2','L031E1',8,794,0,36614,NULL,NULL),(33,'ame','holeschedule','2','L031E2',8,840,0,17451,NULL,NULL),(34,'ame','holeschedule','2','L031E3',8,54,0,16473,NULL,NULL),(35,'ame','holeschedule','2','L031E3A',0,34,0,16503,NULL,NULL),(36,'ame','holeschedule','2','L031E3A',8,124,0,16502,NULL,NULL),(37,'ame','holeschedule','2','L031E3A',5,4,0,16485,NULL,NULL),(38,'ame','holeschedule','2','L031E4',8,302,0,17463,NULL,NULL),(39,'ame','holeschedule','2','L031E4',5,3,0,34767,NULL,NULL),(40,'ame','holeschedule','2','R031A1',8,1370,0,23348,NULL,NULL),(41,'ame','holeschedule','2','R031B1',8,98,0,19658,NULL,NULL),(42,'ame','holeschedule','2','R031B2',8,47,11063,11114,NULL,NULL),(43,'ame','holeschedule','2','R031C1',8,1172,0,19942,NULL,NULL),(44,'ame','holeschedule','2','R031D1',8,294,0,17358,NULL,NULL),(45,'ame','holeschedule','2','R031D1',0,72,18920,18991,NULL,NULL),(46,'ame','holeschedule','2','R031E1',3,144,0,19063,NULL,NULL),(47,'ame','holeschedule','2','R031E1',8,795,0,19291,NULL,NULL),(48,'ame','holeschedule','2','R031E2',8,1131,0,19941,NULL,NULL),(49,'ame','holeschedule','2','R031E3',8,194,0,19922,NULL,NULL),(50,'ame','holeschedule','2','L031E1',2,45,14001,100019,NULL,NULL);
/*!40000 ALTER TABLE `panel_generation_source` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `params`
--

DROP TABLE IF EXISTS `params`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `params` (
  `paramID` text,
  `processID` text,
  `paramName` text,
  `paramValue` text,
  `unit` text,
  KEY `idx_params_process` (`processID`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `params`
--

LOCK TABLES `params` WRITE;
/*!40000 ALTER TABLE `params` DISABLE KEYS */;
INSERT INTO `params` VALUES ('PAR-DOT-1','PROC-DOT','Vel','800','mm/min'),('PAR-DOT-2','PROC-DOT','Press','0.3','MPa'),('PAR-DRILL-1','PROC-DRILL','RotVel','9000','rpm'),('PAR-DRILL-2','PROC-DRILL','FastVel','15000','mm/min'),('PAR-DRILL-3','PROC-DRILL','Deep','0.55','mm'),('PAR-MEAS-1','PROC-MEAS','Accuracy','±0.01','mm');
/*!40000 ALTER TABLE `params` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `point_info`
--

DROP TABLE IF EXISTS `point_info`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `point_info` (
  `source_file` text,
  `node_name` text,
  `index` text,
  `part_number` text,
  `x` text,
  `y` text,
  `z` text,
  `nx` text,
  `ny` text,
  `nz` text,
  `material1` text,
  `t1` text,
  `material2` text,
  `t2` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `point_info`
--

LOCK TABLES `point_info` WRITE;
/*!40000 ALTER TABLE `point_info` DISABLE KEYS */;
INSERT INTO `point_info` VALUES ('点位信息文件.xml','点.9980','0','part11','340.000','20.000','0.000','0.0000','0.0000','-1.0000','CFRTP','49.000','Al','20.000');
/*!40000 ALTER TABLE `point_info` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `process_catalog`
--

DROP TABLE IF EXISTS `process_catalog`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `process_catalog` (
  `process_id` varchar(64) NOT NULL,
  `process_code` varchar(64) NOT NULL,
  `process_name` varchar(128) NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`process_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `process_catalog`
--

LOCK TABLES `process_catalog` WRITE;
/*!40000 ALTER TABLE `process_catalog` DISABLE KEYS */;
INSERT INTO `process_catalog` VALUES ('PROC-DRILL','PROC-DRILL','机器人制孔工艺','转速、进给、压脚压力等制孔工艺参数');
/*!40000 ALTER TABLE `process_catalog` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `process_pram`
--

DROP TABLE IF EXISTS `process_pram`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `process_pram` (
  `param_id` varchar(64) NOT NULL,
  `domain_id` varchar(64) NOT NULL,
  `process_id` varchar(64) NOT NULL,
  `drill_mode` varchar(64) DEFAULT NULL,
  `diameter_mm` decimal(10,3) DEFAULT NULL,
  `spindle_speed` varchar(32) DEFAULT NULL,
  `feed_speed` varchar(32) DEFAULT NULL,
  `foot_pressure` varchar(32) DEFAULT NULL,
  `fasten_type` varchar(64) DEFAULT NULL,
  `rivet_thickness` varchar(32) DEFAULT NULL,
  `oil_injection` varchar(32) DEFAULT NULL,
  `source_task_id` int NOT NULL,
  `generated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`param_id`),
  KEY `idx_process_pram_domain` (`domain_id`),
  KEY `idx_process_pram_process` (`process_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `process_pram`
--

LOCK TABLES `process_pram` WRITE;
/*!40000 ALTER TABLE `process_pram` DISABLE KEYS */;
INSERT INTO `process_pram` VALUES ('PRAM-001','DOMAIN-001','PROC-DRILL','双边',4.200,'10000','1200','2250','NAS1097AD6-9','7.5','0.5',1,'2026-06-03 13:04:43'),('PRAM-002','DOMAIN-002','PROC-DRILL','双边',4.730,'8000','800','3000','CFBL1002AG6-AL','10','1',8,'2026-06-03 13:04:43'),('PRAM-003','DOMAIN-003','PROC-DRILL','双边',4.200,'10000','1200','2250','NAS1097AD6-9','7.5','0.5',1,'2026-06-03 13:04:43'),('PRAM-004','DOMAIN-004','PROC-DRILL','双边',4.730,'8000','800','3000','CFBL1002AG6-AL','10','1',8,'2026-06-03 13:07:54'),('PRAM-005','DOMAIN-005','PROC-DRILL','双边',4.870,'10000','1200','2250','NAS1097KE6','4','0.5',2,'2026-06-03 13:22:23');
/*!40000 ALTER TABLE `process_pram` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `processes`
--

DROP TABLE IF EXISTS `processes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `processes` (
  `processID` text,
  `processName` text,
  `equipmentID` text,
  `desc` text,
  KEY `idx_processes_equipment` (`processID`(128),`equipmentID`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `processes`
--

LOCK TABLES `processes` WRITE;
/*!40000 ALTER TABLE `processes` DISABLE KEYS */;
INSERT INTO `processes` VALUES ('PROC-DOT','DottingStep','E-DOT-01','Mark hole center'),('PROC-DRILL','DrillingStep','E-DRILL-01','Drill fastener holes'),('PROC-MEAS','HolesMeasStep','E-MEAS-01','Measure hole dia');
/*!40000 ALTER TABLE `processes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `products`
--

DROP TABLE IF EXISTS `products`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `products` (
  `product_id` varchar(64) NOT NULL,
  `product_batch` varchar(64) NOT NULL,
  `product_label` varchar(128) NOT NULL,
  `fixture_id` varchar(64) DEFAULT NULL,
  `material_profile` varchar(255) DEFAULT NULL,
  `generated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`product_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `products`
--

LOCK TABLES `products` WRITE;
/*!40000 ALTER TABLE `products` DISABLE KEYS */;
INSERT INTO `products` VALUES ('000000','000000','批次000000','2','fasten=NAS1097AD6-9; thickness=-~-; rivet_thickness=7.5','2026-06-03 11:56:59'),('10123L','10123L','批次10123L','2','fasten=NAS1097AD6-9; thickness=-~-; rivet_thickness=7.5','2026-06-03 12:14:17');
/*!40000 ALTER TABLE `products` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `resource_bindings`
--

DROP TABLE IF EXISTS `resource_bindings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `resource_bindings` (
  `binding_id` varchar(64) NOT NULL,
  `domain_id` varchar(64) NOT NULL,
  `process_id` varchar(64) NOT NULL,
  `equipment_id` varchar(64) NOT NULL,
  `binding_reason` varchar(255) NOT NULL,
  PRIMARY KEY (`binding_id`),
  KEY `idx_resource_domain` (`domain_id`),
  KEY `idx_resource_equipment` (`equipment_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `resource_bindings`
--

LOCK TABLES `resource_bindings` WRITE;
/*!40000 ALTER TABLE `resource_bindings` DISABLE KEYS */;
INSERT INTO `resource_bindings` VALUES ('BIND-001','DOMAIN-001','PROC-DRILL','E-DRILL-02','任务域按中心端映射规则分配设备');
/*!40000 ALTER TABLE `resource_bindings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `routes`
--

DROP TABLE IF EXISTS `routes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `routes` (
  `routeID` text,
  `taskID` text,
  `processID` text,
  `stepNo` text,
  KEY `idx_routes_task` (`taskID`(128),`stepNo`(32)),
  KEY `idx_routes_process` (`processID`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `routes`
--

LOCK TABLES `routes` WRITE;
/*!40000 ALTER TABLE `routes` DISABLE KEYS */;
INSERT INTO `routes` VALUES ('R1','T001','PROC-DOT','10'),('R2','T001','PROC-DRILL','20'),('R3','T001','PROC-MEAS','30'),('R4','T002','PROC-DOT','10'),('R5','T002','PROC-DRILL','20'),('R6','T002','PROC-MEAS','30');
/*!40000 ALTER TABLE `routes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sql_table_catalog`
--

DROP TABLE IF EXISTS `sql_table_catalog`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sql_table_catalog` (
  `source_file` text,
  `table_name` text,
  `column_count` text,
  `columns` text,
  `insert_rows_in_file` text,
  `note` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sql_table_catalog`
--

LOCK TABLES `sql_table_catalog` WRITE;
/*!40000 ALTER TABLE `sql_table_catalog` DISABLE KEYS */;
INSERT INTO `sql_table_catalog` VALUES ('ame_hdym1.sql','axisinfo','30','ID, VEL1, VEL2, VEL3, VEL4, VEL5, VEL6, VELX1, CURRENT1, CURRENT2, CURRENT3, CURRENT4, CURRENT5, CURRENT6','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','drillprocess','19','ID, Diameter, RotVel1, Vel1, RotVel2, Vel2, RotVel3, Vel3, SocketRotVel, SocketVel, FastVel, ReturnVel, Deep, FastenType','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','footpressinfo','12','ID, FootPress, FootOut, FootLength, NormalBeta, NormalTheata, NormalGamma, Normal1, Normal2, Normal3, Normal4, Time','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','holediameas','8','ID, Diameter, OriVol, OriPos, Advance, Deep, Vel, Time','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','holeschedule','9','ID, fixtureID, SortieCode, HoleID, TaskId, HoleOKCounts, Hole_Schedule, HoleCounts, Time','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','holesmeas','7','ID, fixtureID, SortieCode, HoleID, DiamMeasResult, CounterSink, Time','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','loginfo','7','ID, TYPE, CONTENT, USERCODE, SORTIECODE, REMARK, TIME','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','posinfo','16','ID, X, Y, Z, X1, X11, Z11, V2, V3, A1, A2, A3, A4, A5','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('ame_hdym1.sql','statusinfo','22','ID, FootOpenStatus, FootCloseStatus, CameraCoverOpenStatus, CameraCoverCloseStatus, ToolCoverOpenStatus, ToolCoverCloseStatus, ToolSOpenStatus, ToolSCloseStatus, HoleMeaOpenStatus, HoleMeaCloseStatus, SPOpenStatus, SPCloseStatus, OilOpenStatus','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','axisinfo','30','ID, VEL1, VEL2, VEL3, VEL4, VEL5, VEL6, VELX1, CURRENT1, CURRENT2, CURRENT3, CURRENT4, CURRENT5, CURRENT6','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','bindata','4','ID, NAME, DATA, Time','7','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','drillprocess','31','ID, DrillMode, Diameter, RotVel1, Vel1, RotVel2, Vel2, RotVel3, Vel3, SocketRotVel, SocketVel, FastVel, ReturnVel, Deep','17','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','footpressinfo','13','ID, FootOut, FootLength, Normal1, Normal2, Normal3, Normal4, Normal5, Normal6, NormalBeta, NormalTheata, NormalGamma, Time','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','holediameas','8','ID, Diameter, OriVol, OriPos, Advance, Deep, Vel, Time','1','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','holeschedule','9','ID, fixtureID, SortieCode, HoleID, TaskId, HoleOKCounts, Hole_Schedule, HoleCounts, Time','210064','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','holesmeas','7','ID, fixtureID, SortieCode, HoleID, DiamMeasResult, CounterSink, Time','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','loginfo','7','ID, TYPE, CONTENT, USERCODE, SORTIECODE, REMARK, TIME','7439','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','posinfo','16','ID, X1, Y1, Z1, A1, B1, X2, Y2, Z2, A2, B2, X11, Z11, X12','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名'),('amezmj1.sql','statusinfo','23','ID, ToolStatus, FootOpenStatus, FootCloseStatus, CameraCoverOpenStatus, CameraCoverCloseStatus, ToolCoverOpenStatus, ToolCoverCloseStatus, ToolSOpenStatus, ToolSCloseStatus, HoleMeaOpenStatus, HoleMeaCloseStatus, SPOpenStatus, SPCloseStatus','0','SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名');
/*!40000 ALTER TABLE `sql_table_catalog` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sync_outbox`
--

DROP TABLE IF EXISTS `sync_outbox`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sync_outbox` (
  `event_id` bigint NOT NULL AUTO_INCREMENT,
  `entity_type` varchar(64) NOT NULL,
  `entity_id` varchar(128) NOT NULL,
  `operation` enum('INSERT','UPDATE','DELETE') NOT NULL,
  `payload_json` json NOT NULL,
  `created_at` timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `synced_at` timestamp(3) NULL DEFAULT NULL,
  `sync_status` enum('PENDING','SYNCED','FAILED') NOT NULL DEFAULT 'PENDING',
  `error_message` text,
  `latency_ms` int DEFAULT NULL,
  PRIMARY KEY (`event_id`),
  KEY `idx_sync_pending` (`sync_status`,`event_id`),
  KEY `idx_sync_entity` (`entity_type`,`entity_id`)
) ENGINE=InnoDB AUTO_INCREMENT=2923 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sync_outbox`
--

LOCK TABLES `sync_outbox` WRITE;
/*!40000 ALTER TABLE `sync_outbox` DISABLE KEYS */;
INSERT INTO `sync_outbox` VALUES (2904,'Task','TASK-001','INSERT','{\"status\": \"PLANNED\", \"taskID\": \"TASK-001\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 0, \"taskCode\": \"TASK-001\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 19:56:59.000000\", \"parentTaskID\": null}','2026-06-03 11:56:59.389','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2905,'Task','TASK-002','INSERT','{\"status\": \"PLANNED\", \"taskID\": \"TASK-002\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 0, \"taskCode\": \"TASK-002\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 19:57:34.000000\", \"parentTaskID\": null}','2026-06-03 11:57:34.744','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2906,'Task','TASK-001','DELETE','{\"status\": \"PLANNED\", \"taskID\": \"TASK-001\", \"progress\": 0, \"taskCode\": \"TASK-001\", \"taskType\": \"Task\", \"productID\": \"000000\", \"deleted_at\": \"2026-06-03 20:11:20.890000\", \"parentTaskID\": null}','2026-06-03 12:11:20.890','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2907,'Task','TASK-002','DELETE','{\"status\": \"PLANNED\", \"taskID\": \"TASK-002\", \"progress\": 0, \"taskCode\": \"TASK-002\", \"taskType\": \"Task\", \"productID\": \"000000\", \"deleted_at\": \"2026-06-03 20:11:20.890000\", \"parentTaskID\": null}','2026-06-03 12:11:20.890','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2908,'Task','TASK-000000','INSERT','{\"status\": \"PLANNED\", \"taskID\": \"TASK-000000\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 0, \"taskCode\": \"TASK-000000\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 20:11:20.000000\", \"parentTaskID\": null}','2026-06-03 12:11:20.898','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2909,'Task','TASK-10123L','INSERT','{\"status\": \"PLANNED\", \"taskID\": \"TASK-10123L\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 0, \"taskCode\": \"TASK-10123L\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"10123L\", \"updated_at\": \"2026-06-03 20:14:17.000000\", \"parentTaskID\": null}','2026-06-03 12:14:17.672','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2910,'Task','TASK-10123L','UPDATE','{\"status\": \"PLANNED\", \"taskID\": \"TASK-10123L\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 0, \"taskCode\": \"TASK-10123L\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"10123L\", \"updated_at\": \"2026-06-03 20:14:17.000000\", \"parentTaskID\": null}','2026-06-03 13:07:54.756','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2911,'Task','TASK-10123L','UPDATE','{\"status\": \"PLANNED\", \"taskID\": \"TASK-10123L\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 0, \"taskCode\": \"TASK-10123L\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"10123L\", \"updated_at\": \"2026-06-03 20:14:17.000000\", \"parentTaskID\": null}','2026-06-03 13:22:23.115','2026-06-03 13:46:24.000','SYNCED',NULL,NULL),(2912,'Task','TASK-000000','UPDATE','{\"status\": \"RUNNING\", \"taskID\": \"TASK-000000\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 25, \"taskCode\": \"TASK-000000\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 21:54:16.000000\", \"parentTaskID\": null}','2026-06-03 13:54:16.567','2026-06-03 13:54:17.000','SYNCED',NULL,NULL),(2913,'Equipment','E-DRILL-02','UPDATE','{\"status\": \"BUSY\", \"capability\": \"drilling, pressure foot, spindle power collection\", \"updated_at\": \"2026-06-03 21:54:16.000000\", \"equipment_id\": \"E-DRILL-02\", \"equipment_name\": \"制孔机器人 E-DRILL-02\"}','2026-06-03 13:54:16.574','2026-06-03 13:54:17.000','SYNCED',NULL,NULL),(2914,'Task','TASK-000000','UPDATE','{\"status\": \"RUNNING\", \"taskID\": \"TASK-000000\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 50, \"taskCode\": \"TASK-000000\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 21:55:54.000000\", \"parentTaskID\": null}','2026-06-03 13:55:54.964','2026-06-03 13:55:55.000','SYNCED',NULL,NULL),(2915,'Equipment','E-DRILL-02','UPDATE','{\"status\": \"IDLE\", \"capability\": \"drilling, pressure foot, spindle power collection\", \"updated_at\": \"2026-06-03 21:55:54.000000\", \"equipment_id\": \"E-DRILL-02\", \"equipment_name\": \"制孔机器人 E-DRILL-02\"}','2026-06-03 13:55:54.965','2026-06-03 13:55:55.000','SYNCED',NULL,NULL),(2916,'Task','TASK-000000','UPDATE','{\"status\": \"RUNNING\", \"taskID\": \"TASK-000000\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 75, \"taskCode\": \"TASK-000000\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 21:57:33.000000\", \"parentTaskID\": null}','2026-06-03 13:57:33.448','2026-06-03 13:57:33.000','SYNCED',NULL,NULL),(2917,'Equipment','E-DRILL-02','UPDATE','{\"status\": \"BUSY\", \"capability\": \"drilling, pressure foot, spindle power collection\", \"updated_at\": \"2026-06-03 21:57:33.000000\", \"equipment_id\": \"E-DRILL-02\", \"equipment_name\": \"制孔机器人 E-DRILL-02\"}','2026-06-03 13:57:33.454','2026-06-03 13:57:33.000','SYNCED',NULL,NULL),(2918,'Task','TASK-000000','UPDATE','{\"status\": \"DONE\", \"taskID\": \"TASK-000000\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 100, \"taskCode\": \"TASK-000000\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 21:58:16.000000\", \"parentTaskID\": null}','2026-06-03 13:58:16.116','2026-06-03 13:58:16.000','SYNCED',NULL,NULL),(2919,'Equipment','E-DRILL-02','UPDATE','{\"status\": \"IDLE\", \"capability\": \"drilling, pressure foot, spindle power collection\", \"updated_at\": \"2026-06-03 21:58:16.000000\", \"equipment_id\": \"E-DRILL-02\", \"equipment_name\": \"制孔机器人 E-DRILL-02\"}','2026-06-03 13:58:16.120','2026-06-03 13:58:16.000','SYNCED',NULL,NULL),(2920,'Task','TASK-000000','UPDATE','{\"status\": \"RUNNING\", \"taskID\": \"TASK-000000\", \"factEnd\": null, \"planEnd\": \"2026-06-03\", \"progress\": 0, \"taskCode\": \"TASK-000000\", \"taskType\": \"Task\", \"factStart\": null, \"planStart\": \"2026-06-03\", \"productID\": \"000000\", \"updated_at\": \"2026-06-03 22:02:43.000000\", \"parentTaskID\": null}','2026-06-03 14:02:43.802','2026-06-03 14:02:44.000','SYNCED',NULL,NULL),(2921,'Equipment','E-DRILL-02','UPDATE','{\"status\": \"BUSY\", \"capability\": \"drilling, pressure foot, spindle power collection\", \"updated_at\": \"2026-06-03 22:02:43.000000\", \"equipment_id\": \"E-DRILL-02\", \"equipment_name\": \"制孔机器人 E-DRILL-02\"}','2026-06-03 14:02:43.809','2026-06-03 14:02:44.000','SYNCED',NULL,NULL),(2922,'Equipment','E-DRILL-02','UPDATE','{\"status\": \"BUSY\", \"capability\": \"drilling, pressure foot, spindle power collection\", \"updated_at\": \"2026-06-03 22:03:58.000000\", \"equipment_id\": \"E-DRILL-02\", \"equipment_name\": \"Drilling Robot 02\"}','2026-06-03 14:03:58.894',NULL,'PENDING',NULL,NULL);
/*!40000 ALTER TABLE `sync_outbox` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `task_domains`
--

DROP TABLE IF EXISTS `task_domains`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `task_domains` (
  `domain_id` varchar(64) NOT NULL,
  `domain_code` varchar(64) NOT NULL,
  `domain_name` varchar(128) NOT NULL,
  `product_id` varchar(64) NOT NULL,
  `task_id` varchar(64) NOT NULL,
  `process_id` varchar(64) NOT NULL,
  `source_id` int NOT NULL,
  `hole_count` int NOT NULL,
  `generated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`domain_id`),
  KEY `idx_task_domains_product` (`product_id`),
  KEY `idx_task_domains_task` (`task_id`),
  KEY `idx_task_domains_process` (`process_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `task_domains`
--

LOCK TABLES `task_domains` WRITE;
/*!40000 ALTER TABLE `task_domains` DISABLE KEYS */;
INSERT INTO `task_domains` VALUES ('DOMAIN-001','DOMAIN-001','任务域001','000000','TASK-000000','PROC-DRILL',1,3,'2026-06-03 11:56:59'),('DOMAIN-002','DOMAIN-002','任务域002','000000','TASK-000000','PROC-DRILL',2,3,'2026-06-03 11:57:34'),('DOMAIN-003','DOMAIN-003','任务域003','10123L','TASK-10123L','PROC-DRILL',3,3,'2026-06-03 12:14:17'),('DOMAIN-004','DOMAIN-004','任务域004','10123L','TASK-10123L','PROC-DRILL',4,3,'2026-06-03 13:07:54'),('DOMAIN-005','DOMAIN-005','任务域005','10123L','TASK-10123L','PROC-DRILL',5,3,'2026-06-03 13:22:23');
/*!40000 ALTER TABLE `task_domains` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tasks`
--

DROP TABLE IF EXISTS `tasks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tasks` (
  `taskID` text,
  `taskCode` text,
  `productID` text,
  `planStart` text,
  `planEnd` text,
  `factStart` text,
  `factEnd` text,
  `progress` int NOT NULL DEFAULT '0',
  `status` varchar(32) NOT NULL DEFAULT 'PLANNED',
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `parentTaskID` varchar(64) DEFAULT NULL,
  `taskType` varchar(32) DEFAULT NULL,
  `target_id` varchar(64) DEFAULT NULL,
  KEY `idx_tasks_product` (`productID`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tasks`
--

LOCK TABLES `tasks` WRITE;
/*!40000 ALTER TABLE `tasks` DISABLE KEYS */;
INSERT INTO `tasks` VALUES ('TASK-000000','TASK-000000','000000','2026-06-03','2026-06-03',NULL,NULL,0,'RUNNING','2026-06-03 14:02:43',NULL,'Task','000000'),('TASK-10123L','TASK-10123L','10123L','2026-06-03','2026-06-03',NULL,NULL,0,'PLANNED','2026-06-03 12:14:17',NULL,'Task','10123L');
/*!40000 ALTER TABLE `tasks` ENABLE KEYS */;
UNLOCK TABLES;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/ /*!50003 TRIGGER `trg_tasks_ai_sync` AFTER INSERT ON `tasks` FOR EACH ROW INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task',
              NEW.taskID,
              'INSERT',
              JSON_OBJECT(
                'taskID', NEW.taskID,
                'taskCode', NEW.taskCode,
                'productID', NEW.productID,
                'planStart', NEW.planStart,
                'planEnd', NEW.planEnd,
                'factStart', NEW.factStart,
                'factEnd', NEW.factEnd,
                'progress', NEW.progress,
                'status', NEW.status,
                'parentTaskID', NEW.parentTaskID,
                'taskType', NEW.taskType,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            ) */;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/ /*!50003 TRIGGER `trg_tasks_au_sync` AFTER UPDATE ON `tasks` FOR EACH ROW INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task',
              NEW.taskID,
              'UPDATE',
              JSON_OBJECT(
                'taskID', NEW.taskID,
                'taskCode', NEW.taskCode,
                'productID', NEW.productID,
                'planStart', NEW.planStart,
                'planEnd', NEW.planEnd,
                'factStart', NEW.factStart,
                'factEnd', NEW.factEnd,
                'progress', NEW.progress,
                'status', NEW.status,
                'parentTaskID', NEW.parentTaskID,
                'taskType', NEW.taskType,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            ) */;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
/*!50003 CREATE*/ /*!50017 DEFINER=`root`@`localhost`*/ /*!50003 TRIGGER `trg_tasks_bd_sync` BEFORE DELETE ON `tasks` FOR EACH ROW INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task',
              OLD.taskID,
              'DELETE',
              JSON_OBJECT(
                'taskID', OLD.taskID,
                'taskCode', OLD.taskCode,
                'productID', OLD.productID,
                'progress', OLD.progress,
                'status', OLD.status,
                'parentTaskID', OLD.parentTaskID,
                'taskType', OLD.taskType,
                'deleted_at', DATE_FORMAT(NOW(3), '%Y-%m-%d %H:%i:%s.%f')
              )
            ) */;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;

--
-- Table structure for table `xml_process_mapping`
--

DROP TABLE IF EXISTS `xml_process_mapping`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `xml_process_mapping` (
  `source_file` text,
  `process` text,
  `紧固件编号` text,
  `叠层层数` text,
  `材料类型` text,
  KEY `idx_xml_mapping_process` (`process`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `xml_process_mapping`
--

LOCK TABLES `xml_process_mapping` WRITE;
/*!40000 ALTER TABLE `xml_process_mapping` DISABLE KEYS */;
INSERT INTO `xml_process_mapping` VALUES ('工艺映射文件.xml','Process1','YSA731-05-03EE','2','CFRTP A1'),('工艺映射文件.xml','Process2','YSA731-05-04EE','2','CFRTP A1'),('工艺映射文件.xml','Process3','YSA731-05-05EE','2','CFRTP A1');
/*!40000 ALTER TABLE `xml_process_mapping` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `xml_process_params`
--

DROP TABLE IF EXISTS `xml_process_params`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `xml_process_params` (
  `source_file` text,
  `process` text,
  `孔径` text,
  `转轴转速` text,
  `进给速度` text,
  `压脚压力` text,
  `加工起始位置` text,
  KEY `idx_xml_params_process` (`process`(128))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `xml_process_params`
--

LOCK TABLES `xml_process_params` WRITE;
/*!40000 ALTER TABLE `xml_process_params` DISABLE KEYS */;
INSERT INTO `xml_process_params` VALUES ('工艺参数文件.xml','Process1','10','3000','500','20','-15'),('工艺参数文件.xml','Process2','10','2500','600','20','-15'),('工艺参数文件.xml','Process3','10','2000','500','20','-15');
/*!40000 ALTER TABLE `xml_process_params` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'data_integration_demo'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-06-04  9:06:54
