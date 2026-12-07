#!/usr/bin/env python3
"""珞珈学业智能体 · AI Agent 接口回归测试（标准库，无第三方依赖）。"""
import json
import sys
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8787").rstrip("/")


def call(path, data=None, token=None, method=None, raw=False):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data, ensure_ascii=False).encode() if data is not None else None
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            text = r.read().decode()
            return r.status, text if raw else json.loads(text)
    except urllib.error.HTTPError as e:
        text = e.read().decode()
        try:
            return e.code, json.loads(text)
        except json.JSONDecodeError:
            return e.code, text


def check(ok, label):
    if not ok:
        raise AssertionError(label)
    print("PASS " + label)


status, out = call("/api/auth/login", {"username": "2024302111001", "password": "demo123", "role": "student"})
check(status == 200 and out.get("token"), "学生登录")
stu = out["token"]
status, admin_out = call("/api/auth/login", {"username": "admin", "password": "admin123", "role": "admin"})
check(status == 200 and admin_out.get("token"), "管理员登录")
admin = admin_out["token"]

status, meta = call("/api/meta")
check(status == 200 and meta["app"] == "珈途 · LuojiaPath", "元数据已切换为珈途 · LuojiaPath")
check(meta["ai"]["mode"] in ("local", "online") and meta["ai"]["tools"], "AI 状态与工具列表可见")

status, out = call("/api/ai/status", token=stu)
check(status == 200 and out.get("enabled") is True, "学生可读取 AI 状态")

status, out = call("/api/ai/chat", {"message": "我还差哪些官方分类学分？", "curriculum_id": "sim-imis-2024"}, stu)
check(status == 200 and out["intent"] == "gaps", "非流式问答：意图识别为 gaps")
check("专业核心" in out["answer"] and "跨学院选修" in out["answer"], "回答列出官方类别缺口")
check(out["tools"] == ["get_category_gaps"] and out["validation"]["ok"], "工具调用与输出校验")
check(out["citations"] and out["citations"][0]["pdf"] == "sim_2024_plan.pdf", "回答带官方 PDF 引用")

status, out = call("/api/ai/chat", {"message": "帮我排第 6 学期，24 学分，优先补缺口", "curriculum_id": "sim-imis-2024"}, stu)
check(status == 200 and out["intent"] == "plan", "排课问题意图识别为 plan")
check("24" in out["answer"] and "build_plan" in out["tools"], "生成 24 学分方案并留下工具轨迹")

status, out = call("/api/ai/chat", {"message": "信息组织在 PDF 第几页？", "curriculum_id": "sim-imis-2024"}, stu)
check(status == 200 and out["intent"] == "source", "课程来源问题意图识别为 source")
check(any(c.get("page") for c in out["citations"]), "来源回答带具体 PDF 页码")

status, out = call("/api/ai/chat", {"message": "重修成绩怎么记？"}, stu)
check(status == 200 and out["intent"] == "policy", "政策问题意图识别为 policy")
check("60" in out["answer"], "重修回答引用官方 60 分规则")

status, raw = call("/api/ai/chat", {"message": "我还差哪些学分？", "curriculum_id": "sim-imis-2024", "stream": True}, stu, raw=True)
check(status == 200 and "event: meta" in raw and "event: step" in raw and "event: token" in raw, "流式 SSE：meta / step / token")
check("event: citations" in raw and "event: done" in raw, "流式 SSE：citations / done")

status, out = call("/api/admin/ai/status", token=stu)
check(status == 403, "学生访问管理员 AI 状态返回 403")
status, out = call("/api/admin/ai/status", token=admin)
check(status == 200 and "tools" in out and "key_set" in out, "管理员读取 AI 状态（不回显密钥）")
status, out = call("/api/admin/ai/logs", token=admin)
check(status == 200 and len(out["logs"]) >= 5, "管理员读取 Agent 调用日志")
status, out = call("/api/admin/ai/eval", {}, admin)
check(status == 200 and out["total"] == 10 and out["passed"] == 10, "10 题 Agent 回归评测全部通过")

status, out = call("/api/admin/ai/toggle", {"enabled": False}, admin)
check(status == 200 and out["enabled"] is False, "管理员可暂停 AI 助手")
status, out = call("/api/ai/chat", {"message": "我还差哪些学分？"}, stu)
check(status == 503, "暂停后学生问答返回 503")
call("/api/admin/ai/toggle", {"enabled": True}, admin)
status, out = call("/api/ai/chat", {"message": "我还差哪些学分？"}, stu)
check(status == 200, "重新启用后学生问答恢复")

status, out = call("/api/ai/chat", {"message": "你好"}, None)
check(status == 401, "未登录问答返回 401")
print("ALL PASS")
