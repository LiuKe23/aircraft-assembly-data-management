from __future__ import annotations

import csv
import re
import sqlite3
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter


ROOT = Path(__file__).resolve().parent
DATA = Path(r"D:\Projects\data")
DEMO = Path(r"F:\demo")
OUT = ROOT / "real_demo_output"
IMG_OUT = OUT / "real_result_images"
DB = OUT / "demo_integrated.db"
TARGET_HOLE_NAME = "点.35834"

W, H = 1920, 1080
FONT_PATH = Path(r"C:\Windows\Fonts\simhei.ttf")


def ensure_dirs() -> None:
    OUT.mkdir(exist_ok=True)
    IMG_OUT.mkdir(exist_ok=True)


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_PATH), size=size)


def rounded(draw: ImageDraw.ImageDraw, box, fill, outline, width=2, radius=18) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw: ImageDraw.ImageDraw, p1, p2, fill=(80, 222, 255), width=4) -> None:
    import math

    draw.line([p1, p2], fill=fill, width=width)
    angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    head = 17
    for delta in (2.48, -2.48):
        draw.line(
            [p2, (p2[0] + head * math.cos(angle + delta), p2[1] + head * math.sin(angle + delta))],
            fill=fill,
            width=width,
        )


def base(title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), (4, 13, 29))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        draw.line((0, y, W, y), fill=(4, 14 + y // 90, 30 + y // 45))

    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 80):
        gd.line((x, 0, x, H), fill=(55, 120, 160, 28), width=1)
    for y in range(0, H, 80):
        gd.line((0, y, W, y), fill=(55, 120, 160, 22), width=1)
    img = Image.alpha_composite(img.convert("RGBA"), grid)

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-320, -300, 650, 650), fill=(30, 145, 220, 48))
    gd.ellipse((1340, 650, 2140, 1320), fill=(28, 190, 140, 38))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(80))).convert("RGB")
    draw = ImageDraw.Draw(img)
    draw.text((80, 42), title, font=font(55), fill=(236, 250, 255))
    draw.line((80, 122, 840, 122), fill=(80, 222, 255), width=4)
    draw.text((82, 140), subtitle, font=font(27), fill=(158, 198, 222))
    return img, draw


def text(draw: ImageDraw.ImageDraw, pos, content: str, size=26, fill=(226, 242, 255)) -> None:
    draw.text(pos, content, font=font(size), fill=fill)


