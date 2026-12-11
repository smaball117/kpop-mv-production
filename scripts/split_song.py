#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按段落切歌，每段不超过指定秒数，并生成逐句歌词模板。

为什么要有这个脚本：AI 无法一次性识别整首歌某一段的曲子和歌词。必须先把歌切成
<=10s 的独立段落，每段单独配逐句歌词，口型才能对得上。

用法：
  # 按人工指定的时间段切（推荐，切点由人根据换气/停顿定）
  python split_song.py --audio song.mp3 --outdir 08_subtitles \
      --segments "0:08-0:15,0:44-0:55,1:33-1:42,1:47-1:59"

  # 按静音自动切，再人工微调
  python split_song.py --audio song.mp3 --outdir 08_subtitles --auto --max 10
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path


def parse_time(s: str) -> float:
    """支持 93 / 1:33 / 1:33.5 / 01:33.50"""
    s = s.strip()
    if not s:
        raise ValueError("empty time")
    parts = s.split(":")
    if len(parts) == 1:
        return float(parts[0])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    raise ValueError(f"bad time: {s}")


def fmt_name(t: float) -> str:
    m = int(t // 60)
    s = t - m * 60
    if abs(s - round(s)) < 0.05:
        return f"{m:02d}m{int(round(s)):02d}s"
    whole = int(s)
    frac = int(round((s - whole) * 10))
    if frac >= 10:
        whole += 1
        frac = 0
    return f"{m:02d}m{whole:02d}s{frac}"


def run(cmd: list) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def cut(audio: Path, outdir: Path, start: float, end: float) -> tuple:
    base = f"seg_{fmt_name(start)}-{fmt_name(end)}"
    wav = outdir / (base + ".wav")
    mp3 = outdir / (base + ".mp3")
    r1 = run(["ffmpeg", "-y", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
              "-i", str(audio), "-ac", "1", "-ar", "44100", str(wav)])
    if r1.returncode != 0:
        raise RuntimeError(r1.stderr[-800:])
    r2 = run(["ffmpeg", "-y", "-i", str(wav), "-codec:a", "libmp3lame",
              "-q:a", "2", str(mp3)])
    if r2.returncode != 0:
        raise RuntimeError(r2.stderr[-800:])
    return wav, mp3


def detect_silences(audio: Path, noise: str = "-35dB", dur: float = 0.35) -> list:
    r = run(["ffmpeg", "-i", str(audio), "-af",
             f"silencedetect=noise={noise}:d={dur}", "-f", "null", "-"])
    text = r.stderr
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", text)]
    # 用静音区中点作为候选切点
    return [(a + b) / 2 for a, b in zip(starts, ends)]


def probe_duration(audio: Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(audio)])
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise RuntimeError("无法读取音频时长，请确认 ffprobe 可用且文件有效")


def auto_segments(audio: Path, max_sec: float) -> tuple:
    total = probe_duration(audio)
    cuts = sorted(c for c in detect_silences(audio) if 0 < c < total)
    segs = []
    hard = 0
    start = 0.0
    while start < total - 0.05:
        limit = start + max_sec
        if limit >= total:
            segs.append((start, total))
            break
        candidates = [c for c in cuts if start + 1.0 < c <= limit]
        if candidates:
            end = candidates[-1]
        else:
            end = limit
            hard += 1
        segs.append((start, end))
        start = end
    return segs, hard


def write_lyrics_template(outdir: Path, segs: list) -> Path:
    p = outdir / "segment-lyrics.md"
    lines = [
        "# 分段歌词表（每段 <= 设定秒数）",
        "",
        "> 逐段填写歌词。口型镜头只喂「本段音频 + 本段这几句词」，不要把整首丢进去。",
        "",
        "| 段 | 时间段 | 时长 | 逐句歌词 | 是否对口型 |",
        "|---|---|---|---|---|",
    ]
    for i, (a, b) in enumerate(segs, 1):
        lines.append(
            f"| {i:02d} | {fmt_name(a)} – {fmt_name(b)} | {b - a:.1f}s |  |  |"
        )
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def main() -> int:
    ap = argparse.ArgumentParser(description="按段落切歌并生成歌词模板")
    ap.add_argument("--audio", required=True, help="主曲文件")
    ap.add_argument("--outdir", required=True, help="输出目录")
    ap.add_argument("--segments", help='显式时间段，如 "0:08-0:15,0:44-0:55"')
    ap.add_argument("--auto", action="store_true", help="按静音自动切")
    ap.add_argument("--max", type=float, default=10.0, help="每段最大秒数，默认 10")
    ap.add_argument("--no-mp3", action="store_true", help="只输出 wav")
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        print("找不到 ffmpeg，请先安装并加入 PATH", file=sys.stderr)
        return 2

    audio = Path(args.audio).resolve()
    if not audio.exists():
        print(f"音频不存在：{audio}", file=sys.stderr)
        return 2

    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    if args.segments:
        segs = []
        for chunk in args.segments.split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            a, b = chunk.split("-")
            start, end = parse_time(a), parse_time(b)
            if end <= start:
                print(f"时间段非法：{chunk}", file=sys.stderr)
                return 2
            if end - start > args.max + 0.01:
                print(f"警告：{chunk} 超过 {args.max}s，建议拆开", file=sys.stderr)
            segs.append((start, end))
    elif args.auto:
        segs, hard = auto_segments(audio, args.max)
        if hard:
            print(
                f"注意：有 {hard} 个切点未落在静音处，属硬切，会切断乐句。"
                "口型镜头务必改用 --segments 手工指定切点。",
                file=sys.stderr,
            )
    else:
        print("必须提供 --segments 或 --auto", file=sys.stderr)
        return 2

    for i, (a, b) in enumerate(segs, 1):
        wav, mp3 = cut(audio, outdir, a, b)
        print(f"[{i:02d}] {fmt_name(a)}–{fmt_name(b)}  {b - a:.2f}s  -> {mp3.name}")

    tpl = write_lyrics_template(outdir, segs)
    print(f"\n共 {len(segs)} 段，歌词模板：{tpl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
