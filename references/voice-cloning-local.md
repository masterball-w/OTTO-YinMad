# 本地语音克隆与 AI 音频调音（D:\program\videomake）

整句生成新词，试听确认发音后再对齐。需要保留原声梗时，把对应片段作为单独的替换素材。以下是特定机器的实测记录，运行前检查本机路径、解释器、显存和模型文件。

## 1. 本地可用模型（`D:\program\videomake`）

| 模型 | 位置 | 环境 | 状态 |
|---|---|---|---|
| **IndexTTS-2.5** | `tts_eval/models/indextts25`（gpt.pth 3.3G / s2mel.pth 415M / codec.pth 607M / qwen0.6bemo4） | `tts_eval/venv_index/Scripts/python.exe`（Python 3.11.12, torch 2.8.0+cu128, CUDA 可用） | **已实测可跑**（2026-12-21） |
| Qwen3-TTS Base | `tts_eval/models/hf/hub/models--Qwen--Qwen3-TTS-12Hz-*-Base` | `tts_eval/venv/Scripts/python.exe`（torch 2.12+cu130, qwen_tts 可用） | 未实测克隆（worker 已写） |
| Fun-CosyVoice3-0.5B-2512 | `shared/CosyVoice/pretrained_models/FunAudioLLM/Fun-CosyVoice3-0.5B-2512` + `shared/CosyVoice` 仓库 | 代码/模型在，但现有 venv 未安装 `cosyvoice` 模块；需按 README 配 conda 环境 | 备选 |
| 参考音频/样本 | `shared/ref.wav`（3.24s，未知音色）、多项目 voice refs | — | 核实音色后再选用，已测语录见下文 |

GPU：RTX 5060 Ti 16GB（测试时 ComfyUI 未占用，空闲 14.5GB）。

## 2. 实测（IndexTTS-2.5，零样本克隆）

- 参考音频：`work/otto/voice_refs/otto_ref_p27.wav`（`BV1DV411q72V_p27` 4.07s，内容“你是职业选手吗？我觉得我是。”，中位 F0 203Hz）。
- 生成文本：“我觉得我是有手就行，队友呢救一下呀。”
- 输出：`work/otto/voice_refs/otto_clone_test1.wav`（3.23s，F0 中位 220.1Hz，p10/p90 115/500Hz）。
- ASR 校验：`我觉得我是有手就行。队友呢就一下呀。`（清晰；救→就 一个同音误差）→ 克隆音色可用、可做 B 线。
- 耗时：首次冷加载约 4 分 40 秒，OS 缓存热后 `clone_voice.py` 端到端单句约 **26 秒**（模型加载+推理），单句推理 1.8s；批量生成可节省重复加载时间，局部返工只重做异常句。
- 端到端脚本已复测：`clone_voice.py --text "队友呢救一下呀。"` → 25.9s，raw 与清理后 wav 的 ASR 都是「队友呢救一下呀。」；清理步骤曾因 `afade=t=out:st=0` 把整段静音，已修复（`work/otto/cloned/test_worker2/line1.wav`）。
- 参考文本：IndexTTS-2.5 的 `infer(spk_audio_prompt=...)` 不需要 ref_text；Qwen3-TTS 克隆需要 `--ref-text`。

## 3. 脚本

### 3.1 `clone_voice.py`（主入口，命令从 rea-video 仓库根目录运行）

```bash
# 1) 准备参考音频：3–10s 干净电棍说话（最好选与目标情绪一致的片段）
ffmpeg -i work/otto/audio/BV1DV411q72V_p27.m4a -ac 1 -ar 44100 work/otto/voice_refs/otto_ref_p27.wav
# 想要愤怒/鬼叫情绪：从 p24 队友呢/鬼叫合集截 3–6s，或用 emo_audio 引一段情绪参考

# 2) 写歌词 JSON
cat > work/otto/lyrics.json <<'EOF'
[{"id":"l01","text":"我觉得我是有手就行，队友呢救一下呀。"},
 {"id":"l02","text":"你白银觉得是我的锅，那就是我的锅。"}]
EOF

# 3) 批量克隆（IndexTTS-2.5，一次加载跑完所有行；产物含 manifest.json）
python skills/otto-yinmad/scripts/clone_voice.py --backend indextts \
  --ref work/otto/voice_refs/otto_ref_p27.wav \
  --lines work/otto/lyrics.json --out-dir work/otto/cloned/raw
# 可选：--backend qwen --ref-text "参考音频说的原文"
# 可选：jobs 里加 emo_text / emo_audio / emo_alpha（IndexTTS 情感控制）
```

输出包括 `<out-dir>/raw/`、清理后的 `<out-dir>/<id>.wav` 与 `manifest.json`。清理目标为单声道 44.1 kHz，尝试按 −19 LUFS 处理。用唯一的行 ID 和新的输出目录，核对请求、manifest 和真实文件一一对应，确认非静音、无截字。多个候选使用不同 ID。生成日志和识别都不能替代试听。

### 精细调音

