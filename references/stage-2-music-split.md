# 环节 3–4：歌曲生成与按段切分

## 一、歌曲生成（Suno）

### 提示词结构

一段完整的 style prompt 要覆盖 7 个维度，缺一个风格就会飘：

```
[风格定位] + [情绪] + [BPM/调性] + [配器] + [人声质感] + [结构要求] + [制作质感]
```

示例（可直接改用）：

> Sweet K-pop girl group Christmas pop song, bright and catchy, 120 BPM, C major, sparkling synth bells, jingle bells, upbeat electronic beats, airy feminine vocals with breathy layered harmonies, playful and dreamy, cute dollhouse fantasy mood, festive warm atmosphere, polished K-pop production, clear hook, dynamic build in pre-chorus, explosive chorus, emotional bridge, dance break, triumphant outro.

### Negative prompt（同样重要）

> Sad, dark, slow ballad, heavy rock, distorted vocals, aggressive rap, melancholic, lo-fi, pessimistic, minor key, heavy auto-tune, aggressive EDM.

### 时长决定一切

- 先定**目标时长**，再生成。2 分钟是最稳的（短、密、不拖）。
- Suno 出多个版本，**人工挑一个**：副歌要一耳朵记住，主歌不能平。
- 定稿后立刻转成 **mp3 单声道副本**用于切分和转写，保留原始立体声版用于成片。

```bash
# 转单声道，方便转写与切分
ffmpeg -y -i MAIN-song.mp3 -ac 1 -ar 44100 MAIN-mono.wav
```

## 二、为什么必须先切分（核心教训）

**AI 无法一次性识别"整首歌里某一段"的曲子和歌词。** 把整曲丢给它对口型，它会：

- 把副歌的嘴型对到主歌上
- 在间奏里继续做唱歌动作
- 句与句之间抢拍或拖拍
- 完全对不上真实音节

正确做法：**先把歌按连贯段落切成 ≤10s 的音频，每段单独配逐句歌词，再把这一段喂给模型。** 每段独立成立，模型才认得出"这几秒唱的是这几句"。

## 三、切分规则

### 切点选择（按优先级）

1. **优先在乐句之间的换气/停顿处切**，不要切在字中间
2. 段长 **6–10s**，太短模型没上下文，太长又会漂
3. 一个段落 = 一个完整乐句或两个短句，**不要把两句不同情绪的拼在一段**
4. 副歌单独成段，不要和主歌混切
5. 间奏、dance break 单独标出来（这几段不需要对口型）

### 命名规范

```
08_subtitles/
├── clip-00-08-to-00-15/     seg-01_00m08s-00m15s.mp3 + lyrics.md
├── clip-00-44-to-00-55/
├── clip-01-33-to-01-42/
└── clip-01-47-wakeup/
```

每段目录里放：`音频.mp3` + `歌词.md`（逐句 + 时间码）+ `原曲片段.wav`。

### 用脚本切

```bash
# 按显式时间段切（推荐，切点由人定）
python scripts/split_song.py --audio 01_music/MAIN-song.mp3 \
  --outdir 08_subtitles --segments "0:08-0:15,0:44-0:55,1:33-1:42,1:47-1:59"

# 或按静音自动切（先跑，人工再微调）
python scripts/split_song.py --audio 01_music/MAIN-song.mp3 \
  --outdir 08_subtitles --auto --max 10
```

脚本会：切出 mp3 + wav、生成 `segment-lyrics.md` 模板（每段留空待填逐句歌词）。

## 四、时间码校准（不要相信分镜手写时间）

分镜脚本里手写的"副歌 1:00 / 梦醒 2:12"极可能是**估算值**，和真实音频能差 20 秒。正确流程：

1. 用 `AudioTranscribe` 对**整曲**转写，拿到真实起唱点和句间停顿
2. 对**每个切段**再单独转写一次（3s 以内更准），确认句子归属
3. 用真实转写的时间覆盖分镜里的估算时间
4. 分镜表、字幕、切段**三处时间必须同源**

```bash
# 抽帧核对画面与时间码
ffmpeg -y -ss 124 -i 05_final/成片.mp4 -frames:v 1 -q:v 3 t124.jpg
```

## 五、字幕（SRT / ASS / LRC 三格式同源）

先写一份 **SRT 作为唯一真相源**，再用脚本派生 ASS 和 LRC，保证三份时间轴完全一致。

```bash
python scripts/srt_to_ass_lrc.py 08_subtitles/成片.srt \
  --ass 08_subtitles/成片.ass --lrc 08_subtitles/成片.lrc \
  --title "Sweet Wish" --artist "WISHY"
```

### 字幕样式（参考项目定稿）

- 中文：白色（ivory），Microsoft YaHei，58px
- 英文：浅粉白（blush white），Arial，40px
- 描边：豆沙粉，2–3px；阴影：深梅色，低透明度
- 淡入淡出 150ms
- 中文在上、英文在下，居中对齐，底部留 70px

### 歌词对齐的两个坑

- 一句歌词跨两个切段时，字幕按**演唱起点**归属，不要按切段边界硬切
- 间奏、dance break 不留字幕空档，直接跳过，不要插入"……"

## 六、交付物清单

- [ ] 主曲 mp3（立体声，成片用）+ 单声道 wav（切分/转写用）
- [ ] 每个 ≤10s 切段：mp3 + wav + 逐句歌词
- [ ] `segment-lyrics.md` 总表（段落/时间码/歌词/是否对口型）
- [ ] SRT / ASS / LRC 三份字幕
- [ ] 真实转写时间覆盖后的分镜表
