from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import textwrap


OUT = Path(__file__).resolve().parent / "ppt_demo_images"
OUT.mkdir(exist_ok=True)

W, H = 1920, 1080
FONT = Path("C:/Windows/Fonts/simhei.ttf")
BOLD = Path("C:/Windows/Fonts/simhei.ttf")


def font(size):
    return ImageFont.truetype(str(FONT), size=size)


def text_size(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def rounded(draw, xy, fill, outline=None, width=2, radius=22):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw, p1, p2, fill=(78, 218, 255), width=5):
    draw.line([p1, p2], fill=fill, width=width)
    angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    head = 18
    for delta in (math.pi * 0.82, -math.pi * 0.82):
        end = (p2[0] + head * math.cos(angle + delta), p2[1] + head * math.sin(angle + delta))
        draw.line([p2, end], fill=fill, width=width)


def wrap_text(text, max_chars):
    lines = []
    for part in text.split("\n"):
        lines.extend(textwrap.wrap(part, width=max_chars, break_long_words=False, replace_whitespace=False) or [""])
    return lines


def draw_text_box(draw, xy, title, lines, fill=(20, 38, 58), outline=(66, 204, 255),
                  title_color=(112, 242, 255), text_color=(226, 241, 255), wchars=14):
    x1, y1, x2, y2 = xy
    rounded(draw, xy, fill=fill, outline=outline, width=2, radius=18)
    draw.text((x1 + 28, y1 + 22), title, font=font(34), fill=title_color)
    y = y1 + 78
    for line in lines:
        wrapped = wrap_text(line, wchars)
        for idx, item in enumerate(wrapped):
            prefix = "- " if idx == 0 else "  "
            draw.text((x1 + 30, y), prefix + item, font=font(24), fill=text_color)
            y += 34


def draw_indicator_panel(draw, indicators, x=1310, y=92, w=520):
    h = 92 + len(indicators) * 42
    rounded(draw, (x, y, x + w, y + h), fill=(15, 44, 42), outline=(77, 232, 166), width=2, radius=18)
    draw.text((x + 26, y + 18), "项目指标", font=font(32), fill=(108, 255, 184))
    yy = y + 68
    for item in indicators:
        draw.text((x + 26, yy), "- " + item, font=font(23), fill=(226, 255, 241))
        yy += 42


def base(title, subtitle=None):
    img = Image.new("RGB", (W, H), (5, 13, 28))
    draw = ImageDraw.Draw(img)

    for y in range(H):
        c = int(20 + 30 * y / H)
        draw.line((0, y, W, y), fill=(4, 12 + c // 6, 28 + c // 3))

    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 80):
        gd.line((x, 0, x, H), fill=(42, 96, 134, 30), width=1)
    for y in range(0, H, 80):
        gd.line((0, y, W, y), fill=(42, 96, 134, 24), width=1)
    img = Image.alpha_composite(img.convert("RGBA"), grid)

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-280, -280, 620, 620), fill=(26, 139, 205, 55))
    gd.ellipse((1320, 650, 2140, 1330), fill=(22, 180, 132, 38))
    glow = glow.filter(ImageFilter.GaussianBlur(80))
    img = Image.alpha_composite(img, glow).convert("RGB")
    draw = ImageDraw.Draw(img)

    draw.text((80, 42), title, font=font(58), fill=(235, 250, 255))
    draw.line((80, 122, 840, 122), fill=(71, 221, 255), width=4)
    if subtitle:
        draw.text((82, 136), subtitle, font=font(27), fill=(154, 191, 216))
    return img, ImageDraw.Draw(img)


def save(img, name):
    path = OUT / name
    img.save(path)
    return path


def fig1():
    img, draw = base("数据集成任务总览", "活动翼面群机智能制造：从多源数据到查询追溯与智能应用")
    indicators = [
        "完成群机制造本体建模",
        "完成“产品-工艺-任务-设备”关系建模",
        "明确采集数据种类",
        "构建基于本体的数据存储体系",
        "实现查询、关系提取、条件筛选",
    ]
    draw_indicator_panel(draw, indicators)

    draw_text_box(draw, (90, 250, 545, 820), "项目对象", [
        "移动制孔设备", "测量设备", "AGV", "传感器", "环境采集系统"
    ], wchars=12)
    draw_text_box(draw, (705, 235, 1215, 850), "数据集成核心模块", [
        "数据采集", "数据清洗", "时间戳校正", "本体映射", "关联存储", "查询追溯"
    ], fill=(18, 36, 66), wchars=13)
    draw_text_box(draw, (1375, 420, 1830, 850), "应用输出", [
        "质量预测", "因果追溯", "异常定位", "数字孪生展示", "任务重规划"
    ], fill=(17, 44, 48), outline=(77, 232, 166), title_color=(108, 255, 184), wchars=12)
    arrow(draw, (560, 535), (685, 535))
    arrow(draw, (1235, 535), (1360, 535), fill=(77, 232, 166))
    draw.text((120, 890), "建设目标：把加工、设备、质量、工艺数据统一组织为可查、可筛、可关联、可追溯的数据资产。", font=font(31), fill=(216, 235, 255))
    return save(img, "01_数据集成任务总览.png")


