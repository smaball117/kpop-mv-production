#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 SRT 派生成 ASS 与 LRC，三种格式共用同一份时间轴。

原则：SRT 是唯一真相源。先写/校对 SRT，再用本脚本派生 ASS、LRC，
避免三份文件时间轴各自漂移。

用法：
  python srt_to_ass_lrc.py input.srt --ass out.ass --lrc out.lrc \
      --title "Sweet Wish" --artist "WISHY"

样式（默认值即项目定稿风格）：
  中文 ivory 白、微软雅黑、58px；英文 blush 浅粉白、Arial、40px；
  描边豆沙粉 3px；淡入淡出 150ms。
"""
import argparse
import re
from pathlib import Path

DEFAULT_CN_STYLE = (
    "Style: CN,Microsoft YaHei,{size},&H00FAF0FF,&H00FFFFFF,&H00857BA8,"
    "&H80101020,-1,0,0,0,100,100,1,0,1,{outline},2,2,60,60,{margin_v},1"
)
DEFAULT_EN_STYLE = (
    "Style: EN,Arial,{size},&H00D8E6FF,&H00FFFFFF,&H00857BA8,"
    "&H80101020,0,0,0,0,100,100,0.5,0,1,{outline},1,2,60,60,{margin_v},1"
)


def srt_ts(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ass_ts(t: float) -> str:
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def lrc_ts(t: float) -> str:
    m = int(t // 60)
    s = t - m * 60
    return f"[{m:02d}:{s:05.2f}]"


def parse_srt(raw: str) -> list:
    blocks = re.split(r"\n\s*\n", raw.strip())
    cues = []
    for b in blocks:
        lines = [x for x in b.splitlines() if x.strip()]
        if len(lines) < 3:
            continue
        m = re.match(
            r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*"
            r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})",
            lines[1],
        )
        if not m:
            continue
        g = list(map(int, m.groups()))
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        cues.append((start, end, lines[2:]))
    return cues


def is_cn(s: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in s)


def build_ass(cues: list, title: str, resx: int, resy: int,
              cn_size: int, en_size: int, outline: int, margin_v: int,
              fade_in: int, fade_out: int) -> str:
    head = [
        "[Script Info]",
        f"Title: {title}",
        "ScriptType: v4.00+",
        f"PlayResX: {resx}",
        f"PlayResY: {resy}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        DEFAULT_CN_STYLE.format(size=cn_size, outline=outline, margin_v=margin_v),
        DEFAULT_EN_STYLE.format(size=en_size, outline=outline, margin_v=margin_v),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text",
    ]
    events = []
    for start, end, tl in cues:
        first = tl[0] if len(tl) > 0 else ""
        second = tl[1] if len(tl) > 1 else ""
        if is_cn(first):
            primary, secondary = first, second
            s1, s2 = "CN", "EN"
        else:
            primary, secondary = first, second
            s1, s2 = "EN", "CN"
        line = (
            f"Dialogue: 0,{ass_ts(start)},{ass_ts(end)},{s1},,0,0,0,,"
            f"{{\\fad({fade_in},{fade_out})}}{{\\r{s1}}}{primary}"
        )
        if secondary:
            line += f"\\N{{\\r{s2}}}{secondary}"
        events.append(line)
    return "\n".join(head + events) + "\n"


def build_lrc(cues: list, title: str, artist: str, album: str, total: float) -> str:
    head = [
        f"[ar:{artist}]",
        f"[ti:{title}]",
        f"[al:{album}]",
        f"[length:{int(total // 60):02d}:{int(total % 60):02d}]",
        "[offset:0]",
        "",
    ]
    body = [lrc_ts(s) + " / ".join(tl) for s, _, tl in cues]
    return "\n".join(head + body) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="SRT 派生 ASS / LRC")
    ap.add_argument("srt", help="输入 SRT")
    ap.add_argument("--ass", help="输出 ASS 路径")
    ap.add_argument("--lrc", help="输出 LRC 路径")
    ap.add_argument("--title", default="Untitled")
    ap.add_argument("--artist", default="")
    ap.add_argument("--album", default="")
    ap.add_argument("--resx", type=int, default=1920)
    ap.add_argument("--resy", type=int, default=1080)
    ap.add_argument("--cn-size", type=int, default=58)
    ap.add_argument("--en-size", type=int, default=40)
    ap.add_argument("--outline", type=int, default=3)
    ap.add_argument("--margin-v", type=int, default=70)
    ap.add_argument("--fade-in", type=int, default=150)
    ap.add_argument("--fade-out", type=int, default=150)
    args = ap.parse_args()

    srt_path = Path(args.srt).resolve()
    if not srt_path.exists():
        print(f"SRT 不存在：{srt_path}")
        return 2

    cues = parse_srt(srt_path.read_text(encoding="utf-8"))
    if not cues:
        print("没有解析到任何字幕条目，请检查 SRT 格式")
        return 2

    total = cues[-1][1]
    base = srt_path.with_suffix("")

    if args.ass:
        out = Path(args.ass).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            build_ass(cues, args.title, args.resx, args.resy, args.cn_size,
                      args.en_size, args.outline, args.margin_v,
                      args.fade_in, args.fade_out),
            encoding="utf-8",
        )
        print(f"ASS -> {out}")

    if args.lrc:
        out = Path(args.lrc).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            build_lrc(cues, args.title, args.artist, args.album or args.title, total),
            encoding="utf-8",
        )
        print(f"LRC -> {out}")

    if not args.ass and not args.lrc:
        (base.parent / (base.name + ".ass")).write_text(
            build_ass(cues, args.title, args.resx, args.resy, args.cn_size,
                      args.en_size, args.outline, args.margin_v,
                      args.fade_in, args.fade_out),
            encoding="utf-8",
        )
        (base.parent / (base.name + ".lrc")).write_text(
            build_lrc(cues, args.title, args.artist, args.album or args.title, total),
            encoding="utf-8",
        )
        print(f"已生成 {base.name}.ass 和 {base.name}.lrc")

    print(f"cues={len(cues)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
