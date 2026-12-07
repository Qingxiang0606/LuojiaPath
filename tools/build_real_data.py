# -*- coding: utf-8 -*-
"""从已核对的官方培养方案 PDF 表格构建结构化数据。

来源：
- 信息管理学院 2024 级：research/raw/sim_2024_plan.pdf
- 计算机学院 2024 版：research/raw/cs_2024_plan.pdf
- 经济与管理学院 2024 版：research/raw/ems_2024_plan.pdf
- 新闻与传播学院 2025 版：research/raw/journal_2025_plan.pdf

课程学分、学时、建议学期均取自 PDF 教学计划表；课程号为内部 ID，不是教务课程号。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "real"
OUT.mkdir(parents=True, exist_ok=True)

def c(cid, name, cat, credits, sem, page, theory=None, practice=None, hours=None,
      required=True, note="", bucket=False, choice=""):
    if theory is None:
        theory = credits
    if practice is None:
        practice = 0
    if hours is None:
        hours = int(round(credits * 16))
    return {
        "id": cid, "name": name, "category_id": cat, "credits": credits,
        "theory_credits": theory, "practice_credits": practice, "hours": hours,
        "semesters": sem if isinstance(sem, list) else [sem],
        "required": required, "note": note, "bucket": bucket, "choice": choice,
        "source_page": page,
    }

def cat(cid, name, group, required, note="", status="verified"):
    return {"id": cid, "name": name, "group": group, "required": required,
            "note": note, "status": status}

def ge_required(page):
    """四门导引课在每份 PDF 中出现的页码不同，不能共用固定页码。"""
    return [
        c("ge-r1", "人文社科经典导引", "ge_req", 2, [1,2,3], page, note="4 门导引课中任选 3 门", required=False, choice="4选3"),
        c("ge-r2", "自然科学经典导引", "ge_req", 2, [1,2,3], page, note="4 门导引课中任选 3 门", required=False, choice="4选3"),
        c("ge-r3", "中国精神导引", "ge_req", 2, [1,2,3], page, note="4 门导引课中任选 3 门", required=False, choice="4选3"),
        c("ge-r4", "人工智能导引", "ge_req", 2, [1,2,3], page, note="4 门导引课中任选 3 门", required=False, choice="4选3"),
    ]

def ge_elective(prefix, page):
    return c(f"{prefix}-ge-e", "通识选修（模块课程）", "ge_elec", 6, [2,3,4,5,6,7,8], page,
             bucket=True, note="中华文化与世界文明、艺术体验与审美鉴赏等模块；艺术模块至少 2 学分")

def cross_elective(prefix, page, note="至少 6 学分，须选其他学院的专业教育必修或选修课程"):
    return c(f"{prefix}-cross-e", "跨学院选修（其他学院专业课程）", "cross_elec", 6, [5,6,7,8], page,
             bucket=True, note=note)

# ---------------------------------------------------------------- 信息管理学院
sim_cats = [
    cat("ge_req", "通识教育必修", "通识教育", 6, "4 门导引课中任选 3 门"),
    cat("ge_elec", "通识教育选修", "通识教育", 6, "艺术体验与审美鉴赏模块至少 2 学分"),
    cat("pub_req", "公共基础必修", "公共基础", 39),
    cat("pub_elec", "公共基础选修", "公共基础", 8, "信管/电商/大数据专业须修高等数学 C1、C2"),
    cat("cross_pub", "跨学院公共基础必修", "跨学院", 5),
    cat("platform", "大类平台课程（专业必修）", "专业教育", 20, "官方口径：平台课（专业必修）"),
    cat("core", "专业核心", "专业教育", 37),
    cat("major_elec", "专业选修", "专业教育", 13, "学院内专业选修"),
    cat("cross_elec", "跨学院选修", "跨学院", 6, "至少 6 学分，须选其他学院课程"),
]
sim_courses = ge_required(6) + [
    ge_elective("sim-imis", 6),
    # 公共基础必修 39
    c("sim-pub-01", "马克思主义基本原理", "pub_req", 3, 2, 6, theory=2.5, practice=0.5, hours=52),
    c("sim-pub-02", "毛泽东思想和中国特色社会主义理论体系概论", "pub_req", 3, 3, 6, theory=2.5, practice=0.5, hours=52),
    c("sim-pub-03", "中国近现代史纲要", "pub_req", 3, 2, 6, theory=2.5, practice=0.5, hours=52),
    c("sim-pub-04", "思想道德与法治", "pub_req", 3, 1, 6, theory=2.5, practice=0.5, hours=52),
    c("sim-pub-05", "习近平新时代中国特色社会主义思想概论", "pub_req", 3, 4, 6, theory=3, practice=0, hours=48),
    c("sim-pub-06", "形势与政策", "pub_req", 2, [1,2,3,4], 6, theory=2, practice=0, hours=32),
    c("sim-pub-07", "体育", "pub_req", 4, [1,2,3,4], 6, theory=0, practice=4, hours=128),
    c("sim-pub-08", "大学英语", "pub_req", 6, [1,2], 6, theory=6, practice=0, hours=96),
    c("sim-pub-09", "军事理论与技能", "pub_req", 4, [1,2], 6, theory=2, practice=2, hours=200),
    c("sim-pub-10", "新时代中国特色社会主义劳动教育", "pub_req", 2, [3,4], 6, theory=0.5, practice=1.5, hours=44),
    c("sim-pub-11", "大学生心理健康", "pub_req", 2, [1,2], 6, theory=2, practice=0, hours=32),
    c("sim-pub-12", "国家安全教育", "pub_req", 1, 1, 6, theory=1, practice=0, hours=16),
    c("sim-pub-13", "“四史”教育模块", "pub_req", 1, [1,2], 6, theory=1, practice=0, hours=16),
    c("sim-pub-14", "数据科学导论B", "pub_req", 2, 1, 6, theory=2, practice=0, hours=32),
    c("sim-pub-e1", "高等数学C1", "pub_elec", 4, 1, 6, theory=4, practice=0, hours=64),
    c("sim-pub-e2", "高等数学C2", "pub_elec", 4, 2, 6, theory=4, practice=0, hours=64),
    c("sim-xpub-1", "管理学", "cross_pub", 3, 1, 6, theory=3, practice=0, hours=48),
    c("sim-xpub-2", "法理学", "cross_pub", 2, 3, 6, theory=2, practice=0, hours=32),
    # 平台 20
    c("sim-plat-01", "信息管理学基础", "platform", 2, 1, 6, hours=32),
    c("sim-plat-02", "新生研讨课", "platform", 1, 1, 6, hours=16),
    c("sim-plat-03", "Python 语言（理论）", "platform", 2, 2, 6, hours=32),
    c("sim-plat-04", "Python 语言（实验）", "platform", 1, 2, 6, theory=0, practice=1, hours=24),
    c("sim-plat-05", "信息组织", "platform", 2, 2, 6, hours=32),
    c("sim-plat-06", "信息检索", "platform", 3, 3, 6, hours=48),
    c("sim-plat-07", "社会调查与统计分析（理论）", "platform", 2, 3, 6, hours=32),
    c("sim-plat-08", "社会调查与统计分析（实验）", "platform", 1, 3, 7, theory=0, practice=1, hours=24),
    c("sim-plat-09", "数据库原理（理论）", "platform", 2, 4, 7, hours=32),
    c("sim-plat-10", "数据库原理（实验）", "platform", 1, 4, 7, theory=0, practice=1, hours=24),
    c("sim-plat-11", "信息系统分析与设计（理论）", "platform", 2, 5, 7, hours=32),
    c("sim-plat-12", "信息系统分析与设计（实验）", "platform", 1, 5, 7, theory=0, practice=1, hours=24),
    # 专业核心 37
    c("sim-core-01", "概率论与数理统计A", "core", 3, 4, 8, hours=48),
    c("sim-core-02", "数据结构（理论）", "core", 3, 3, 8, hours=48),
    c("sim-core-03", "数据结构（实验）", "core", 1, 3, 8, theory=0, practice=1, hours=24),
    c("sim-core-04", "计算机网络（理论）", "core", 2, 4, 8, hours=32),
    c("sim-core-05", "计算机网络（实验）", "core", 1, 4, 8, theory=0, practice=1, hours=24),
    c("sim-core-06", "Java 应用开发（理论）", "core", 1, 5, 8, hours=16),
    c("sim-core-07", "Java 应用开发（实验）", "core", 2, 5, 8, theory=0, practice=2, hours=48),
    c("sim-core-08", "数据挖掘", "core", 2, 5, 8, hours=32),
    c("sim-core-09", "信息分析", "core", 2, 5, 8, hours=32),
    c("sim-core-10", "信息服务与用户", "core", 2, 5, 8, hours=32),
    c("sim-core-11", "数据可视化", "core", 2, 5, 8, hours=32),
    c("sim-core-12", "人机交互", "core", 2, 5, 8, hours=32),
    c("sim-core-13", "应用机器学习（理论）", "core", 2, 6, 8, hours=32),
    c("sim-core-14", "应用机器学习（实验）", "core", 1, 6, 8, theory=0, practice=1, hours=24),
    c("sim-core-15", "信息管理课程设计", "core", 3, 6, 8, theory=0, practice=3, hours=72),
    c("sim-core-16", "智能信息系统", "core", 2, 6, 8, hours=32),
    c("sim-core-17", "信息计量学", "core", 2, 6, 8, hours=32),
    c("sim-core-18", "毕业实习", "core", 2, [5,6], 8, theory=0, practice=2, hours=48, note="三学期制安排"),
    c("sim-core-19", "毕业论文或设计", "core", 2, 8, 8, theory=0, practice=2, hours=48),
    # 专业选修（学院内）
    c("sim-ele-01", "信息政策与法律", "major_elec", 3, 2, 11, hours=48, required=False),
    c("sim-ele-02", "知识管理", "major_elec", 2, 3, 11, hours=32, required=False),
    c("sim-ele-03", "社会网络计算", "major_elec", 2, 4, 11, hours=32, required=False),
    c("sim-ele-04", "决策支持系统", "major_elec", 2, 5, 11, hours=32, required=False),
    c("sim-ele-05", "数字人文", "major_elec", 3, 5, 11, hours=48, required=False),
    c("sim-ele-06", "信息可视化", "major_elec", 3, 5, 11, hours=48, required=False),
    c("sim-ele-07", "大数据安全与保密", "major_elec", 2, 5, 11, hours=32, required=False),
    c("sim-ele-08", "数据伦理与治理", "major_elec", 2, 6, 11, hours=32, required=False),
    c("sim-ele-09", "数据要素", "major_elec", 2, 6, 11, hours=32, required=False),
    c("sim-ele-10", "数据分析与处理（R）", "major_elec", 3, 6, 11, hours=48, required=False),
    cross_elective("sim-imis", 11),
]

# ---------------------------------------------------------------- 计算机学院
cs_cats = [
    cat("ge_req", "通识教育必修", "通识教育", 6, "4 门导引课中任选 3 门"),
    cat("ge_elec", "通识教育选修", "通识教育", 6),
    cat("pub_req", "公共基础必修", "公共基础", 37),
    cat("pub_elec", "公共基础选修", "公共基础", 24, "高等数学、大学物理等为必选"),
    cat("cross_pub", "跨学院公共基础必修", "跨学院", 3),
    cat("platform", "大类平台课程", "专业教育", 27, "A/B 两类；方案原文要求 A 类平台课程全部修习"),
    cat("core", "专业核心", "专业教育", 20),
    cat("module_elec", "专业模块选修", "专业教育", 10, "软件与理论模块 10 学分"),
    cat("practice", "专业实践", "专业教育", 14),
    cat("free_elec", "专业任选", "专业教育", 4, "科技写作、计算机系统基础为指定选修"),
    cat("cross_elec", "跨学院选修", "跨学院", 6, "数据伦理与治理为必选"),
]
cs_courses = ge_required(7) + [
    ge_elective("cs", 7),
    c("cs-pub-01", "马克思主义基本原理", "pub_req", 2.5, 2, 7, theory=2.5, hours=40),
    c("cs-pub-02", "毛泽东思想和中国特色社会主义理论体系概论", "pub_req", 2.5, 3, 7, theory=2.5, hours=40),
    c("cs-pub-03", "中国近现代史纲要", "pub_req", 2.5, 2, 7, theory=2.5, hours=40),
    c("cs-pub-04", "思想道德与法治", "pub_req", 2.5, 1, 7, theory=2.5, hours=40),
    c("cs-pub-05", "习近平新时代中国特色社会主义思想概论", "pub_req", 3, 4, 7, hours=48),
    c("cs-pub-06", "大思政实践课", "pub_req", 2, [2,3], 7, theory=0, practice=2, hours=48),
    c("cs-pub-07", "形势与政策", "pub_req", 2, [1,2,3,4], 7, hours=32),
    c("cs-pub-08", "体育", "pub_req", 4, [1,2,3,4], 7, theory=0, practice=4, hours=128),
    c("cs-pub-09", "大学英语", "pub_req", 6, [1,2], 7, hours=96),
    c("cs-pub-10", "军事理论与技能", "pub_req", 4, [1,2], 7, theory=2, practice=2, hours=200),
    c("cs-pub-11", "新时代中国特色社会主义劳动教育", "pub_req", 2, [3,4], 7, theory=0.5, practice=1.5, hours=44),
    c("cs-pub-12", "大学生心理健康", "pub_req", 2, [1,2], 7, hours=32),
    c("cs-pub-13", "国家安全教育", "pub_req", 1, 1, 7, hours=16),
    c("cs-pub-14", "“四史”教育模块", "pub_req", 1, [1,2], 7, hours=16),
    c("cs-pub-e1", "高等数学A1", "pub_elec", 6, 1, 7, hours=96),
    c("cs-pub-e2", "高等数学A2", "pub_elec", 6, 2, 7, hours=96),
    c("cs-pub-e3", "线性代数A", "pub_elec", 3, 1, 7, hours=48),
    c("cs-pub-e4", "大学物理B", "pub_elec", 7, [2,3], 7, hours=112),
    c("cs-pub-e5", "大学物理实验", "pub_elec", 2, [2,3], 7, theory=0, practice=2, hours=48),
    c("cs-xpub-1", "概率论与数理统计A", "cross_pub", 3, 3, 7, hours=48),
    c("cs-plat-01", "计算机科学导论", "platform", 2, 1, 8, hours=32, note="PDF 以 ○ 与“创”标注为创新创业课程"),
    c("cs-plat-02", "高级语言程序设计A/B", "platform", 4, 1, 8, theory=3, practice=1, hours=72, note="方案要求修 A 类"),
    c("cs-plat-03", "数字逻辑与数字电路", "platform", 3, 2, 8, theory=2.5, practice=0.5, hours=52),
    c("cs-plat-04", "数据结构A/B", "platform", 3.5, 2, 8, theory=3, practice=0.5, hours=60, note="方案要求修 A 类"),
    c("cs-plat-05", "离散数学A/B", "platform", 4, 3, 8, hours=64, note="方案要求修 A 类"),
    c("cs-plat-06", "计算机组成与体系结构A/B", "platform", 4, 3, 8, theory=3.5, practice=0.5, hours=68, note="方案要求修 A 类"),
    c("cs-plat-07", "操作系统A/B", "platform", 3.5, 4, 8, theory=3, practice=0.5, hours=60, note="方案要求修 A 类"),
    c("cs-plat-08", "计算机网络A/B", "platform", 3, 5, 8, hours=48, note="方案要求修 A 类"),
    c("cs-core-01", "程序语言理论与编译技术", "core", 4, 4, 8, hours=64),
    c("cs-core-02", "微机系统与接口技术", "core", 1.5, 4, 8, hours=24),
    c("cs-core-03", "算法设计与分析", "core", 3.5, 5, 8, theory=3, practice=0.5, hours=60),
    c("cs-core-04", "机器学习", "core", 3, 5, 8, theory=2, practice=1, hours=56),
    c("cs-core-05", "现代数据库系统", "core", 4, 6, 8, theory=3.5, practice=0.5, hours=68),
    c("cs-core-06", "计算机科学经典理论与方法", "core", 1, 5, 8, hours=16),
    c("cs-core-07", "网络安全", "core", 3, 5, 8, theory=2.5, practice=0.5, hours=52),
    c("cs-mod-01", "软件工程", "module_elec", 3, 5, 8, theory=2.5, practice=0.5, hours=52, required=False),
    c("cs-mod-02", "组合数学", "module_elec", 2, 6, 8, hours=32, required=False),
    c("cs-mod-03", "软件质量保障与测试", "module_elec", 3, 6, 8, theory=2, practice=1, hours=56, required=False),
    c("cs-mod-04", "计算理论导引", "module_elec", 2, 6, 8, hours=32, required=False),
    c("cs-prac-01", "数字逻辑与数字电路设计", "practice", 1, 1, 9, theory=0, practice=1, hours=24),
    c("cs-prac-02", "软件系统实践", "practice", 1, 1, 9, theory=0, practice=1, hours=24, note="PDF 以 ○ 与“创”标注为创新创业课程"),
    c("cs-prac-03", "计算机系统综合设计A/B", "practice", 1, 2, 9, theory=0, practice=1, hours=24),
    c("cs-prac-04", "编译系统实践", "practice", 1, 2, 9, theory=0, practice=1, hours=24),
    c("cs-prac-05", "操作系统实践A/B", "practice", 1, 5, 9, theory=0, practice=1, hours=24),
    c("cs-prac-06", "计算机网络实践A/B", "practice", 1, 6, 9, theory=0, practice=1, hours=24),
    c("cs-prac-07", "数据库系统实现", "practice", 1, 3, 9, theory=0, practice=1, hours=24),
    c("cs-prac-08", "计算机综合项目实践", "practice", 1, 3, 9, theory=0, practice=1, hours=24, note="PDF 以 ○ 与“创”标注为创新创业课程"),
    c("cs-prac-09", "毕业设计", "practice", 6, 8, 9, theory=0, practice=6, hours=96),
    c("cs-free-01", "科技写作", "free_elec", 1, 5, 10, hours=16, required=False, note="指定选修"),
    c("cs-free-02", "计算机系统基础", "free_elec", 3, 2, 10, hours=48, required=False, note="计算机科学与技术专业指定选修"),
    cross_elective("cs", 10, "至少 6 学分，数据伦理与治理为必选"),
]


# ---------------------------------------------------------------- 信息管理学院其余 5 个专业
# 官方 p.5 的毕业总学分表按专业分列；p.6–p.9 为公共课与各专业核心课；p.11 为学院内选修。
# 下列专业与信息管理与信息系统共用通识、公共基础、跨学院公共基础和大类平台课，
# 但公共基础选修要求、专业核心与专业选修学分按官方表逐专业区分。
sim_common_cats = {x["id"]: dict(x) for x in sim_cats}


def sim_variant(prefix, major, degree, pub_elec_required, core_courses, elective_courses, elective_required, note):
    cats = [
        cat("ge_req", "通识教育必修", "通识教育", 6, "4 门导引课中任选 3 门"),
        cat("ge_elec", "通识教育选修", "通识教育", 6, "艺术体验与审美鉴赏模块至少 2 学分"),
        cat("pub_req", "公共基础必修", "公共基础", 39),
        cat("pub_elec", "公共基础选修", "公共基础", pub_elec_required,
            "信息管理类三个专业须修高等数学 C1、C2（8 学分）；其余专业修满 4 学分"),
        cat("cross_pub", "跨学院公共基础必修", "跨学院", 5),
        cat("platform", "大类平台课程（专业必修）", "专业教育", 20, "官方口径：平台课（专业必修）"),
        cat("core", "专业核心", "专业教育", 37),
        cat("major_elec", "专业选修", "专业教育", elective_required, "学院内专业选修"),
        cat("cross_elec", "跨学院选修", "跨学院", 6, "至少 6 学分，须选其他学院课程"),
    ]
    # 公共课与平台课来自同一份官方教学计划；课程 ID 加专业前缀，避免不同专业记录混淆。
    common = []
    for x in sim_courses:
        if x["category_id"] in {"ge_req", "ge_elec", "pub_req", "pub_elec", "cross_pub", "platform"}:
            y = dict(x)
            y["id"] = f"{prefix}-{x['id']}"
            common.append(y)
    courses = common + core_courses + elective_courses + [cross_elective(prefix, 11)]
    return {
        "id": f"sim-{prefix}-2024", "college": "信息管理学院", "major": major,
        "year": 2024, "degree": degree, "total_credits": 140,
        "source": {"title": "信息管理学院2024级培养方案", "url": "https://sim.whu.edu.cn/info/1756/99892.htm",
                   "pdf": "sim_2024_plan.pdf", "pages": "p.5–p.12", "published": "2024-11-11",
                   "attachment": "信息管理学院2024级培养方案.pdf"},
        "status": "needs_review", "status_label": "部分待核实",
        "notes": [
            {"level": "warn", "text": note},
            {"level": "info", "text": "课程编号为系统内部 ID，不是武汉大学教务系统课程号。"}
        ],
        "categories": cats, "courses": courses,
    }


def sim_core(prefix, rows, page):
    return [c(f"{prefix}-core-{i:02d}", name, "core", credits, sem, page,
              theory=theory, practice=practice, hours=hours, note=note)
            for i, (name, credits, sem, theory, practice, hours, note) in enumerate(rows, 1)]


LIB_CORE = sim_core("lib", [
    ("线性代数与数理统计", 2, 4, 2, 0, 32, ""),
    ("信息行为分析（理论）", 2, 4, 2, 0, 32, ""),
    ("信息行为分析（实验）", 1, 4, 0, 1, 24, ""),
    ("大数据与文化", 2, 4, 2, 0, 32, ""),
    ("数据分析与可视化（理论）", 2, 5, 2, 0, 32, ""),
    ("数据分析与可视化（实验）", 1, 5, 0, 1, 24, ""),
    ("图书馆学基础", 2, 4, 2, 0, 32, "官方表列理论 26 学时、实践 6 学时"),
    ("信息组织实务", 2, 4, 1, 1, 32, "官方表列理论 16 学时、实践 16 学时"),
    ("信息描述", 3, 5, 2, 1, 48, "官方表列理论 32 学时、实践 16 学时"),
    ("目录学概论", 2, 5, 2, 0, 32, "官方表列理论 26 学时、实践 6 学时"),
    ("信息资源建设", 2, 5, 2, 0, 32, "官方表列理论 26 学时、实践 6 学时"),
    ("信息服务与用户", 2, 5, 2, 0, 32, "官方表列理论 26 学时、实践 6 学时"),
    ("信息管理研究方法", 2, 6, 2, 0, 32, "官方表列理论 26 学时、实践 6 学时"),
    ("知识产权管理", 2, 6, 2, 0, 32, "官方表列理论 23 学时、实践 9 学时"),
    ("信息咨询与决策", 2, 6, 2, 0, 32, "官方表列理论 23 学时、实践 9 学时"),
    ("智慧图书馆原理与技术", 2, 6, 2, 0, 32, "官方表列理论 23 学时、实践 9 学时"),
    ("信息计量学", 2, 6, 2, 0, 32, "官方表列理论 23 学时、实践 9 学时"),
    ("毕业实习", 2, [5, 6], 0, 2, 48, "PDF 标注第三学期、创新创业课程"),
    ("毕业论文或设计", 2, 8, 0, 2, 48, ""),
], 7)

ARC_CORE = sim_core("arc", [
    ("线性代数与数理统计", 2, 4, 2, 0, 32, ""),
    ("信息行为分析（理论）", 2, 4, 2, 0, 32, ""),
    ("信息行为分析（实验）", 1, 4, 0, 1, 24, ""),
    ("大数据与文化", 2, 4, 2, 0, 32, ""),
    ("数据分析与可视化（理论）", 2, 5, 2, 0, 32, ""),
    ("数据分析与可视化（实验）", 1, 5, 0, 1, 24, ""),
    ("档案学基础", 3, 4, 2.5, 0.5, 48, "官方表列理论 36 学时、实践 12 学时"),
    ("政策信息学", 2, 4, 2, 0, 32, ""),
    ("档案管理学", 3, 5, 3, 0, 48, ""),
    ("政务大数据管理", 3, 5, 3, 0, 48, ""),
    ("电子文件管理", 3, 5, 3, 0, 48, ""),
    ("档案文献遗产保护", 3, 6, 2.5, 0.5, 48, "官方表列理论 36 学时、实践 12 学时"),
    ("计算档案学", 2, 6, 2, 0, 32, ""),
    ("专门档案管理", 2, 6, 2, 0, 32, ""),
    ("档案文献编纂学", 2, 6, 2, 0, 32, ""),
    ("毕业实习", 2, [5, 6], 0, 2, 48, "PDF 标注第三学期、创新创业课程"),
    ("毕业论文或设计", 2, 8, 0, 2, 48, ""),
], 7)

PUB_CORE = sim_core("pub", [
    ("线性代数与数理统计", 2, 4, 2, 0, 32, ""),
    ("信息行为分析（理论）", 2, 4, 2, 0, 32, ""),
    ("信息行为分析（实验）", 1, 4, 0, 1, 24, ""),
    ("大数据与文化", 2, 4, 2, 0, 32, ""),
    ("数据分析与可视化（理论）", 2, 5, 2, 0, 32, ""),
    ("数据分析与可视化（实验）", 1, 5, 0, 1, 24, ""),
    ("出版学基础", 3, 4, 2.5, 0.5, 48, "官方表列理论 42 学时、实践 6 学时"),
    ("数字媒介传播", 2, 4, 1.75, 0.25, 32, "官方表列理论 28 学时、实践 4 学时"),
    ("数字出版概论", 3, 5, 2, 1, 48, "官方表列理论 32 学时、实践 16 学时"),
    ("数字媒体编辑", 3, 5, 1.75, 1.25, 48, "官方表列理论 28 学时、实践 20 学时"),
    ("出版营销管理", 3, 5, 2.25, 0.75, 48, "官方表列理论 36 学时、实践 12 学时"),
    ("数字叙事理论与应用", 2, 5, 1.5, 0.5, 32, "官方表列理论 24 学时、实践 8 学时"),
    ("知识产权法", 2, 5, 1.75, 0.25, 32, "官方表列理论 28 学时、实践 4 学时"),
    ("数字产品设计与制作", 3, 6, 1.75, 1.25, 48, "官方表列理论 28 学时、实践 20 学时"),
    ("文化经济学", 2, 6, 1.5, 0.5, 32, "官方表列理论 26 学时、实践 6 学时"),
    ("毕业实习", 2, [5, 6], 0, 2, 48, "PDF 标注第三学期、创新创业课程"),
    ("毕业论文或设计", 2, 8, 0, 2, 48, ""),
], 8)

EC_CORE = sim_core("ec", [
    ("概率论与数理统计 A", 3, 4, 3, 0, 48, ""),
    ("数据结构（理论）", 3, 3, 3, 0, 48, ""),
    ("数据结构（实验）", 1, 3, 0, 1, 24, ""),
    ("计算机网络（理论）", 2, 4, 2, 0, 32, ""),
    ("计算机网络（实验）", 1, 4, 0, 1, 24, ""),
    ("Java应用开发（理论）", 1, 5, 1, 0, 16, ""),
    ("Java应用开发（实验）", 2, 5, 0, 2, 48, ""),
    ("数据挖掘", 2, 5, 2, 0, 32, ""),
], 8) + sim_core("ec", [
    ("数字经济学", 3, 5, 3, 0, 48, ""),
    ("数字商务规则建模", 2, 5, 2, 0, 32, ""),
    ("数字支付与商务安全", 2, 5, 2, 0, 32, ""),
    ("数字产品与服务", 2, 5, 2, 0, 32, ""),
    ("数字商务项目策划与创新创业", 2, 6, 2, 0, 32, "PDF 标注创新创业课程"),
    ("数字经济案例分析与研究前沿", 2, 6, 2, 0, 32, ""),
    ("数字供应链管理", 2, 6, 2, 0, 32, ""),
    ("机器学习与商务智能（理论）", 2, 6, 2, 0, 32, ""),
    ("机器学习与商务智能（实验）", 1, 6, 0, 1, 24, ""),
    ("毕业实习", 2, [5, 6], 0, 2, 48, "PDF 标注第三学期、创新创业课程"),
    ("毕业论文或设计", 2, 8, 0, 2, 48, ""),
], 9)
# 重新编号，避免两段列表的 01–08 重复。
for i, x in enumerate(EC_CORE, 1):
    x["id"] = f"ec-core-{i:02d}"

BD_CORE = sim_core("bd", [
    ("概率论与数理统计 A", 3, 4, 3, 0, 48, ""),
    ("数据结构（理论）", 3, 3, 3, 0, 48, ""),
    ("数据结构（实验）", 1, 3, 0, 1, 24, ""),
    ("计算机网络（理论）", 2, 4, 2, 0, 32, ""),
    ("计算机网络（实验）", 1, 4, 0, 1, 24, ""),
    ("Java应用开发（理论）", 1, 5, 1, 0, 16, ""),
    ("Java应用开发（实验）", 2, 5, 0, 2, 48, ""),
    ("数据挖掘", 2, 5, 2, 0, 32, ""),
    ("计算思维与数据科学", 2, 4, 1.5, 0.5, 32, "官方表列理论 24 学时、实践 8 学时"),
    ("数字资产管理", 2, 5, 2, 0, 32, ""),
    ("数据治理", 2, 5, 2, 0, 32, ""),
    ("网络用户分析与可视化", 2, 5, 2, 0, 32, ""),
    ("大数据技术与应用（理论）", 2, 5, 2, 0, 32, ""),
    ("大数据技术与应用（实验）", 1, 5, 0, 1, 24, ""),
    ("大数据机器学习", 3, 6, 2, 1, 48, "官方表列理论 32 学时、实践 16 学时"),
    ("大数据管理前沿", 2, 6, 2, 0, 32, ""),
    ("大数据综合课程设计", 2, 6, 0, 2, 48, ""),
    ("毕业实习", 2, [5, 6], 0, 2, 48, "PDF 标注第三学期、创新创业课程"),
    ("毕业论文或设计", 2, 8, 0, 2, 48, ""),
], 9)


def sim_electives(prefix, rows):
    return [c(f"{prefix}-ele-{i:02d}", name, "major_elec", credits, sem, 11,
              theory=theory, practice=practice, hours=hours, required=False, note=note)
            for i, (name, credits, sem, theory, practice, hours, note) in enumerate(rows, 1)]


LIB_ELECTIVES = sim_electives("lib", [
    ("信息政策与法律", 3, 2, 2.5, 0.5, 48, ""),
    ("中国图书和图书馆史", 3, 3, 2.25, 0.75, 48, "官方表列理论 36 学时、实践 12 学时"),
    ("文献学概论", 3, 4, 2.25, 0.75, 48, "官方表列理论 36 学时、实践 12 学时"),
    ("数字人文", 3, 5, 3, 0, 48, ""),
    ("信息可视化", 3, 5, 2, 1, 48, "官方表列理论 33 学时、实践 15 学时"),
    ("公共文化服务导论", 2, 5, 2, 0, 32, ""),
    ("图书馆与信息中心管理", 2, 6, 1.6, 0.4, 32, "官方表列理论 26 学时、实践 6 学时"),
])
ARC_ELECTIVES = sim_electives("arc", [
    ("信息政策与法律", 3, 2, 2.5, 0.5, 48, ""),
    ("中国书籍史与出版史", 3, 3, 2.25, 0.75, 48, "官方表列理论 36 学时、实践 12 学时"),
    ("文献学概论", 3, 4, 2.25, 0.75, 48, "官方表列理论 36 学时、实践 12 学时"),
    ("数字人文", 3, 5, 3, 0, 48, ""),
    ("多媒体数据管理", 3, 6, 2, 1, 48, "官方表列理论 32 学时、实践 16 学时"),
    ("科学大数据管理", 2, 6, 2, 0, 32, ""),
    ("数据伦理与治理", 2, 5, 2, 0, 32, ""),
])
PUB_ELECTIVES = sim_electives("pub", [
    ("数字营销与消费者行为学", 2, 3, 2, 0, 32, ""),
    ("出版物市场管理", 2, 4, 2, 0, 32, ""),
    ("数字平台", 3, 4, 3, 0, 48, ""),
    ("专业英语", 2, 3, 1.6, 0.4, 32, "官方表列理论 26 学时、实践 6 学时"),
    ("学术出版", 2, 6, 2, 0, 32, ""),
    ("数字人文", 3, 5, 3, 0, 48, ""),
    ("多媒体数据管理", 3, 6, 2, 1, 48, "官方表列理论 32 学时、实践 16 学时"),
    ("数字商务综合实践", 2, 6, 0, 2, 48, "PDF 标注创新创业课程"),
])
EC_ELECTIVES = sim_electives("ec", [
    ("数字营销与消费者行为学", 2, 3, 2, 0, 32, ""),
    ("数字平台", 3, 4, 3, 0, 48, ""),
    ("人工智能商业应用", 1, 5, 1, 0, 16, "PDF 标注创新创业课程"),
    ("用户体验设计", 3, 5, 2, 1, 48, "PDF 标注创新创业课程"),
    ("数据伦理与治理", 2, 5, 2, 0, 32, ""),
    ("数字商务综合实践", 2, 6, 0, 2, 48, "PDF 标注创新创业课程"),
    ("运筹学", 2, 6, 2, 0, 32, ""),
    ("数据分析与处理(R)", 3, 6, 3, 0, 48, ""),
])
BD_ELECTIVES = sim_electives("bd", [
    ("科学大数据管理", 2, 6, 2, 0, 32, ""),
    ("数据伦理与治理", 2, 5, 2, 0, 32, ""),
    ("数据采集与预处理", 2.5, 6, 1.5, 1, 40, "官方表列理论 24 学时、实践 16 学时"),
    ("数据分析与处理(SAS)", 2, 6, 1, 1, 32, "官方表列理论 16 学时、实践 16 学时"),
    ("数据分析与处理(R)", 3, 6, 3, 0, 48, ""),
    ("运筹学", 2, 6, 2, 0, 32, ""),
    ("图像数据智能管理", 3, 5, 3, 0, 48, "PDF 标注创新创业课程"),
])

SIM_VARIANTS = [
    sim_variant("lib", "图书馆学", "管理学学士", 4, LIB_CORE, LIB_ELECTIVES, 17,
                "PDF p.6 写“专业教育课程 81 学分”，p.5 分类表逐项相加为 70 学分；本系统以 p.5 毕业总学分表为准。"),
    sim_variant("arc", "档案学", "管理学学士", 4, ARC_CORE, ARC_ELECTIVES, 17,
                "PDF p.6 写“专业教育课程 81 学分”，p.5 分类表逐项相加为 70 学分；本系统以 p.5 毕业总学分表为准。"),
    sim_variant("pub", "编辑出版学（数字出版方向）", "文学学士", 4, PUB_CORE, PUB_ELECTIVES, 17,
                "PDF p.6 写“专业教育课程 81 学分”，p.5 分类表逐项相加为 70 学分；本系统以 p.5 毕业总学分表为准。"),
    sim_variant("ec", "电子商务", "管理学学士", 8, EC_CORE, EC_ELECTIVES, 13,
                "PDF p.6 写“专业教育课程 81 学分”，p.5 分类表逐项相加为 70 学分；本系统以 p.5 毕业总学分表为准。"),
    sim_variant("bd", "大数据管理与应用", "管理学学士", 8, BD_CORE, BD_ELECTIVES, 13,
                "PDF p.6 写“专业教育课程 81 学分”，p.5 分类表逐项相加为 70 学分；本系统以 p.5 毕业总学分表为准。"),
]

# ---------------------------------------------------------------- 计算机学院其余 2 个专业
def cs_variant(prefix, major, core_required, core_courses, module_required, module_courses,
               practice_courses, free_courses, note):
    cats = [
        cat("ge_req", "通识教育必修", "通识教育", 6, "4 门导引课中任选 3 门"),
        cat("ge_elec", "通识教育选修", "通识教育", 6),
        cat("pub_req", "公共基础必修", "公共基础", 37),
        cat("pub_elec", "公共基础选修", "公共基础", 24, "高等数学、大学物理等为必选"),
        cat("cross_pub", "跨学院公共基础必修", "跨学院", 3),
        cat("platform", "大类平台课程", "专业教育", 27, "A/B 两类；方案原文要求 A 类平台课程全部修习"),
        cat("core", "专业核心", "专业教育", core_required),
        cat("module_elec", "专业模块选修", "专业教育", module_required, "选定模块后修完该模块全部课程"),
        cat("practice", "专业实践", "专业教育", 14),
        cat("free_elec", "专业任选", "专业教育", 4, "至少选修 4 学分；科技写作为指定选修"),
        cat("cross_elec", "跨学院选修", "跨学院", 6, "数据伦理与治理为必选"),
    ]
    common = []
    for x in cs_courses:
        if x["category_id"] in {"ge_req", "ge_elec", "pub_req", "pub_elec", "cross_pub", "platform"}:
            y = dict(x)
            y["id"] = f"{prefix}-{x['id']}"
            common.append(y)
    courses = common + core_courses + module_courses + practice_courses + free_courses + [cross_elective(prefix, 10)]
    return {
        "id": f"cs-{prefix}-2024", "college": "计算机学院", "major": major,
        "year": 2024, "degree": "工学学士", "total_credits": 157,
        "source": {"title": "计算机学院2024版本科培养方案", "url": "https://cs.whu.edu.cn/info/1079/48211.htm",
                   "pdf": "cs_2024_plan.pdf", "pages": "p.3, p.7–p.10", "published": "2024",
                   "attachment": "计算机学院2024版本科培养方案.pdf"},
        "status": "needs_review", "status_label": "部分待核实",
        "notes": [
            {"level": "warn", "text": note},
            {"level": "info", "text": "方案原文明确：A 类平台课程须全部修习；系统在“先修优先”中把 A 类课程排在前面。"}
        ],
        "categories": cats, "courses": courses,
    }


SE_CORE = [
    c("se-core-01", "面向对象程序设计", "core", 2, 3, 8, hours=32),
    c("se-core-02", "算法设计与分析", "core", 3.5, 4, 8, theory=3, practice=0.5, hours=60),
    c("se-core-03", "软件工程", "core", 4, 4, 8, theory=3, practice=1, hours=72),
    c("se-core-04", "机器学习", "core", 3, 5, 8, theory=2, practice=1, hours=56),
    c("se-core-05", "数据库系统", "core", 3, 5, 8, theory=2.5, practice=0.5, hours=52),
    c("se-core-06", "编译原理", "core", 3, 5, 8, theory=2.5, practice=0.5, hours=52),
    c("se-core-07", "分布式软件原理与技术", "core", 2, 6, 8, theory=1.5, practice=0.5, hours=36),
    c("se-core-08", "软件安全", "core", 1.5, 6, 8, theory=1, practice=0.5, hours=28),
]
AI_CORE = [
    c("ai-core-01", "人工智能引论", "core", 2.5, 3, 8, theory=2, practice=0.5, hours=44),
    c("ai-core-02", "最优化方法", "core", 2.5, 4, 8, hours=40),
    c("ai-core-03", "算法设计与分析", "core", 3.5, 4, 8, theory=3, practice=0.5, hours=60),
    c("ai-core-04", "随机过程", "core", 2.5, 5, 8, hours=40),
    c("ai-core-05", "机器学习", "core", 3, 4, 8, theory=2, practice=1, hours=56),
    c("ai-core-06", "组合数学", "core", 3, 5, 8, hours=48),
    c("ai-core-07", "深度学习与强化学习", "core", 3, 5, 8, theory=2, practice=1, hours=56),
]
SE_MODULE = [
    c("se-mod-01", "嵌入式软件设计", "module_elec", 2, 5, 9, theory=1.5, practice=0.5, hours=36, required=False),
    c("se-mod-02", "现代编程思想", "module_elec", 2, 6, 9, theory=1.5, practice=0.5, hours=36, required=False),
    c("se-mod-03", "云计算平台与技术", "module_elec", 2, 6, 9, theory=1.5, practice=0.5, hours=36, required=False),
    c("se-mod-04", "移动编程技术", "module_elec", 2, 6, 9, theory=1.5, practice=0.5, hours=36, required=False),
]
AI_MODULE = [
    c("ai-mod-01", "自然语言处理", "module_elec", 2, 6, 9, theory=1.5, practice=0.5, hours=36, required=False),
    c("ai-mod-02", "智能计算系统", "module_elec", 1.5, 6, 9, theory=1, practice=0.5, hours=28, required=False),
    c("ai-mod-03", "大数据计算架构", "module_elec", 2, 6, 9, theory=1.5, practice=0.5, hours=36, required=False),
    c("ai-mod-04", "认知计算与知识工程", "module_elec", 2, 6, 9, theory=1.5, practice=0.5, hours=36, required=False),
    c("ai-mod-05", "数据挖掘与信息检索", "module_elec", 2.5, 6, 9, theory=2, practice=0.5, hours=44, required=False),
]
SE_PRACTICE = [
    c("se-prac-01", "DevOps 驱动的软件工程初级项目实践", "practice", 2, 1, 9, theory=0, practice=2, hours=48),
    c("se-prac-02", "软件开发框架与设计", "practice", 1, 2, 9, theory=0, practice=1, hours=24),
    c("se-prac-03", "软件工程高级项目实践", "practice", 2, 2, 10, theory=0, practice=2, hours=48),
    c("se-prac-04", "编译系统实践", "practice", 1, 3, 10, theory=0, practice=1, hours=24),
    c("se-prac-05", "创新项目实践", "practice", 1, 3, 10, theory=0, practice=1, hours=24, note="PDF 标注创新创业课程"),
    c("se-prac-06", "操作系统实践 A/B", "practice", 1, 5, 10, theory=0, practice=1, hours=24),
    c("se-prac-07", "毕业设计", "practice", 6, 8, 10, theory=0, practice=6, hours=96),
]
AI_PRACTICE = [
    c("ai-prac-01", "人工智能程序设计实训", "practice", 2, 1, 10, theory=0, practice=2, hours=48),
    c("ai-prac-02", "智能系统设计与实现", "practice", 2, 2, 10, theory=0, practice=2, hours=48),
    c("ai-prac-03", "智能计算系统实践", "practice", 1, 2, 10, theory=0, practice=1, hours=24),
    c("ai-prac-04", "人工智能综合项目实践", "practice", 2, 3, 10, theory=0, practice=2, hours=48, note="PDF 标注创新创业课程"),
    c("ai-prac-05", "人工智能高级项目实践", "practice", 1, 3, 10, theory=0, practice=1, hours=24),
    c("ai-prac-06", "毕业设计", "practice", 6, [7, 8], 10, theory=0, practice=6, hours=96),
]
CS_FREE_COMMON = [
    c("se-free-01", "科技写作", "free_elec", 1, 5, 10, hours=16, required=False, note="指定选修"),
    c("se-free-02", "软件构造基础", "free_elec", 2, 4, 10, theory=1.5, practice=0.5, hours=36, required=False),
    c("se-free-03", "人工智能前沿与交叉", "free_elec", 2, 5, 10, theory=1.5, practice=0.5, hours=36, required=False),
]
AI_FREE = [
    c("ai-free-01", "科技写作", "free_elec", 1, 5, 10, hours=16, required=False, note="指定选修"),
    c("ai-free-02", "软件构造基础", "free_elec", 2, 4, 10, theory=1.5, practice=0.5, hours=36, required=False),
    c("ai-free-03", "人工智能前沿与交叉", "free_elec", 2, 5, 10, theory=1.5, practice=0.5, hours=36, required=False),
]
CS_VARIANTS = [
    cs_variant("se", "软件工程", 22, SE_CORE, 8, SE_MODULE, SE_PRACTICE, CS_FREE_COMMON,
               "PDF p.2 写“公共基础课程 80 学分”，与 p.3、p.10 的分项（64 学分）不一致；本系统采用 64 学分自洽口径。"),
    cs_variant("ai", "人工智能", 20, AI_CORE, 10, AI_MODULE, AI_PRACTICE, AI_FREE,
               "PDF p.2 写“公共基础课程 80 学分”，与 p.3、p.10 的分项（64 学分）不一致；本系统采用 64 学分自洽口径。"),
]

# ---------------------------------------------------------------- 经济与管理学院（金融学）
ems_cats = [
    cat("ge_req", "通识教育必修", "通识教育", 6, "4 门导引课中任选 3 门"),
    cat("ge_elec", "通识教育选修", "通识教育", 6, "至少 6 学分"),
    cat("pub_req", "公共基础必修", "公共基础", 37),
    cat("pub_elec", "公共基础选修", "公共基础", 14, "至少 14 学分"),
    cat("cross_pub", "跨学院公共基础必修", "跨学院", 7),
    cat("platform", "大类平台课程", "专业教育", 24),
    cat("core", "专业核心", "专业教育", 23),
    cat("major_elec", "专业选修（学院内）", "专业教育", 23, "至少 23 学分"),
    cat("cross_elec", "跨学院选修", "跨学院", 6, "至少 6 学分"),
]
ems_courses = ge_required(4) + [
    ge_elective("ems", 4),
    c("ems-pub-01", "马克思主义基本原理", "pub_req", 2.5, 2, 4, theory=2.5, hours=40),
    c("ems-pub-02", "毛泽东思想和中国特色社会主义理论体系概论", "pub_req", 2.5, 3, 4, theory=2.5, hours=40),
    c("ems-pub-03", "中国近现代史纲要", "pub_req", 2.5, 2, 4, theory=2.5, hours=40),
    c("ems-pub-04", "思想道德与法治", "pub_req", 2.5, 1, 4, theory=2.5, hours=40),
    c("ems-pub-05", "习近平新时代中国特色社会主义思想概论", "pub_req", 3, 4, 4, hours=48),
    c("ems-pub-06", "大思政实践课", "pub_req", 2, [2,3], 4, theory=0, practice=2, hours=48),
    c("ems-pub-07", "形势与政策", "pub_req", 2, [1,2,3,4], 4, hours=32),
    c("ems-pub-08", "体育", "pub_req", 4, [1,2,3,4], 4, theory=0, practice=4, hours=128),
    c("ems-pub-09", "大学英语", "pub_req", 6, [1,2], 4, hours=96),
    c("ems-pub-10", "军事理论与技能", "pub_req", 4, [1,2], 4, theory=2, practice=2, hours=200),
    c("ems-pub-11", "新时代中国特色社会主义劳动教育", "pub_req", 2, [3,4], 4, theory=0.5, practice=1.5, hours=44),
    c("ems-pub-12", "大学生心理健康", "pub_req", 2, [1,2], 4, hours=32),
    c("ems-pub-13", "国家安全教育", "pub_req", 1, 1, 4, hours=16),
    c("ems-pub-14", "“四史”教育模块", "pub_req", 1, [1,2], 4, hours=16),
    c("ems-pub-e1", "高等数学C1", "pub_elec", 4, 1, 4, hours=64, note="金融学修 C；金融工程/国际金融试验班修 B"),
    c("ems-pub-e2", "高等数学C2", "pub_elec", 4, 2, 4, hours=64),
    c("ems-pub-e3", "线性代数A", "pub_elec", 3, 2, 4, hours=48),
    c("ems-pub-e4", "概率论与数理统计A", "pub_elec", 3, 3, 4, hours=48),
    c("ems-xpub-1", "管理学", "cross_pub", 3, 1, 4, hours=48),
    c("ems-xpub-2", "数据结构与程序设计(A)(Python语言)", "cross_pub", 4, 4, 4, theory=3, practice=1, hours=72),
    c("ems-plat-01", "政治经济学", "platform", 3, 1, 4, hours=48),
    c("ems-plat-02", "微观经济学", "platform", 3, 1, 4, hours=48),
    c("ems-plat-03", "宏观经济学", "platform", 3, 2, 4, hours=48),
    c("ems-plat-04", "会计学", "platform", 3, 2, 4, hours=48),
    c("ems-plat-05", "货币金融学", "platform", 3, 3, 4, hours=48),
    c("ems-plat-06", "统计学", "platform", 3, 3, 4, hours=48),
    c("ems-plat-07", "计量经济学", "platform", 3, 4, 4, hours=48),
    c("ems-plat-08", "商业伦理与社会责任（创）", "platform", 1, 4, 4, hours=16),
    c("ems-plat-09", "数字经济概论（创）", "platform", 2, 4, 4, theory=1, practice=1, hours=40),
    c("ems-core-01", "公司金融", "core", 3, 5, 5, hours=48),
    c("ems-core-02", "投资学", "core", 3, 5, 5, hours=48),
    c("ems-core-03", "金融经济学", "core", 3, 5, 5, hours=48),
    c("ems-core-04", "银行经营管理", "core", 3, 5, 5, hours=48),
    c("ems-core-05", "国际金融学", "core", 3, 6, 5, hours=48),
    c("ems-core-06", "毕业论文", "core", 6, 8, 5, theory=0, practice=6, hours=144),
    c("ems-core-07", "毕业实习", "core", 2, [6,7,8], 5, theory=0, practice=2, hours=240),
    c("ems-ele-01", "财政学", "major_elec", 3, 3, 6, hours=48, required=False, note="经济学类指定专业选修"),
    c("ems-ele-02", "当代中国经济改革与发展", "major_elec", 3, 3, 6, hours=48, required=False, note="经济学类指定专业选修"),
    c("ems-ele-03", "国际经济学", "major_elec", 3, 4, 6, hours=48, required=False, note="经济学类指定专业选修"),
    c("ems-ele-04", "财务管理", "major_elec", 2, 3, 6, hours=32, required=False),
    c("ems-ele-05", "管理信息系统", "major_elec", 2, 3, 6, theory=1.5, practice=0.5, hours=36, required=False),
    c("ems-ele-06", "市场营销", "major_elec", 2, 3, 6, hours=32, required=False),
    c("ems-ele-07", "组织行为学", "major_elec", 2, 4, 6, hours=32, required=False),
    c("ems-ele-08", "金融市场学", "major_elec", 3, 5, 6, theory=2.5, practice=0.5, hours=52, required=False),
    c("ems-ele-09", "证券投资分析", "major_elec", 3, 6, 6, hours=48, required=False),
    c("ems-ele-10", "金融科技学", "major_elec", 3, 6, 6, theory=2, practice=1, hours=56, required=False),
    c("ems-ele-11", "机器学习基础", "major_elec", 2, 6, 6, theory=1.5, practice=0.5, hours=36, required=False),
    c("ems-ele-12", "区块链技术及其应用", "major_elec", 2, 6, 6, theory=1.5, practice=0.5, hours=36, required=False),
    c("ems-ele-13", "数据库系统原理", "major_elec", 2, 6, 6, theory=1.5, practice=0.5, hours=36, required=False),
    c("ems-ele-14", "金融研究方法", "major_elec", 2, 6, 6, theory=1.5, practice=0.5, hours=36, required=False),
    cross_elective("ems", 7, "至少 6 学分"),
]

# ---------------------------------------------------------------- 新闻与传播学院（国际传播试验班）
jou_cats = [
    cat("ge_req", "通识教育必修", "通识教育", 6, "4 门导引课中任选 3 门"),
    cat("ge_elec", "通识教育选修", "通识教育", 6),
    cat("pub_req", "公共基础必修", "公共基础", 40),
    cat("cross_pub", "跨学院公共基础必修", "跨学院", 7),
    cat("platform", "大类平台课程", "专业教育", 23),
    cat("core", "专业核心", "专业教育", 36),
    cat("found_elec", "学科基础选修（8选6）", "专业教育", 12,
        "官方 PDF 表内仅列 4 门（合计 8 学分），与“8选6”的 12 学分不一致，待学院核实", "needs_review"),
    cat("major_elec", "学院内选修", "专业教育", 20, "国际传播试验班至少 20 学分"),
]
jou_courses = ge_required(1) + [
    ge_elective("jou", 1),
    c("jou-pub-01", "马克思主义基本原理", "pub_req", 2.5, 2, 1, theory=2.5, hours=40),
    c("jou-pub-02", "毛泽东思想和中国特色社会主义理论体系概论", "pub_req", 2.5, 3, 1, theory=2.5, hours=40),
    c("jou-pub-03", "中国近现代史纲要", "pub_req", 2.5, 2, 1, theory=2.5, hours=40),
    c("jou-pub-04", "思想道德与法治", "pub_req", 2.5, 1, 1, theory=2.5, hours=40),
    c("jou-pub-05", "习近平新时代中国特色社会主义思想概论", "pub_req", 3, 4, 1, hours=48),
    c("jou-pub-06", "大思政实践课", "pub_req", 2, [2,3], 1, theory=0, practice=2, hours=48),
    c("jou-pub-07", "形势与政策", "pub_req", 2, [1,2,3,4], 1, hours=32),
    c("jou-pub-08", "体育", "pub_req", 4, [1,2,3,4], 1, theory=0, practice=4, hours=128),
    c("jou-pub-09", "大学英语", "pub_req", 6, [1,2], 1, hours=96),
    c("jou-pub-10", "军事理论与技能", "pub_req", 4, [1,2], 1, theory=2, practice=2, hours=200),
    c("jou-pub-11", "新时代中国特色社会主义劳动教育", "pub_req", 2, [3,4], 1, theory=0.5, practice=1.5, hours=44),
    c("jou-pub-12", "大学生心理健康", "pub_req", 2, [1,2], 1, hours=32),
    c("jou-pub-13", "国家安全教育", "pub_req", 1, 1, 1, hours=16),
    c("jou-pub-14", "“四史”教育模块", "pub_req", 1, [1,2], 1, hours=16),
    c("jou-pub-15", "数据科学导论A", "pub_req", 3, 1, 1, theory=2, practice=1, hours=56),
    c("jou-xpub-1", "数据伦理与治理", "cross_pub", 2, 3, 1, hours=32),
    c("jou-xpub-2", "学术写作", "cross_pub", 3, 7, 1, hours=48),
    c("jou-xpub-3", "逻辑思维训练", "cross_pub", 2, 2, 1, hours=32),
    c("jou-plat-01", "新闻学概论", "platform", 3, 1, 1, hours=48),
    c("jou-plat-02", "视听传播导论", "platform", 2, 1, 1, hours=32),
    c("jou-plat-03", "现代广告学", "platform", 2, 1, 1, hours=32),
    c("jou-plat-04", "新媒体基础", "platform", 2, 1, 1, hours=32),
    c("jou-plat-05", "马克思主义新闻观", "platform", 2, 2, 1, hours=32),
    c("jou-plat-06", "传播理论", "platform", 3, 3, 1, theory=2, practice=1, hours=56),
    c("jou-plat-07", "传播伦理与法规", "platform", 2, 3, 1, hours=32),
    c("jou-plat-08", "数字媒体技术", "platform", 2, 2, 1, hours=32),
    c("jou-plat-09", "传播统计学", "platform", 2, 2, 1, theory=1, practice=1, hours=40),
    c("jou-plat-10", "传播学研究方法", "platform", 3, 3, 1, hours=48),
    c("jou-core-01", "国际传播概论", "core", 2, 4, 2, hours=32),
    c("jou-core-02", "国际传播史", "core", 2, 4, 2, hours=32),
    c("jou-core-03", "政治传播", "core", 2, 5, 2, hours=32),
    c("jou-core-04", "跨文化传播", "core", 2, 5, 2, hours=32),
    c("jou-core-05", "前沿议题国际传播专题", "core", 2, 4, 2, hours=32),
    c("jou-core-06", "国际传播经典案例评析", "core", 2, 5, 2, hours=32),
    c("jou-core-07", "国际新闻阅读与写作", "core", 3, 4, 2, hours=48),
    c("jou-core-08", "国际传播叙事策略", "core", 2, 5, 2, hours=32),
    c("jou-core-09", "国际视听传播与内容创作", "core", 2, 4, 2, hours=32),
    c("jou-core-10", "全球媒介与文化产业", "core", 2, 4, 2, hours=32),
    c("jou-core-11", "智能国际传播", "core", 2, 4, 2, hours=32, note="PDF 以 ○ 与“创”标注为创新创业课程"),
    c("jou-core-12", "国际传播综合实践", "core", 3, 5, 2, theory=0, practice=3, hours=72, note="PDF 以 ○ 与“创”标注为创新创业课程"),
    c("jou-core-13", "专业实习", "core", 6, 6, 2, theory=0, practice=6, hours=240),
    c("jou-core-14", "毕业论文或设计", "core", 4, 8, 2, theory=0, practice=4, hours=96),
    c("jou-found-01", "中国古代文学", "found_elec", 2, 1, 2, hours=32, required=False, choice="8选6"),
    c("jou-found-02", "中国现当代文学", "found_elec", 2, 2, 2, hours=32, required=False, choice="8选6"),
    c("jou-found-03", "社会学导论", "found_elec", 2, 3, 2, hours=32, required=False, choice="8选6"),
    c("jou-found-04", "心理学基础", "found_elec", 2, 3, 2, hours=32, required=False, choice="8选6"),
    c("jou-ele-01", "新生研讨课", "major_elec", 1, 1, 2, hours=16, required=False),
    c("jou-ele-02", "融媒体技术实践", "major_elec", 3, [2,3], 2, theory=0, practice=3, hours=72, required=False),
    c("jou-ele-03", "媒介经营与管理", "major_elec", 2, 3, 2, theory=1, practice=1, hours=40, required=False),
    c("jou-ele-04", "摄影技术基础", "major_elec", 2, [2,3], 2, hours=32, required=False),
    c("jou-ele-05", "公共关系学", "major_elec", 3, [2,3], 2, theory=2, practice=1, hours=56, required=False),
    c("jou-ele-06", "文化产业政策与实务", "major_elec", 2, 3, 2, hours=32, required=False),
    c("jou-ele-07", "国际新闻报道", "major_elec", 2, 4, 3, hours=32, required=False),
    c("jou-ele-08", "社交媒体", "major_elec", 2, 4, 3, hours=32, required=False),
    c("jou-ele-09", "舆论学", "major_elec", 2, 4, 3, hours=32, required=False),
    c("jou-ele-10", "视觉报道", "major_elec", 2, 5, 3, hours=32, required=False),
    c("jou-ele-11", "数字视觉传达", "major_elec", 2, 5, 3, hours=32, required=False),
    c("jou-ele-12", "战略传播", "major_elec", 2, 7, 3, hours=32, required=False),
    c("jou-ele-13", "网络舆情分析", "major_elec", 2, 7, 3, theory=1, practice=1, hours=40, required=False),
    c("jou-ele-14", "互联网创新创业", "major_elec", 3, 7, 3, theory=2, practice=1, hours=56, required=False, note="PDF 以 ○ 与“创”标注为创新创业课程"),
]

CURRICULA = [
    {
        "id": "sim-imis-2024", "college": "信息管理学院", "major": "信息管理与信息系统",
        "year": 2024, "degree": "管理学学士", "total_credits": 140,
        "source": {"title": "信息管理学院2024级培养方案", "url": "https://sim.whu.edu.cn/info/1756/99892.htm",
                   "pdf": "sim_2024_plan.pdf", "pages": "p.5–p.12", "published": "2024-11-11",
                   "attachment": "信息管理学院2024级培养方案.pdf"},
        "status": "needs_review",
        "status_label": "部分待核实",
        "notes": [
            {"level": "warn", "text": "PDF p.6 写“专业教育课程 81 学分”，但 p.5 分类表逐项相加为 70 学分（平台 20 + 核心 37 + 专业选修 13），再加跨学院选修 6 后总学分 140 自洽。本系统以 p.5 毕业总学分表为准，p.6 的 81 学分口径待学院核实。"},
            {"level": "info", "text": "课程编号为系统内部 ID，不是武汉大学教务系统课程号。"}
        ],
        "categories": sim_cats, "courses": sim_courses,
    },
    *SIM_VARIANTS,
    {
        "id": "cs-cs-2024", "college": "计算机学院", "major": "计算机科学与技术",
        "year": 2024, "degree": "工学学士", "total_credits": 157,
        "source": {"title": "计算机学院2024版本科培养方案", "url": "https://cs.whu.edu.cn/info/1079/48211.htm",
                   "pdf": "cs_2024_plan.pdf", "pages": "p.3, p.7–p.10", "published": "2024",
                   "attachment": "计算机学院2024版本科培养方案.pdf"},
        "status": "needs_review",
        "status_label": "部分待核实",
        "notes": [
            {"level": "warn", "text": "PDF p.2 写“公共基础课程 80 学分”，与 p.3、p.10 的分项（64 学分）不一致；本系统采用 p.3 与 p.10 自洽口径：通识 12 + 公共基础 64 + 专业教育 81 = 157。"},
            {"level": "info", "text": "方案原文明确：A 类平台课程须全部修习。系统据此在“先修优先”中把 A 类课程排在前面。"}
        ],
        "categories": cs_cats, "courses": cs_courses,
    },
    *CS_VARIANTS,
    {
        "id": "ems-fin-2024", "college": "经济与管理学院", "major": "金融学",
        "year": 2024, "degree": "经济学学士", "total_credits": 146,
        "source": {"title": "经济与管理学院2024版本科人才培养方案", "url": "https://ems.whu.edu.cn/2025/content.jsp?urltype=news.NewsContentUrl&wbtreeid=1651&wbnewsid=250031",
                   "pdf": "ems_2024_plan.pdf", "pages": "p.3–p.7", "published": "2025",
                   "attachment": "经济与管理学院2024版本科人才培养方案.pdf"},
        "status": "verified",
        "status_label": "已核对",
        "notes": [
            {"level": "info", "text": "经济学类总学分不少于 146；金融工程专业不少于 150。本页为金融学专业，按 146 学分口径。"},
            {"level": "info", "text": "公共基础选修、专业选修、跨学院选修均为“至少”学分，实际修读可能高于下限。"}
        ],
        "categories": ems_cats, "courses": ems_courses,
    },
    {
        "id": "jou-intl-2025", "college": "新闻与传播学院", "major": "国际传播试验班",
        "year": 2025, "degree": "文学学士", "total_credits": 150,
        "source": {"title": "2025版新闻传播学类（国际传播、智能传播试验班）培养方案", "url": "http://journal.whu.edu.cn/undergraduate/index",
                   "pdf": "journal_2025_plan.pdf", "pages": "p.1–p.3", "published": "2025",
                   "attachment": "2025版新闻传播学类培养方案.pdf"},
        "status": "needs_review",
        "status_label": "部分待核实",
        "notes": [
            {"level": "warn", "text": "“学科基础选修（8选6）”要求 12 学分，但官方 PDF 表内只列出 4 门、合计 8 学分；本系统保留官方原文与缺口，不擅自补齐。"},
            {"level": "warn", "text": "智能传播试验班存在 93/91 学分口径矛盾，首版暂不纳入，仅收录国际传播试验班。"}
        ],
        "categories": jou_cats, "courses": jou_courses,
    },
]

# 校验分类学分、总学分、课程 ID、来源页码
PDF_PAGES = {"sim_2024_plan.pdf": 12, "cs_2024_plan.pdf": 39,
             "ems_2024_plan.pdf": 24, "journal_2025_plan.pdf": 4}
for cur in CURRICULA:
    total = sum(x["required"] for x in cur["categories"])
    assert abs(total - cur["total_credits"]) < 1e-6, (cur["id"], total, cur["total_credits"])
    ids = [x["id"] for x in cur["courses"]]
    assert len(ids) == len(set(ids)), (cur["id"], "重复课程 ID")
    pages = PDF_PAGES[cur["source"]["pdf"]]
    for cc in cur["courses"]:
        assert cc["category_id"] in {x["id"] for x in cur["categories"]}, (cur["id"], cc["id"])
        assert isinstance(cc["source_page"], int) and 1 <= cc["source_page"] <= pages, (
            cur["id"], cc["id"], cc["source_page"], pages)

# 学生演示成绩单：2024 级信管，第 1–4 学期已修，第 5 学期在修
# 同一门课只出现一次；已获学分不得超过该官方类别要求，避免出现 47/39 这类失真。
TRANSCRIPT = []
for cid, sem, grade in [
    # 第 1 学期
    ("sim-pub-04",1,86),("sim-pub-06",1,88),("sim-pub-09",1,90),("sim-pub-11",1,89),
    ("sim-pub-12",1,92),("sim-pub-13",1,91),("sim-pub-14",1,85),("sim-pub-e1",1,78),
    ("sim-xpub-1",1,83),("sim-plat-01",1,89),("sim-plat-02",1,91),("ge-r1",1,88),
    # 第 2 学期
    ("sim-pub-01",2,81),("sim-pub-03",2,85),("sim-pub-08",2,86),("sim-pub-e2",2,74),
    ("sim-plat-03",2,88),("sim-plat-04",2,92),("sim-plat-05",2,84),("ge-r2",2,84),
    # 第 3 学期
    ("sim-pub-02",3,79),("sim-pub-10",3,86),("sim-xpub-2",3,82),("sim-plat-06",3,87),
    ("sim-plat-07",3,80),("sim-plat-08",3,89),("sim-core-02",3,76),("sim-core-03",3,85),
    ("sim-ele-02",3,88),("ge-r3",3,90),
    # 第 4 学期
    ("sim-pub-05",4,84),("sim-pub-07",4,87),("sim-plat-09",4,86),("sim-plat-10",4,90),
    ("sim-core-01",4,72),("sim-core-04",4,83),("sim-core-05",4,88),("sim-ele-01",4,85),
    ("sim-ele-03",4,86),("sim-imis-ge-e",4,86),
]:
    TRANSCRIPT.append({"course_id": cid, "semester": sem, "grade": grade, "status": "passed"})
for cid in ["sim-plat-11","sim-plat-12","sim-core-06","sim-core-07","sim-core-08","sim-core-09",
            "sim-core-10","sim-core-11","sim-core-12","sim-core-18"]:
    TRANSCRIPT.append({"course_id": cid, "semester": 5, "grade": None, "status": "in_progress"})

# 课程口碑：明确标注为模拟数据
REVIEWS = [
    {"id": "rv-01", "course_id": "sim-core-08", "course": "数据挖掘", "author": "匿名（模拟）", "rating": 4, "content": "实验和理论结合紧密，期末项目工作量偏大，建议提前组队。", "status": "approved", "created": "2026-11-12"},
    {"id": "rv-02", "course_id": "sim-core-12", "course": "人机交互", "author": "匿名（模拟）", "rating": 5, "content": "课程设计占比较高，组队展示能学到不少原型工具。", "status": "approved", "created": "2026-11-09"},
    {"id": "rv-03", "course_id": "sim-core-01", "course": "概率论与数理统计A", "author": "匿名（模拟）", "rating": 3, "content": "A 类难度明显高于 B 类，选课时要按方案要求核对 A/B 类别。", "status": "approved", "created": "2026-11-03"},
    {"id": "rv-04", "course_id": "sim-plat-09", "course": "数据库原理（理论）", "author": "匿名（模拟）", "rating": 4, "content": "理论课节奏偏快，配套实验课一定要选。", "status": "pending", "created": "2026-11-20"},
    {"id": "rv-05", "course_id": "cs-core-04", "course": "机器学习", "author": "匿名（模拟）", "rating": 5, "content": "作业含较多推导，适合愿意投入时间的同学。", "status": "approved", "created": "2026-11-18"},
    {"id": "rv-06", "course_id": "ems-core-01", "course": "公司金融", "author": "匿名（模拟）", "rating": 4, "content": "案例多，考试计算量大，平时作业要跟上。", "status": "pending", "created": "2026-11-21"},
    {"id": "rv-07", "course_id": "jou-core-07", "course": "国际新闻阅读与写作", "author": "匿名（模拟）", "rating": 5, "content": "英文阅读量大，但写作训练很扎实。", "status": "approved", "created": "2026-11-16"},
    {"id": "rv-08", "course_id": "sim-core-13", "course": "应用机器学习（理论）", "author": "匿名（模拟）", "rating": 1, "content": "这条是演示用的驳回样例，含不当内容。", "status": "rejected", "created": "2026-11-22"},
]

AUDIT = [
    {"id": "au-01", "time": "2026-11-30 16:10", "actor": "admin", "action": "导入培养方案", "target": "sim-imis-2024", "detail": "从官方 PDF 导入信息管理学院 2024 级信息管理与信息系统方案"},
    {"id": "au-02", "time": "2026-11-30 16:22", "actor": "admin", "action": "标记待核实", "target": "jou-intl-2025", "detail": "学科基础选修 8选6 与表内 4 门课程不一致"},
    {"id": "au-03", "time": "2026-12-01 09:05", "actor": "admin", "action": "审核口碑", "target": "rv-08", "detail": "驳回：演示样例，含不当内容"},
]

def dump(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

dump("curricula.json", CURRICULA)
dump("transcript.json", {"student_id": "2024302111001", "student_name": "陈珞", "curriculum_id": "sim-imis-2024",
                         "current_semester": 5, "entries": TRANSCRIPT})
dump("reviews.json", REVIEWS)
dump("audit.json", AUDIT)
dump("users.json", {
    "students": [{"id": "2024302111001", "password": "demo123", "name": "陈珞", "role": "student",
                  "college": "信息管理学院", "major": "信息管理与信息系统", "year": 2024, "curriculum_id": "sim-imis-2024"}],
    "admins": [{"id": "admin", "password": "admin123", "name": "系统管理员", "role": "admin"}],
})
print("written", OUT)
for cur in CURRICULA:
    print(cur["id"], cur["major"], "categories", len(cur["categories"]), "courses", len(cur["courses"]),
          "sum", sum(x["required"] for x in cur["categories"]))
