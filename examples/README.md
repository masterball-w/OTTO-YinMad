# Demo v2：21.1 秒 otto 音MAD（清晰歌词 + 跑调/拉长音/鬼叫 + 大头贴图 MV）

产物在 `work/otto/demo_v2/`：

- `plan.json` / `../examples/demo_plan_v2.json`：8 小节、128 BPM、**56 个音符**；歌词：`你白银觉得是我的锅 / 那就是我的锅 / 为什么你知道吗 / 你是职业选手吗 / 我觉得我是 / 这怎么这么菜呀 / 他都已经这样了 / 干就完了×2`；曲线：55% 音带微失谐 `cents`（±10~40 音分）、18% 带滑音/甩尾（`scoop_st`/`fall_st`）、16% 长音带颤音（`vibrato_st` 0.2–0.3 @5–6Hz）、1 个调外半音（`道` D#）+ `菜` 偏高 45 cents、4–6 个 16 分长音。
- `tune/vocal.wav` + `tune/timeline.json`：逐字两段半程 rubberband（formant=preserved）；按每条源句 F0 就近选目标音域（+1 半音整体偏置后，源句+0~+5 半音），`--max-tempo 2.0 --min-tempo 0.25`，RMS 对齐 0.115；bar4 的“是”借 `p1_l0_s5` 并 `src_trim=0.8` 去掉“我”的字头。
- `bgm.wav`：`bgm --fit-plan plan.json --break-bars 2`（逐小节自动配和弦 D,Ab,Am,F,Ab,Dm,Dm,C#，第 3 小节只留 pad，让“为什么你知道吗”露出来；逐句就近音域会让各小节调性不同，`--fit-plan` 按小节旋律音选覆盖率最高的大小三和弦，本次 69% 音符落在和弦内，固定 Am/F/C/G 仅 28%）。
- `screams/`：从 `BV1x2GDzTE19` 最大 RMS 窗口截的 8 段鬼叫，`short_2/3/4/5` 是 0.3–0.4s 短鬼叫；`work/otto/ottohzys_daoli.ogg` 是 `ottohzys` 生成的「说的道理」4.5s 鬼叫（尾奏）。
- `final.wav`：`--vocal-vs-music-db 5.0 --duck-db 9.0 --bgm-carve-db 4.0 --drive 1.15 --lufs -8.5`；4 段 adlib：`scream_1@0.05@0.35`（开场）、`short_2@4.32@0.28`（句间休止）、`short_4@9.90@0.26`、`ottohzys_daoli.ogg@15.95@0.48`（尾奏）。
- `qa.json`：**6/6 checks 通过**（plan F0 中位 174.6Hz、级进 0.727、大跳 0.127、时值 2.0×16 分、包络质心 1704Hz；−8.6 LUFS / TP 0.0 dBFS；人声/伴奏目标 +5dB、duck 9dB、carve 4dB）。
- **ASR 清晰度**（rea-video SenseVoice）：v2 final **CER 0.071**（v1 final 0.929），v2 vocal 0.107（v1 0.804）：
  - v2 final 识别：`你白天觉得是我的锅，那就是我的锅，为什么你知道吗？ / 你是职业选手吗？ / 我觉得我是这什么这么菜啊，他都已经知大了。 / 干就完了干就完了。`（只差同音/口音字）
  - v1 同段只识别出：`是么东来的？你咬子我的枪手。`
- `otto_mad_demo_v2.mp4`：1280×720 30fps，**`video --style meme`** 大头贴图剪辑（参考海绵宝宝小风儿）：自动切脸大头贴纸、随机背景（参考帧）、TV 包装（动物篇 自然大观走廊/CCTV 综合/竖排标题/动物世界）、大字贴纸、第 3 小节纯绿幕 + 黑色卡通身体 + 大头蹦跳、闪白/反色/切片 glitch/扫描线；`contact.jpg` 是 12 帧联系表。
- 素材：`video_assets/faces/*.jpg`（切脸源：`gy_0/1/2` 电棍真人帧、`xf_*` 参考帧）、`video_assets/bg/*.jpg`（36 张背景帧：参考动物世界/大脸二创/国玉动画与主播）；这些只在 `work/`，不进仓库。

