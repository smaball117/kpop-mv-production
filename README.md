# kpop-mv-production

从主题到成片：一支 2 分钟 K-pop 女团 MV 的全流程 AI 制作 Skill。

覆盖 10 个环节：主题与小故事 → 人物/场景资产 → 歌曲生成 → **歌曲按段切分（≤10s）** → 即梦画布上传 → 分镜视频生成 → 剪映剪辑 → 标题字 → 16:9 / 3:4 封面 → 小红书宣发文案。

> 经验来自一次完整项目：《Sweet Wish》161s，29 个镜头，全 AI 生成。

## 核心认知

**AI 擅长生成，不擅长判断。**

审美搭配、截图选帧、口型对轨这三类判断，AI 会稳定地给出"看起来对、实际不能用"的结果，必须由人把关。

## 四个必须写进流程的坑

| 问题 | 根因 | 解法 |
|---|---|---|
| 人物/场景资产反复、搭配不合理 | AI 识别不出"错在哪" | 人物锚点图 + LOOK 编号制 + 配色铁律（70–80/15–25/≤5%）+ 人工逐张验收 |
| 口型对不上 | AI 无法一次识别整首歌某一段的曲子和歌词 | 先把歌按连贯段落切成 **≤10s 音频 + 逐句歌词**，单独喂给模型 |
| 截图清晰度不够 | 让 AI 自己截图选图，选的是糊帧/崩坏帧 | **人工截到满意帧** → AI 只做升分辨率 / 高清重绘 |
| 剪辑对不齐 | AI 难识别口型与节拍的对应 | 工程一律**剪映人工剪**，AI 只交素材、清单、时间码 |

## 目录结构

```
kpop-mv-production/
├── SKILL.md                            十环节流程 + 五条坑 + 目录约定
├── references/
│   ├── stage-1-story-assets.md         主题、三幕线、人物锚点、造型、配色、验收清单
│   ├── stage-2-music-split.md          Suno 提示词、≤10s 切分、ffmpeg、转写校准、字幕三格式
│   ├── stage-3-jimeng.md               即梦画布、素材上传、分镜提示词、m2v/i2v、积分控制
│   ├── stage-4-edit-cover.md           剪映对轨、截图升分辨率、标题字、16:9 与 3:4 封面
│   └── stage-5-xhs-copy.md             小红书宣发公式、真实样本、观众视角审查
├── scripts/
│   ├── split_song.py                   按段落切 ≤10s 音频 + 生成逐句歌词模板
│   └── srt_to_ass_lrc.py               SRT → ASS / LRC 三格式同源
└── assets/
    ├── storyboard-template.md          分镜脚本模板
    └── shot-list-template.md           镜头清单模板
```

## 安装

把整个目录放进 WorkBuddy 的用户技能目录：

```bash
git clone https://github.com/smaball117/kpop-mv-production.git \
  ~/.workbuddy/skills/kpop-mv-production
```

Windows 下为 `C:\Users\<你>\.workbuddy\skills\kpop-mv-production\`。

开新会话即可触发。也可以直接说：

> 用 kpop-mv-production 做一支 XX 主题的 MV。

## 脚本用法

### 按段落切歌（口型成败的关键）

```bash
# 人工指定切点（推荐，切点落在换气/停顿处）
python scripts/split_song.py --audio song.mp3 --outdir 08_subtitles \
  --segments "0:08-0:15,0:44-0:55,1:33-1:42"

# 按静音自动切（密集舞曲常找不到静音，会硬切并给出警告）
python scripts/split_song.py --audio song.mp3 --outdir 08_subtitles --auto --max 10
```

输出每段的 `mp3` + `wav`，并生成 `segment-lyrics.md` 逐句歌词模板。

### 字幕三格式同源

以 SRT 为唯一真相源，派生 ASS 与 LRC：

```bash
python scripts/srt_to_ass_lrc.py song.srt --ass song.ass --lrc song.lrc \
  --title "Sweet Wish" --artist "WISHY"
```

## 依赖

- `ffmpeg` / `ffprobe`（切歌、抽帧、转码）
- Python 3.8+
- 即梦 CLI（画布与视频生成），命令细节见技能 `dreamina-canvas-cli`

## License

MIT
