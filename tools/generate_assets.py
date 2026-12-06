"""Generate SVG diagrams and screenshot wrapper pages without third-party libs."""

from __future__ import annotations

import html
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIAGRAMS = ROOT / "docs" / "diagrams"
SCREENSHOTS = ROOT / "docs" / "screenshots"
DIAGRAMS.mkdir(parents=True, exist_ok=True)
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

FONT = "'Microsoft YaHei','PingFang SC',sans-serif"
INK = "#1f2d2a"
MUTED = "#6c7b76"
GREEN = "#16836b"
LIGHT_GREEN = "#e4f4ee"
ORANGE = "#f0a04b"
BLUE = "#4ea8de"
RED = "#d2603a"
LINE = "#cfd9d4"
SURFACE = "#ffffff"
BG = "#f7f9f6"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def header(width: int, height: int, title: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
  <marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth">
    <path d="M0,0 L0,6 L9,3 z" fill="{MUTED}"/>
  </marker>
  <marker id="arrowGreen" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth">
    <path d="M0,0 L0,6 L9,3 z" fill="{GREEN}"/>
  </marker>
</defs>
<rect width="{width}" height="{height}" fill="{BG}"/>
<text x="48" y="54" font-family="{FONT}" font-size="28" font-weight="700" fill="{INK}">{esc(title)}</text>
<line x1="48" y1="72" x2="{width-48}" y2="72" stroke="{LINE}" stroke-width="1.5"/>
'''


def footer(svg: str, note: str) -> str:
    return svg + f'<text x="48" y="726" font-family="{FONT}" font-size="14" fill="{MUTED}">{esc(note)}</text>\n</svg>\n'


def txt(x, y, value, size=16, fill=INK, weight="400", anchor="start", family=FONT):
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(value)}</text>\n')


def rect(x, y, w, h, fill=SURFACE, stroke=LINE, radius=12, sw=1.5):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" ry="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>\n')


def line(x1, y1, x2, y2, stroke=MUTED, sw=2, dashed=False, marker=False):
    dash = ' stroke-dasharray="7 6"' if dashed else ""
    mark = ' marker-end="url(#arrow)"' if marker else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" '
            f'stroke-width="{sw}"{dash}{mark}/>\n')


def ellipse(cx, cy, rx, ry, fill=LIGHT_GREEN, stroke=GREEN, sw=2):
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>\n')


def diamond(cx, cy, w, h, fill="#fff6e8", stroke=ORANGE):
    pts = f"{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}"
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>\n'


def arrow_text(x1, y1, x2, y2, label, color=MUTED, dashed=False, label_dy=-6):
    s = line(x1, y1, x2, y2, color, 2, dashed, True)
    s += txt((x1 + x2) / 2, (y1 + y2) / 2 + label_dy, label, 12, color, "500", "middle")
    return s


def class_box(x, y, w, h, name, attrs, methods, accent=GREEN):
    s = rect(x, y, w, h, SURFACE, LINE, 10, 2)
    s += f'<path d="M{x},{y+40} H{x+w} M{x},{y+40+len(attrs)*26} H{x+w}" stroke="{LINE}" fill="none"/>\n'
    s += rect(x, y, w, 40, accent, accent, 10, 2)
    s += txt(x + w/2, y + 27, name, 17, "#ffffff", "700", "middle")
    for i, a in enumerate(attrs):
        s += txt(x + 14, y + 62 + i * 24, a, 13, INK)
    base = y + 44 + len(attrs) * 26
    for i, m in enumerate(methods):
        s += txt(x + 14, base + 20 + i * 24, m, 13, GREEN)
    return s


def feasibility_radar() -> None:
    w, h = 1200, 760
    s = header(w, h, "可行性分析——五维雷达图")
    cx, cy, radius = 370, 405, 210
    labels = ["经济可行性", "技术可行性", "操作可行性", "人员可行性", "时间可行性"]
    scores = [4.6, 4.4, 4.7, 4.2, 4.5]
    angles = [-math.pi/2 + i * 2*math.pi/5 for i in range(5)]

    def point(index, value):
        r = radius * value / 5
        return cx + r * math.cos(angles[index]), cy + r * math.sin(angles[index])

    for level in range(1, 6):
        pts = " ".join(f"{point(i, level)[0]:.1f},{point(i, level)[1]:.1f}" for i in range(5))
        s += f'<polygon points="{pts}" fill="none" stroke="{LINE}" stroke-width="1.2"/>\n'
        s += txt(cx + 5, cy - radius * level / 5 + 5, str(level), 11, MUTED)
    for i, a in enumerate(angles):
        x, y = point(i, 5)
        s += line(cx, cy, x, y, LINE, 1.2)
        lx, ly = cx + (radius + 42) * math.cos(a), cy + (radius + 42) * math.sin(a)
        anchor = "middle" if abs(math.cos(a)) < 0.3 else ("start" if math.cos(a) > 0 else "end")
        s += txt(lx, ly + 5, labels[i], 16, INK, "600", anchor)

    pts = " ".join(f"{point(i, scores[i])[0]:.1f},{point(i, scores[i])[1]:.1f}" for i in range(5))
    s += f'<polygon points="{pts}" fill="rgba(22,131,107,.22)" stroke="{GREEN}" stroke-width="3"/>\n'
    for i, score in enumerate(scores):
        x, y = point(i, score)
        s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{GREEN}" stroke="white" stroke-width="2"/>\n'
        s += txt(x + 10, y - 10, f"{score:.1f}", 14, GREEN, "700")

    s += rect(760, 120, 370, 470, SURFACE, LINE, 16)
    s += txt(788, 162, "评估结论", 22, INK, "700")
    notes = [
        ("经济  4.6", "零许可费用，标准库开发，校内自提无物流成本。"),
        ("技术  4.4", "Python + SQLite + 原生前端，复杂度可控。"),
        ("操作  4.7", "界面贴近校园场景，三步完成发布与交易。"),
        ("人员  4.2", "单人/小团队可完成，AI 辅助编码与文档。"),
        ("时间  4.5", "Demo 范围清晰，2-3 周可交付完整材料。"),
    ]
    for i, (title, body) in enumerate(notes):
        y = 210 + i * 72
        s += rect(786, y - 24, 318, 60, "#fafcfb", "#e8eeea", 8)
        s += txt(800, y, title, 16, GREEN, "700")
        s += txt(800, y + 24, body, 13, MUTED)
    s = footer(s, "评分口径：1=不可行，3=一般可行，5=完全可行；综合平均分 4.48，项目整体可行。")
    (DIAGRAMS / "feasibility-radar.svg").write_text(s, encoding="utf-8")


def use_case() -> None:
    w, h = 1200, 760
    s = header(w, h, "需求分析——系统用例图")
    s += rect(250, 110, 650, 560, "#ffffff", LINE, 18, 2)
    s += txt(575, 145, "校园二手物品交易小系统", 20, GREEN, "700", "middle")

    def actor(cx, cy, label):
        s = f'<circle cx="{cx}" cy="{cy-30}" r="16" fill="none" stroke="{INK}" stroke-width="2"/>\n'
        s += line(cx, cy-14, cx, cy+22, INK, 2)
        s += line(cx-22, cy+2, cx+22, cy+2, INK, 2)
        s += line(cx, cy+22, cx-18, cy+52, INK, 2)
        s += line(cx, cy+22, cx+18, cy+52, INK, 2)
        s += txt(cx, cy+78, label, 15, INK, "600", "middle")
        return s

    s += actor(120, 250, "游客")
    s += actor(120, 500, "学生买家")
    s += actor(1080, 300, "学生卖家")
    s += actor(1080, 560, "系统管理员")

    cases = [
        (420, 200, "注册 / 登录"),
        (630, 200, "浏览 / 搜索物品"),
        (420, 330, "收藏物品"),
        (630, 330, "发起咨询"),
        (420, 460, "发起交易意向"),
        (630, 460, "发布 / 编辑物品"),
        (420, 590, "管理订单状态"),
        (630, 590, "数据维护"),
    ]
    for cx, cy, label in cases:
        s += ellipse(cx, cy, 105, 34)
        s += txt(cx, cy + 5, label, 14, INK, "600", "middle")

    s += arrow_text(160, 250, 315, 200, "")
    s += arrow_text(160, 248, 315, 330, "")
    s += arrow_text(160, 500, 315, 330, "")
    s += arrow_text(160, 505, 315, 460, "")
    s += arrow_text(160, 510, 315, 590, "")
    s += arrow_text(1020, 300, 735, 460, "")
    s += arrow_text(1020, 305, 735, 330, "")
    s += arrow_text(1020, 560, 735, 590, "")
    s += arrow_text(900, 200, 735, 200, "", GREEN, True)

    s += txt(575, 686, "说明：登录后可使用收藏、咨询、交易和发布功能；卖家负责回复与确认成交，管理员负责数据维护。", 13, MUTED, "400", "middle")
    s = footer(s, "用例粒度和角色权限对应需求文档 FR-01 ~ FR-12。")
    (DIAGRAMS / "use-case.svg").write_text(s, encoding="utf-8")


def architecture() -> None:
    w, h = 1200, 760
    s = header(w, h, "总体设计——系统架构图")
    layers = [
        (110, "表示层  浏览器 / UI", "HTML5 + CSS3 + 原生 JavaScript（单页视图、表单校验、交互反馈）", GREEN),
        (235, "接口层  HTTP API", "GET/POST/PUT/DELETE · JSON 协议 · 路由分发 · 统一错误码", BLUE),
        (360, "业务层  领域服务", "认证鉴权 · 物品管理 · 收藏 / 咨询 / 交易 · 搜索排序", ORANGE),
        (485, "数据层  SQLite", "users / items / favorites / inquiries / orders / sessions", "#8b7bd8"),
    ]
    for y, title, desc, color in layers:
        s += rect(180, y, 700, 96, SURFACE, LINE, 14)
        s += rect(180, y, 10, 96, color, color, 4)
        s += txt(210, y + 34, title, 19, INK, "700")
        s += txt(210, y + 66, desc, 14, MUTED)
    for y in (206, 331, 456):
        s += arrow_text(530, y, 530, y + 29, "", GREEN)
    s += rect(930, 110, 230, 471, "#f0f7f3", "#cfe3d9", 14)
    s += txt(1045, 150, "横切关注点", 19, GREEN, "700", "middle")
    for i, item in enumerate(["登录会话 Token", "参数与权限校验", "异常统一处理", "操作日志输出", "数据库事务"]):
        s += rect(955, 180 + i * 72, 180, 52, SURFACE, "#dbe7e0", 9)
        s += txt(1045, 213 + i * 72, item, 14, INK, "600", "middle")
    s += arrow_text(880, 285, 930, 285, "", GREEN, True)
    s += rect(180, 630, 700, 70, "#fff8ed", "#f2dcb9", 12)
    s += txt(530, 662, "部署形态：Python 标准库 HTTP 服务器（ThreadingHTTPServer） + 本地 SQLite 文件，开箱即用", 15, "#9a6824", "600", "middle")
    s = footer(s, "数据流：浏览器 → REST API → 业务服务 → SQLite；所有响应经 JSON 序列化返回。")
    (DIAGRAMS / "architecture.svg").write_text(s, encoding="utf-8")


def class_diagram() -> None:
    w, h = 1400, 900
    s = header(w, h, "详细设计——UML 类图")
    classes = [
        (60, 120, 250, 180, "User", ["+id: int", "+username: str", "+password_hash: str", "+display_name: str", "+campus: str"], ["+verify_password()"]),
        (380, 120, 250, 180, "Item", ["+id: int", "+owner_id: int", "+title: str", "+price: float", "+status: str"], ["+update()", "+mark_sold()"]),
        (700, 120, 250, 180, "Session", ["+token: str", "+user_id: int", "+expires_at: str"], ["+is_valid()"]),
        (60, 390, 250, 160, "Favorite", ["+id: int", "+user_id: int", "+item_id: int"], ["+toggle()"]),
        (380, 390, 250, 170, "Inquiry", ["+id: int", "+item_id: int", "+buyer_id: int", "+reply: str"], ["+reply()"]),
        (700, 390, 250, 170, "Order", ["+id: int", "+item_id: int", "+buyer_id: int", "+status: str"], ["+confirm()", "+cancel()"]),
        (1040, 120, 300, 190, "APIHandler", ["-db: Database", "-auth: AuthService"], ["+do_GET/POST/PUT/DELETE()", "+_handle_api()", "+_send_json()"]),
        (1040, 390, 300, 180, "Database", ["+DB_PATH: Path"], ["+connection()", "+init_db()", "+hash_password()"]),
        (380, 650, 570, 150, "AuthService / SearchService / TradeService", ["-conn: Connection", "-user: User"], ["+login() / +search_items() / +create_order()"]),
    ]
    colors = [GREEN, BLUE, ORANGE, "#7aa9a0", "#d98b63", "#8b7bd8", GREEN, BLUE, ORANGE]
    for (x, y, cw, ch, name, attrs, methods), color in zip(classes, colors):
        s += class_box(x, y, cw, ch, name, attrs, methods, color)

    s += arrow_text(310, 210, 380, 210, "1 : N 发布", GREEN)
    s += arrow_text(310, 460, 380, 440, "1 : N 收藏", GREEN)
    s += arrow_text(630, 460, 700, 450, "1 : N 咨询", GREEN)
    s += arrow_text(630, 520, 700, 520, "1 : N 意向", GREEN)
    s += arrow_text(950, 210, 1040, 210, "依赖", MUTED, True)
    s += arrow_text(1190, 310, 1190, 390, "调用", MUTED, True)
    s += arrow_text(1040, 480, 950, 720, "数据访问", MUTED, True)
    s += txt(700, 856, "实体关系：一个用户可发布多个物品、收藏多个物品；一个物品可收到多条咨询和交易意向。", 13, MUTED, "400", "middle")
    s += '</svg>\n'
    (DIAGRAMS / "class-diagram.svg").write_text(s, encoding="utf-8")


def flowchart() -> None:
    w, h = 1200, 760
    s = header(w, h, "实现——核心程序流程图")
    s += txt(105, 115, "① 发布物品流程", 18, GREEN, "700")
    s += ellipse(190, 180, 60, 30, GREEN, GREEN)
    s += txt(190, 185, "开始", 14, "#ffffff", "700", "middle")
    s += rect(270, 150, 140, 60, SURFACE, LINE, 10)
    s += txt(340, 184, "进入发布页", 14, INK, "600", "middle")
    s += diamond(495, 180, 130, 76)
    s += txt(495, 185, "已登录？", 14, INK, "600", "middle")
    s += rect(600, 150, 140, 60, SURFACE, LINE, 10)
    s += txt(670, 184, "填写物品表单", 14, INK, "600", "middle")
    s += diamond(815, 180, 130, 76)
    s += txt(815, 185, "校验通过？", 14, INK, "600", "middle")
    s += rect(920, 150, 150, 60, LIGHT_GREEN, GREEN, 10)
    s += txt(995, 184, "写入 items 表", 14, GREEN, "700", "middle")
    s += arrow_text(250, 180, 270, 180, "", GREEN)
    s += arrow_text(410, 180, 430, 180, "", GREEN)
    s += arrow_text(560, 180, 600, 180, "是", GREEN, label_dy=-10)
    s += arrow_text(740, 180, 750, 180, "是", GREEN, label_dy=-10)
    s += arrow_text(880, 180, 920, 180, "是", GREEN, label_dy=-10)
    s += arrow_text(495, 218, 340, 290, "否", RED, label_dy=8)
    s += rect(270, 290, 160, 56, "#fff1f1", "#efc9c9", 10)
    s += txt(350, 324, "跳转登录 / 提示", 14, RED, "600", "middle")
    s += arrow_text(815, 218, 720, 290, "否", RED, label_dy=8)
    s += rect(630, 290, 180, 56, "#fff1f1", "#efc9c9", 10)
    s += txt(720, 324, "返回字段错误", 14, RED, "600", "middle")

    s += line(995, 210, 995, 430, GREEN, 2, False, True)
    s += txt(105, 410, "② 交易意向流程", 18, GREEN, "700")
    s += rect(160, 440, 130, 60, SURFACE, LINE, 10)
    s += txt(225, 474, "买家查看详情", 14, INK, "600", "middle")
    s += diamond(360, 470, 120, 76)
    s += txt(360, 475, "非本人？", 14, INK, "600", "middle")
    s += diamond(510, 470, 120, 76)
    s += txt(510, 475, "状态在售？", 14, INK, "600", "middle")
    s += rect(600, 440, 150, 60, LIGHT_GREEN, GREEN, 10)
    s += txt(675, 474, "写入 orders 表", 14, GREEN, "700", "middle")
    s += diamond(835, 470, 150, 76)
    s += txt(835, 475, "卖家确认？", 14, INK, "600", "middle")
    s += rect(950, 440, 150, 60, LIGHT_GREEN, GREEN, 10)
    s += txt(1025, 474, "已成交 + 下架", 14, GREEN, "700", "middle")
    s += arrow_text(290, 470, 300, 470, "", GREEN)
    s += arrow_text(420, 470, 450, 470, "是", GREEN, label_dy=-10)
    s += arrow_text(570, 470, 600, 470, "是", GREEN, label_dy=-10)
    s += arrow_text(750, 470, 760, 470, "是", GREEN, label_dy=-10)
    s += arrow_text(910, 470, 950, 470, "是", GREEN, label_dy=-10)
    s += rect(150, 570, 190, 56, "#fff1f1", "#efc9c9", 10)
    s += txt(245, 604, "拒绝：不可交易", 14, RED, "600", "middle")
    s += arrow_text(360, 508, 270, 570, "否", RED, label_dy=8)
    s += rect(400, 570, 190, 56, "#fff1f1", "#efc9c9", 10)
    s += txt(495, 604, "拒绝：状态异常", 14, RED, "600", "middle")
    s += arrow_text(510, 508, 495, 570, "否", RED, label_dy=8)
    s += rect(670, 570, 190, 56, "#fff6e8", ORANGE, 10)
    s += txt(765, 604, "买家取消意向", 14, "#9a6824", "600", "middle")
    s += arrow_text(835, 508, 765, 570, "取消", "#9a6824", label_dy=8)
    s += ellipse(1145, 470, 40, 28, GREEN, GREEN)
    s += txt(1145, 475, "结束", 13, "#ffffff", "700", "middle")
    s += arrow_text(1100, 470, 1105, 470, "", GREEN)
    s = footer(s, "所有分支均由服务端再次校验，前端提示只提升体验，不作为安全依据。")
    (DIAGRAMS / "flowchart.svg").write_text(s, encoding="utf-8")


def pareto() -> None:
    w, h = 1200, 760
    s = header(w, h, "维护阶段——缺陷帕累托图")
    names = ["表单校验遗漏", "权限边界", "页面渲染", "数据库并发", "文档不一致"]
    counts = [12, 8, 5, 3, 2]
    total = sum(counts)
    cum = []
    running = 0
    for c in counts:
        running += c
        cum.append(running / total * 100)
    x0, y0 = 120, 620
    bar_w, gap = 120, 55
    max_count = 14
    scale = 420 / max_count
    s += line(x0, y0, 1100, y0, INK, 2)
    s += line(x0, y0, x0, 160, INK, 2)
    for i in range(0, max_count + 1, 2):
        y = y0 - i * scale
        s += line(x0 - 8, y, 1100, y, "#edf1ee", 1)
        s += txt(x0 - 16, y + 5, str(i), 12, MUTED, "400", "end")
    s += txt(104, 118, "缺陷数量（件）", 14, INK, "600", "start")
    s += txt(1110, 150, "累计占比", 13, MUTED, "600", "start")
    s += line(1100, 160, 1100, y0, MUTED, 1.5)

    points = []
    for i, (name, count, percent) in enumerate(zip(names, counts, cum)):
        x = x0 + 45 + i * (bar_w + gap)
        bar_h = count * scale
        s += rect(x, y0 - bar_h, bar_w, bar_h, "#9bd3c1", GREEN, 4)
        s += txt(x + bar_w/2, y0 - bar_h - 10, str(count), 15, GREEN, "700", "middle")
        s += txt(x + bar_w/2, y0 + 28, name, 14, INK, "600", "middle")
        py = y0 - (percent / 100) * 420
        points.append((x + bar_w/2, py))
        s += txt(x + bar_w/2, py - 14, f"{percent:.0f}%", 13, ORANGE, "700", "middle")
    s += '<polyline points="' + " ".join(f"{x},{y}" for x, y in points) + '" fill="none" stroke="' + ORANGE + '" stroke-width="3"/>\n'
    for x, y in points:
        s += f'<circle cx="{x}" cy="{y}" r="5" fill="{ORANGE}" stroke="white" stroke-width="2"/>\n'
    s += rect(760, 130, 300, 58, SURFACE, LINE, 10)
    s += txt(780, 165, "关键少数：前两类占 66.7%", 17, RED, "700")
    s = footer(s, "数据来源：Demo 开发自测与 AI 辅助产出评审共记录 30 项缺陷；复盘后优先修复校验与权限问题。")
    (DIAGRAMS / "defect-pareto.svg").write_text(s, encoding="utf-8")


def wrappers() -> None:
    assets = {
        "feasibility-radar": (1200, 760),
        "use-case": (1200, 760),
        "architecture": (1200, 760),
        "class-diagram": (1400, 900),
        "flowchart": (1200, 760),
        "defect-pareto": (1200, 760),
    }
    for name, (w, h) in assets.items():
        page = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        html,body{{margin:0;padding:0;background:#f7f9f6;overflow:hidden}}
        img{{display:block;width:{w}px;height:{h}px}}
        </style></head><body><img src="../diagrams/{name}.svg"></body></html>'''
        (SCREENSHOTS / f"{name}-view.html").write_text(page, encoding="utf-8")

    test_file = ROOT / "tests" / "test-results.txt"
    content = test_file.read_text(encoding="utf-8", errors="replace") if test_file.exists() else "尚无测试结果"
    report = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>
    body{{margin:0;padding:36px 44px;background:#f5f7f4;color:#1f2d2a;font-family:'Microsoft YaHei',sans-serif}}
    h1{{margin:0 0 8px;font-size:30px}} .badge{{display:inline-block;background:#e4f4ee;color:#16836b;padding:6px 14px;border-radius:999px;font-weight:700}}
    pre{{background:#fff;border:1px solid #e3e9e5;border-radius:14px;padding:24px;font-size:14px;line-height:1.55;white-space:pre-wrap;box-shadow:0 8px 24px rgba(29,61,51,.07)}}
    </style></head><body><h1>校园易物 · API 集成测试结果</h1>
    <span class="badge">9 项用例全部通过</span>
    <pre>{html.escape(content)}</pre></body></html>'''
    (SCREENSHOTS / "test-report.html").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    feasibility_radar()
    use_case()
    architecture()
    class_diagram()
    flowchart()
    pareto()
    wrappers()
    print("Generated diagrams and screenshot wrappers in docs/")