对最终选定的清理或编辑后波形标定源区间。若拼接其他来源或去掉内部噪声，记录编辑后坐标。见 [源与目标对齐](reference-and-syllable-alignment.md)、[带源区间的锁音命令](melody-transcription-and-pitch-lock.md)。分段 TTS 与歌词的停顿可能不同，休止取自目标计划。

### 3.2 `clone_corpus.py`（快速切片草稿）

```bash
python skills/otto-yinmad/scripts/clone_corpus.py \
  --manifest work/otto/cloned/raw/manifest.json --out work/otto/cloned/corpus
# -> corpus/clips/<lineid>_sK.wav + corpus/syllables.json（与 prep-corpus 同格式，可直接给 tune）
```

- 每行按字符/音节能量谷点切分；整句 pyin 测 `src_midi`。
- **按句生成、按字调音**：不要把单字丢给 TTS（不自然）；整句 TTS 富有语调，切片后 tune 再把每个字拉到旋律音高。

### 3.3 旧版切片试调与混音示例

```bash
# 1) 歌词/旋律 plan（自然男声区，参考 tuning-reference-BV1bV4y1k7tF.md）
#    每个 note 的 clip 填 "<lineid>_sK"（从 syllables.json 查）
python skills/otto-yinmad/scripts/otto_mad.py tune --plan plan.json \
  --corpus work/otto/cloned/corpus/syllables.json --out tune/ \
  --method rubberband --formant preserved --legato --porta-ms 45 --auto-vibrato 0.18
# 2) 保留原配乐的场景。重编曲则用新伴奏，单独检查音效轨串音
python skills/otto-yinmad/scripts/otto_mad.py mix --vocal tune/vocal.wav \
  --bgm <原片 stems/music.wav> --bed <原片 stems/effects.wav> \
  --vocal-vs-music-db 3 --vocal-reverb 0.12 --duck-db 6 --bgm-carve-db 3 --glue \
  --drive 1.15 --lufs -8.0 --out final.wav
```

## 4. 参考音频与数据建议

- **参考音频审计红线（必查！）**：
  - 3–10s、**严格单人**、无 BGM、干声、吐字饱满清楚、与目标语气接近。选定前必须实听并检查静音底噪（建议 `p5 < -45 dB`）与是否混入他人声音或背景乐。
  - **已踩坑反面教材**：早期 `otto_ref_p27.wav`（`BV1DV411q72V_p27`，4.07s 《敬行》采访切片）前 2.0s 为**女采访者**（「你是职业选手吗？」，F0≈217Hz、底噪 −33.8 dB），后 2.0s 才是电棍（142Hz）。直接拿它克隆会把女声和房间底噪一起克隆进去，导致人声偏高、不像本人且发虚有噪感。**切勿再用它作电棍参考。**
  - 原素材含 BGM 或伴奏时，必须先用 `rea-video stems -o <out> <video>` 分离出干净 `vocals.wav`，再截取最饱满的片段并过 `highpass=f=75,afftdn=nr=10:nf=-48:tn=1` + 峰值归一（0.90）。
  - **三声部已实测优选干净参考（2026-12）**：
    - 电棍（自然口播/抒情段）：`assets/meme_clips/otto/脑门纹急下巴纹乐.wav` `[3.70, 9.90]`（6.20s，底噪 −67.0 dB，F0 中位 165–167 Hz，东北男声纯干声；**注意**：发声偏慵懒，`SF-H1 ≈ −26.4 dB`，燃曲/快歌直接用易听出“肾虚/无力感”）
    - 电棍（**燃曲/中气十足首选**）：`assets/meme_clips/otto/你在装什么我就不明白了.wav` `[1.05, 5.45]`（4.40s，零 BGM，`SF-H1 ≈ −13.6 dB`、`H1-Mid ≈ +9.2 dB`、`medF0 ≈ 220 Hz`，发声张力贴近原曲高能量唱腔）；可选 `emo_audio`：`assets/meme_clips/otto/猪鼻吧这怎么这么菜啊.wav` `[0.35, 3.25]`（`SF-H1 ≈ −10.6 dB`、`crest ≈ 9.3 dB`）
    - 炫狗：`assets/meme_clips/xuandog/S6第一个王者.mp4` 经 `rea-video stems` 分离后取 `[0.20, 6.80]`（6.60s，吐字极其饱满清晰，优于 `我是狗_怎么肯定不是狗呀.wav`）
    - 山泥若：`assets/meme_clips/shanniruo/乌兹永远的神.wav` `[0.50, 7.50]`（7.00s，底噪 −57.3 dB，F0 中位 170–173 Hz）
