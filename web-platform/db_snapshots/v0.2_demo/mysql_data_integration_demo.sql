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
-- Table structure for table `data_collection_catalog`
--

DROP TABLE IF EXISTS `data_collection_catalog`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `data_collection_catalog` (
  `item_id` bigint NOT NULL AUTO_INCREMENT,
  `category` varchar(64) NOT NULL,
  `subgroup` varchar(64) NOT NULL,
  `item_name` varchar(128) NOT NULL,
  `storage_table` varchar(64) NOT NULL,
  `storage_field` varchar(64) NOT NULL,
  `display_mode` varchar(32) NOT NULL,
  `source_note` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`item_id`),
  UNIQUE KEY `uq_collection_item` (`category`,`subgroup`,`item_name`,`storage_table`,`storage_field`)
) ENGINE=InnoDB AUTO_INCREMENT=1190 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `data_collection_catalog`
--

LOCK TABLES `data_collection_catalog` WRITE;
/*!40000 ALTER TABLE `data_collection_catalog` DISABLE KEYS */;
INSERT INTO `data_collection_catalog` VALUES (1,'制孔设备','基坐标系','X','equipment_process_samples','coord_x','line','设备末端基坐标 X'),(2,'制孔设备','基坐标系','Y','equipment_process_samples','coord_y','line','设备末端基坐标 Y'),(3,'制孔设备','基坐标系','Z','equipment_process_samples','coord_z','line','设备末端基坐标 Z'),(4,'制孔设备','基坐标系','A','equipment_process_samples','axis_a','line','姿态轴 A'),(5,'制孔设备','基坐标系','B','equipment_process_samples','axis_b','line','姿态轴 B'),(6,'制孔设备','基坐标系','C','equipment_process_samples','axis_c','line','姿态轴 C'),(7,'制孔设备','目标位置','目标X','equipment_process_samples','target_x','line','目标位置 X'),(8,'制孔设备','目标位置','目标Y','equipment_process_samples','target_y','line','目标位置 Y'),(9,'制孔设备','目标位置','目标Z','equipment_process_samples','target_z','line','目标位置 Z'),(10,'制孔设备','余程','余程X','equipment_process_samples','remaining_x','line','剩余行程 X'),(11,'制孔设备','余程','余程Y','equipment_process_samples','remaining_y','line','剩余行程 Y'),(12,'制孔设备','余程','余程Z','equipment_process_samples','remaining_z','line','剩余行程 Z'),(13,'制孔设备','关节坐标','地轨X1','equipment_process_samples','rail_x1','line','地轨坐标'),(14,'制孔设备','关节坐标','A1','equipment_process_samples','joint_a1','line','关节 A1'),(15,'制孔设备','关节坐标','A2','equipment_process_samples','joint_a2','line','关节 A2'),(16,'制孔设备','关节坐标','A3','equipment_process_samples','joint_a3','line','关节 A3'),(17,'制孔设备','关节坐标','A4','equipment_process_samples','joint_a4','line','关节 A4'),(18,'制孔设备','关节坐标','A5','equipment_process_samples','joint_a5','line','关节 A5'),(19,'制孔设备','关节坐标','A6','equipment_process_samples','joint_a6','line','关节 A6'),(20,'制孔设备','主轴信息','主轴转速','equipment_process_samples','spindle_speed','line','主轴实时转速'),(21,'制孔设备','主轴信息','进给速度','equipment_process_samples','feed_speed','line','实时进给速度'),(22,'制孔设备','主轴信息','温度','equipment_process_samples','temperature','line','主轴温度'),(23,'制孔设备','主轴信息','负载','equipment_process_samples','load_value','line','主轴负载'),(24,'制孔设备','主轴信息','电流','equipment_process_samples','current_value','line','主轴电流'),(25,'制孔设备','主轴信息','主轴扭矩','equipment_process_samples','spindle_torque','line','主轴扭矩'),(26,'制孔设备','主轴信息','切削功率','equipment_process_samples','cutting_power','line','切削功率'),(27,'制孔设备','主轴信息','主轴长度计','equipment_process_samples','spindle_length_meter','line','长度计读数'),(28,'制孔设备','压脚信息','压力设定值','equipment_process_samples','foot_pressure_set','line','压脚压力设定'),(29,'制孔设备','压脚信息','伸出距离','equipment_process_samples','foot_extend_distance','line','压脚伸出距离'),(30,'制孔设备','压脚信息','Beta','equipment_process_samples','beta','line','压脚姿态 Beta'),(31,'制孔设备','压脚信息','Gamma','equipment_process_samples','gamma','line','压脚姿态 Gamma'),(32,'制孔设备','压脚信息','Theata','equipment_process_samples','theata','line','压脚姿态 Theata'),(33,'制孔设备','压脚信息','1#','equipment_process_samples','foot_1','line','压脚通道 1'),(34,'制孔设备','压脚信息','2#','equipment_process_samples','foot_2','line','压脚通道 2'),(35,'制孔设备','压脚信息','3#','equipment_process_samples','foot_3','line','压脚通道 3'),(36,'制孔设备','压脚信息','4#','equipment_process_samples','foot_4','line','压脚通道 4'),(37,'制孔设备','压脚信息','当前参数ID','equipment_process_samples','current_param_id','line','当前工艺参数 ID'),(38,'加工工艺参数','基础参数','ID','process_parameters','param_id','table','工艺参数主键'),(39,'加工工艺参数','基础参数','刀具编号','process_parameters','tool_id','table','关联刀具'),(40,'加工工艺参数','基础参数','公称孔径','process_parameters','nominal_diameter','table','公称孔径'),(41,'加工工艺参数','基础参数','制孔压紧力','process_parameters','press_force','table','压紧力'),(42,'加工工艺参数','基础参数','锪窝转速','process_parameters','countersink_speed','table','锪窝转速'),(43,'加工工艺参数','基础参数','锪窝进给','process_parameters','countersink_feed','table','锪窝进给'),(44,'加工工艺参数','基础参数','锪窝深度','process_parameters','countersink_depth','table','锪窝深度'),(45,'加工工艺参数','基础参数','喷油开关','process_parameters','oil_enabled','table','喷油开关'),(46,'加工工艺参数','基础参数','喷油时间','process_parameters','oil_time','table','喷油时间'),(47,'加工工艺参数','基础参数','提前量','process_parameters','advance_distance','table','提前量'),(48,'加工工艺参数','基础参数','快进','process_parameters','fast_feed','table','快进'),(49,'加工工艺参数','基础参数','快退','process_parameters','fast_return','table','快退'),(50,'加工工艺参数','基础参数','慢退速度','process_parameters','slow_return_speed','table','慢退速度'),(51,'加工工艺参数','层参数','层主轴转速/进给/厚度/材料/钻透量/啄钻参数','process_layer_parameters','layer_no','table','第一到第四层参数'),(52,'刀具信息','刀具属性','刀具编号/直径/刃长/寿命/阈值','tools','tool_id','table','刀具台账'),(53,'工装信息','工装属性','坐标/速度/建站基准点/定位器坐标/压脚压力/吸盘压力','fixtures','fixture_id','table','工装台账'),(54,'工件信息','孔特征','三维数模/孔编号/孔坐标/孔法向/孔径/基准孔/原始孔/修正孔/建站孔/偏差/工艺编号','hole_features','hole_id','table','工件孔特征');
/*!40000 ALTER TABLE `data_collection_catalog` ENABLE KEYS */;
UNLOCK TABLES;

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
-- Table structure for table `equipment_process_samples`
--

DROP TABLE IF EXISTS `equipment_process_samples`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `equipment_process_samples` (
  `sample_id` bigint NOT NULL AUTO_INCREMENT,
  `equipment_id` varchar(64) NOT NULL,
  `task_id` varchar(64) DEFAULT NULL,
  `domain_id` varchar(64) DEFAULT NULL,
  `hole_id` varchar(96) DEFAULT NULL,
  `sample_time` timestamp(3) NOT NULL,
  `coord_x` decimal(12,3) DEFAULT NULL,
  `coord_y` decimal(12,3) DEFAULT NULL,
  `coord_z` decimal(12,3) DEFAULT NULL,
  `axis_a` decimal(12,3) DEFAULT NULL,
  `axis_b` decimal(12,3) DEFAULT NULL,
  `axis_c` decimal(12,3) DEFAULT NULL,
  `target_x` decimal(12,3) DEFAULT NULL,
  `target_y` decimal(12,3) DEFAULT NULL,
  `target_z` decimal(12,3) DEFAULT NULL,
  `remaining_x` decimal(12,3) DEFAULT NULL,
  `remaining_y` decimal(12,3) DEFAULT NULL,
  `remaining_z` decimal(12,3) DEFAULT NULL,
  `rail_x1` decimal(12,3) DEFAULT NULL,
  `joint_a1` decimal(12,3) DEFAULT NULL,
  `joint_a2` decimal(12,3) DEFAULT NULL,
  `joint_a3` decimal(12,3) DEFAULT NULL,
  `joint_a4` decimal(12,3) DEFAULT NULL,
  `joint_a5` decimal(12,3) DEFAULT NULL,
  `joint_a6` decimal(12,3) DEFAULT NULL,
  `spindle_speed` decimal(12,3) DEFAULT NULL,
  `feed_speed` decimal(12,3) DEFAULT NULL,
  `temperature` decimal(12,3) DEFAULT NULL,
  `load_value` decimal(12,3) DEFAULT NULL,
  `current_value` decimal(12,3) DEFAULT NULL,
  `spindle_torque` decimal(12,3) DEFAULT NULL,
  `cutting_power` decimal(12,3) DEFAULT NULL,
  `spindle_length_meter` decimal(12,3) DEFAULT NULL,
  `foot_pressure_set` decimal(12,3) DEFAULT NULL,
  `foot_extend_distance` decimal(12,3) DEFAULT NULL,
  `beta` decimal(12,3) DEFAULT NULL,
  `gamma` decimal(12,3) DEFAULT NULL,
  `theata` decimal(12,3) DEFAULT NULL,
  `foot_1` decimal(12,3) DEFAULT NULL,
  `foot_2` decimal(12,3) DEFAULT NULL,
  `foot_3` decimal(12,3) DEFAULT NULL,
  `foot_4` decimal(12,3) DEFAULT NULL,
  `current_param_id` varchar(64) DEFAULT NULL,
  PRIMARY KEY (`sample_id`),
  KEY `idx_equipment_time` (`equipment_id`,`sample_time`),
  KEY `idx_domain_time` (`domain_id`,`sample_time`),
  KEY `idx_hole_time` (`hole_id`,`sample_time`)
) ENGINE=InnoDB AUTO_INCREMENT=129 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `equipment_process_samples`
--

