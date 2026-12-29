# OTTO-YinMad

**电棍（otto）音 MAD、鬼畜调音、人力 VOCALOID 与小风儿式配音二创工具箱。**

动物园梗词典、原声切片库、自然连唱克隆、逐字定谱与 WORLD 锁音高、用「嘟嘟嘟」等原声拟合整轨乐器、跟脸与磨砂滚动字幕 MV、成片验收——做电棍系二创需要的一整条流水线都在这里。通用曲目的音 MAD 请见姊妹仓库 [yinmad-studio](https://github.com/masterball-w/yinmad-studio)。

---

## 范例作品

### ♿十年白银无人晓，徒留欧西嚎♿【电棍 / 炫狗 / 山泥若】

[▶ 在哔哩哔哩观看](https://www.bilibili.com/video/BV1qyStzSEg8/?share_source=copy_web&vd_source=93c8e20831026e0f7e923a13def9e43b)

以泽国同学《八千里路明月照》为旋律骨架的 30 句三人改词翻唱：电棍（主歌 + 第一遍副歌）、炫狗、山泥若分声部接力，末尾三人合唱与电棍收尾。梗词按人物归属逐条查证，原声点缀落在指定字上（「哇袄」鬼叫、欧西给原声卡点、「龙哥就是龙」背景、炫狗「啊哈」高音鬼叫、山泥若「主播不犯法…当庄要被警察抓」配警笛、尾声「欧西给」收音机滤波长混响淡出），底部逐字高亮歌词与角色表情头贴贯穿全片。

这一个例子几乎用到了本技能的全部能力：**梗词典填词 → 原声切片 → 逐字对齐定谱 → WORLD 锁音高 → 多声部混音 → 画面与字幕验收**。

---

## 有什么特别之处

- **123 条动物园梗词典 + 83 条原声切片**：`meme_dict.json` 按电棍 / 山泥若 / 炫狗归属收录词条、出处、敏感度与填词提示；`assets/meme_clips/` 按内容命名的 `.mp4` + `.wav` 切片，`index.json` 记来源 BVID 与源内起止。`meme_dict.py` 查词/校验，`lyric_fill.py` 出字数与押韵工作单并审稿。
- **7 大人声乐器预设**：`assets/instrument_presets.json` 收录实测预设 `otto_dudu`（标志性「嘟嘟嘟」伪唢呐主奏）、`otto_wao`、`otto_bass`、`otto_daoli`、`otto_oxg`、`xuandog_aha`、`shanniruo_bin`；`vocal_instrument.py` 可把人声采样变成 lead / stab / pluck / arp / chord / bass，旧 `dudu_lead.py` 作为兼容封装保留。
- **自然连唱，不再「一顿一顿」**：整句 TTS 连读（禁逗号分字）+ `duration_factor` 控速 + `afftdn` 去噪（禁 `loudnorm` 抬底噪）；参考音严格筛查单人无 BGM、发声张力与音域匹配。
- **`fa_slice.py` 强制对齐**：FunASR `fa-zh` 逐字对齐 + 辅音能量谷保护 + 去起音死静音；`post` 轻量 HPF / 去嘶声。
- **`--tune-preset crisp / natural`**：一键启用 `--no-preserve-consonant --smart-long-hold --link-legato --glide-ms 24 --pcenter-align 40 --ref-follow-strength 0.96 --pitch-quantize 0.25 --presence-db 2.6 --vocal-drive 0.22 --level-strength 0.35 --fade-in-ms 3.0 --voiced-ap-scale 0.78`，全音节歌唱化辅音压缩 + 元音延音、字头激励、连续 F0 彩带与分频去气声；另有 `--formant-shift`、`--voiced-ap-scale` 等细调旋钮。
- **coding-video 引擎集成**：整片画面（分镜、动效、艺术风格、素材生成、包装）不在本仓库硬写，而是接到 `D:\program\videomake` 的 coding-video 集合：`video-studio` 九阶段总控（含 Flow D 鬼畜）+ Remotion / OpenFilm / lemo-opuscar（99 风格）/ huashu-art-motion / video-shotcraft（124 镜头卡 + 卡点）/ cinematic / Manim / motion-prompt（264 具名效果）/ anatomy / ComfyUI；`scripts/coding_video.py doctor|engines|recommend|config` 负责一键诊断与路由，交接契约见 [references/coding-video-engines.md](references/coding-video-engines.md)。
- **可验收**：`check_melody.py`（调后纯净干声 vs 真实原唱人声 F0）、`check_sync.py`、三份离线单测，以及逐字时值表、ASR 清晰度与画面文字审计清单。

---

## 快速开始

环境：支持 `pyworld / numpy / scipy / librosa / soundfile` 的 Python、`ffmpeg / ffprobe`；对齐需 FunASR `fa-zh`，本地克隆需 IndexTTS-2.5 等。命令从本目录运行。

```bash
# 1) 查梗 / 填词 / 审稿
python scripts/meme_dict.py search 欧系给 --safe-only
python scripts/meme_dict.py get otto-ouxi-gei
python scripts/lyric_fill.py worksheet --brief "十年白银 无人晓" --people otto,xuandog,shanniruo \
  --slots "7,7,7,7" --out work_sheet.md
python scripts/lyric_fill.py audit --lyrics draft.txt --slots "7,7,7,7" --people otto --safe-only --strict

# 2) 连续语流逐字对齐与切片
python scripts/fa_slice.py align --wav line.wav --text "十年白银无人晓" --out fa.json
python scripts/fa_slice.py slice --wav line.wav --text "十年白银无人晓" --fa-json fa.json --out segs.json
python scripts/fa_slice.py post --in src.wav --out src_clean.wav

# 3) WORLD 锁音高（跟随真实原唱 F0）
python scripts/pitch_lock_tune.py \
  --src src_clean.wav --text "十年白银无人晓" \
  --segs-json segs.json --notes-json notes.json \
  --pitch-ref ref_line.wav --pitch-ref-offset 0.010 --require-pitch-ref \
  --tune-preset crisp --report articulation.json --out tuned.wav

# 4) 用「嘟嘟嘟」等原声拟合乐器 / 重编伴奏
python scripts/vocal_instrument.py --list-presets
python scripts/vocal_instrument.py --preset otto_dudu --mode lead --music music.wav --out-dir out

# 5) coding-video 引擎诊断与路由（整片画面走 D:/program/videomake 集合）
python scripts/coding_video.py doctor
python scripts/coding_video.py recommend "做一支鬼畜卡点 MV，素材循环 + 逐字歌词"
# → 再按 video-studio 九阶段 / Flow D 与 references/coding-video-engines.md 执行

# 6) 单测与成片检查
python -m unittest discover -s scripts -p "test_*.py"
python scripts/check_melody.py
python scripts/check_sync.py
```

`SKILL.md` 是给 AI agent 的完整入口（含硬红线、任务分流与验收表）；`references/` 收录词典、填词、语料、语音克隆、调音参数、节奏与交付、跟脸与字幕、coding-video 引擎集成等专题文档；`examples/` 留有 21 秒 Demo v2 的计划与 QA 记录。

---

## 目录

```
SKILL.md
assets/
  instrument_presets.json     # 7 大动物园人声乐器预设
  meme_clips/                 # 83 组 mp4+wav 切片，来源见 index.json，署名见 sources.json 和 additional_credits.json
references/                   # 梗词典、填词、对齐、调参、语料、克隆、画面规范
examples/                     # Demo v2 计划与 QA 样例
scripts/
  meme_dict.py / lyric_fill.py / otto_mad.py
  fa_slice.py / pitch_lock_tune.py / singing.py / legato.py / vocal_instrument.py / dudu_lead.py
  coding_video.py               # videomake coding-video 集合桥接：doctor / engines / recommend / config
  clone_voice.py / clone_corpus.py / clone_voice_*_worker.py
  extract_melody.py / bighead_track.py / comfy_gen.py / meme_video.py / lyrics_mv.py
  check_melody.py / check_sync.py / test_*.py
```

## 硬红线

1. **原曲作唱腔，禁作背景铺底**：必须按真实原唱逐字/逐拍对齐并传 `--pitch-ref` 跟随 F0；禁平阶梯 MIDI 均分字长，禁把原唱人声当 ghost layer 混回干声或伴奏。
2. **画内禁 AI 标识与多余常驻文字**：AI / 二创说明写在外部简介或交付说明里，不在画面内画水印、角标、横幅、道具贴字或片尾免责卡；歌词与梗词不硬贴进场景道具。
3. **梗按人物归属**：不把 A 的梗写给 B；用户提到的形象特征只是制作提示，不是歌词素材；敏感词按主题与 `sensitivity` 处理。
4. **未经授权不上传发布**；使用合成声音与真人形象二创时清楚说明，不冒充本人。

---

仅供二创与调音技术研究；原曲、原声切片与人物素材版权归原作者及相关权利人所有。
