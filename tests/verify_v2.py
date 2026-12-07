# -*- coding: utf-8 -*-
"""真实版 HTTP 端到端验证。默认连接 http://127.0.0.1:8788。"""
import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8788"
CSRF = {}


def req(path, data=None, token=None, method=None):
    headers = {}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
        if token in CSRF:
            headers["X-CSRF-Token"] = CSRF[token]
    r = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def login(user, password, role):
    status, out = req("/api/auth/login", {"username": user, "password": password, "role": role})
    assert status == 200, (status, out)
    assert out["user"]["role"] == role
    if out.get("csrf"):
        CSRF[out["token"]] = out["csrf"]
    return out["token"]


def main():
    # 未登录必须被拒绝
    status, _ = req("/api/admin/overview")
    assert status == 401
    print("PASS 未登录访问管理员接口返回 401")

    student = login("2024302111001", "demo123", "student")
    status, meta = req("/api/meta")
    assert status == 200
    assert meta["program_count"] == 11 and meta["structured_count"] == 11
    assert meta["pdf_major_count"] == 23
    assert meta["course_count"] > 500
    assert "绩点" not in " ".join(meta["modes"].values())
    print("PASS 元数据：%d 条课程、%d 个已结构化专业、4 份 PDF 覆盖 23 个专业" % (
        meta["course_count"], meta["structured_count"]))

    status, curricula = req("/api/student/curricula", token=student)
    assert status == 200 and len(curricula["curricula"]) == 11
    counts = {}
    for c in curricula["curricula"]:
        counts[c["college"]] = counts.get(c["college"], 0) + 1
    assert counts == {"信息管理学院": 6, "计算机学院": 3, "经济与管理学院": 1, "新闻与传播学院": 1}
    print("PASS 学生端可切换 11 个专业方案：信管 6 + 计算机 3 + 经管 1 + 新闻 1")

    status, plan = req("/api/student/plan", {
        "curriculum_id": "sim-imis-2024", "mode": "curriculum",
        "target_semester": 6, "budget": 24}, token=student)
    assert status == 200 and plan["courses"] and plan["sessions"]
    print("PASS 学生端生成选课方案：%d 门 / %s 学分" % (len(plan["courses"]), plan["selected_credits"]))

    status, policy = req("/api/source/policy")
    assert status == 200 and "60分" in policy["quote"].replace(" ", "")
    print("PASS 官方重修政策可读取")

    admin = login("admin", "admin123", "admin")
    status, overview = req("/api/admin/overview", token=admin)
    assert status == 200 and overview["stats"]["courses"] == meta["course_count"]
    assert overview["stats"]["curricula"] == 11
    print("PASS 管理员概览：%d 条课程、11 个方案" % overview["stats"]["courses"])

    # 课程 CRUD + 审计留痕
    name = "端到端验证课程"
    status, created = req("/api/admin/courses", {
        "curriculum_id": "sim-imis-2024", "category_id": "core", "name": name,
        "credits": 2, "hours": 32, "semester": 6, "required": False,
        "note": "HTTP 验证后删除"}, token=admin)
    assert status == 201, (status, created)
    key = created["course"]["id"]
    # 用 catalog key 编辑，而不是裸课程 ID
    full_key = "sim-imis-2024::" + key
    from urllib.parse import quote
    status, edited = req("/api/admin/courses/" + quote(full_key, safe=""),
                         {"credits": 3}, token=admin, method="PUT")
    assert status == 200, (status, edited)
    status, rows = req("/api/admin/courses", token=admin)
    row = next(x for x in rows["courses"] if x["key"] == full_key)
    assert row["credits"] == 3
    status, _ = req("/api/admin/courses/" + quote(full_key, safe=""), token=admin, method="DELETE")
    assert status == 200
    print("PASS 管理员课程新增 / 编辑 / 删除")

    # 方案状态切换并恢复
    status, plans = req("/api/admin/curricula", token=admin)
    cur = next(c for c in plans["curricula"] if c["id"] == "sim-imis-2024")
    original = cur["status"]
    target = "needs_review" if original == "verified" else "verified"
    status, _ = req("/api/admin/curricula/sim-imis-2024", {"status": target}, token=admin, method="PUT")
    assert status == 200
    status, _ = req("/api/admin/curricula/sim-imis-2024", {"status": original}, token=admin, method="PUT")
    assert status == 200
    print("PASS 管理员培养方案核对状态可切换并恢复")

    # 口碑审核切换并恢复
    status, reviews = req("/api/admin/reviews", token=admin)
    rv = reviews["reviews"][0]
    original = rv["status"]
    target = "pending" if original == "approved" else "approved"
    status, _ = req("/api/admin/reviews/" + rv["id"] + "/status", {"status": target}, token=admin, method="POST")
    assert status == 200
    status, _ = req("/api/admin/reviews/" + rv["id"] + "/status", {"status": original}, token=admin, method="POST")
    assert status == 200
    print("PASS 管理员口碑审核可切换并恢复")

    status, audit = req("/api/admin/audit", token=admin)
    assert status == 200 and any("端到端验证课程" in x["detail"] for x in audit["audit"])
    print("PASS 管理员写操作有审计日志")
    print("ALL PASS")


if __name__ == "__main__":
    main()
