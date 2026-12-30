#!/usr/bin/env python3
"""말 빠르기 검사 (ffmpeg 필요).

  python3 tools/rate_check.py word  clips/al....mp3 목도리        # 낱말 한 개
  python3 tools/rate_check.py sheet sheets/w....json               # 낱말 듣기 한 장(보통·천천히)
  python3 tools/rate_check.py clip  clips/<id>.mp3                 # 문제 듣기 한 개(옆의 .json 대본 사용)

빠르기 = 소리 나는 시간(0.3초 넘는 쉼은 뺌) 동안의 한글 음절 수 / 초.
범위를 벗어나면 '✗'와 함께 종료 코드 1.
"""
import json, re, subprocess, sys

RANGE = {            # 음절/초 (docs/말속도_검수_2026-12-30.md 의 제안값)
    "word": (1.8, 2.6),
    "slow": (1.0, 1.5),
    "clip": (3.2, 4.4),
}

def speech_seconds(path, min_sil=0.3):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af",
                          f"silencedetect=noise=-35dB:d={min_sil}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    total = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    if len(e) < len(s):
        e.append(total)
    return total - sum(b - a for a, b in zip(s, e))

def syllables(text):
    text = re.sub(r"<[^>]+>", "", text)
    n = len(re.findall(r"[가-힣]", text))
    for num in re.findall(r"\d+", text):          # 숫자는 읽는 소리를 어림
        n += len(num) + (1 if len(num) > 1 else 0)
    return n

def judge(kind, rate):
    lo, hi = RANGE[kind]
    return lo <= rate <= hi, f"{rate:.2f}음절/초 (기준 {lo}~{hi})"

def main(a):
    bad = 0
    if a[0] == "word":
        ok, msg = judge("word", syllables(a[2]) / speech_seconds(a[1])); bad += not ok
        print("✓" if ok else "✗", a[2], msg)
    elif a[0] == "sheet":
        base = a[1].rsplit("/sheets/", 1)[0] if "/sheets/" in a[1] else "."
        for it in json.load(open(a[1], encoding="utf-8"))["items"]:
            for key, kind in (("clip", "word"), ("slow", "slow")):
                ok, msg = judge(kind, syllables(it["w"]) / speech_seconds(f"{base}/clips/{it[key]}.mp3")); bad += not ok
                print("✓" if ok else "✗", it["w"], "천천히" if kind == "slow" else "보통", msg)
    elif a[0] == "clip":
        d = json.load(open(a[1][:-4] + ".json", encoding="utf-8"))
        text = " ".join(s[0] for s in d["segments"]) if d.get("segments") else d["text"]
        ok, msg = judge("clip", syllables(text) / speech_seconds(a[1])); bad += not ok
        print("✓" if ok else "✗", a[1], msg)
    else:
        print(__doc__); return 2
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 2 else (print(__doc__) or 2))
