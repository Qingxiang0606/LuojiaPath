# -*- coding: utf-8 -*-
"""检查 LibreOffice 渲染后的 PDF：页数、文字越界、近似重叠、图片页。
运行：.venv/bin/python tools/check_pdf.py /tmp/pptcheck/xxx.pdf
"""
import sys
from pypdf import PdfReader

path = sys.argv[1]
reader = PdfReader(path)
print("pages", len(reader.pages))
issues = []
for pno, page in enumerate(reader.pages, 1):
    W = float(page.mediabox.width)
    H = float(page.mediabox.height)
    spans = []
    def visitor(text, cm, tm, font_dict, font_size):
        t = text.strip()
        if not t:
            return
        size = abs(font_size or 10) * (abs(tm[0]) or 1)
        x = tm[4] * (cm[0] or 1) + cm[4]
        y = tm[5] * (cm[3] or 1) + cm[5]
        w = size * len(t) * 0.95
        spans.append((x, y, w, size, t[:26]))
    page.extract_text(visitor_text=visitor)
    if not spans:
        issues.append(f"p{pno}: no text")
    out = [s for s in spans if s[0] < 18 or s[1] < 12 or s[0] + s[2] > W - 18 or s[1] > H - 12]
    for s in out[:6]:
        issues.append(f"p{pno}: edge x={s[0]:.1f} y={s[1]:.1f} w={s[2]:.1f} :: {s[4]}")
    # approximate collision between spans on different lines
    coll = 0
    for i in range(len(spans)):
        for j in range(i + 1, len(spans)):
            a, b = spans[i], spans[j]
            ox = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(0, max(a[1], b[1]) - min(a[1], b[1]))
            if ox > 0.55 * min(a[2], b[2]) and abs(a[1] - b[1]) < 1.2 and a[4] != b[4]:
                coll += 1
    if coll > 2:
        issues.append(f"p{pno}: possible overlapping spans {coll}")
    imgs = len(page.images)
    print(f"p{pno}: {W:.0f}x{H:.0f} text_spans={len(spans)} images={imgs}")
print("issues", len(issues))
for i in issues:
    print(" -", i)
sys.exit(1 if issues else 0)
