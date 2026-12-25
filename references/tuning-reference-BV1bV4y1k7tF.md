# 调音参考：BV1bV4y1k7tF《电棍：向♿奔去 (完整修复版)》

> 以下统计和调参仅针对旧样本。指定歌曲以本曲实际旋律、节奏和停顿为准，精调见 [逐字对齐](reference-and-syllable-alignment.md) 和 [锁音高](melody-transcription-and-pitch-lock.md)。重配乐器与成片检查见 [节奏与交付](rhythm-and-delivery.md)。


抓取/分析：2026-12-21。参考视频：`BV1bV4y1k7tF`（Stalyer，260.4s，178 万播放，标签 人力VOCALOID / 鬼畜 / 原作 @_Karasu_，简介称“视频和伴奏做了很久”）。音频 130k m4a；用 rea-video UVR MDX-Net 分轨（`work/otto/ref_tune/stems/vocals.wav`）后分析。

## 1. 它为什么“有调音感”

| 指标 | 参考 BV1bV4y1k7tF | 我们此前的样本（慌啥子嘛） | 差距/结论 |
|---|---:|---:|---|
| 时长 | 260.3s（全曲） | 40.6s | 参考是完整编曲 |
| 人声 F0 中位 | **185.8 Hz**（前 60s 171.4） | 250.9 Hz | 参考是**自然男声区**（仅比电棍原声 163Hz 高约 +2.3 半音），我们整体 chipmunk 抬太高 |
| F0 p10–p90 | 131.4–312.5 Hz（15.0 st） | 150.0–375.9 Hz（15.9 st） | 音域跨度接近，但参考峰值高音来自旋律本身，不是整段变调 |
| 音符/秒 | **3.65/s**（前 60s 3.23） | 4.28/s | 参考更舒展 |
| 中位音符时值 | **186 ms**（前 60s 同为 186） | 93 ms | 我们切片太短、像机关枪念字；参考每个音有 0.18s 左右的持续，旋律才听得出来 |
| 级进≤2半音 | **61.3%**（前 60s 66.8%） | 54.9% | 参考以级进为主，旋律线条顺 |
| 大跳≥5半音 | **17.5%** | 32.4% | 我们跳进太多，听感破碎 |
| 同音连续 | **7.3%** | 2.9%（plan 中 28.9%） | 参考重复音适中；我们的 plan 大量同音堆叠（猪逼吧=4 个同音），旋律平 |
| 100ms 音高调制 std | 0.111 st（前 60s 0.105） | 0.167 st | 参考有稳定颤音/滑音但不过冲 |
| 逐帧 Δ>0.5 半音比例 | **8.3%**（前 60s 7.6%） | 14.0% | 我们音与音之间是“阶跃”，参考是**连续滑过去**（portamento） |
| 声谱包络质心 | 2021.8 Hz | 1740.9 Hz | 参考音色更亮、靠前（formant 保持/轻微上移） |
| 频谱/音程 top | −2:+154、+2:+144、−1:+112、+1:+102、+3:+75、0:+69 | +1:40、−1:38、−3:9、+3:7… | 参考有大量 ±1/±2/±3 的级进运动；我们级进也少且集中 |

**结论：调音感 ≠ 把声音整体调高。** 参考的关键是：
1. **自然男声区**（F0 中位约 170–200Hz，仅比电棍原声高 0~+3 半音；高音峰值 300Hz 左右靠旋律上行获得，不是整首升调）；
2. **旋律线条连续**：每音 150–250ms、3–4 音/秒、级进 60%+、大跳 <20%，音与音之间有滑音/颤音；
3. **保持/略提亮音色**（formant-preserving，包络约 2kHz），不是重采样变调；
4. 人声与原曲伴奏同调、混音贴合。

我们此前的 `慌啥子嘛` 样片错在：用 `--method resample` 把整段抬到 F0 中位 251Hz、`猪逼吧` 等句 4 个同音、连续排字导致 93ms/音、音高阶跃 14%+，听感是“变声念词”，不是“调音唱歌”。