LOCK TABLES `equipment_process_samples` WRITE;
/*!40000 ALTER TABLE `equipment_process_samples` DISABLE KEYS */;
INSERT INTO `equipment_process_samples` VALUES (1,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:01.000',1200.000,450.000,861.500,0.000,0.200,0.000,1260.000,452.000,858.000,60.000,12.000,7.000,500.000,10.000,20.800,30.000,40.500,50.000,60.300,2450.000,615.000,42.000,65.000,12.500,18.000,1.800,128.000,20.000,8.000,0.200,0.320,0.400,19.500,20.300,19.800,20.250,'PARAM-DEMO-001'),(2,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:03.000',1200.800,450.249,861.488,0.012,0.198,0.003,1260.000,452.000,858.000,59.350,11.880,6.920,501.600,10.150,20.794,30.044,40.500,50.012,60.300,2464.961,614.727,42.187,65.500,12.488,18.274,1.844,128.020,20.000,8.031,0.202,0.320,0.401,19.537,20.298,19.816,20.250,'PARAM-DEMO-001'),(3,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:05.000',1201.600,450.495,861.453,0.025,0.194,0.006,1260.000,452.000,858.000,58.700,11.760,6.840,503.200,10.297,20.775,30.087,40.498,50.025,60.300,2479.688,613.912,42.374,65.997,12.453,18.544,1.887,128.040,20.000,8.062,0.205,0.319,0.402,19.574,20.294,19.831,20.248,'PARAM-DEMO-001'),(4,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:07.000',1202.400,450.733,861.396,0.037,0.186,0.009,1260.000,452.000,858.000,58.050,11.640,6.760,504.800,10.440,20.744,30.130,40.496,50.037,60.299,2493.953,612.568,42.559,66.491,12.396,18.806,1.928,128.060,20.000,8.092,0.207,0.319,0.404,19.610,20.286,19.847,20.246,'PARAM-DEMO-001'),(5,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:09.000',1203.200,450.959,861.316,0.048,0.176,0.012,1260.000,452.000,858.000,57.400,11.520,6.680,506.400,10.575,20.702,30.173,40.493,50.050,60.299,2507.531,610.715,42.742,66.979,12.316,19.055,1.968,128.080,20.000,8.120,0.210,0.318,0.405,19.644,20.276,19.862,20.242,'PARAM-DEMO-001'),(6,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:11.000',1204.000,451.170,861.216,0.059,0.162,0.015,1260.000,452.000,858.000,56.750,11.400,6.600,508.000,10.702,20.649,30.215,40.489,50.062,60.298,2520.212,608.384,42.922,67.460,12.216,19.287,2.005,128.100,20.000,8.146,0.212,0.316,0.406,19.676,20.262,19.877,20.238,'PARAM-DEMO-001'),(7,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:13.000',1204.800,451.363,861.098,0.068,0.146,0.018,1260.000,452.000,858.000,56.100,11.280,6.520,509.600,10.818,20.585,30.256,40.484,50.075,60.297,2531.797,605.609,43.099,67.930,12.098,19.500,2.039,128.120,20.000,8.170,0.214,0.315,0.407,19.704,20.246,19.892,20.233,'PARAM-DEMO-001'),(8,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:15.000',1205.600,451.535,860.961,0.077,0.128,0.021,1260.000,452.000,858.000,55.450,11.160,6.440,511.200,10.921,20.513,30.297,40.479,50.087,60.295,2542.105,602.435,43.271,68.389,11.961,19.689,2.069,128.140,20.000,8.192,0.215,0.313,0.408,19.730,20.228,19.906,20.226,'PARAM-DEMO-001'),(9,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:17.000',1206.400,451.683,860.810,0.084,0.108,0.024,1260.000,452.000,858.000,54.800,11.040,6.360,512.800,11.010,20.432,30.336,40.472,50.099,60.294,2550.977,598.911,43.438,68.835,11.810,19.851,2.095,128.160,20.000,8.210,0.217,0.311,0.410,19.752,20.208,19.920,20.219,'PARAM-DEMO-001'),(10,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:19.000',1207.200,451.805,860.647,0.090,0.086,0.027,1260.000,452.000,858.000,54.150,10.920,6.280,514.400,11.083,20.345,30.373,40.465,50.111,60.292,2558.272,595.091,43.600,69.266,11.647,19.985,2.116,128.180,20.000,8.226,0.218,0.309,0.411,19.771,20.186,19.933,20.211,'PARAM-DEMO-001'),(11,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:21.000',1208.000,451.898,860.473,0.095,0.063,0.029,1260.000,452.000,858.000,53.500,10.800,6.200,516.000,11.139,20.252,30.410,40.457,50.123,60.291,2563.878,591.036,43.755,69.681,11.473,20.088,2.132,128.200,20.000,8.237,0.219,0.306,0.412,19.785,20.163,19.946,20.203,'PARAM-DEMO-001'),(12,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:23.000',1208.800,451.962,860.292,0.098,0.039,0.032,1260.000,452.000,858.000,52.850,10.680,6.120,517.600,11.177,20.156,30.444,40.448,50.135,60.289,2567.707,586.809,43.904,70.077,11.292,20.158,2.143,128.220,20.000,8.245,0.220,0.304,0.413,19.794,20.139,19.959,20.193,'PARAM-DEMO-001'),(13,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:25.000',1209.600,451.995,860.106,0.100,0.014,0.034,1260.000,452.000,858.000,52.200,10.560,6.040,519.200,11.197,20.057,30.477,40.439,50.147,60.287,2569.699,582.476,44.045,70.453,11.106,20.194,2.149,128.240,20.000,8.249,0.220,0.301,0.414,19.799,20.114,19.970,20.183,'PARAM-DEMO-001'),(14,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:27.000',1210.400,451.997,859.919,0.100,-0.011,0.036,1260.000,452.000,858.000,51.550,10.440,5.960,520.800,11.198,19.957,30.508,40.428,50.158,60.284,2569.824,578.104,44.178,70.808,10.919,20.197,2.149,128.260,20.000,8.250,0.220,0.299,0.415,19.800,20.089,19.982,20.172,'PARAM-DEMO-001'),(15,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:29.000',1211.200,451.968,859.733,0.098,-0.036,0.038,1260.000,452.000,858.000,50.900,10.320,5.880,522.400,11.181,19.857,30.537,40.417,50.169,60.282,2568.078,573.761,44.303,71.140,10.733,20.165,2.144,128.280,20.000,8.246,0.220,0.296,0.415,19.795,20.064,19.992,20.160,'PARAM-DEMO-001'),(16,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:31.000',1212.000,451.908,859.551,0.095,-0.060,0.040,1260.000,452.000,858.000,50.250,10.200,5.800,524.000,11.145,19.760,30.564,40.405,50.181,60.279,2564.490,569.516,44.418,71.449,10.551,20.099,2.134,128.300,20.000,8.239,0.219,0.294,0.416,19.786,20.040,20.002,20.148,'PARAM-DEMO-001'),(17,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:33.000',1212.800,451.819,859.376,0.091,-0.083,0.042,1260.000,452.000,858.000,49.600,10.080,5.720,525.600,11.091,19.667,30.589,40.393,50.192,60.276,2559.116,565.435,44.524,71.732,10.376,20.000,2.118,128.320,20.000,8.227,0.218,0.292,0.417,19.773,20.017,20.010,20.135,'PARAM-DEMO-001'),(18,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:35.000',1213.600,451.701,859.211,0.085,-0.105,0.044,1260.000,452.000,858.000,48.950,9.960,5.640,527.200,11.020,19.579,30.612,40.380,50.203,60.273,2552.038,561.581,44.621,71.989,10.211,19.871,2.098,128.340,20.000,8.213,0.217,0.289,0.417,19.755,19.995,20.018,20.122,'PARAM-DEMO-001'),(19,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:37.000',1214.400,451.556,859.058,0.078,-0.126,0.045,1260.000,452.000,858.000,48.300,9.840,5.560,528.800,10.934,19.497,30.632,40.366,50.213,60.270,2543.369,558.014,44.707,72.218,10.058,19.712,2.072,128.360,20.000,8.195,0.216,0.287,0.418,19.733,19.974,20.026,20.108,'PARAM-DEMO-001'),(20,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:39.000',1215.200,451.387,858.920,0.069,-0.144,0.046,1260.000,452.000,858.000,47.650,9.720,5.480,530.400,10.832,19.424,30.649,40.351,50.224,60.267,2533.242,554.790,44.782,72.419,9.920,19.526,2.043,128.380,20.000,8.173,0.214,0.286,0.419,19.708,19.956,20.032,20.093,'PARAM-DEMO-001'),(21,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:41.000',1216.000,451.197,858.798,0.060,-0.160,0.047,1260.000,452.000,858.000,47.000,9.600,5.400,532.000,10.718,19.359,30.664,40.336,50.234,60.263,2521.817,551.960,44.847,72.592,9.798,19.317,2.009,128.400,20.000,8.150,0.212,0.284,0.419,19.680,19.940,20.037,20.079,'PARAM-DEMO-001'),(22,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:43.000',1216.800,450.988,858.696,0.049,-0.174,0.048,1260.000,452.000,858.000,46.350,9.480,5.320,533.600,10.593,19.304,30.677,40.320,50.244,60.260,2509.270,549.567,44.900,72.735,9.696,19.087,1.973,128.420,20.000,8.123,0.210,0.283,0.419,19.648,19.926,20.042,20.064,'PARAM-DEMO-001'),(23,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:45.000',1217.600,450.763,858.614,0.038,-0.185,0.049,1260.000,452.000,858.000,45.700,9.360,5.240,535.200,10.458,19.261,30.687,40.304,50.254,60.256,2495.799,547.649,44.943,72.847,9.614,18.840,1.934,128.440,20.000,8.095,0.208,0.282,0.420,19.614,19.915,20.045,20.049,'PARAM-DEMO-001'),(24,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:47.000',1218.400,450.527,858.553,0.026,-0.193,0.050,1260.000,452.000,858.000,45.050,9.240,5.160,536.800,10.316,19.228,30.694,40.287,50.263,60.252,2481.614,546.236,44.973,72.929,9.553,18.580,1.892,128.460,20.000,8.066,0.205,0.281,0.420,19.579,19.907,20.048,20.033,'PARAM-DEMO-001'),(25,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:49.000',1219.200,450.282,858.515,0.014,-0.198,0.050,1260.000,452.000,858.000,44.400,9.120,5.080,538.400,10.169,19.208,30.698,40.270,50.273,60.248,2466.934,545.350,44.992,72.980,9.515,18.310,1.849,128.480,20.000,8.035,0.203,0.280,0.420,19.542,19.902,20.049,20.018,'PARAM-DEMO-001'),(26,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:51.000',1220.000,450.033,858.500,0.002,-0.200,0.050,1260.000,452.000,858.000,43.750,9.000,5.000,540.000,10.020,19.200,30.700,40.252,50.282,60.243,2451.991,545.005,45.000,73.000,9.500,18.037,1.806,128.500,20.000,8.004,0.200,0.280,0.420,19.505,19.900,20.050,20.002,'PARAM-DEMO-001'),(27,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:53.000',1220.800,449.784,858.509,-0.011,-0.199,0.050,1260.000,452.000,858.000,43.100,8.880,4.920,541.600,9.870,19.205,30.699,40.234,50.290,60.239,2437.017,545.205,44.996,72.988,9.509,17.762,1.762,128.520,20.000,7.973,0.198,0.280,0.420,19.468,19.901,20.050,19.986,'PARAM-DEMO-001'),(28,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:05:55.000',1221.600,449.537,858.541,-0.023,-0.195,0.050,1260.000,452.000,858.000,42.450,8.760,4.840,543.200,9.722,19.222,30.695,40.216,50.299,60.234,2422.245,545.949,44.980,72.946,9.541,17.491,1.719,128.540,20.000,7.942,0.195,0.281,0.420,19.431,19.905,20.048,19.971,'PARAM-DEMO-001'),(29,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:05:57.000',1222.400,449.298,858.595,-0.035,-0.187,0.049,1260.000,452.000,858.000,41.800,8.640,4.760,544.800,9.579,19.251,30.689,40.197,50.307,60.229,2407.906,547.224,44.952,72.872,9.595,17.228,1.677,128.560,20.000,7.912,0.193,0.281,0.420,19.395,19.913,20.046,19.955,'PARAM-DEMO-001'),(30,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:05:59.000',1223.200,449.070,858.672,-0.046,-0.177,0.049,1260.000,452.000,858.000,41.150,8.520,4.680,546.400,9.442,19.292,30.680,40.177,50.315,60.225,2394.224,549.010,44.913,72.767,9.672,16.977,1.637,128.580,20.000,7.884,0.191,0.282,0.419,19.361,19.923,20.043,19.940,'PARAM-DEMO-001'),(31,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:01.000',1224.000,448.857,858.769,-0.057,-0.164,0.048,1260.000,452.000,858.000,40.500,8.400,4.600,548.000,9.314,19.344,30.668,40.158,50.322,60.220,2381.413,551.280,44.862,72.633,9.769,16.743,1.600,128.600,20.000,7.857,0.189,0.284,0.419,19.329,19.936,20.039,19.925,'PARAM-DEMO-001'),(32,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:03.000',1224.800,448.661,858.886,-0.067,-0.149,0.047,1260.000,452.000,858.000,39.850,8.280,4.520,549.600,9.197,19.406,30.653,40.138,50.330,60.214,2369.671,553.999,44.801,72.468,9.886,16.527,1.566,128.620,20.000,7.833,0.187,0.285,0.419,19.299,19.951,20.033,19.910,'PARAM-DEMO-001'),(33,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:05.000',1225.600,448.486,859.020,-0.076,-0.131,0.045,1260.000,452.000,858.000,39.200,8.160,4.440,551.200,9.092,19.477,30.637,40.118,50.337,60.209,2359.184,557.122,44.728,72.274,10.020,16.335,1.535,128.640,20.000,7.811,0.185,0.287,0.418,19.273,19.969,20.027,19.896,'PARAM-DEMO-001'),(34,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:07.000',1226.400,448.335,859.169,-0.083,-0.111,0.044,1260.000,452.000,858.000,38.550,8.040,4.360,552.800,9.001,19.557,30.617,40.097,50.343,60.204,2350.113,560.603,44.645,72.052,10.169,16.169,1.509,128.660,20.000,7.792,0.183,0.289,0.418,19.250,19.989,20.020,19.882,'PARAM-DEMO-001'),(35,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:09.000',1227.200,448.210,859.331,-0.089,-0.089,0.043,1260.000,452.000,858.000,37.900,7.920,4.280,554.400,8.926,19.643,30.595,40.077,50.349,60.198,2342.601,564.387,44.551,71.803,10.331,16.031,1.487,128.680,20.000,7.776,0.182,0.291,0.417,19.232,20.011,20.013,19.868,'PARAM-DEMO-001'),(36,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:11.000',1228.000,448.113,859.503,-0.094,-0.066,0.041,1260.000,452.000,858.000,37.250,7.800,4.200,556.000,8.868,19.735,30.571,40.056,50.355,60.192,2336.765,568.414,44.447,71.526,10.503,15.924,1.470,128.700,20.000,7.764,0.181,0.293,0.416,19.217,20.034,20.004,19.855,'PARAM-DEMO-001'),(37,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:13.000',1228.800,448.045,859.684,-0.098,-0.042,0.039,1260.000,452.000,858.000,36.600,7.680,4.120,557.600,8.827,19.831,30.545,40.035,50.361,60.186,2332.696,572.622,44.334,71.225,10.684,15.849,1.458,128.720,20.000,7.756,0.180,0.296,0.416,19.207,20.058,19.995,19.843,'PARAM-DEMO-001'),(38,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:15.000',1229.600,448.008,859.869,-0.100,-0.017,0.037,1260.000,452.000,858.000,35.950,7.560,4.040,559.200,8.805,19.930,30.516,40.015,50.366,60.181,2330.458,576.945,44.212,70.899,10.869,15.808,1.451,128.740,20.000,7.751,0.180,0.298,0.415,19.201,20.083,19.984,19.831,'PARAM-DEMO-001'),(39,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:17.000',1230.400,448.001,860.056,-0.100,0.008,0.035,1260.000,452.000,858.000,35.300,7.440,3.960,560.800,8.801,20.030,30.486,39.994,50.371,60.175,2330.085,581.316,44.081,70.549,11.056,15.802,1.450,128.760,20.000,7.750,0.180,0.301,0.414,19.200,20.108,19.973,19.820,'PARAM-DEMO-001'),(40,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:19.000',1231.200,448.026,860.243,-0.099,0.032,0.032,1260.000,452.000,858.000,34.650,7.320,3.880,562.400,8.816,20.130,30.453,39.973,50.375,60.168,2331.583,585.666,43.942,70.179,11.243,15.829,1.455,128.780,20.000,7.753,0.180,0.303,0.413,19.204,20.132,19.962,19.809,'PARAM-DEMO-001'),(41,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:21.000',1232.000,448.082,860.425,-0.096,0.057,0.030,1260.000,452.000,858.000,34.000,7.200,3.800,564.000,8.849,20.227,30.419,39.952,50.380,60.162,2334.929,589.928,43.795,69.788,11.425,15.890,1.464,128.800,20.000,7.760,0.181,0.306,0.412,19.212,20.157,19.950,19.800,'PARAM-DEMO-001'),(42,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:23.000',1232.800,448.168,860.602,-0.092,0.080,0.027,1260.000,452.000,858.000,33.350,7.080,3.720,565.600,8.901,20.321,30.383,39.931,50.383,60.156,2340.071,594.035,43.642,69.378,11.602,15.985,1.479,128.820,20.000,7.771,0.182,0.308,0.411,19.225,20.180,19.937,19.791,'PARAM-DEMO-001'),(43,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:25.000',1233.600,448.282,860.768,-0.086,0.102,0.025,1260.000,452.000,858.000,32.700,6.960,3.640,567.200,8.969,20.410,30.346,39.911,50.387,60.149,2346.928,597.923,43.482,68.951,11.768,16.110,1.499,128.840,20.000,7.785,0.183,0.310,0.410,19.242,20.202,19.923,19.783,'PARAM-DEMO-001'),(44,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:27.000',1234.400,448.423,860.923,-0.079,0.123,0.022,1260.000,452.000,858.000,32.050,6.840,3.560,568.800,9.054,20.492,30.307,39.890,50.390,60.143,2355.393,601.531,43.316,68.509,11.923,16.266,1.524,128.860,20.000,7.803,0.184,0.312,0.409,19.263,20.223,19.910,19.775,'PARAM-DEMO-001'),(45,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:29.000',1235.200,448.589,861.063,-0.071,0.142,0.019,1260.000,452.000,858.000,31.400,6.720,3.480,570.400,9.153,20.567,30.267,39.870,50.392,60.136,2365.335,604.803,43.145,68.053,12.063,16.448,1.553,128.880,20.000,7.824,0.186,0.314,0.408,19.288,20.242,19.895,19.769,'PARAM-DEMO-001'),(46,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:31.000',1236.000,448.777,861.187,-0.061,0.158,0.016,1260.000,452.000,858.000,30.750,6.600,3.400,572.000,9.266,20.633,30.226,39.850,50.395,60.129,2376.598,607.689,42.970,67.585,12.187,16.654,1.586,128.900,20.000,7.847,0.188,0.316,0.406,19.316,20.258,19.881,19.763,'PARAM-DEMO-001'),(47,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:33.000',1236.800,448.983,861.292,-0.051,0.172,0.013,1260.000,452.000,858.000,30.100,6.480,3.320,573.600,9.390,20.689,30.184,39.830,50.396,60.123,2389.007,610.142,42.790,67.108,12.292,16.882,1.622,128.920,20.000,7.873,0.190,0.317,0.405,19.348,20.272,19.866,19.759,'PARAM-DEMO-001'),(48,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:35.000',1237.600,449.206,861.377,-0.040,0.184,0.010,1260.000,452.000,858.000,29.450,6.360,3.240,575.200,9.524,20.734,30.142,39.811,50.398,60.116,2402.367,612.124,42.608,66.621,12.377,17.127,1.661,128.940,20.000,7.901,0.192,0.318,0.404,19.381,20.284,19.851,19.755,'PARAM-DEMO-001'),(49,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:37.000',1238.400,449.441,861.440,-0.028,0.192,0.007,1260.000,452.000,858.000,28.800,6.240,3.160,576.800,9.665,20.768,30.099,39.792,50.399,60.109,2416.470,613.606,42.423,66.129,12.440,17.385,1.702,128.960,20.000,7.930,0.194,0.319,0.403,19.416,20.292,19.835,19.753,'PARAM-DEMO-001'),(50,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:39.000',1239.200,449.685,861.481,-0.016,0.198,0.004,1260.000,452.000,858.000,28.150,6.120,3.080,578.400,9.811,20.790,30.055,39.773,50.400,60.102,2431.097,614.563,42.237,65.632,12.481,17.653,1.745,128.980,20.000,7.961,0.197,0.320,0.402,19.453,20.298,19.820,19.751,'PARAM-DEMO-001'),(51,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:41.000',1240.000,449.934,861.499,-0.003,0.200,0.001,1260.000,452.000,858.000,27.500,6.000,3.000,580.000,9.960,20.800,30.012,39.755,50.400,60.095,2446.018,614.981,42.050,65.133,12.499,17.927,1.788,129.000,20.000,7.992,0.199,0.320,0.400,19.490,20.300,19.804,19.750,'PARAM-DEMO-001'),(52,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:43.000',1240.800,450.183,861.494,0.009,0.199,-0.002,1260.000,452.000,858.000,26.850,5.880,2.920,581.600,10.110,20.797,29.968,39.737,50.400,60.087,2461.002,614.853,41.862,64.633,12.494,18.202,1.832,129.020,20.000,8.023,0.202,0.320,0.399,19.528,20.299,19.789,19.750,'PARAM-DEMO-001'),(53,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:45.000',1241.600,450.430,861.465,0.022,0.195,-0.005,1260.000,452.000,858.000,26.200,5.760,2.840,583.200,10.258,20.781,29.924,39.719,50.399,60.080,2475.814,614.181,41.675,64.134,12.465,18.473,1.875,129.040,20.000,8.054,0.204,0.320,0.398,19.565,20.295,19.773,19.751,'PARAM-DEMO-001'),(54,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:47.000',1242.400,450.670,861.413,0.034,0.188,-0.009,1260.000,452.000,858.000,25.550,5.640,2.760,584.800,10.402,20.754,29.881,39.702,50.399,60.073,2490.224,612.975,41.490,63.639,12.413,18.737,1.917,129.060,20.000,8.084,0.207,0.319,0.397,19.601,20.288,19.757,19.754,'PARAM-DEMO-001'),(55,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:49.000',1243.200,450.900,861.340,0.045,0.179,-0.012,1260.000,452.000,858.000,24.900,5.520,2.680,586.400,10.540,20.714,29.838,39.686,50.397,60.066,2504.005,611.255,41.306,63.150,12.340,18.990,1.958,129.080,20.000,8.113,0.209,0.318,0.395,19.635,20.279,19.742,19.757,'PARAM-DEMO-001'),(56,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:51.000',1244.000,451.116,861.245,0.056,0.166,-0.015,1260.000,452.000,858.000,24.250,5.400,2.600,588.000,10.669,20.664,29.796,39.670,50.396,60.058,2516.944,609.048,41.125,62.667,12.245,19.227,1.995,129.100,20.000,8.139,0.211,0.317,0.394,19.667,20.266,19.727,19.761,'PARAM-DEMO-001'),(57,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:53.000',1244.800,451.314,861.131,0.066,0.151,-0.018,1260.000,452.000,858.000,23.600,5.280,2.520,589.600,10.788,20.603,29.754,39.655,50.394,60.051,2528.838,606.387,40.948,62.194,12.131,19.445,2.030,129.120,20.000,8.164,0.213,0.315,0.393,19.697,20.251,19.712,19.766,'PARAM-DEMO-001'),(58,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:06:55.000',1245.600,451.492,860.999,0.075,0.133,-0.020,1260.000,452.000,858.000,22.950,5.160,2.440,591.200,10.895,20.533,29.714,39.640,50.391,60.044,2539.502,603.314,40.774,61.731,11.999,19.641,2.061,129.140,20.000,8.186,0.215,0.313,0.392,19.724,20.233,19.698,19.772,'PARAM-DEMO-001'),(59,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:06:57.000',1246.400,451.646,860.852,0.082,0.114,-0.023,1260.000,452.000,858.000,22.300,5.040,2.360,592.800,10.988,20.454,29.675,39.626,50.388,60.036,2548.770,599.877,40.606,61.282,11.852,19.811,2.088,129.160,20.000,8.206,0.216,0.311,0.391,19.747,20.214,19.684,19.779,'PARAM-DEMO-001'),(60,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:06:59.000',1247.200,451.775,860.691,0.089,0.092,-0.026,1260.000,452.000,858.000,21.650,4.920,2.280,594.400,11.065,20.369,29.637,39.612,50.385,60.029,2556.496,596.131,40.442,60.846,11.691,19.952,2.111,129.180,20.000,8.222,0.218,0.309,0.390,19.766,20.192,19.670,19.786,'PARAM-DEMO-001'),(61,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:07:01.000',1248.000,451.876,860.520,0.094,0.069,-0.029,1260.000,452.000,858.000,21.000,4.800,2.200,596.000,11.126,20.277,29.600,39.599,50.382,60.021,2562.560,592.132,40.285,60.428,11.520,20.064,2.128,129.200,20.000,8.234,0.219,0.307,0.389,19.781,20.169,19.657,19.795,'PARAM-DEMO-001'),(62,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:07:03.000',1248.800,451.948,860.340,0.097,0.045,-0.031,1260.000,452.000,858.000,20.350,4.680,2.120,597.600,11.169,20.182,29.565,39.587,50.378,60.014,2566.868,587.945,40.135,60.026,11.340,20.143,2.141,129.220,20.000,8.243,0.219,0.305,0.388,19.792,20.145,19.645,19.804,'PARAM-DEMO-001'),(63,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:07:05.000',1249.600,451.989,860.156,0.099,0.021,-0.033,1260.000,452.000,858.000,19.700,4.560,2.040,599.200,11.194,20.083,29.531,39.576,50.373,60.006,2569.352,583.633,39.992,59.645,11.156,20.188,2.148,129.240,20.000,8.249,0.220,0.302,0.387,19.798,20.121,19.633,19.814,'PARAM-DEMO-001'),(64,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:07:07.000',1250.400,452.000,859.968,0.100,-0.004,-0.036,1260.000,452.000,858.000,19.050,4.440,1.960,600.800,11.200,19.983,29.500,39.565,50.369,59.999,2569.973,579.264,39.857,59.284,10.968,20.200,2.150,129.260,20.000,8.250,0.220,0.300,0.386,19.800,20.096,19.621,19.825,'PARAM-DEMO-001'),(65,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:07:09.000',1251.200,451.979,859.782,0.099,-0.029,-0.038,1260.000,452.000,858.000,18.400,4.320,1.880,602.400,11.187,19.884,29.470,39.555,50.364,59.991,2568.723,574.907,39.730,58.946,10.782,20.177,2.146,129.280,20.000,8.247,0.220,0.297,0.385,19.797,20.071,19.611,19.837,'PARAM-DEMO-001'),(66,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:07:11.000',1252.000,451.927,859.598,0.096,-0.054,-0.040,1260.000,452.000,858.000,17.750,4.200,1.800,604.000,11.156,19.786,29.443,39.546,50.358,59.984,2565.620,570.630,39.612,58.631,10.598,20.120,2.137,129.300,20.000,8.241,0.219,0.295,0.384,19.789,20.046,19.601,19.849,'PARAM-DEMO-001'),(67,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:07:13.000',1252.800,451.845,859.421,0.092,-0.077,-0.042,1260.000,452.000,858.000,17.100,4.080,1.720,605.600,11.107,19.691,29.417,39.538,50.353,59.976,2560.713,566.499,39.503,58.341,10.421,20.030,2.123,129.320,20.000,8.231,0.218,0.292,0.383,19.777,20.023,19.592,19.861,'PARAM-DEMO-001'),(68,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:07:15.000',1253.600,451.735,859.253,0.087,-0.100,-0.043,1260.000,452.000,858.000,16.450,3.960,1.640,607.200,11.041,19.602,29.394,39.530,50.347,59.969,2554.078,562.578,39.404,58.077,10.253,19.908,2.104,129.340,20.000,8.217,0.217,0.290,0.383,19.760,20.000,19.584,19.875,'PARAM-DEMO-001'),(69,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:07:17.000',1254.400,451.597,859.097,0.080,-0.120,-0.045,1260.000,452.000,858.000,15.800,3.840,1.560,608.800,10.958,19.518,29.374,39.524,50.340,59.961,2545.818,558.930,39.315,57.840,10.097,19.757,2.079,129.360,20.000,8.200,0.216,0.288,0.382,19.740,19.980,19.576,19.888,'PARAM-DEMO-001'),(70,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:07:19.000',1255.200,451.434,858.955,0.072,-0.139,-0.046,1260.000,452.000,858.000,15.150,3.720,1.480,610.400,10.861,19.443,29.355,39.518,50.333,59.954,2536.064,555.610,39.237,57.631,9.955,19.578,2.051,129.380,20.000,8.179,0.214,0.286,0.382,19.715,19.961,19.570,19.903,'PARAM-DEMO-001'),(71,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:07:21.000',1256.000,451.249,858.829,0.062,-0.156,-0.047,1260.000,452.000,858.000,14.500,3.600,1.400,612.000,10.750,19.375,29.339,39.513,50.326,59.947,2524.967,552.670,39.169,57.451,9.829,19.374,2.019,129.400,20.000,8.156,0.212,0.284,0.381,19.687,19.944,19.564,19.917,'PARAM-DEMO-001'),(72,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:07:23.000',1256.800,451.045,858.721,0.052,-0.171,-0.048,1260.000,452.000,858.000,13.850,3.480,1.320,613.600,10.627,19.318,29.326,39.508,50.319,59.939,2512.700,550.158,39.113,57.300,9.721,19.149,1.983,129.420,20.000,8.131,0.210,0.283,0.381,19.657,19.929,19.559,19.932,'PARAM-DEMO-001'),(73,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:07:25.000',1257.600,450.824,858.633,0.041,-0.182,-0.049,1260.000,452.000,858.000,13.200,3.360,1.240,615.200,10.495,19.271,29.316,39.505,50.311,59.932,2499.454,548.110,39.067,57.180,9.633,18.907,1.944,129.440,20.000,8.103,0.208,0.282,0.380,19.624,19.918,19.556,19.947,'PARAM-DEMO-001'),(74,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:07:27.000',1258.400,450.591,858.567,0.030,-0.191,-0.049,1260.000,452.000,858.000,12.550,3.240,1.160,616.800,10.354,19.236,29.308,39.502,50.303,59.925,2485.437,546.561,39.034,57.090,9.567,18.650,1.903,129.460,20.000,8.074,0.206,0.281,0.380,19.589,19.909,19.553,19.963,'PARAM-DEMO-001'),(75,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:07:29.000',1259.200,450.348,858.523,0.017,-0.197,-0.050,1260.000,452.000,858.000,11.900,3.120,1.080,618.400,10.209,19.212,29.303,39.501,50.295,59.917,2470.867,545.533,39.011,57.031,9.523,18.383,1.861,129.480,20.000,8.043,0.203,0.280,0.380,19.552,19.903,19.551,19.978,'PARAM-DEMO-001'),(76,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:07:31.000',1260.000,450.100,858.502,0.005,-0.200,-0.050,1260.000,452.000,858.000,11.250,3.000,1.000,620.000,10.060,19.201,29.300,39.500,50.286,59.910,2455.971,545.043,39.001,57.002,9.502,18.109,1.817,129.500,20.000,8.012,0.201,0.280,0.380,19.515,19.900,19.550,19.994,'PARAM-DEMO-001'),(77,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:07:33.000',1260.800,449.850,858.504,-0.008,-0.199,-0.050,1260.000,452.000,858.000,10.600,2.880,0.920,621.600,9.910,19.202,29.300,39.500,50.277,59.903,2440.982,545.099,39.002,57.006,9.504,17.835,1.774,129.520,20.000,7.981,0.198,0.280,0.380,19.477,19.901,19.550,20.009,'PARAM-DEMO-001'),(78,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 05:07:35.000',1261.600,449.602,858.530,-0.020,-0.196,-0.050,1260.000,452.000,858.000,9.950,2.760,0.840,623.200,9.761,19.216,29.304,39.501,50.268,59.896,2426.134,545.699,39.015,57.040,9.530,17.562,1.730,129.540,20.000,7.950,0.196,0.280,0.380,19.440,19.904,19.551,20.025,'PARAM-DEMO-001'),(79,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 05:07:37.000',1262.400,449.361,858.579,-0.032,-0.190,-0.049,1260.000,452.000,858.000,9.300,2.640,0.760,624.800,9.617,19.242,29.309,39.503,50.259,59.889,2411.658,546.835,39.040,57.106,9.579,17.297,1.688,129.560,20.000,7.920,0.194,0.281,0.380,19.404,19.910,19.553,20.040,'PARAM-DEMO-001'),(80,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 05:07:39.000',1263.200,449.130,858.649,-0.044,-0.180,-0.049,1260.000,452.000,858.000,8.650,2.520,0.680,626.400,9.478,19.280,29.318,39.506,50.249,59.882,2397.780,548.488,39.076,57.202,9.649,17.043,1.648,129.580,20.000,7.891,0.191,0.282,0.381,19.369,19.920,19.556,20.056,'PARAM-DEMO-001'),(81,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:12:45.000',1264.800,448.711,858.853,-0.064,-0.153,-0.047,1260.000,452.000,858.000,21.120,5.520,2.950,629.600,9.227,19.388,29.342,39.514,50.229,59.868,2372.674,553.236,39.182,57.485,9.853,16.582,1.574,129.620,20.000,7.839,0.187,0.285,0.381,19.307,19.947,19.565,20.086,'PARAM-DEMO-001'),(82,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:12:47.000',1265.600,448.531,858.982,-0.073,-0.136,-0.046,1260.000,452.000,858.000,20.640,5.440,2.900,631.200,9.118,19.457,29.359,39.519,50.219,59.862,2361.836,556.256,39.252,57.671,9.982,16.384,1.543,129.640,20.000,7.816,0.185,0.286,0.382,19.280,19.964,19.571,20.100,'PARAM-DEMO-001'),(83,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:12:49.000',1266.400,448.373,859.128,-0.081,-0.116,-0.044,1260.000,452.000,858.000,20.160,5.360,2.850,632.800,9.024,19.535,29.378,39.525,50.208,59.855,2352.375,559.647,39.332,57.886,10.128,16.210,1.515,129.660,20.000,7.797,0.184,0.288,0.382,19.256,19.984,19.578,20.114,'PARAM-DEMO-001'),(84,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:12:51.000',1267.200,448.241,859.287,-0.088,-0.095,-0.043,1260.000,452.000,858.000,19.680,5.280,2.800,634.400,8.944,19.620,29.399,39.532,50.198,59.849,2344.437,563.356,39.423,58.129,10.287,16.065,1.492,129.680,20.000,7.780,0.182,0.290,0.383,19.236,20.005,19.585,20.128,'PARAM-DEMO-001'),(85,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:12:53.000',1268.000,448.136,859.457,-0.093,-0.072,-0.041,1260.000,452.000,858.000,19.200,5.200,2.750,636.000,8.881,19.710,29.422,39.539,50.187,59.842,2338.146,567.325,39.524,58.398,10.457,15.949,1.474,129.700,20.000,7.767,0.181,0.293,0.383,19.220,20.028,19.594,20.141,'PARAM-DEMO-001'),(86,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:12:55.000',1268.800,448.060,859.635,-0.097,-0.049,-0.039,1260.000,452.000,858.000,18.720,5.120,2.700,637.600,8.836,19.806,29.448,39.548,50.175,59.836,2333.600,571.491,39.635,58.693,10.635,15.866,1.461,129.720,20.000,7.758,0.181,0.295,0.384,19.209,20.051,19.603,20.154,'PARAM-DEMO-001'),(87,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:12:57.000',1269.600,448.015,859.820,-0.099,-0.024,-0.037,1260.000,452.000,858.000,18.240,5.040,2.650,639.200,8.809,19.904,29.476,39.557,50.164,59.830,2330.871,575.790,39.755,59.013,10.820,15.816,1.453,129.740,20.000,7.752,0.180,0.298,0.385,19.202,20.076,19.613,20.166,'PARAM-DEMO-001'),(88,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:12:59.000',1270.400,448.000,860.007,-0.100,0.001,-0.035,1260.000,452.000,858.000,17.760,4.960,2.600,640.800,8.800,20.004,29.506,39.567,50.153,59.823,2330.001,580.155,39.883,59.356,11.007,15.800,1.450,129.760,20.000,7.750,0.180,0.300,0.386,19.200,20.101,19.624,20.177,'PARAM-DEMO-001'),(89,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:13:01.000',1271.200,448.017,860.194,-0.099,0.026,-0.033,1260.000,452.000,858.000,17.280,4.880,2.550,642.400,8.810,20.103,29.538,39.578,50.141,59.817,2331.004,584.517,40.020,59.721,11.194,15.818,1.453,129.780,20.000,7.752,0.180,0.303,0.387,19.203,20.126,19.635,20.188,'PARAM-DEMO-001'),(90,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:13:03.000',1272.000,448.064,860.378,-0.097,0.050,-0.031,1260.000,452.000,858.000,16.800,4.800,2.500,644.000,8.839,20.201,29.572,39.590,50.129,59.812,2333.863,588.809,40.165,60.107,11.378,15.871,1.461,129.800,20.000,7.758,0.181,0.305,0.388,19.210,20.150,19.647,20.198,'PARAM-DEMO-001'),(91,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:13:05.000',1272.800,448.142,860.556,-0.093,0.074,-0.028,1260.000,452.000,858.000,16.320,4.720,2.450,645.600,8.885,20.296,29.607,39.602,50.117,59.806,2338.535,592.964,40.317,60.511,11.556,15.956,1.475,129.820,20.000,7.768,0.181,0.307,0.389,19.221,20.174,19.660,20.207,'PARAM-DEMO-001'),(92,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:13:07.000',1273.600,448.249,860.725,-0.088,0.097,-0.025,1260.000,452.000,858.000,15.840,4.640,2.400,647.200,8.949,20.387,29.644,39.615,50.105,59.800,2344.946,596.916,40.475,60.934,11.725,16.074,1.494,129.840,20.000,7.781,0.182,0.310,0.390,19.237,20.197,19.673,20.215,'PARAM-DEMO-001'),(93,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:13:39.000',1274.400,448.383,860.883,-0.081,0.118,-0.023,1260.000,452.000,858.000,15.360,4.560,2.350,648.800,9.030,20.471,29.683,39.629,50.093,59.795,2352.996,600.604,40.640,61.372,11.883,16.222,1.517,129.860,20.000,7.798,0.184,0.312,0.391,19.257,20.218,19.687,20.223,'PARAM-DEMO-001'),(94,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:13:41.000',1275.200,448.543,861.027,-0.073,0.137,-0.020,1260.000,452.000,858.000,14.880,4.480,2.300,650.400,9.126,20.548,29.722,39.643,50.081,59.789,2362.560,603.970,40.809,61.824,12.027,16.397,1.545,129.880,20.000,7.818,0.185,0.314,0.392,19.281,20.237,19.701,20.229,'PARAM-DEMO-001'),(95,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:13:43.000',1276.000,448.725,861.156,-0.064,0.154,-0.017,1260.000,452.000,858.000,14.400,4.400,2.250,652.000,9.235,20.616,29.763,39.658,50.069,59.784,2373.489,606.963,40.983,62.289,12.156,16.597,1.577,129.900,20.000,7.841,0.187,0.315,0.393,19.309,20.254,19.715,20.235,'PARAM-DEMO-001'),(96,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:13:45.000',1276.800,448.927,861.266,-0.054,0.169,-0.014,1260.000,452.000,858.000,13.920,4.320,2.200,653.600,9.356,20.675,29.804,39.673,50.056,59.779,2385.611,609.535,41.162,62.765,12.266,16.820,1.612,129.920,20.000,7.866,0.189,0.317,0.394,19.339,20.269,19.730,20.240,'PARAM-DEMO-001'),(97,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:13:47.000',1277.600,449.146,861.356,-0.043,0.181,-0.011,1260.000,452.000,858.000,13.440,4.240,2.150,655.200,9.487,20.723,29.847,39.689,50.044,59.774,2398.739,611.646,41.343,63.249,12.356,17.060,1.650,129.940,20.000,7.893,0.191,0.318,0.396,19.372,20.281,19.745,20.244,'PARAM-DEMO-001'),(98,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:13:49.000',1278.400,449.378,861.426,-0.031,0.190,-0.008,1260.000,452.000,858.000,12.960,4.160,2.100,656.800,9.627,20.760,29.890,39.706,50.032,59.769,2412.666,613.263,41.527,63.740,12.426,17.316,1.691,129.960,20.000,7.922,0.194,0.319,0.397,19.407,20.290,19.761,20.247,'PARAM-DEMO-001'),(99,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:13:51.000',1279.200,449.620,861.473,-0.019,0.196,-0.005,1260.000,452.000,858.000,12.480,4.080,2.050,658.400,9.772,20.785,29.933,39.723,50.019,59.764,2427.175,614.361,41.713,64.236,12.473,17.582,1.733,129.980,20.000,7.952,0.196,0.320,0.398,19.443,20.296,19.776,20.249,'PARAM-DEMO-001'),(100,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:13:53.000',1280.000,449.867,861.497,-0.007,0.200,-0.002,1260.000,452.000,858.000,60.000,12.000,7.000,660.000,9.920,20.798,29.977,39.740,50.007,59.760,2442.041,614.923,41.900,64.735,12.497,17.854,1.777,130.000,20.000,7.983,0.199,0.320,0.399,19.480,20.300,19.792,20.250,'PARAM-DEMO-001'),(101,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:13:55.000',1280.800,450.117,861.497,0.006,0.200,0.001,1260.000,452.000,858.000,59.520,11.920,6.950,661.600,10.070,20.799,30.021,39.759,49.994,59.755,2457.031,614.940,42.088,65.234,12.497,18.129,1.821,130.020,20.000,8.015,0.201,0.320,0.401,19.518,20.300,19.807,20.250,'PARAM-DEMO-001'),(102,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:13:57.000',1281.600,450.365,861.475,0.018,0.197,0.005,1260.000,452.000,858.000,59.040,11.840,6.900,663.200,10.219,20.787,30.064,39.777,49.982,59.751,2471.912,614.412,42.275,65.733,12.475,18.402,1.864,130.040,20.000,8.046,0.204,0.320,0.402,19.555,20.297,19.823,20.249,'PARAM-DEMO-001'),(103,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:13:59.000',1282.400,450.608,861.429,0.030,0.191,0.008,1260.000,452.000,858.000,58.560,11.760,6.850,664.800,10.365,20.762,30.108,39.796,49.969,59.747,2486.450,613.346,42.461,66.230,12.429,18.668,1.906,130.060,20.000,8.076,0.206,0.319,0.403,19.591,20.291,19.838,20.247,'PARAM-DEMO-001'),(104,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:01.000',1283.200,450.840,861.361,0.042,0.181,0.011,1260.000,452.000,858.000,58.080,11.680,6.800,666.400,10.504,20.726,30.151,39.815,49.957,59.743,2500.420,611.761,42.645,66.721,12.361,18.924,1.947,130.080,20.000,8.105,0.208,0.318,0.404,19.626,20.281,19.854,20.244,'PARAM-DEMO-001'),(105,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:03.000',1284.000,451.060,861.272,0.053,0.170,0.014,1260.000,452.000,858.000,57.600,11.600,6.750,668.000,10.636,20.678,30.193,39.834,49.944,59.739,2513.603,609.679,42.827,67.206,12.272,19.166,1.986,130.100,20.000,8.133,0.211,0.317,0.406,19.659,20.270,19.869,20.240,'PARAM-DEMO-001'),(106,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:05.000',1284.800,451.263,861.163,0.063,0.155,0.017,1260.000,452.000,858.000,57.120,11.520,6.700,669.600,10.758,20.620,30.235,39.854,49.932,59.736,2525.793,607.135,43.006,67.682,12.163,19.390,2.021,130.120,20.000,8.158,0.213,0.316,0.407,19.689,20.255,19.884,20.236,'PARAM-DEMO-001'),(107,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:07.000',1285.600,451.447,861.036,0.072,0.138,0.020,1260.000,452.000,858.000,56.640,11.440,6.650,671.200,10.868,20.552,30.275,39.874,49.920,59.732,2536.801,604.167,43.180,68.147,12.036,19.591,2.053,130.140,20.000,8.181,0.214,0.314,0.408,19.717,20.238,19.898,20.230,'PARAM-DEMO-001'),(108,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:09.000',1286.400,451.608,860.892,0.080,0.119,0.023,1260.000,452.000,858.000,56.160,11.360,6.600,672.800,10.965,20.476,30.315,39.895,49.907,59.729,2546.454,600.822,43.350,68.600,11.892,19.768,2.081,130.160,20.000,8.201,0.216,0.312,0.409,19.741,20.219,19.913,20.223,'PARAM-DEMO-001'),(109,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:11.000',1287.200,451.743,860.735,0.087,0.098,0.025,1260.000,452.000,858.000,55.680,11.280,6.550,674.400,11.046,20.392,30.353,39.915,49.895,59.726,2554.602,597.152,43.515,69.040,11.735,19.918,2.105,130.180,20.000,8.218,0.217,0.310,0.410,19.762,20.198,19.926,20.216,'PARAM-DEMO-001'),(110,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:13.000',1288.000,451.852,860.566,0.093,0.076,0.028,1260.000,452.000,858.000,55.200,11.200,6.500,676.000,11.111,20.302,30.391,39.936,49.883,59.723,2561.118,593.215,43.674,69.463,11.566,20.037,2.124,130.200,20.000,8.231,0.219,0.308,0.411,19.778,20.176,19.939,20.207,'PARAM-DEMO-001'),(111,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:15.000',1288.800,451.932,860.389,0.097,0.052,0.030,1260.000,452.000,858.000,54.720,11.120,6.450,677.600,11.159,20.207,30.426,39.956,49.871,59.720,2565.900,589.071,43.826,69.869,11.389,20.125,2.138,130.220,20.000,8.241,0.219,0.305,0.412,19.790,20.152,19.952,20.198,'PARAM-DEMO-001'),(112,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:17.000',1289.600,451.981,860.205,0.099,0.027,0.033,1260.000,452.000,858.000,54.240,11.040,6.400,679.200,11.189,20.109,30.460,39.977,49.860,59.717,2568.873,584.786,43.971,70.256,11.205,20.179,2.147,130.240,20.000,8.248,0.220,0.303,0.413,19.797,20.127,19.964,20.188,'PARAM-DEMO-001'),(113,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:19.000',1290.400,452.000,860.018,0.100,0.002,0.035,1260.000,452.000,858.000,53.760,10.960,6.350,680.800,11.200,20.010,30.492,39.998,49.848,59.715,2569.991,580.426,44.108,70.622,11.018,20.200,2.150,130.260,20.000,8.250,0.220,0.300,0.414,19.800,20.102,19.976,20.178,'PARAM-DEMO-001'),(114,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:21.000',1291.200,451.987,859.831,0.099,-0.023,0.037,1260.000,452.000,858.000,53.280,10.880,6.300,682.400,11.192,19.910,30.522,40.019,49.837,59.713,2569.237,576.059,44.238,70.967,10.831,20.186,2.148,130.280,20.000,8.248,0.220,0.298,0.415,19.798,20.077,19.986,20.167,'PARAM-DEMO-001'),(115,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:23.000',1292.000,451.944,859.647,0.097,-0.047,0.039,1260.000,452.000,858.000,52.800,10.800,6.250,684.000,11.166,19.812,30.550,40.040,49.825,59.711,2566.622,571.754,44.358,71.288,10.647,20.138,2.140,130.300,20.000,8.243,0.219,0.295,0.416,19.792,20.053,19.997,20.155,'PARAM-DEMO-001'),(116,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:25.000',1292.800,451.870,859.468,0.093,-0.071,0.041,1260.000,452.000,858.000,52.320,10.720,6.200,685.600,11.122,19.716,30.576,40.060,49.814,59.709,2562.187,567.578,44.469,71.585,10.468,20.057,2.127,130.320,20.000,8.234,0.219,0.293,0.416,19.780,20.029,20.006,20.142,'PARAM-DEMO-001'),(117,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:27.000',1293.600,451.767,859.297,0.088,-0.094,0.043,1260.000,452.000,858.000,51.840,10.640,6.150,687.200,11.060,19.625,30.600,40.081,49.803,59.707,2556.002,563.595,44.571,71.856,10.297,19.943,2.109,130.340,20.000,8.221,0.218,0.291,0.417,19.765,20.006,20.014,20.129,'PARAM-DEMO-001'),(118,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:29.000',1294.400,451.636,859.137,0.082,-0.115,0.044,1260.000,452.000,858.000,51.360,10.560,6.100,688.800,10.982,19.540,30.621,40.101,49.792,59.705,2548.163,559.868,44.662,72.100,10.137,19.800,2.086,130.360,20.000,8.205,0.216,0.288,0.418,19.745,19.985,20.022,20.115,'PARAM-DEMO-001'),(119,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:31.000',1295.200,451.480,858.991,0.074,-0.135,0.046,1260.000,452.000,858.000,50.880,10.480,6.050,690.400,10.888,19.462,30.640,40.122,49.782,59.704,2538.791,556.456,44.744,72.316,9.991,19.628,2.059,130.380,20.000,8.185,0.215,0.287,0.418,19.722,19.965,20.029,20.101,'PARAM-DEMO-001'),(120,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:33.000',1296.000,451.301,858.860,0.065,-0.152,0.047,1260.000,452.000,858.000,50.400,10.400,6.000,692.000,10.780,19.392,30.657,40.142,49.771,59.703,2528.035,553.411,44.814,72.504,9.860,19.431,2.028,130.400,20.000,8.163,0.213,0.285,0.419,19.695,19.948,20.034,20.087,'PARAM-DEMO-001'),(121,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:35.000',1296.800,451.101,858.748,0.055,-0.167,0.048,1260.000,452.000,858.000,49.920,10.320,5.950,693.600,10.661,19.332,30.670,40.162,49.761,59.702,2516.060,550.781,44.873,72.663,9.748,19.211,1.993,130.420,20.000,8.138,0.211,0.283,0.419,19.665,19.933,20.039,20.072,'PARAM-DEMO-001'),(122,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:37.000',1297.600,450.884,858.655,0.044,-0.179,0.049,1260.000,452.000,858.000,49.440,10.240,5.900,695.200,10.531,19.282,30.682,40.181,49.751,59.701,2503.055,548.607,44.922,72.791,9.655,18.973,1.955,130.440,20.000,8.111,0.209,0.282,0.419,19.633,19.921,20.043,20.057,'PARAM-DEMO-001'),(123,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:39.000',1298.400,450.654,858.582,0.033,-0.189,0.049,1260.000,452.000,858.000,48.960,10.160,5.850,696.800,10.392,19.244,30.690,40.201,49.742,59.701,2489.221,546.922,44.959,72.889,9.582,18.719,1.914,130.460,20.000,8.082,0.207,0.281,0.420,19.598,19.911,20.047,20.041,'PARAM-DEMO-001'),(124,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:41.000',1299.200,450.413,858.532,0.021,-0.196,0.050,1260.000,452.000,858.000,48.480,10.080,5.800,698.400,10.248,19.217,30.696,40.219,49.732,59.700,2474.776,545.754,44.984,72.957,9.532,18.454,1.872,130.480,20.000,8.052,0.204,0.280,0.420,19.562,19.904,20.049,20.026,'PARAM-DEMO-001'),(125,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:43.000',1300.000,450.166,858.505,0.008,-0.199,0.050,1260.000,452.000,858.000,48.000,10.000,5.750,700.000,10.099,19.203,30.699,40.238,49.723,59.700,2459.944,545.120,44.997,72.993,9.505,18.182,1.829,130.500,20.000,8.021,0.202,0.280,0.420,19.525,19.901,20.050,20.010,'PARAM-DEMO-001'),(126,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011277','2026-06-04 07:14:45.000',1300.800,449.916,858.501,-0.004,-0.200,0.050,1260.000,452.000,858.000,47.520,9.920,5.700,701.600,9.950,19.201,30.700,40.256,49.714,59.700,2444.957,545.031,44.999,72.998,9.501,17.908,1.785,130.520,20.000,7.989,0.199,0.280,0.420,19.487,19.900,20.050,19.995,'PARAM-DEMO-001'),(127,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011278','2026-06-04 07:14:47.000',1301.600,449.667,858.521,-0.017,-0.197,0.050,1260.000,452.000,858.000,47.040,9.840,5.650,703.200,9.800,19.211,30.698,40.274,49.706,59.700,2430.049,545.487,44.990,72.972,9.521,17.634,1.742,130.540,20.000,7.958,0.197,0.280,0.420,19.450,19.903,20.049,19.979,'PARAM-DEMO-001'),(128,'E-DRILL-02','TASK-10123L','DOMAIN-005','HOLE-2-10123L-011279','2026-06-04 07:14:49.000',1302.400,449.424,858.564,-0.029,-0.192,0.049,1260.000,452.000,858.000,46.560,9.760,5.600,704.800,9.655,19.234,30.693,40.291,49.697,59.701,2415.452,546.482,44.968,72.915,9.564,17.367,1.699,130.560,20.000,7.928,0.194,0.281,0.420,19.414,19.908,20.047,19.964,'PARAM-DEMO-001');
/*!40000 ALTER TABLE `equipment_process_samples` ENABLE KEYS */;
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
-- Table structure for table `fixtures`
--

DROP TABLE IF EXISTS `fixtures`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `fixtures` (
  `fixture_id` varchar(64) NOT NULL,
  `coordinate` varchar(255) DEFAULT NULL,
  `speed` decimal(10,3) DEFAULT NULL,
  `station_reference_points` varchar(255) DEFAULT NULL,
  `locator_coordinates` varchar(255) DEFAULT NULL,
  `foot_pressure` decimal(10,3) DEFAULT NULL,
  `vacuum_pressure` decimal(10,3) DEFAULT NULL,
  PRIMARY KEY (`fixture_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `fixtures`
--

LOCK TABLES `fixtures` WRITE;
/*!40000 ALTER TABLE `fixtures` DISABLE KEYS */;
INSERT INTO `fixtures` VALUES ('2','X=1200,Y=450,Z=860,A=0,B=0,C=0',60.000,'P0/P1/P2','L1=(120,35,8);L2=(560,35,8)',20.000,62.000);
/*!40000 ALTER TABLE `fixtures` ENABLE KEYS */;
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
  `process_id` varchar(64) DEFAULT NULL,
  `nx` decimal(12,6) DEFAULT NULL,
  `ny` decimal(12,6) DEFAULT NULL,
  `nz` decimal(12,6) DEFAULT NULL,
  `is_reference_hole` tinyint NOT NULL DEFAULT '0',
  `is_original_hole` tinyint NOT NULL DEFAULT '1',
  `is_corrected_hole` tinyint NOT NULL DEFAULT '0',
  `is_station_hole` tinyint NOT NULL DEFAULT '0',
  `start_point` varchar(64) DEFAULT NULL,
  `end_point` varchar(64) DEFAULT NULL,
  `offset_x` decimal(10,3) DEFAULT NULL,
  `offset_y` decimal(10,3) DEFAULT NULL,
  `offset_z` decimal(10,3) DEFAULT NULL,
  PRIMARY KEY (`hole_id`),
  KEY `idx_hole_features_domain` (`domain_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `hole_features`
--

LOCK TABLES `hole_features` WRITE;
/*!40000 ALTER TABLE `hole_features` DISABLE KEYS */;
INSERT INTO `hole_features` VALUES ('HOLE-1-000000-014048',14048,'DOMAIN-001',4.200,0.000,0.000,0.000,'2026-06-03 11:56:59',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-1-000000-014052',14052,'DOMAIN-001',4.200,0.000,0.000,0.000,'2026-06-03 11:56:59',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-1-000000-014053',14053,'DOMAIN-001',4.200,0.000,0.000,0.000,'2026-06-03 11:56:59',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-1-10123L-000000',0,'DOMAIN-003',4.200,0.000,0.000,0.000,'2026-06-03 12:14:18',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-1-10123L-006056',6056,'DOMAIN-003',4.200,0.000,0.000,0.000,'2026-06-03 12:14:18',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-1-10123L-006058',6058,'DOMAIN-003',4.200,0.000,0.000,0.000,'2026-06-03 12:14:18',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-2-10123L-011277',11277,'DOMAIN-005',4.870,0.000,0.000,0.000,'2026-06-03 13:22:23','PROC-DRILL',0.000000,0.000000,1.000000,1,1,0,1,'SP-01','EP-01',0.000,0.000,0.000),('HOLE-2-10123L-011278',11278,'DOMAIN-005',4.870,0.000,0.000,0.000,'2026-06-03 13:22:23','PROC-DRILL',0.000000,0.000000,1.000000,0,1,0,0,'SP-02','EP-02',0.020,-0.010,0.015),('HOLE-2-10123L-011279',11279,'DOMAIN-005',4.870,0.000,0.000,0.000,'2026-06-03 13:22:23','PROC-DRILL',0.000000,0.000000,1.000000,0,1,1,0,'SP-03','EP-03',0.040,-0.020,0.030),('HOLE-8-000000-014099',14099,'DOMAIN-002',4.730,0.000,0.000,0.000,'2026-06-03 11:57:35',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-8-000000-014100',14100,'DOMAIN-002',4.730,0.000,0.000,0.000,'2026-06-03 11:57:35',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-8-000000-014101',14101,'DOMAIN-002',4.730,0.000,0.000,0.000,'2026-06-03 11:57:35',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-8-10123L-005815',5815,'DOMAIN-004',4.730,0.000,0.000,0.000,'2026-06-03 13:07:55',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-8-10123L-005818',5818,'DOMAIN-004',4.730,0.000,0.000,0.000,'2026-06-03 13:07:55',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL),('HOLE-8-10123L-005819',5819,'DOMAIN-004',4.730,0.000,0.000,0.000,'2026-06-03 13:07:55',NULL,NULL,NULL,NULL,0,1,0,0,NULL,NULL,NULL,NULL,NULL);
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
-- Table structure for table `process_layer_parameters`
--

DROP TABLE IF EXISTS `process_layer_parameters`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `process_layer_parameters` (
  `layer_param_id` varchar(64) NOT NULL,
  `param_id` varchar(64) NOT NULL,
  `layer_no` int NOT NULL,
  `spindle_speed` decimal(10,3) DEFAULT NULL,
  `spindle_feed` decimal(10,3) DEFAULT NULL,
  `thickness` decimal(10,3) DEFAULT NULL,
  `material_type` varchar(64) DEFAULT NULL,
  `drill_through_amount` decimal(10,3) DEFAULT NULL,
  `peck_return_speed` decimal(10,3) DEFAULT NULL,
  `peck_feed_amount` decimal(10,3) DEFAULT NULL,
  `peck_return_amount` decimal(10,3) DEFAULT NULL,
  PRIMARY KEY (`layer_param_id`),
  UNIQUE KEY `uq_layer_param` (`param_id`,`layer_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `process_layer_parameters`
--

LOCK TABLES `process_layer_parameters` WRITE;
/*!40000 ALTER TABLE `process_layer_parameters` DISABLE KEYS */;
INSERT INTO `process_layer_parameters` VALUES ('LAYER-PARAM-001','PARAM-DEMO-001',1,2500.000,600.000,1.800,'AL7050',0.180,300.000,0.350,0.120),('LAYER-PARAM-002','PARAM-DEMO-001',2,2300.000,520.000,2.200,'CFRP',0.200,280.000,0.300,0.150),('LAYER-PARAM-003','PARAM-DEMO-001',3,2100.000,480.000,1.600,'TC4',0.160,260.000,0.250,0.100),('LAYER-PARAM-004','PARAM-DEMO-001',4,1900.000,420.000,1.400,'AL-LAYER',0.140,240.000,0.220,0.080);
/*!40000 ALTER TABLE `process_layer_parameters` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `process_parameters`
--

DROP TABLE IF EXISTS `process_parameters`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `process_parameters` (
  `param_id` varchar(64) NOT NULL,
  `domain_id` varchar(64) NOT NULL,
  `process_id` varchar(64) NOT NULL,
  `tool_id` varchar(64) NOT NULL,
  `nominal_diameter` decimal(10,3) DEFAULT NULL,
  `press_force` decimal(10,3) DEFAULT NULL,
  `countersink_speed` decimal(10,3) DEFAULT NULL,
  `countersink_feed` decimal(10,3) DEFAULT NULL,
  `countersink_depth` decimal(10,3) DEFAULT NULL,
  `oil_enabled` tinyint NOT NULL DEFAULT '0',
  `oil_time` decimal(10,3) DEFAULT NULL,
  `advance_distance` decimal(10,3) DEFAULT NULL,
  `fast_feed` decimal(10,3) DEFAULT NULL,
  `fast_return` decimal(10,3) DEFAULT NULL,
  `slow_return_speed` decimal(10,3) DEFAULT NULL,
  `safe_value_layer_2` decimal(10,3) DEFAULT NULL,
  `safe_value_layer_3` decimal(10,3) DEFAULT NULL,
  `safe_value_layer_4` decimal(10,3) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`param_id`),
  KEY `idx_process_param_domain` (`domain_id`),
  KEY `idx_process_param_process` (`process_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `process_parameters`
--

LOCK TABLES `process_parameters` WRITE;
/*!40000 ALTER TABLE `process_parameters` DISABLE KEYS */;
INSERT INTO `process_parameters` VALUES ('PARAM-DEMO-001','DOMAIN-005','PROC-DRILL','TOOL-DRILL-6',6.000,20.000,1800.000,220.000,1.200,1,2.500,0.800,1200.000,900.000,180.000,0.400,0.600,0.800,'2026-06-04 05:07:39');
/*!40000 ALTER TABLE `process_parameters` ENABLE KEYS */;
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
-- Table structure for table `tools`
--

DROP TABLE IF EXISTS `tools`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tools` (
  `tool_id` varchar(64) NOT NULL,
  `tool_code` varchar(64) NOT NULL,
  `diameter` decimal(10,3) DEFAULT NULL,
  `blade_length` decimal(10,3) DEFAULT NULL,
  `tip_distance` decimal(10,3) DEFAULT NULL,
  `spindle_length_reading` decimal(10,3) DEFAULT NULL,
  `position` varchar(64) DEFAULT NULL,
  `countersink_angle` decimal(10,3) DEFAULT NULL,
  `life_value` decimal(10,3) DEFAULT NULL,
  `length_threshold_ti` decimal(10,3) DEFAULT NULL,
  `length_threshold_composite` decimal(10,3) DEFAULT NULL,
  `edit_time` timestamp NULL DEFAULT NULL,
  `operator_no` varchar(64) DEFAULT NULL,
  PRIMARY KEY (`tool_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tools`
--

LOCK TABLES `tools` WRITE;
/*!40000 ALTER TABLE `tools` DISABLE KEYS */;
INSERT INTO `tools` VALUES ('TOOL-DRILL-6','DRILL-D6-001',6.000,42.500,11.200,128.600,'MAG-01',100.000,86.500,39.000,37.000,'2026-06-04 05:07:39','OP-001');
/*!40000 ALTER TABLE `tools` ENABLE KEYS */;
UNLOCK TABLES;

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

-- Dump completed on 2026-06-04 16:11:29