def fig2():
    img, draw = base("加工全过程数据采集清单", "按加工前、加工中、加工后与辅助数据组织真实项目数据项")
    draw_indicator_panel(draw, [
        "支持加工前/中/后全过程采集",
        "支持结构化、半结构化、非结构化统一管理",
        "支持边缘端实时清洗、质量评估、时间戳校正",
    ], x=1170, y=92, w=660)

    cols = [
        ("加工前", ["基准孔测量结果", "法向测量结果"]),
        ("加工中", ["孔位编号", "压脚压力", "主轴功率", "转速", "进给速度", "力 / 力矩", "电流", "振动"]),
        ("加工后", ["孔位精度", "孔径", "窝深"]),
        ("辅助数据", ["激光跟踪仪", "结构光扫描仪", "孔位几何检测仪", "扭矩/拉力传感器", "环境采集系统", "测量图像 / 点云", "NC程序文件", "离线编程轨迹"]),
    ]
    x = 80
    for i, (title, items) in enumerate(cols):
        x1 = x + i * 455
        y1 = 335
        x2 = x1 + 410
        y2 = 905
        color = (17, 38, 62) if i < 3 else (20, 45, 48)
        outline = (72, 205, 255) if i < 3 else (77, 232, 166)
        rounded(draw, (x1, y1, x2, y2), fill=color, outline=outline, width=2, radius=20)
        draw.text((x1 + 30, y1 + 28), title, font=font(38), fill=(235, 250, 255))
        draw.line((x1 + 30, y1 + 82, x2 - 30, y1 + 82), fill=outline, width=3)
        yy = y1 + 118
        for item in items:
            draw.text((x1 + 32, yy), "- " + item, font=font(27), fill=(224, 240, 255))
            yy += 54
    draw.text((100, 935), "数据进入存储前统一执行：去重 / 失真剔除 / 质量评估 / 时间戳校正 / 弹性窗口采样率补偿", font=font(30), fill=(108, 255, 184))
    return save(img, "02_全过程数据采集清单.png")


