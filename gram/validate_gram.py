#!/usr/bin/env python3
"""Kiểm tra file video ngữ pháp: python3 validate_gram.py week-N.json  (0 lỗi thì mới giao)."""
import json, re, sys
EMO = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
TYPES = ["context", "elicit", "ccq", "rule", "transform", "practice", "recap"]
def main(p):
    E, W = [], []
    v = json.load(open(p, encoding="utf-8"))
    if "parts" in v:
        import tempfile, os
        rc = 0
        if not isinstance(v["parts"], list) or not v["parts"]: print("LỖI: parts rỗng"); return 1
        if not v.get("title"): print("Cảnh báo: thiếu title chung của video nhiều phần")
        for i, pt in enumerate(v["parts"]):
            pt = dict(pt); pt.setdefault("schema", "grammar-video/1")
            f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8"); json.dump(pt, f, ensure_ascii=False); f.close()
            print("== Phần %d: %s ==" % (i + 1, pt.get("point", "?"))); rc |= main(f.name); os.unlink(f.name)
        return rc
    def l1(o, where):
        if not isinstance(o, dict) or not o.get("vi") or not o.get("zh"): E.append(where + ": thiếu vi hoặc zh")
        elif re.search("[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữự]", o["zh"]): E.append(where + ": zh có chữ Việt")
    if v.get("schema") != "grammar-video/1": E.append("schema phải là grammar-video/1")
    if not v.get("point"): E.append("thiếu point")
    l1(v.get("title"), "title")
    sc = v.get("scenes") or []
    kinds = [s.get("type") for s in sc]
    for need in ["context", "elicit", "rule", "transform", "practice", "recap"]:
        if need not in kinds: E.append("thiếu cảnh " + need)
    order = [TYPES.index(k) for k in kinds if k in TYPES]
    if order != sorted(order): E.append("thứ tự cảnh sai: context, elicit, ccq, rule, transform, practice, recap")
    for i, s in enumerate(sc):
        t, w = s.get("type"), "cảnh %d (%s)" % (i + 1, s.get("type"))
        if t not in TYPES: E.append(w + ": loại cảnh lạ"); continue
        if t != "recap" or True: l1(s.get("title"), w + " title")
        sct = s.get("script")
        if not isinstance(sct, list) or not [x for x in sct if isinstance(x, dict) and x.get("vi")]: E.append(w + ": thiếu script (kịch bản giảng, mảng lời giảng vi/zh và {pause})")
        else:
            for k, x in enumerate(sct):
                if "pause" in x:
                    if not isinstance(x["pause"], (int, float)) or not 1 <= x["pause"] <= 10: E.append(w + " script %d: pause phải từ 1 đến 10 giây" % (k + 1))
                else: l1(x, w + " script %d" % (k + 1))
        for x in s.get("scriptAfter") or []:
            if "pause" not in x: l1(x, w + " scriptAfter")
        if t == "context":
            b = s.get("beats") or []
            if not 3 <= len(b) <= 8: E.append(w + ": cần 3 đến 8 beats")
            for k, x in enumerate(b):
                if not x.get("en"): E.append(w + " beat %d: thiếu en" % (k + 1))
                l1(x, w + " beat %d" % (k + 1))
        if t == "elicit":
            ss = s.get("sentences") or ([s["sentence"]] if s.get("sentence") else [])
            txt = " ".join(ss).lower(); pk = s.get("pick") or []
            if not ss or not pk: E.append(w + ": thiếu sentences hoặc pick")
            for x in pk:
                if not re.search(r"\b" + re.escape(x.lower()) + r"\b", txt): E.append(w + ": pick '%s' không có trong sentences" % x)
            l1(s.get("prompt"), w + " prompt"); l1(s.get("found"), w + " found")
        if t == "ccq":
            o = s.get("options") or []
            if len(o) < 2 or not isinstance(s.get("answer"), int) or s["answer"] >= len(o): E.append(w + ": options hoặc answer sai")
            l1(s.get("q"), w + " q"); l1(s.get("why"), w + " why")
            for k, x in enumerate(o): l1(x, w + " option %d" % (k + 1))
        if t == "rule":
            op = s.get("options") or ["am", "is", "are"]
            for k, sl in enumerate(s.get("slots") or []):
                if sl.get("fill") not in op: E.append(w + " slot %d: fill không nằm trong options" % (k + 1))
            if not s.get("slots"): E.append(w + ": thiếu slots")
            if not s.get("formula"): W.append(w + ": nên có formula")
            l1(s.get("prompt"), w + " prompt")
        if t == "transform":
            for k, c in enumerate(s.get("chains") or []):
                st = c.get("steps") or []
                if len(st) < 3: E.append(w + " chain %d: cần ít nhất 3 bước" % (k + 1))
                if st and "?" in st[-1].get("text", ""): E.append(w + " chain %d: bước cuối không được còn dấu ?" % (k + 1))
                for j, x in enumerate(st):
                    if not x.get("text"): E.append(w + " chain %d bước %d: thiếu text" % (k + 1, j + 1))
                    if x.get("note"): l1(x["note"], w + " chain %d bước %d note" % (k + 1, j + 1))
            if not s.get("chains"): E.append(w + ": thiếu chains")
        if t == "practice":
            it = s.get("items") or []
            if len(it) < 5: E.append(w + ": cần ít nhất 5 câu")
            if len({x.get("kind") for x in it}) < 2: W.append(w + ": nên dùng ít nhất 2 kiểu (gap, type, order)")
            for k, x in enumerate(it):
                ww = w + " câu %d" % (k + 1); kd = x.get("kind")
                if kd not in ("gap", "type", "order"): E.append(ww + ": kind phải là gap, type hoặc order"); continue
                if not x.get("answer"): E.append(ww + ": thiếu answer")
                if kd == "gap" and x.get("answer") not in (x.get("options") or ["am", "is", "are"]): E.append(ww + ": answer không nằm trong options")
                if kd == "order" and len(str(x.get("answer", "")).split()) < 3: E.append(ww + ": câu order quá ngắn")
                if kd != "order" and not (x.get("before") or x.get("after")): E.append(ww + ": cần before hoặc after")
                if x.get("hint"): l1(x["hint"], ww + " hint")
        if t == "recap":
            if len(s.get("points") or []) < 2: E.append(w + ": cần ít nhất 2 points")
            for k, x in enumerate(s.get("points") or []): l1(x, w + " point %d" % (k + 1))
    for i, s in enumerate(sc):
        if not any("pause" in x for x in (s.get("script") or []) + (s.get("scriptAfter") or []) if isinstance(x, dict)) and s.get("type") in ("elicit", "ccq", "rule", "recap"): W.append("cảnh %d (%s): chưa có khoảng lặng {pause} để người học suy nghĩ" % (i + 1, s.get("type")))
        for ln in [x for x in (s.get("script") or []) + (s.get("scriptAfter") or []) if isinstance(x, dict) and "vi" in x]:
            if len(ln["vi"].split()) > 45 or len(ln["zh"]) > 70: W.append("cảnh %d: một lượt giảng quá dài, nên chia nhỏ" % (i + 1))
        for k in ("prompt", "q", "why", "found", "note"):
            o = s.get(k)
            if isinstance(o, dict):
                n_vi, n_zh = len(o.get("vi", "").split()), len(o.get("zh", ""))
                if n_vi > 45 or n_zh > 70: W.append("cảnh %d %s: lời giảng dài (vi %d chữ, zh %d ký tự), nên cắt ngắn" % (i + 1, k, n_vi, n_zh))
    imgs = 0
    def chk_img(o, where):
        nonlocal_imgs.append(1)
        if not isinstance(o, dict) or not str(o.get("url", "")).startswith("https://") and not str(o.get("url", "")).startswith("data:image/"): E.append(where + ": image.url phải là https:// (ảnh có giấy phép tự do) ")
        if not o.get("credit"): E.append(where + ": image thiếu credit (tác giả, nguồn, giấy phép)")
        if not isinstance(o.get("alt"), dict) or not o["alt"].get("vi") or not o["alt"].get("zh"): E.append(where + ": image thiếu alt vi/zh")
    nonlocal_imgs = []
    for i, s in enumerate(sc):
        for o in (s.get("images") or []) + ([s["image"]] if s.get("image") else []): chk_img(o, "cảnh %d" % (i + 1))
        for b in s.get("beats") or []:
            if b.get("image"): chk_img(b["image"], "cảnh %d beat" % (i + 1))
        if len(s.get("images") or []) > 3: W.append("cảnh %d: tối đa 3 ảnh mỗi cảnh" % (i + 1))
        if s.get("type") in ("rule", "transform") and not s.get("legend"): W.append("cảnh %d (%s): nên có legend (chú thích màu)" % (i + 1, s.get("type")))
        for k in ("prompt", "note", "found", "hint", "q", "why"):
            o = s.get(k)
            if isinstance(o, dict) and (len(o.get("vi", "").split()) > 14 or len(o.get("zh", "")) > 24): W.append("cảnh %d %s: chữ trên màn hình quá dài, rút ngắn (không lặp lời giảng)" % (i + 1, k))
        for pt in s.get("points") or []:
            if isinstance(pt, dict) and (len(pt.get("vi", "").split()) > 14 or len(pt.get("zh", "")) > 24): W.append("cảnh %d: một ý recap quá dài" % (i + 1))
    if not nonlocal_imgs: W.append("video chưa có hình minh họa nào; nên có 2 đến 4 hình (context, ccq hoặc rule)")
    if re.search(r"\[\[[^\]|]+\]\]", json.dumps(v, ensure_ascii=False)): W.append("còn dùng [[...]] không màu; nên dùng [[chữ|s]], [[chữ|v]], [[chữ|o]], [[chữ|t]]")
    if EMO.search(json.dumps(v, ensure_ascii=False)): E.append("có emoji, phải bỏ")
    print("\n".join("LỖI: " + e for e in E) or "0 lỗi"); print("\n".join("Cảnh báo: " + x for x in W))
    return 1 if E else 0
if __name__ == "__main__": sys.exit(main(sys.argv[1]))