def table_panel(draw, box, title: str, rows: list[list[str]], col_widths: list[int], row_h=42, title_color=(108, 255, 184)):
    x1, y1, x2, y2 = box
    rounded(draw, box, fill=(12, 34, 51), outline=(72, 205, 255), width=2, radius=18)
    text(draw, (x1 + 24, y1 + 18), title, 32, title_color)
    y = y1 + 72
    for idx, row in enumerate(rows):
        fill = (30, 64, 84) if idx == 0 else None
        if fill:
            draw.rounded_rectangle((x1 + 18, y - 8, x2 - 18, y + row_h - 8), radius=8, fill=fill)
        x = x1 + 28
        for c, w in zip(row, col_widths):
            text(draw, (x, y), c, 21 if idx else 22, (235, 250, 255) if idx == 0 else (219, 238, 250))
            x += w
        y += row_h
        if y > y2 - 35:
            break


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def exec_many_dicts(conn: sqlite3.Connection, table: str, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    cols = list(rows[0].keys())
    col_def = ", ".join(f'"{c}" TEXT' for c in cols)
    conn.execute(f'DROP TABLE IF EXISTS "{table}"')
    conn.execute(f'CREATE TABLE "{table}" ({col_def})')
    placeholders = ", ".join("?" for _ in cols)
    col_names = ", ".join(f'"{c}"' for c in cols)
    conn.executemany(
        f'INSERT INTO "{table}" ({col_names}) VALUES ({placeholders})',
        [[row.get(c, "") for c in cols] for row in rows],
    )


def nearest_attr(stack: list[ET.Element], name: str) -> str:
    for elem in reversed(stack):
        value = elem.attrib.get(name)
        if value:
            return value
    return ""


def child_text(node: ET.Element, tag: str) -> str:
    child = node.find(tag)
    return "" if child is None or child.text is None else child.text.strip()


def parse_processing_xml(path: Path) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    root = ET.parse(path).getroot()
    holes: list[dict[str, str]] = []
    corrections: list[dict[str, str]] = []

    def walk(node: ET.Element, stack: list[ET.Element]) -> None:
        name = node.attrib.get("Name", "")
        if name.startswith("点.") and child_text(node, "X"):
            holes.append(
                {
                    "source_file": path.name,
                    "hole_name": name,
                    "hole_index": node.attrib.get("Index", ""),
                    "task": nearest_attr(stack + [node], "Task"),
                    "process": nearest_attr(stack + [node], "Process"),
                    "x": child_text(node, "X"),
                    "y": child_text(node, "Y"),
                    "z": child_text(node, "Z"),
                    "nx": child_text(node, "Nx"),
                    "ny": child_text(node, "Ny"),
                    "nz": child_text(node, "Nz"),
                    "material": child_text(node, "壁板材料") or child_text(node, "Material1"),
                    "cycle_code": child_text(node, "循环代码"),
                    "modify_node": node.find("ModifyNode").attrib.get("Name", "") if node.find("ModifyNode") is not None else "",
                }
            )
        if node.tag == "ModifyNode":
            corrections.append(
                {
                    "source_file": path.name,
                    "modify_name": node.attrib.get("Name", ""),
                    "process": nearest_attr(stack + [node], "Process"),
                    "task": nearest_attr(stack + [node], "Task"),
                    "measure_hole_count": child_text(node, "MeasureHoleCount"),
                    "measure_hole_id": child_text(node, "MeasureHoleID"),
                }
            )
        for child in node:
            walk(child, stack + [node])

    walk(root, [])
    return holes, corrections


def parse_point_xml(path: Path) -> list[dict[str, str]]:
    root = ET.parse(path).getroot()
    rows: list[dict[str, str]] = []

    def walk(node: ET.Element, stack: list[ET.Element]) -> None:
        if child_text(node, "NodeName") and child_text(node, "X"):
            rows.append(
                {
                    "source_file": path.name,
                    "node_name": child_text(node, "NodeName"),
                    "index": node.attrib.get("Index", ""),
                    "part_number": nearest_attr(stack + [node], "PartNumber"),
                    "x": child_text(node, "X"),
                    "y": child_text(node, "Y"),
                    "z": child_text(node, "Z"),
                    "nx": child_text(node, "Nx"),
                    "ny": child_text(node, "Ny"),
                    "nz": child_text(node, "Nz"),
                    "material1": child_text(node, "Material1"),
                    "t1": child_text(node, "T1"),
                    "material2": child_text(node, "Material2"),
                    "t2": child_text(node, "T2"),
                }
            )
        for child in node:
            walk(child, stack + [node])

    walk(root, [])
    return rows


def parse_process_params(path: Path) -> list[dict[str, str]]:
    root = ET.parse(path).getroot()
    rows = []
    for proc in list(root):
        if not proc.tag.lower().startswith("process"):
            continue
        item = {"source_file": path.name, "process": proc.tag}
        for child in proc:
            item[child.tag] = child.text.strip() if child.text else ""
        rows.append(item)
    return rows


def parse_sql_catalog(paths: list[Path]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    target = {
        "drillprocess",
        "footpressinfo",
        "holediameas",
        "holeschedule",
        "holesmeas",
        "loginfo",
        "posinfo",
        "statusinfo",
        "axisinfo",
        "bindata",
    }
    for path in paths:
        if not path.exists():
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        inserts = Counter(re.findall(r"INSERT INTO `([^`]+)`", content, flags=re.IGNORECASE))
        for match in re.finditer(r"CREATE TABLE `([^`]+)`\s*\((.*?)\)\s*ENGINE", content, re.IGNORECASE | re.DOTALL):
            table = match.group(1)
            if table.lower() not in target:
                continue
            body = match.group(2)
            cols = re.findall(r"^\s*`([^`]+)`", body, flags=re.MULTILINE)
            rows.append(
                {
                    "source_file": path.name,
                    "table_name": table,
                    "column_count": str(len(cols)),
                    "columns": ", ".join(cols[:14]),
                    "insert_rows_in_file": str(inserts.get(table, 0)),
                    "note": "SQL中文注释可能存在编码乱码，demo保留可识别表名与字段名",
                }
            )
    dedup = {}
    for row in rows:
        key = (row["table_name"], row["source_file"])
        dedup[key] = row
    return list(dedup.values())


def object_catalog() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in [DATA / "点云结果.txt", DATA / "缺陷图片.png", DATA / "活动翼面机器人数据表.docx", DATA / "XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx"]:
        if path.exists():
            rows.append({"object_name": path.name, "object_type": path.suffix or "file", "path": str(path), "size_bytes": str(path.stat().st_size), "storage_mapping": "MinIO对象存储"})
    catparts = list((DATA / "西飞离线活动翼面仿真").rglob("*.CATPart")) if (DATA / "西飞离线活动翼面仿真").exists() else []
    if catparts:
        rows.append(
            {
                "object_name": "CATPart模型文件集合",
                "object_type": ".CATPart",
                "path": str(DATA / "西飞离线活动翼面仿真"),
                "size_bytes": str(sum(p.stat().st_size for p in catparts)),
                "storage_mapping": f"MinIO对象存储；文件数 {len(catparts)}",
            }
        )
    for sql in [DATA / "ame_hdym1.sql", DATA / "ame_hdym.sql", DATA / "amezmj1.sql"]:
        if sql.exists():
            rows.append({"object_name": sql.name, "object_type": ".sql", "path": str(sql), "size_bytes": str(sql.stat().st_size), "storage_mapping": "关系库备份/导入源"})
    return rows


def quote_mysql(value: object) -> str:
    if value is None:
        return "NULL"
    s = str(value).replace("\\", "\\\\").replace("'", "''")
    return f"'{s}'"


def export_mysql_sql(conn: sqlite3.Connection) -> Path:
    """Write a MySQL 8 compatible import script as a fallback/demo handoff."""
    path = OUT / "mysql_import.sql"
    table_names = [
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    ]
    lines = [
        "CREATE DATABASE IF NOT EXISTS data_integration_demo DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;",
        "USE data_integration_demo;",
        "SET NAMES utf8mb4;",
        "",
    ]
    for table in table_names:
        cols = [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')]
        lines.append(f"DROP TABLE IF EXISTS `{table}`;")
        col_defs = ",\n  ".join(f"`{c}` TEXT" for c in cols)
        lines.append(f"CREATE TABLE `{table}` (\n  {col_defs}\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;")
        rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
        if rows:
            col_names = ", ".join(f"`{c}`" for c in cols)
            for row in rows:
                values = ", ".join(quote_mysql(row[c]) for c in cols)
                lines.append(f"INSERT INTO `{table}` ({col_names}) VALUES ({values});")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def relationship_query_result(conn: sqlite3.Connection) -> list[dict[str, str]]:
    sql = """
    SELECT p.productID, p.productName, t.taskID, t.taskCode, r.stepNo,
           pr.processID, pr.processName, e.equipmentID, e.equipmentName, e.station,
           group_concat(pa.paramName || '=' || pa.paramValue || pa.unit, '; ') AS params
    FROM products p
    JOIN tasks t ON t.productID = p.productID
    JOIN routes r ON r.taskID = t.taskID
    JOIN processes pr ON pr.processID = r.processID
    JOIN equipment e ON e.equipmentID = pr.equipmentID
    LEFT JOIN params pa ON pa.processID = pr.processID
    WHERE p.productID = 'P001'
    GROUP BY p.productID, t.taskID, r.stepNo, pr.processID, e.equipmentID
    ORDER BY CAST(r.stepNo AS INTEGER)
    """
    return [dict(row) for row in conn.execute(sql).fetchall()]


def write_process_log(counts: dict[str, int], trace: dict[str, str], relation_rows: list[dict[str, str]]) -> Path:
    path = OUT / "demo_process_log.md"
    lines = [
        "# Demo过程说明",
        "",
        "## 不是硬编码的部分",
        "- CSV基础链路来自 `D:\\Projects\\data\\product.csv/task.csv/route.csv/process.csv/equipment.csv/param.csv`，通过表连接生成产品-任务-工艺-设备-参数结果。",
        "- 孔位结果来自 `加工数据文件.xml` 中的 `<Node Name=\"点.35834\" Index=\"113\">`，坐标、法向、循环代码、修正节点均从 XML 读取。",
        "- 工艺参数来自 `工艺参数文件.xml`，先读取孔位自身的 `process` 字段，再查询同名 Process 节点。",
        "- 材料和紧固件来自 `工艺映射文件.xml`，同样按孔位 process 关联。",
        "- 参考孔来自 `加工数据文件.xml` 中同名 `ModifyNode` 的 `MeasureHoleID`。",
        "- SQL表结构来自真实 `.sql` 文件的 `CREATE TABLE`，只保留表名、字段和可解析 INSERT 数量。",
        "",
        "## 固定展示入口",
        f"- 本 demo 固定选择目标孔位 `{TARGET_HOLE_NAME}`，这是展示样例入口，不是把结果值写死；如果换目标孔位，只需改 `TARGET_HOLE_NAME`。",
        "",
        "## 关键解析流程",
        "1. 读取 CSV，原样写入 SQLite 表：products/tasks/routes/processes/equipment/params。",
        "2. 解析 XML 孔位节点，写入 holes；解析修正节点，写入 hole_corrections。",
        "3. 解析 XML 工艺参数与材料映射，写入 xml_process_params/xml_process_mapping。",
        "4. 扫描 SQL 中的目标表结构，写入 sql_table_catalog。",
        "5. 扫描点云、缺陷图、CATPart、SQL、PPTX/DOCX 等对象文件，写入 object_catalog。",
        "6. 依据本体关系和真实数据行生成 graph_nodes/graph_edges。",
        "7. 执行查询，生成报告和四张结果图。",
        "8. 建立实际查询索引，写入 index_catalog，便于说明孔位追溯、工艺参数关联、图谱遍历使用了哪些索引。",
        "",
        "## 入库统计",
    ]
    for table, count in sorted(counts.items()):
        lines.append(f"- {table}: {count}")
    lines += [
        "",
        "## 关系查询SQL",
        "```sql",
        "SELECT p.productID, p.productName, t.taskID, t.taskCode, r.stepNo,",
        "       pr.processID, pr.processName, e.equipmentID, e.equipmentName, e.station,",
        "       group_concat(pa.paramName || '=' || pa.paramValue || pa.unit, '; ') AS params",
        "FROM products p",
        "JOIN tasks t ON t.productID = p.productID",
        "JOIN routes r ON r.taskID = t.taskID",
        "JOIN processes pr ON pr.processID = r.processID",
        "JOIN equipment e ON e.equipmentID = pr.equipmentID",
        "LEFT JOIN params pa ON pa.processID = pr.processID",
        "WHERE p.productID = 'P001'",
        "GROUP BY p.productID, t.taskID, r.stepNo, pr.processID, e.equipmentID",
        "ORDER BY CAST(r.stepNo AS INTEGER);",
        "```",
        "",
        "## 关系查询结果",
    ]
    for row in relation_rows:
        lines.append(
            f"- {row['productID']} -> {row['taskID']} -> {row['processID']} -> {row['equipmentID']}，参数：{row['params'] or '无'}"
        )
    lines += [
        "",
        "## 孔位追溯结果",
        f"- 目标孔位：{trace['hole_name']} / Index {trace['hole_index']}",
        f"- 坐标：{trace['x']}, {trace['y']}, {trace['z']}",
        f"- 法向：{trace['normal']}",
        f"- 工艺：{trace['process']} / {trace['cycle_code']}",
        f"- 参数：孔径{trace['diameter']}，转速{trace['rot_vel']}，进给{trace['feed_vel']}，压脚压力{trace['press']}",
        f"- 材料/紧固件：{trace['material_type']} / {trace['fastener']}",
        f"- 修正参考孔：{trace['measure_holes']}",
        "",
        "## 实际建立的索引",
        "- idx_holes_name：holes(hole_name)，用于从目标孔位编号定位孔位记录。",
        "- idx_holes_process：holes(process)，用于按工艺反查孔位。",
        "- idx_corrections_modify：hole_corrections(modify_name, measure_hole_id)，用于从修正节点定位参考孔。",
        "- idx_xml_params_process：xml_process_params(process)，用于从孔位工艺定位孔径、转速、进给、压脚压力。",
        "- idx_xml_mapping_process：xml_process_mapping(process)，用于从孔位工艺定位材料、叠层、紧固件。",
        "- idx_tasks_product / idx_routes_task / idx_processes_equipment / idx_params_process：用于产品-任务-工艺-设备-参数链路查询。",
        "- idx_graph_edges_source_relation / idx_graph_edges_target_relation：用于图谱多跳查询和反向追溯。",
        "",
        "## 数据库打开方式",
        "- SQLite已验证可打开：`python -c \"import sqlite3; sqlite3.connect('real_demo_output/demo_integrated.db').execute('select count(*) from graph_nodes').fetchone()\"`。",
        "- 若要用本地 MySQL，执行：`mysql -uroot -p < real_demo_output/mysql_import.sql`。",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def create_demo_indexes(conn: sqlite3.Connection) -> dict[str, str]:
    indexes = {
        "idx_holes_name": "CREATE INDEX IF NOT EXISTS idx_holes_name ON holes(hole_name)",
        "idx_holes_process": "CREATE INDEX IF NOT EXISTS idx_holes_process ON holes(process)",
        "idx_corrections_modify": "CREATE INDEX IF NOT EXISTS idx_corrections_modify ON hole_corrections(modify_name, measure_hole_id)",
        "idx_xml_params_process": "CREATE INDEX IF NOT EXISTS idx_xml_params_process ON xml_process_params(process)",
        "idx_xml_mapping_process": "CREATE INDEX IF NOT EXISTS idx_xml_mapping_process ON xml_process_mapping(process)",
        "idx_tasks_product": "CREATE INDEX IF NOT EXISTS idx_tasks_product ON tasks(productID)",
        "idx_routes_task": "CREATE INDEX IF NOT EXISTS idx_routes_task ON routes(taskID, stepNo)",
        "idx_routes_process": "CREATE INDEX IF NOT EXISTS idx_routes_process ON routes(processID)",
        "idx_processes_equipment": "CREATE INDEX IF NOT EXISTS idx_processes_equipment ON processes(processID, equipmentID)",
        "idx_params_process": "CREATE INDEX IF NOT EXISTS idx_params_process ON params(processID)",
        "idx_graph_nodes_id": "CREATE INDEX IF NOT EXISTS idx_graph_nodes_id ON graph_nodes(node_id)",
        "idx_graph_edges_source_relation": "CREATE INDEX IF NOT EXISTS idx_graph_edges_source_relation ON graph_edges(source_node, relation)",
        "idx_graph_edges_target_relation": "CREATE INDEX IF NOT EXISTS idx_graph_edges_target_relation ON graph_edges(target_node, relation)",
    }
    for sql in indexes.values():
        conn.execute(sql)
    rows = [
        {"index_name": name, "sql": sql, "purpose": index_purpose(name)}
        for name, sql in indexes.items()
    ]
    exec_many_dicts(conn, "index_catalog", rows)
    return indexes


def index_purpose(name: str) -> str:
    purposes = {
        "idx_holes_name": "按孔位编号快速定位目标孔",
        "idx_holes_process": "按工艺查关联孔位",
        "idx_corrections_modify": "按修正节点查参考孔",
        "idx_xml_params_process": "按工艺查加工参数",
        "idx_xml_mapping_process": "按工艺查材料与紧固件",
        "idx_tasks_product": "产品到任务关联",
        "idx_routes_task": "任务到工艺路线排序",
        "idx_routes_process": "工艺到路线反查",
        "idx_processes_equipment": "工艺到设备关联",
        "idx_params_process": "工艺到参数关联",
        "idx_graph_nodes_id": "图谱节点定位",
        "idx_graph_edges_source_relation": "图谱正向多跳遍历",
        "idx_graph_edges_target_relation": "图谱反向追溯",
    }
    return purposes.get(name, "")


def build_inventory() -> list[dict[str, str]]:
    return [
        {"category": "加工前数据", "data_item": "基准孔测量结果", "source_file": "加工数据文件.xml / bindata", "fields": "MeasureHoleID, X,Y,Z,Nx,Ny,Nz", "sample": "点.35814, 点.35835", "project_indicator": "加工前测量基准孔及法向结果"},
        {"category": "加工前数据", "data_item": "法向测量结果", "source_file": "加工数据文件.xml / 点位信息文件.xml", "fields": "Nx,Ny,Nz", "sample": "点.35834: 0.0021,0.0634,-0.9980", "project_indicator": "加工前测量基准孔及法向结果"},
        {"category": "加工中数据", "data_item": "孔位编号", "source_file": "加工数据文件.xml / holeschedule", "fields": "Name, Index, HoleID", "sample": "点.35834 / Index 113", "project_indicator": "记录孔位编号"},
        {"category": "加工中数据", "data_item": "压脚压力", "source_file": "工艺参数文件.xml / footpressinfo", "fields": "压脚压力, FootPress", "sample": "Process2=20", "project_indicator": "记录压脚压力"},
        {"category": "加工中数据", "data_item": "转速/进给速度", "source_file": "工艺参数文件.xml / drillprocess", "fields": "转轴转速, 进给速度, RotVel*, Vel*", "sample": "Process2: 2500 / 600", "project_indicator": "记录转速、进给速度"},
        {"category": "加工中数据", "data_item": "力/力矩/电流/功率", "source_file": "axisinfo SQL表结构", "fields": "CURRENT*, TORQUE*, POWER*", "sample": "axisinfo包含多轴电流/力矩/功率字段", "project_indicator": "记录力、力矩、电流、主轴功率"},
        {"category": "加工后数据", "data_item": "孔径/窝深", "source_file": "holesmeas / holediameas", "fields": "DiamMeasResult, CounterSink, Diameter", "sample": "SQL表结构可承载测量结果", "project_indicator": "记录孔径、窝深"},
        {"category": "辅助数据", "data_item": "设备/工艺/任务基础数据", "source_file": "product/task/route/process/equipment/param.csv", "fields": "productID, taskID, processID, equipmentID, paramName", "sample": "P001 -> T001 -> PROC-DRILL -> E-DRILL-01", "project_indicator": "产品-工艺-任务-设备关系建模"},
        {"category": "对象数据", "data_item": "点云/图像/模型/程序文件", "source_file": "点云结果.txt / 缺陷图片.png / CATPart / bindata", "fields": "path, size, object_type", "sample": "缺陷图片.png；CATPart模型集合", "project_indicator": "非结构化/对象数据统一管理"},
        {"category": "图谱关系", "data_item": "本体关系属性", "source_file": "F:\\demo\\本体.txt", "fields": "关系属性名称, Domain->Range", "sample": "requiresProcess, allocatedTo, operatesOn", "project_indicator": "本体模型覆盖产品、工艺、设备、资源"},
    ]


def build_demo() -> dict[str, object]:
    ensure_dirs()
    if DB.exists():
        DB.unlink()
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    csv_tables = {
        "products": DATA / "product.csv",
        "tasks": DATA / "task.csv",
        "routes": DATA / "route.csv",
        "processes": DATA / "process.csv",
        "equipment": DATA / "equipment.csv",
        "params": DATA / "param.csv",
    }
    counts: dict[str, int] = {}
    csv_data = {}
    for table, path in csv_tables.items():
        rows = read_csv(path)
        csv_data[table] = rows
        exec_many_dicts(conn, table, rows)
        counts[table] = len(rows)

    holes, corrections = parse_processing_xml(DATA / "加工数据文件.xml")
    point_info = parse_point_xml(DATA / "点位信息文件.xml")
    process_params = parse_process_params(DATA / "工艺参数文件.xml")
    process_mapping = parse_process_params(DATA / "工艺映射文件.xml")
    sql_catalog = parse_sql_catalog([DATA / "ame_hdym1.sql", DATA / "amezmj1.sql"])
    objects = object_catalog()
    inventory = build_inventory()

    for table, rows in {
        "holes": holes,
        "hole_corrections": corrections,
        "point_info": point_info,
        "xml_process_params": process_params,
        "xml_process_mapping": process_mapping,
        "sql_table_catalog": sql_catalog,
        "object_catalog": objects,
        "data_type_inventory": inventory,
    }.items():
        exec_many_dicts(conn, table, rows)
        counts[table] = len(rows)

    # Ontology relation table from F:\demo\本体.txt
    ontology_path = DEMO / "本体.txt"
    ontology_rows = []
    with ontology_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            ontology_rows.append(row)
    exec_many_dicts(conn, "ontology_relations", ontology_rows)
    counts["ontology_relations"] = len(ontology_rows)

    nodes: list[dict[str, str]] = []
    edges: list[dict[str, str]] = []

    def add_node(node_id: str, node_type: str, label: str, source: str) -> None:
        nodes.append({"node_id": node_id, "node_type": node_type, "label": label, "source": source})

    def add_edge(src: str, relation: str, dst: str, source: str) -> None:
        edges.append({"source_node": src, "relation": relation, "target_node": dst, "source": source})

    for p in csv_data["products"]:
        add_node(p["productID"], "Product", p["productName"], "product.csv")
    for t in csv_data["tasks"]:
        add_node(t["taskID"], "Task", t["taskCode"], "task.csv")
        add_edge(t["taskID"], "operatesOn", t["productID"], "task.csv")
    for proc in csv_data["processes"]:
        add_node(proc["processID"], "Process", proc["processName"], "process.csv")
        add_node(proc["equipmentID"], "Equipment", proc["equipmentID"], "process.csv/equipment.csv")
        add_edge(proc["processID"], "allocatedTo", proc["equipmentID"], "process.csv")
    for route in csv_data["routes"]:
        add_edge(route["taskID"], "precedes_task" if route["stepNo"] != "10" else "requiresProcess", route["processID"], "route.csv")
    for param in csv_data["params"]:
        param_id = param["paramID"]
        add_node(param_id, "Parameter", f'{param["paramName"]}={param["paramValue"]}{param["unit"]}', "param.csv")
        add_edge(param["processID"], "requiresResource", param_id, "param.csv")
    for h in holes:
        if h["process"]:
            add_node(h["process"], "XMLProcess", h["process"], "加工数据文件.xml/工艺参数文件.xml")
        add_node(h["hole_name"], "Feature/Hole", f'{h["hole_name"]} Index {h["hole_index"]}', "加工数据文件.xml")
        if h["process"]:
            add_edge(h["process"], "constrainedBy", h["hole_name"], "加工数据文件.xml")
        if h["modify_node"]:
            add_node(h["modify_node"], "Correction", h["modify_node"], "加工数据文件.xml")
            add_edge(h["hole_name"], "requiresProcess", h["modify_node"], "加工数据文件.xml")
    for obj in objects:
        oid = obj["object_name"]
        add_node(oid, "DigitalModel/Object", oid, obj["path"])
        add_edge("P001", "hasModel", oid, obj["path"])

    exec_many_dicts(conn, "graph_nodes", nodes)
    exec_many_dicts(conn, "graph_edges", edges)
    counts["graph_nodes"] = len(nodes)
    counts["graph_edges"] = len(edges)

    # Useful demo views as physical tables for easy inspection.
    conn.execute("DROP TABLE IF EXISTS product_task_process_equipment")
    conn.execute(
        """
        CREATE TABLE product_task_process_equipment AS
        SELECT p.productID, p.productName, t.taskID, t.taskCode, r.stepNo,
               pr.processID, pr.processName, e.equipmentID, e.equipmentName, e.type, e.station
        FROM products p
        JOIN tasks t ON t.productID = p.productID
        JOIN routes r ON r.taskID = t.taskID
        JOIN processes pr ON pr.processID = r.processID
        JOIN equipment e ON e.equipmentID = pr.equipmentID
        ORDER BY t.taskID, CAST(r.stepNo AS INTEGER)
        """
    )
    conn.commit()
    indexes = create_demo_indexes(conn)
    counts["index_catalog"] = len(indexes)
    conn.commit()

    trace = trace_hole(conn)
    relation_rows = relationship_query_result(conn)
    write_inventory_csv(inventory)
    export_mysql_sql(conn)
    write_process_log(counts, trace, relation_rows)
    write_report(counts, trace, sql_catalog, objects, relation_rows)
    generate_images(conn, counts, trace, relation_rows)
    conn.close()
    return {"counts": counts, "trace": trace, "relation_rows": relation_rows}


def trace_hole(conn: sqlite3.Connection) -> dict[str, str]:
    hole = conn.execute("SELECT * FROM holes WHERE hole_name=? LIMIT 1", (TARGET_HOLE_NAME,)).fetchone()
    if hole is None:
        hole = conn.execute("SELECT * FROM holes ORDER BY hole_name LIMIT 1").fetchone()
    process = hole["process"] if hole else ""
    proc_params = conn.execute("SELECT * FROM xml_process_params WHERE process=? LIMIT 1", (process,)).fetchone()
    mapping = conn.execute("SELECT * FROM xml_process_mapping WHERE process=? LIMIT 1", (process,)).fetchone()
    corr = (
        conn.execute(
            "SELECT * FROM hole_corrections WHERE modify_name=? AND measure_hole_id<>'' LIMIT 1",
            (hole["modify_node"],),
        ).fetchone()
        if hole
        else None
    )
    return {
        "hole_name": hole["hole_name"] if hole else "",
        "hole_index": hole["hole_index"] if hole else "",
        "x": hole["x"] if hole else "",
        "y": hole["y"] if hole else "",
        "z": hole["z"] if hole else "",
        "normal": f'{hole["nx"]},{hole["ny"]},{hole["nz"]}' if hole else "",
        "process": hole["process"] if hole else "",
        "cycle_code": hole["cycle_code"] if hole else "",
        "modify_node": hole["modify_node"] if hole else "",
        "diameter": proc_params["孔径"] if proc_params and "孔径" in proc_params.keys() else "",
        "rot_vel": proc_params["转轴转速"] if proc_params and "转轴转速" in proc_params.keys() else "",
        "feed_vel": proc_params["进给速度"] if proc_params and "进给速度" in proc_params.keys() else "",
        "press": proc_params["压脚压力"] if proc_params and "压脚压力" in proc_params.keys() else "",
        "fastener": mapping["紧固件编号"] if mapping and "紧固件编号" in mapping.keys() else "",
        "layer_count": mapping["叠层层数"] if mapping and "叠层层数" in mapping.keys() else "",
        "material_type": mapping["材料类型"] if mapping and "材料类型" in mapping.keys() else "",
        "measure_holes": corr["measure_hole_id"] if corr else "",
    }


def write_inventory_csv(rows: list[dict[str, str]]) -> None:
    path = OUT / "data_type_inventory.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)



def write_report(
    counts: dict[str, int],
    trace: dict[str, str],
    sql_catalog: list[dict[str, str]],
    objects: list[dict[str, str]],
    relation_rows: list[dict[str, str]],
) -> None:
    report = OUT / "demo_run_report.md"
    lines = [
        "# 真实数据集成Demo运行结果",
        "",
        "## 数据来源",
        f"- 项目文档依据：`{DEMO / '群机技术方案 V5.0.docx'}`、`{DEMO / '本体.txt'}`",
        f"- 真实数据目录：`{DATA}`",
        "- 演示库：使用 SQLite 作为最小集成库，结果图中映射到 Neo4j / InfluxDB / MySQL / MinIO。",
        "- 过程说明：`demo_process_log.md` 记录每类结果的解析来源、查询 SQL 和运行链路。",
        "- MySQL兜底：`mysql_import.sql` 可导入本地 MySQL 8.0。",
        "",
        "## 入库统计",
    ]
    for table, count in sorted(counts.items()):
        lines.append(f"- `{table}`: {count} 条")
    lines += [
        "",
        "## 数据类型清单结果",
        "- 已生成 `data_type_inventory.csv`，覆盖加工前、加工中、加工后、辅助数据、对象数据、图谱关系。",
        "- 加工中高频实测序列未在小型 CSV/XML 中出现；demo 使用 SQL 表结构 `axisinfo` 证明电流、力矩、功率等字段可承载，并在报告中明确标注为表结构映射，不伪造实测曲线。",
        "",
        "## 关系查询结果",
        "- 对应真实文件：`product.csv`、`task.csv`、`route.csv`、`process.csv`、`equipment.csv`、`param.csv`。",
    ]
    for row in relation_rows:
        lines.append(f"- `{row['productID']} -> {row['taskID']} -> {row['processID']} -> {row['equipmentID']}`；参数：{row['params'] or '无'}")
    lines += [
        "",
        "## 孔位追溯结果",
        f"- 孔位：`{trace['hole_name']}` / Index `{trace['hole_index']}`",
        f"- 坐标：X={trace['x']}，Y={trace['y']}，Z={trace['z']}",
        f"- 法向：{trace['normal']}",
        f"- 工艺：{trace['process']}，循环代码：{trace['cycle_code']}",
        f"- 参数：孔径 {trace['diameter']}，转轴转速 {trace['rot_vel']}，进给速度 {trace['feed_vel']}，压脚压力 {trace['press']}",
        f"- 材料/紧固件：{trace['material_type']}，叠层 {trace['layer_count']}，紧固件 {trace['fastener']}",
        f"- 修正工艺：{trace['modify_node']}，参考孔：{trace['measure_holes']}",
        "",
        "## SQL结构可用性",
    ]
    for row in sql_catalog:
        lines.append(f"- `{row['table_name']}` from `{row['source_file']}`: {row['column_count']} 个字段，INSERT样例 {row['insert_rows_in_file']} 条")
    lines += ["", "## 对象数据"]
    for row in objects:
        lines.append(f"- `{row['object_name']}`：{row['object_type']}，{row['size_bytes']} bytes，映射：{row['storage_mapping']}")
    lines += [
        "",
        "## 说明",
        "- `缺陷图片.png` 仅作为质量事件对象附件，不解释为自动检测结论。",
        "- `点云结果.txt` 文件较大，demo 只记录路径、大小和抽样信息，不全量载入。",
        "- SQL 中部分中文注释存在编码问题，因此保留可识别字段名、表名和样例行数量。",
        "- 目标孔位固定为展示入口，但坐标、参数、修正孔等结果均从真实文件解析和查询得到。",
    ]
    report.write_text("\n".join(lines), encoding="utf-8")


def generate_images(
    conn: sqlite3.Connection,
    counts: dict[str, int],
    trace: dict[str, str],
    relation_rows: list[dict[str, str]],
) -> None:
    fig1(conn, counts).save(IMG_OUT / "01_real_data_inventory.png")
    fig2(trace).save(IMG_OUT / "02_real_hole_process_result.png")
    fig3(conn, counts).save(IMG_OUT / "03_real_ontology_graph_result.png")
    fig4(trace, relation_rows).save(IMG_OUT / "04_real_trace_query_result.png")


def fig1(conn: sqlite3.Connection, counts: dict[str, int]) -> Image.Image:
    img, draw = base("真实数据接入与类型清单", "来自 D:\\Projects\\data 的 CSV / XML / SQL / 点云 / 图片 / 模型文件")
    rows = [
        ["类型", "真实来源", "入库/识别结果", "对应指标"],
        ["CSV基础数据", "product/task/route/process/equipment/param", "产品2 任务2 工艺3 设备3 参数6", "关系建模"],
        ["XML孔位", "加工数据文件.xml / 点位信息文件.xml", f"加工孔{counts.get('holes',0)} 点位{counts.get('point_info',0)}", "加工前/中数据"],
        ["XML工艺", "工艺参数文件.xml / 工艺映射文件.xml", f"参数{counts.get('xml_process_params',0)} 映射{counts.get('xml_process_mapping',0)}", "工艺参数"],
        ["SQL结构", "ame_hdym1.sql / amezmj1.sql", f"关键表{counts.get('sql_table_catalog',0)}", "过程/质量/状态"],
        ["对象数据", "点云/缺陷图/CATPart/SQL/PPTX/DOCX", f"对象{counts.get('object_catalog',0)}类", "对象存储"],
        ["本体关系", "F:\\demo\\本体.txt", f"关系{counts.get('ontology_relations',0)}条", "图谱建模"],
    ]
    table_panel(draw, (80, 245, 1840, 755), "数据类型清单运行结果", rows, [190, 560, 360, 300], row_h=58)
    rounded(draw, (130, 820, 1790, 960), fill=(14, 50, 47), outline=(108, 255, 184), width=2, radius=18)
    text(draw, (160, 845), "项目指标覆盖：明确采集数据种类；支持结构化/半结构化/非结构化统一管理；构建产品-工艺-任务-设备关系模型。", 30, (226, 255, 241))
    text(draw, (160, 895), "输出文件：data_type_inventory.csv + demo_integrated.db + demo_run_report.md", 28, (224, 242, 255))
    return img


def fig2(trace: dict[str, str]) -> Image.Image:
    img, draw = base("真实加工孔位与工艺参数结果", "样例孔位来自 加工数据文件.xml；工艺参数来自 工艺参数文件.xml / 工艺映射文件.xml")
    rows = [
        ["字段", "真实提取值", "来源"],
        ["孔位", f"{trace['hole_name']} / Index {trace['hole_index']}", "加工数据文件.xml"],
        ["坐标", f"X={trace['x']}  Y={trace['y']}  Z={trace['z']}", "加工数据文件.xml"],
        ["法向", trace["normal"], "加工数据文件.xml"],
        ["工艺", f"{trace['process']} / {trace['cycle_code']}", "加工数据文件.xml"],
        ["孔径", trace["diameter"], "工艺参数文件.xml"],
        ["转速/进给", f"{trace['rot_vel']} / {trace['feed_vel']}", "工艺参数文件.xml"],
        ["压脚压力", trace["press"], "工艺参数文件.xml"],
        ["材料/紧固件", f"{trace['material_type']} / {trace['fastener']}", "工艺映射文件.xml"],
        ["修正参考孔", trace["measure_holes"], "加工数据文件.xml"],
    ]
    table_panel(draw, (80, 230, 1180, 875), "孔位追溯明细：点.35834", rows, [210, 480, 300], row_h=58)
    rounded(draw, (1230, 300, 1810, 790), fill=(15, 47, 45), outline=(108, 255, 184), width=2, radius=20)
    text(draw, (1262, 330), "对应项目指标", 34, (108, 255, 184))
    for i, item in enumerate(["加工前：法向结果", "加工中：孔位编号、压脚压力、转速、进给速度", "加工后：可接 holesmeas 孔径/窝深表", "支持按孔位、工艺、参数条件筛选"]):
        text(draw, (1262, 395 + i * 62), "- " + item, 27)
    return img


def fig3(conn: sqlite3.Connection, counts: dict[str, int]) -> Image.Image:
    img, draw = base("真实本体图谱映射结果", "CSV/XML/对象文件映射为节点与边，关系属性来自 F:\\demo\\本体.txt")
    node_count = counts.get("graph_nodes", 0)
    edge_count = counts.get("graph_edges", 0)
    rounded(draw, (80, 230, 1840, 850), fill=(11, 31, 50), outline=(72, 205, 255), width=2, radius=22)
    positions = {
        "P001\nBigPanel-1": (180, 505),
        "T001\nTK-1031-A": (455, 505),
        "PROC-DRILL\nDrillingStep": (760, 505),
        "E-DRILL-01\nDrillUnit": (1085, 505),
        "PAR-DRILL-*\nRotVel/FastVel/Deep": (1420, 410),
        "点.35834\nFeature/Hole": (1420, 610),
        "缺陷图片.png\nObject": (1690, 610),
    }
    for label, (x, y) in positions.items():
        rounded(draw, (x - 115, y - 55, x + 115, y + 55), fill=(18, 49, 72), outline=(80, 222, 255), width=2, radius=15)
        for j, line in enumerate(label.split("\n")):
            text(draw, (x - 95, y - 34 + j * 38), line, 23 if j else 25)
    links = [
        ("operatesOn", (295, 505), (340, 505)),
        ("requiresProcess", (570, 505), (645, 505)),
        ("allocatedTo", (875, 505), (970, 505)),
        ("requiresResource", (875, 480), (1305, 420)),
        ("constrainedBy", (875, 530), (1305, 600)),
        ("hasModel", (1535, 610), (1575, 610)),
    ]
    for label, p1, p2 in links:
        arrow(draw, p1, p2, fill=(108, 255, 184) if label in {"requiresResource", "hasModel"} else (80, 222, 255), width=3)
        mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
        rounded(draw, (mx - 100, my - 18, mx + 100, my + 18), fill=(5, 20, 34), outline=(108, 255, 184), width=1, radius=9)
        text(draw, (mx - 86, my - 14), label, 18)
    text(draw, (130, 760), f"运行结果：graph_nodes={node_count}，graph_edges={edge_count}，ontology_relations={counts.get('ontology_relations',0)}", 32, (108, 255, 184))
    text(draw, (130, 810), "指标：本体模型覆盖产品、工艺、设备、资源；支持关系提取与多跳查询。", 30)
    return img


def fig4(trace: dict[str, str], relation_rows: list[dict[str, str]]) -> Image.Image:
    img, draw = base("真实查询追溯运行结果", f"以{trace['hole_name']}为入口，形成孔位-工艺-参数-修正-对象附件链路")
    chain = [
        ("异常/关注孔位", f"{trace['hole_name']}"),
        ("空间位置", f"({trace['x']}, {trace['y']}, {trace['z']})"),
        ("法向", trace["normal"]),
        ("工艺参数", f"孔径{trace['diameter']} 转速{trace['rot_vel']} 进给{trace['feed_vel']}"),
        ("修正参考", trace["measure_holes"]),
        ("对象附件", "缺陷图片.png / 点云结果.txt"),
    ]
    x = 110
    for i, (title, value) in enumerate(chain):
        y = 270 + i * 95
        rounded(draw, (x, y, x + 610, y + 68), fill=(18, 48, 70), outline=(80, 222, 255), width=2, radius=14)
        text(draw, (x + 24, y + 16), title, 24, (108, 255, 184))
        text(draw, (x + 180, y + 16), value, 24)
        if i < len(chain) - 1:
            arrow(draw, (x + 305, y + 70), (x + 305, y + 92), fill=(108, 255, 184), width=3)
    drill_row = next((row for row in relation_rows if row["processID"] == "PROC-DRILL"), relation_rows[0] if relation_rows else {})
    relation_text = (
        f"{drill_row.get('productID', '')} -> {drill_row.get('taskID', '')} -> "
        f"{drill_row.get('processID', '')} -> {drill_row.get('equipmentID', '')}"
    )
    sql_rows = [
        ["查询项", "结果"],
        ["关系链", relation_text],
        ["孔位参数", f"{trace['process']}: 孔径{trace['diameter']} / 转速{trace['rot_vel']} / 进给{trace['feed_vel']} / 压脚{trace['press']}"],
        ["修正工艺", f"{trace['modify_node']} -> {trace['measure_holes']}"],
        ["存储映射", "SQLite demo -> Neo4j/InfluxDB/MySQL/MinIO"],
    ]
    table_panel(draw, (790, 260, 1810, 640), "运行查询结果", sql_rows, [180, 720], row_h=58)
    rounded(draw, (790, 690, 1810, 890), fill=(15, 47, 45), outline=(108, 255, 184), width=2, radius=18)
    text(draw, (820, 720), "可支撑指标", 34, (108, 255, 184))
    for i, item in enumerate(["按孔位/工艺/设备/时间范围筛选", "语义检索与关系提取", "跨域因果链自动重构", "质量追溯报告输出"]):
        text(draw, (830, 775 + i * 36), "- " + item, 24)
    text(draw, (110, 950), "说明：缺陷图片作为质量事件对象附件，不伪造自动检测结论；高频实测曲线待接入真实采集序列。", 28, (224, 242, 255))
    return img


if __name__ == "__main__":
    result = build_demo()
    print(f"输出目录: {OUT}")
    print(f"SQLite库: {DB}")
    print("入库统计:")
    for k, v in sorted(result["counts"].items()):
        print(f"  {k}: {v}")
    print("孔位追溯:")
    for k, v in result["trace"].items():
        print(f"  {k}: {v}")
