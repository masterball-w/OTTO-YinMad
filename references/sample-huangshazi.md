# 样片：赵本山《慌啥子嘛》→ 吉吉国音MAD 改编（2026-12-21，**已过时/反面教材**）

> 2026-12-21 晚用户反馈：此版“没有调音感/没有音调变化”，根因是用 `--method resample` 整体抬到 F0 中位 251Hz、逐字 93ms 断字、同音堆叠，把“调音唱歌”做成了“变声念词”。新配方见 `tuning-reference-BV1bV4y1k7tF.md`（自然男声区 170–230Hz + 186ms 音符 + legato）。以下保留作反面教材与流程参考。

产物在 `work/otto/huangshazi/`：
- 成片：`huangshazi_otto_sample.mp4`（39.6s / 1280×720 / 30fps，原 MV 画面 + 电棍大头贴纸 + 吉吉国 TV 包装 + 歌词）
- 音频：`huangshazi_otto_sample.wav`（−7.9 LUFS / TP 0.0 dBFS）
- plan：`plan2b.json`；timeline：`tune2b/timeline.json`；QA：`qa_sample.json`；联系表：`contact.jpg`

## 原曲与段落

- 原曲：赵本山《慌啥子嘛》（网剧《走马上任》推广曲，2026-11 发行），BPM 129.2、B 大调/G# 小调（chroma 估计 D#m/B 最高）。
- 伴奏：`BV1ELsp6ZEDp`（官方伴奏）截取 57.40–96.90s；参考原唱/人声：`BV14XWe6MELq`（官方 MV）分离出的 vocals 做逐字旋律提取。
- 选取段落：预副歌 2 句 + 完整副歌 8 句（原唱 57.70–94.52s，39.6s 样片）。

## 逐句改编（字数与旋律逐音对齐）

| 原句 | 新词（吉吉国语料） | 音符数 |
|---|---|---:|
| 人生路还远 | 我觉得我是 | 5 |
| 你不必事事都完美 | 你白银觉得是我锅 | 8 |
| 慌啥子嘛 慢慢来 | 猪逼吧 这么菜呀 | 7 |
| 太阳下山有月亮爬上来 | 队友呢队友呢救一下呀 | 10 |
| 云会走 花会开 | 猪逼吧 这怎么 | 6 |
| 好运终会为你而等待 | 队友呢队友呢救一下 | 9 |
| 慌啥子嘛 慢慢来 | 猪逼吧 这么菜呀 | 7 |
| 每个人都有自己的节拍 | 我觉得我是职业选手吗 | 10 |
| 得不到就放开 | 那就是我的锅 | 6 |
| 一切都是最好的安排 | 猪逼吧 这怎么这么菜 | 9 |

（“慌啥子嘛慢慢来” 的 7 个字缺干净的 otto 切片；从素材包找到的 慢/慌/啥 单字质量不稳，因此副歌 hook 改成吉吉国词，旋律仍是原曲 hook 的音符。素材里的 慢/慌/啥 已切好放在 `corpus/clips/hsz_*`，后续可补原词 hook。）

## 调音做法（与 v2 demo 的区别）

1. **逐字取原曲人声旋律**：`stems/vocals.wav` 按句 VAD 段（57.70–59.96…90.76–94.52）→ 按字数能量谷点切分 → 每字取 pyin 中位 F0 四舍五入到半音（`melody_syllables.json`）；再手动修正/折叠少量过高的音。
2. **经典音MAD 重采样移调（`tune --method resample`）**：`asetrate=SR*pr` + `atempo` 链；音高与共振峰一起上移（音色变亮、明显“调音感”），比 rubberband formant-preserved 在短切片大移调时清楚得多（pre1 同参数 ASR：resample 完美，rubberband preserved “我那歉”）。
3. **目标音域**：按源句 F0 就近 + 5~9 半音为主；本样片 plan F0 中位 **261.6Hz**（源 163Hz ≈ +8.2 半音），范围 48–68 MIDI，6.5% 音 >400Hz。超过 +10 半音或 >400Hz 的音明显吃字，所以把原曲特别高的 line 做了八度折叠（如 pre2 的 D#4/D4/C4 → D#3/D3/C3；c7 “那就是我的锅” 整体 −12）。
4. **连续排字**：每句在原始句时间窗内按源切片时长顺序排（每字 ×1.55，句尾 ×2.2，超出窗口整体缩放），避免把 0.15s 的说话切片硬拉成 0.6s 长音（会把字拉糊）。
5. **音源优先选高音/响的句子**：p24 队友呢（F0≈295Hz）和 p4 猪逼吧（F0≈340Hz）本身接近副歌高音区，只需 ±5 半音，清楚且调音感强；p1 的低音句（143Hz）要少用高音或折叠八度。
6. 表现力：`cents` ±8~20 音分（28.6% 音）、句尾 `fall_st` 下滑 + 长音 `vibrato_st`（13% 音）、句首 `scoop_st`；4 段鬼叫 adlib 放句间（short_2@6.46/10.16/17.75/32.95s，gain 0.14–0.2）+ 尾奏 `ottohzys_daoli` 4.5s@37.15s。
7. 混音：人声比伴奏 +3.5dB、侧链 duck 6dB、伴奏 2.5k 挖 3dB、`--drive 1.25`、−8.0 LUFS；24.8–31.8s 把伴奏压到 0.08（相当于 break，保住“我觉得我是职业选手吗 / 那就是我的锅”两句）；输出裁到 39.6s 并 0.7s 淡出。

