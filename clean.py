import os, re
from difflib import SequenceMatcher

def norm(lines):
    return re.sub(r"<[^>]+>|[\W_]+", "", " ".join(lines)).lower()

def is_dup(a, b):
    x, y = norm(a["lines"]), norm(b["lines"])
    gap = b["start"] - a["end"]
    if not x or not y or gap > 0.5 or re.findall(r"\d+", x) != re.findall(r"\d+", y):
        return False
    if x == y: return True
    # OCR bat chu dang hien dan: cau sau la cau truoc viet day du hon
    if gap <= 0.1 and min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x)): return True
    close = min(len(x), len(y)) >= 8 and SequenceMatcher(None, x, y).ratio() >= 0.9
    # tieng Trung: lech 1 chu co the doi nghia (星期三/星期四, them 不) nen chi ghi log
    if re.search(r"[\u4e00-\u9fff]", x + y):
        one = len(x) == len(y) >= 5 and sum(i != j for i, j in zip(x, y)) == 1
        return "maybe" if close or one else False
    return close

def stamp(sec):
    ms = round(sec * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def clean_srt(path, cues):
    out, log = [], []
    for c in cues:
        c = dict(c, lines=[l for i, l in enumerate(c["lines"]) if i == 0 or l.strip() != c["lines"][i-1].strip()])
        if not norm(c["lines"]):
            log.append(f"Xóa câu rỗng/chỉ có ký hiệu: {c['time']} | {' '.join(c['lines'])}")
        elif out and is_dup(out[-1], c) is True:
            p = out[-1]
            log.append(f"Gộp: {p['time']} | {' '.join(p['lines'])}  <+>  {c['time']} | {' '.join(c['lines'])}")
            if len(norm(c["lines"])) > len(norm(p["lines"])): p["lines"] = c["lines"]
            p["end"] = max(p["end"], c["end"])
            p["time"] = f"{stamp(p['start'])} --> {stamp(p['end'])}"
        else:
            if out and is_dup(out[-1], c) == "maybe":
                log.append(f"Nghi trùng, CHƯA gộp: {out[-1]['time']} | {' '.join(out[-1]['lines'])}  <?>  {c['time']} | {' '.join(c['lines'])}")
            out.append(c)
    stem = os.path.splitext(path)[0] + "_sach"
    with open(stem + ".srt", "w", encoding="utf-8-sig") as f:
        f.write("\n\n".join(f"{i}\n{c['time']}\n" + "\n".join(c["lines"]) for i, c in enumerate(out, 1)) + "\n")
    with open(stem + "_log.txt", "w", encoding="utf-8-sig") as f:
        f.write("\n".join(log))
    return stem + ".srt", len(cues), len(out)