- **参考音发声张力（反“肾虚感”）与音域匹配红线（必查！）**：
  - 选参考音频**不能只看响度和底噪/信噪比**，必须同时核查**歌手共振峰张力 `SF(2.2–3.8k) − H1`**（建议燃曲/强拍歌 `≥ −16 dB`）及发声态：实测慵懒慢聊参考（`−26.4 dB`）叠加慢速 `duration_factor = 1.35–1.50` 克隆出来的原始 TTS 进 WORLD 前就已经发虚无力（`−17.2 dB`，对比原唱 `−12.4 dB` 与 `BV1vK4y1p7F5` `−10.5 dB`）；燃曲/中快歌克隆推荐 **`duration_factor = 1.05–1.15`**（必要时配 `emo_audio` + `emo_alpha = 0.30–0.40`），把字头咬字和胸腔支撑先在源头拉满。
  - 同时核查 `harvest` 中位 F0：避免把高音尖叫干声硬压低 6+ st（WORLD HNR 会骤降并产生沙哑气声），尽量满足 `|ref_med_f0 − target_med_f0| ≤ 4 st`。
- **谐音/梗词显式注音重克隆**：当显示歌词与实际读音不同（如谐音梗、方言读法）或某字在 TTS 中容易吞音发虚时，直接用明确同音字加逗号停顿重克隆多条候选，同步更新 `notes.json` 对应 `char`（满足 `note['char'] == token`）并按需给弱字加 `gain_db`；俚语/梗词的双 ASR 误判率较高，最终选片须以**实听验证**为准。
- **自然整句克隆 + 语速控制 + 无抬噪清洗 + 双筛法则**：
  - **自然整句优于逗号分字**：不要用逗号逐字分隔（如「十，年，白，银」，会被听出一顿一顿）；直接给自然整句（感叹号往往比句号咬字更清晰），并通过 IndexTTS-2.5 的 `duration_factor` 整体放慢（主歌快句 `1.25–1.35`，副歌慢句 `1.42–1.50`；`clone_voice.py --duration-factor` 与 `clone_voice_indextts_worker.py` 已内置支持，也支持每条 job 独立 `ref`/`duration_factor`/`--skip-existing`）。
  - **禁用 `loudnorm` 清洗原始 TTS**：`loudnorm=I=-19:TP=-3:LRA=7` 会把静音段底噪抬到 −39~−40 dB（听感「噪/发虚」）。现 `clone_voice.py` 已改为 `highpass=75 + afftdn=nr=10:nf=-45:tn=1` → 裁死静音留 0.15s padding → 按**活跃语音帧 RMS 归一到 −18 dBFS**（峰值 ≤ 0.90）+ 8ms 淡入淡出。
  - **双筛法则（先源后调）**：每句批量出 3 个以上 seed，**先查未调音 raw TTS 的 Paraformer 清晰度**（目标 ≥80%–100%），再查调后指标（`ref_follow`、HNR、频谱重心、双引擎 ASR）并实听短 MP3。不要只看调后 ASR 排名——高音/长拖音下 ASR 会固有衰减，可能误杀最清晰的原声 take。
- **合规**：克隆音只用于二创/恶搞/AI 翻唱，默认在外部简介文案或交付说明中标注 AI 合成与二创属性，**不要将 AI 标识、水印或声明卡直接画进视频画面**（除非用户明确要求）；不生成电棍未说过的观点/辱骂/新闻去传播，不冒充本人。
- **技能边界**：A 线仍是音MAD/人力VOCALOID 的主流与“电棍味”来源（原切片口气/鬼叫）；B 线解决任意新词/长句/缺字；两者可混用（关键句用原声切片，新词用克隆，统一目标调性与时间轴）。


## 5. 旧版自由编排的实验记录（不用于复现指定原唱节奏）

以下旧样片的改词和时值建议只适用于可自由创作的草稿。已有定稿歌词的任务保留原词，按原唱旋律和气口处理。

- **clone_corpus 已修**：TTS 整句常带 0.3–0.8s 内部停顿/低噪；先保留 80ms 开头/40ms 结尾、把 ≥0.18s 的低能量停顿压到 ~60ms，再能量谷切字（`clone_corpus.py` 已内置）。否则静音会被并进字切片，调音后缺字/拖糊。
- **节奏不要按原唱窗口拉长每个字**：把 7–10 字硬拉到 3s 窗口（每字 0.4–0.6s，tempo 0.55 拉伸 1.8×）会明显吃字。实测把每字保持 **0.18–0.30s**（句尾 0.35–0.55s 可带颤音），整句 1.5–2.5s，剩余窗口留休止/给 BGM + 短鬼叫 adlib，ASR 与自然度明显更好。`work/otto/v3/build_plan_nat.py` 是按语料时长生成自然节奏的参考脚本。
- **自然音域 + 少拉伸后 `--method resample` 更清晰**：v3 样本 F0 中位 212Hz（自然男声区）时逐字句 ASR 基本可读（“这波全都是我的锅 / 队友呢队友呢救一下呀 / 这波真不怪我 / 这把真的不是我不行 / 那就是我的锅 / 猪逼吧这怎么这么菜”）；`rubberband` 适合少数 hook 句，可整轨/逐句择优拼接。若选 `resample`，仍把 F0 压在 170–230Hz，不要回到 250Hz+ 的“变声念词”。
- **选更易咬字的词**：如“白银觉得是我的锅”被唱成“白音杰都是我的歌”，改成“这波全都是我的锅”后清晰；AI 克隆可按句多 seed 生成再 ASR 筛候选。