## 复现（仓库根目录）

```bash
# 0) 语料：35P 音频已下载到 work/otto/audio（命名 BV1DV411q72V_pN.m4a + BV1x2GDzTE19.m4a）
python skills/otto-yinmad/scripts/otto_mad.py prep-corpus \
  --index skills/otto-yinmad/references/corpus_index.json --audio-dir work/otto/audio \
  --select "1:0,1:1,1:2,1:4,2:3,3:5,4:1,5:4,7:2,21:0,24:0,27:0,27:1" \
  --out work/otto/demo/corpus
# 1) 伴奏：--fit-plan 逐小节选最贴合旋律音的和弦（D,Ab,Am,F,Ab,Dm,Dm,C#）；bar 2 = 第 3 小节 breakdown
python skills/otto-yinmad/scripts/otto_mad.py bgm --bpm 128 --fit-plan work/otto/demo_v2/plan.json \
  --intro-beats 2 --tail 4.2 --break-bars 2 --out work/otto/demo_v2/bgm.wav
# 2) 调音
python skills/otto-yinmad/scripts/otto_mad.py tune --plan work/otto/demo_v2/plan.json \
  --corpus work/otto/demo/corpus/syllables.json --out work/otto/demo_v2/tune --jobs 8 \
  --max-tempo 2.0 --min-tempo 0.25
# 3) 混音（鬼叫文件见 work/otto/demo_v2/screams/short_*.wav）
python skills/otto-yinmad/scripts/otto_mad.py mix --vocal work/otto/demo_v2/tune/vocal.wav \
  --bgm work/otto/demo_v2/bgm.wav \
  --adlib "work/otto/demo_v2/screams/scream_1.wav@0.05@0.35,work/otto/demo_v2/screams/short_2.wav@4.32@0.28,work/otto/demo_v2/screams/short_4.wav@9.90@0.26,work/otto/ottohzys_daoli.ogg@15.95@0.48" \
  --vocal-vs-music-db 5.0 --duck-db 9.0 --bgm-carve-db 4.0 --drive 1.15 --lufs -8.5 \
  --out work/otto/demo_v2/final.wav
# 4) QA
python skills/otto-yinmad/scripts/otto_mad.py qa --audio work/otto/demo_v2/final.wav \
  --vocal work/otto/demo_v2/tune/vocal.wav --bgm work/otto/demo_v2/bgm.wav \
  --plan work/otto/demo_v2/plan.json --out work/otto/demo_v2/qa.json
# 5) 大头贴图 MV
python skills/otto-yinmad/scripts/otto_mad.py video \
  --timeline work/otto/demo_v2/tune/timeline.json --audio work/otto/demo_v2/final.wav \
  --out work/otto/demo_v2/otto_mad_demo_v2.mp4 --title "OTTO 电棍音MAD DEMO v2" \
  --style meme --seed 20261221 \
  --face-image work/otto/demo_v2/video_assets/faces/gy_0.jpg \
  --face-image work/otto/demo_v2/video_assets/faces/gy_1.jpg \
  --face-image work/otto/demo_v2/video_assets/faces/xf_058.jpg \
  --bg-dir work/otto/demo_v2/video_assets/bg
```

可选：用 `work/otto/demo_v2_build.py` 重建 `plan.json`（改歌词/音符的起点）。短鬼叫切片脚本可用 `screams.json` 的时间点重新任意截取。

依赖：ffmpeg（librubberband + libx264/aac）、Python 3.10+、numpy/scipy/librosa/soundfile/Pillow/opencv-python-headless；ASR 校验用 rea-video 的 SenseVoice（`pip install -e ".[asr]"`）。

> v1（`work/otto/demo/`，18.4s、89 字、干净歌词卡）只留作对比：字太碎太密、没有表现力，不推荐。