## 2. 修正后的默认调音配方（v3）

- **音域**：目标 F0 中位落在 **170–230Hz**（男声区）或按原唱/原旋律的自然音域；相对源切片 F0 升 **+0~+5 半音**为主，最高音到 300–350Hz 即可；不要把整段抬到 250Hz+。原本高八度的旋律用八度折叠（−12）或旋律改写落在该带内；`resample` 只用于特殊效果/高音撕裂。
- **音色**：默认 `rubberband formant=preserved`（或 `formant=shifted` 仅小幅 +2~4st 增亮）；包络质心目标约 1800–2200Hz。
- **时值**：每字/音 **150–250ms**（慢歌可更长），密度 3–3.8 音/秒；**不要为了塞进句子把每个字压到 90ms**；按原曲音符时值走，源字不够长时用橡胶带拉伸（≤1.8×）并保持元音，不要截短成断字。
- **旋律**：级进 60–70%，大跳 15–20%，同音连续 <10%（不要连续 3–4 个同音）；保留原曲的经过音/半音（如 D#-D-C），但避免整句只有 2 个音高。
- **旧版切片连唱方案**：`tune --legato --porta-ms 45 --crossfade-ms 10 --auto-vibrato 0.18`：
  - 相邻音（间隔 ≤180ms）自动从前一个目标音高滑到当前音高（portamento scoop，约 45ms）；
  - 相邻切片 10ms 等功率交叉淡化，消除字间静音；
  - ≥0.30s 的长音自动加 0.18 半音颤音；句尾 `fall_st` −0.8~−1.8；
  - 切片电平 RMS 对齐（`--match-rms`），并在混音里铺 2–5% 的呼吸/房间底噪。
- **混音融合（与 BGM）**：
  - 用原视频 `rea-video stems` 的 `music.wav` + `effects.wav`（原环境声/音效）做 bed（`mix --bed ...`），仅用于保留原配乐的任务；
  - `--vocal-reverb 0.10–0.16`（合成房间混响，让干声进入原片空间）；
  - `--duck-db 4–8`、`--bgm-carve-db 2–4`、`--glue` 总线压缩；目标 −8~−7.5 LUFS、TP ≤0；人声比 bed +2~+4dB；
  - 句间保留适当空隙（0.2–0.5s）让伴奏呼吸，不要用鬼叫/字塞满。

## 3. 复现/验证脚本

```bash
# 1) 从原唱人声分离轨逐字提取旋律（自动句切分 + 能量谷切字 + pyin）
python skills/otto-yinmad/scripts/otto_mad.py align-lyrics \
  --vocals work/otto/ref_tune/stems/vocals.wav --lyrics-file lyrics.txt \
  --out work/otto/ref_tune/melody.json

# 2) 按上面配方调音（自然音域 + 连续滑音/交叉淡化/自动颤音）
python skills/otto-yinmad/scripts/otto_mad.py tune --plan plan.json --corpus corpus/syllables.json \
  --out tune/ --jobs 8 --method rubberband --formant preserved \
  --max-tempo 1.8 --min-tempo 0.55 --legato --porta-ms 45 --crossfade-ms 10 --auto-vibrato 0.18

# 3) 原声 bed 混音 + 空间融合
python skills/otto-yinmad/scripts/otto_mad.py mix --vocal tune/vocal.wav \
  --bgm stems/music.wav --bed stems/effects.wav \
  --vocal-vs-music-db 3 --vocal-reverb 0.12 --duck-db 6 --bgm-carve-db 3 --glue \
  --drive 1.15 --lufs -8.0 --out final.wav
```

> 参考的完整 260s 里还有和声/叠唱/过门等编曲；先用上述参数把单轨主旋律做对，再叠加和声。
> 数据存于 `work/otto/ref_tune/`（音频、分轨、分析脚本）。