def node(draw, center, label, fill=(18, 42, 70), outline=(72, 205, 255), r=72, fs=25):
    x, y = center
    rounded(draw, (x - r, y - r // 2, x + r, y + r // 2), fill=fill, outline=outline, width=2, radius=18)
    tw, th = text_size(draw, label, font(fs))
    draw.text((x - tw / 2, y - th / 2 - 2), label, font=font(fs), fill=(235, 250, 255))


def relation(draw, p1, p2, label, color=(78, 218, 255)):
    arrow(draw, p1, p2, fill=color, width=3)
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    rounded(draw, (mx - 92, my - 20, mx + 92, my + 20), fill=(4, 19, 35), outline=color, width=1, radius=10)
    tw, th = text_size(draw, label, font(20))
    draw.text((mx - tw / 2, my - th / 2 - 2), label, font=font(20), fill=(218, 246, 255))


def fig3():
    img, draw = base("本体关系模型与图谱映射", "参考 F:\\demo\\本体.txt：用关系属性表达产品、工艺、任务、设备的项目语义")
    draw_indicator_panel(draw, [
        "本体模型覆盖产品、工艺、设备、资源",
        "形成“产品-工艺-任务-设备”关系模型",
        "支持关系提取与多跳查询",
    ], x=1230, y=92, w=600)

    center = (940, 505)
    node(draw, center, "产品/装配对象", fill=(15, 54, 74), outline=(108, 255, 184), r=112, fs=30)
    nodes = {
        "部件": (525, 300),
        "物理实例": (520, 520),
        "数字模型": (575, 735),
        "工艺过程": (940, 225),
        "任务": (1355, 340),
        "后续任务": (1710, 385),
        "并行任务": (1710, 485),
        "设备/站位": (1440, 585),
        "能力资源": (1195, 760),
    }
    for label, pos in nodes.items():
        node(draw, pos, label, r=88)
    relation(draw, (850, 462), (610, 325), "hasComponent")
    relation(draw, (830, 505), (610, 520), "hasIndividual")
    relation(draw, (855, 550), (650, 712), "hasModel")
    relation(draw, (940, 455), (940, 270), "requiresProcess")
    relation(draw, (1000, 265), (1200, 720), "requiresResource", color=(77, 232, 166))
    relation(draw, (1285, 355), (1020, 500), "operatesOn")
    relation(draw, (1435, 350), (1625, 380), "precedes_task")
    relation(draw, (1435, 360), (1625, 480), "parallel_task", color=(77, 232, 166))
    relation(draw, (1380, 385), (1430, 540), "allocatedTo", color=(77, 232, 166))

    rounded(draw, (120, 860, 1800, 990), fill=(13, 35, 50), outline=(108, 255, 184), width=2, radius=18)
    draw.text((150, 882), "映射说明：本体关系 → Neo4j图数据库节点与边；hasModel 指向 MinIO 对象存储；任务时序与资源分配支持多跳查询和质量追溯。", font=font(30), fill=(232, 248, 255))
    draw.text((150, 932), "示例链路：产品/装配对象 → requiresProcess → 工艺过程 → requiresResource → 能力资源 → allocatedTo → 设备/站位", font=font(27), fill=(108, 255, 184))
    return save(img, "03_本体关系模型与图谱映射.png")


def fig4():
    img, draw = base("图-时序联合存储与质量追溯", "图数据库 + 时序数据库混合架构，支撑语义检索、事件链重构和源头定位")
    draw_indicator_panel(draw, [
        "图数据库与时序数据库混合架构",
        "按毫秒级时间范围、设备集群、物理事件标签定位",
        "支持语义检索、跨域因果链自动重构",
        "高频热数据过滤、压缩、聚合后上传必要特征",
    ], x=1120, y=90, w=710)

    draw_text_box(draw, (85, 280, 465, 775), "清洗后数据", [
        "过程数据：电流、力、扭矩、振动",
        "质量数据：孔位精度、孔径、窝深",
        "事件数据：报警、异常、工序状态",
        "统一时间戳与质量评估"
    ], wchars=13)
    arrow(draw, (485, 525), (595, 525))

    dbs = [
        ("Neo4j", "知识图谱节点与关系", (630, 270, 1035, 380), (20, 54, 73), (72, 205, 255)),
        ("InfluxDB", "电流 / 力 / 扭矩 / 振动", (630, 405, 1035, 515), (17, 48, 63), (108, 255, 184)),
        ("MySQL", "设备档案 / 工艺参数 / 任务流程", (630, 540, 1035, 650), (20, 43, 66), (72, 205, 255)),
        ("MinIO", "点云 / 图像 / NC / 轨迹", (630, 675, 1035, 785), (18, 45, 48), (108, 255, 184)),
    ]
    rounded(draw, (590, 230, 1075, 825), fill=(10, 27, 44), outline=(86, 160, 205), width=2, radius=24)
    draw.text((665, 242), "混合存储体系", font=font(34), fill=(235, 250, 255))
    for name, desc, box, fill, outline in dbs:
        rounded(draw, box, fill=fill, outline=outline, width=2, radius=18)
        draw.text((box[0] + 26, box[1] + 20), name, font=font(32), fill=(235, 250, 255))
        max_desc = 17 if name in {"MySQL", "MinIO", "InfluxDB"} else 18
        desc_lines = wrap_text(desc, max_desc)
        yy = box[1] + 24
        for line in desc_lines[:2]:
            draw.text((box[0] + 170, yy), line, font=font(20), fill=(218, 240, 255))
            yy += 32

    arrow(draw, (1090, 525), (1205, 525), fill=(77, 232, 166))
    draw_text_box(draw, (1230, 355, 1825, 795), "查询追溯链路", [
        "异常孔位 / 质量事件",
        "时间窗口",
        "设备状态",
        "工艺参数",
        "因果链",
        "源头定位"
    ], fill=(16, 45, 48), outline=(77, 232, 166), title_color=(108, 255, 184), wchars=15)
    draw.text((120, 900), "联合索引：时间范围 + 设备集群 + 物理事件标签 + 产品部位 + 工艺步骤", font=font(32), fill=(108, 255, 184))
    draw.text((120, 950), "结果输出：质量追溯报告、异常源头定位、后续质量预测与动态补偿数据基础", font=font(30), fill=(225, 242, 255))
    return save(img, "04_图时序联合存储与质量追溯.png")


if __name__ == "__main__":
    paths = [fig1(), fig2(), fig3(), fig4()]
    for p in paths:
        print(p)