## 实测

- plan：77 音、级进 0.605、大跳 0.171、同音 0.289、密度 1.94 音/秒（慢歌长音）、F0 中位 261.6Hz。
- 频谱包络质心 1740.9Hz（resample 移调，共振峰随音高上移；与 v2 的 formant-preserving 不同）。
- ASR（SenseVoice）：去伴奏 vocal CER **0.286**、成片 final CER **0.377**——传统高移调人力VOCALOID 的可懂度就是会比“自然音域 v2”低（参考真音MAD 的 ASR 也很难看），这是调音感的代价；人耳+字幕可懂。
- 若用户反馈“要更清楚”：把 `--method` 换回 `rubberband` + `--formant preserved` 并降低移调（音域贴近源句）即可，但会牺牲音MAD 调音感；两者可混合（副歌高、主歌低）。
- 仍未解决：没有电棍原声的干净 “慌啥子嘛 慢慢来” 7 字；慢/啥/慌 的单字切片来自素材包分离人声，单独听不稳；若要做全原词 hook，建议再找更清晰的 otto 素材或保留赵本山原唱 hook 做对唱。

复现：
```bash
# 旋律提取（需先跑 rea-video stems 分离原唱 vocals）
python work/otto/huangshazi/align_melody.py
# 建 plan（逐句对应新词 + 连续排字 + 折八度）
python work/otto/huangshazi/build_plan2.py
# 调音（经典 repitch）
python skills/otto-yinmad/scripts/otto_mad.py tune --plan work/otto/huangshazi/plan2b.json \
  --corpus work/otto/huangshazi/corpus/syllables.json --out work/otto/huangshazi/tune2b \
  --jobs 8 --method resample --max-tempo 2.0 --min-tempo 0.4
# 混音 + 视频（伴奏/背景截自 BV1ELsp6ZEDp / BV14XWe6MELq）
python skills/otto-yinmad/scripts/otto_mad.py mix --vocal work/otto/huangshazi/tune2b/vocal.wav \
  --bgm work/otto/huangshazi/bgm_sample_dip2.wav \
  --adlib "work/otto/demo_v2/screams/short_2.wav@6.46@0.18,work/otto/demo_v2/screams/short_4.wav@10.16@0.16,work/otto/demo_v2/screams/short_5.wav@17.75@0.16,work/otto/demo_v2/screams/short_4.wav@32.95@0.18,work/otto/ottohzys_daoli.ogg@37.15@0.42" \
  --vocal-vs-music-db 3.5 --duck-db 6.0 --bgm-carve-db 3.0 --drive 1.25 --lufs -8.0 \
  --out work/otto/huangshazi/final_e.wav
python skills/otto-yinmad/scripts/otto_mad.py video --timeline work/otto/huangshazi/tune2b/timeline.json \
  --audio work/otto/huangshazi/huangshazi_otto_sample.wav --out work/otto/huangshazi/huangshazi_otto_sample.mp4 \
  --title "慌啥子嘛 · 吉吉国音MAD样片" --style meme --seed 20261223 \
  --face-image work/otto/demo_v2/video_assets/faces/gy_0.jpg \
  --face-image work/otto/demo_v2/video_assets/faces/gy_1.jpg \
  --face-image work/otto/demo_v2/video_assets/faces/gy_2.jpg \
  --face-image work/otto/demo_v2/video_assets/faces/xf_058.jpg \
  --bg-dir work/otto/huangshazi/video_assets/bg_clean
```
