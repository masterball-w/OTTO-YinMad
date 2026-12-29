---
name: otto-yinmad
description: 制作、修改和验收电棍（otto）音 MAD、鬼畜调音、人力 VOCALOID 与小风儿式配音二创。适用于从动物园梗词典（电棍/山泥若/炫狗）查梗与填词、原声切片或本地语音克隆、改词翻唱、逐字扒谱与 WORLD 锁音高、用人声采样重编伴奏、排查错拍和串字、静态跟脸、原 MV 字幕替换及成片检查。
---

# 电棍音 MAD 与配音二创

## 接手时先确定改动范围

- 根据用户给定的版本、歌词、参考和反馈决定保留项。续修时先找实际交付的音视频及其输入清单，核对所用干声、混音、画面、逐字表和导出命令。文件名中的版本号可能不同。保留旧交付，在新目录制作。
- 把反馈定位到制作环节。唱错字先查源声、字序与替换片段。拍感不对先比对原曲、干声、鼓和采样。跟脸闪烁先查贴图选择和轨迹身份。只改画面时复用已确认的音轨，只改伴奏时保留已确认的人声时间轴。同一成因要查全片，包括复唱和尾奏。
- 开始制作前用一张表统一时间。每个目标段记录段 ID、原参考及起止、源文件及区间、目标起止、移调、替换及字幕事件。用秒表示半开区间 `[start,end)`，从绝对时间换算采样点和帧。改变时间基准后重算依赖它的图、音轨和字幕。明确任务是整曲、片段还是配音。
- 与《急啥子嘛》终版同类的续作，优先保留原片叙事、镜头内静态跟脸、局部磨砂逐字歌词和清爽画面。具体声部、转调、贴图、插话、包装和时长按本次需求选择。
- 写词/填词先查`references/meme_dict.json`：梗按人物归属（电棍 / 山泥若 / 炫狗），不把 A 的梗写给 B；用户提到的形象/画面特征（如“尖头电棍”）只是识别与制作提示，不是歌词素材；粗口、涉赌、涉毒联想、真实姓名等先看 `sensitivity`。

## 硬性红线（制作与验收必守）

1. **原曲作唱腔，禁作背景铺底。** 按原曲或指定参考（含《说的道理》倒放《浮夸》等非常规曲调）设计曲调时，必须把原曲作为主唱唱腔与伴奏和声的真实旋律源：逐字/逐拍对齐真实参考人声，并强制传 `--pitch-ref` 跟随连续 F0 轮廓。严禁省略 `--pitch-ref` 只用平阶梯 MIDI 加均分字长糊弄；严禁在主唱演唱段把原曲人声以低电平铺底（ghost layer / 身份层）混入干声或伴奏（更禁异调叠底）；重编伴奏（DJ/电音/唢呐等）须匹配移调后的原曲和声并为主唱留出空间。
2. **画内禁 AI 标识与多余常驻文字。** 默认严禁在视频画面内绘制任何 AI 合成标识、二创水印、常驻角标/栏目标、顶部横幅匾额、工具/样片水印及片尾大段 AI/版权免责声明卡（如 `AI合成 · 二创MV`、`演唱：AI合成…`）。AI 合成与二创说明默认仅写在外部简介文案（如 `视频简介.txt`）或交付说明里，除非用户显式要求画进视频帧。
3. **禁把歌词与梗词硬贴进场景或道具。** 画面默认仅保留底部歌词字幕（及用户显式指定的原片剧情字幕/短片头）。严禁把歌词里出现的词句、梗词、地名、道具名或形容词做成画面内浮动大字、道具贴字（如音响贴字）、霓虹灯牌、墙面标语或弹跳文字（反面典型：音响上贴“说的道理”、雪地/顶栏浮“弗雷尔卓德”、夜市浮“大金链子小手表”、澡堂贴“贼拉暖和”、背景硬塞“东北老家/小烧烤/老雪/大澡堂”等直白字牌）；歌词意象应靠具象画面、氛围与动作表达。

## 按任务选择工作流

| 任务 | 实施与参考 |
|---|---|
| 从梗库写新词/填词（冷崩、欧西给、永远的神、含金量等） | 先读 [填词流程](references/lyric-writing.md) 与 [动物园梗词典](references/meme-dictionary.md)；`scripts/meme_dict.py` 查词/取切片，`scripts/lyric_fill.py worksheet` 出字数与押韵工作单、`audit` 审稿。梗按人物归属，注意 `sensitivity`；不要把形象说明或未核实出处写进词。 |
| 现有旋律配新词、返修串字或气口 | 先读 [参考源与逐字对齐](references/reference-and-syllable-alignment.md)，核实原唱内容，分别对齐原唱和新词源声。再读 [扒谱与锁音高](references/melody-transcription-and-pitch-lock.md) 生成可执行计划。 |
| 取原声、鬼叫或替换某个字 | 查 [语料与来源](references/corpus.md)、`references/corpus_index.json` 和 `references/sources.json`。保留来源、切入切出点和原始语气，复听有无带出邻字。 |
| 原声缺字、改词或配音 | 见 [本地语音克隆](references/voice-cloning-local.md)。按句生成再按音节调音，核对 manifest、发音和实际文件。关键梗可单独用原声替换并复验边界。 |
| 重编乐器、用“嘟”做伪唢呐、挂吹唢呐动态、修拍感或检查封装 | 见 [采样编曲、节奏与交付](references/rhythm-and-delivery.md)。分开测拍速、强拍位置、采样起音、成片延时；“嘟嘟嘟”段可用 `assets/suona/` 与 `scripts/suona_overlay.py` 同步挂吹唢呐动态。 |
| 跟脸、字幕遮盖、贴纸或画面收尾 | 见 [分镜跟踪与字幕](references/visual-style.md)。先验连续帧，再检查全片。 |
| 整片 coding-video 级画面（分镜/动效/艺术风格引擎/生成素材/包装） | 先 `python scripts/coding_video.py doctor`（看本机可用性）与 `recommend "<需求>"`，再读 [coding-video 引擎集成](references/coding-video-engines.md)：画面/合成走 `D:\program\videomake` 的 `video-studio` 九阶段（Flow D 鬼畜）与 Remotion / OpenFilm / lemo-opuscar / huashu-art-motion / video-shotcraft / cinematic / Manim / motion-prompt / ComfyUI；音MAD 声音、调音、梗与字幕时间轴仍用本技能。 |
| 配音二创 | 见 [小风儿式配音](references/xiaofeng-dubbing-logic.md)。以动作与镜头安排旁白、角色、环境声、倒放或变速片段。关键台词要清楚，不必强加持续配乐或唱腔。 |

## 词：动物园梗词典与填词

词典在 `references/meme_dict.json`（123 条：电棍 97 / 山泥若 11 / 炫狗 15），配套 `references/meme-dictionary.md`、`references/lyric-writing.md` 和 `assets/meme_clips/`（83 条按内容命名的切片：电棍 62 / 山泥若 9 / 炫狗 12，每条 `.mp4` + `.wav`，`index.json` 记来源 BVID 与源内起止；另附 `assets/suona/` 吹唢呐透明动态挂件包）。切片按人物分目录：`otto/`、`shanniruo/`、`xuandog/`。

```bash
python scripts/meme_dict.py stats
python scripts/meme_dict.py search 欧系给 --safe-only
python scripts/meme_dict.py get otto-ouxi-gei     # 看含义/出处/填词提示/切片路径
python scripts/meme_dict.py validate
# 填词工作单：给定题目、人物、每句字数槽（或 --section 名称:字数,字数...）
python scripts/lyric_fill.py worksheet --brief "东北DJ 冷崩 烧烤摊" --people otto,xuandog   --slots "4,8,7,6,6,5,8,7,7" --safe-only --rhyme 中东 --out work_sheet.md
# 审稿：每行一句，报字数/归属/敏感/押韵
python scripts/lyric_fill.py audit --lyrics draft.txt --slots "4,8,7,6,6,5,8,7,7"   --people otto --safe-only --strict
python scripts/lyric_fill.py rhyme --people otto,xuandog --safe-only
```

**填词规矩：**
1. **先定曲和逐句音节槽**，再写词；有原唱/参考时按 `references/reference-and-syllable-alignment.md` 对齐真实字界，不按字数均分或硬凑。字数槽是硬约束，句尾气口/停顿照参考留。
2. **归属到人**：`永远的神` 原出山泥若评价 Uzi（电棍版是“诶乌兹”复读），`卧槽炫狗` 是电棍说炫狗，`啊哈/含金量/龙哥/马头/程璐/S6第一个王者` 属炫狗，`欧西给/奥利安费/all in/哈利路/尊尼获加/说的道理` 属电棍。联动句须明确谁在说，不能把三人的梗搅成一锅。
3. **控量与叙事**：一段 4–8 句只放 1–2 个古神语/鬼叫，其余写人话、动作、场景或情绪推进；不要只堆关键词、不要整段复读、不要为押韵写病句。
4. **敏感与低可信**：`卧槽冰/小溜一下`（涉毒联想；山泥若司法事实是开设赌场罪）、`滕杨天下`（真实姓名）、`主播不犯法`（刑案回旋镖）、粗口/攻击性词条，按主题决定是否使用；大众向用 `--safe-only`，反赌/反毒主题加批判与警示，不写体验式描写；`confidence=low/medium` 先用 `get` 看说明或换稳妥词。
5. **显示文本与 TTS 文本分开**：字幕/歌词保留热梗原字，TTS 可按可懂度写同音字；原声梗直接取 `assets/meme_clips/` 的 `.wav` 做采样/adlib，不用克隆硬念。发现新梗或新切片时按 `references/meme-dictionary.md` 第 6 节增补并 `validate`。
6. **形象/制作说明不进词**：用户说“尖头电棍”“说的道理的头”等，是在指认画面角色或参考视频；写进歌词前必须有热梗依据，不能自造“尖头一甩”等口号。

## 连唱、长音和字内转音

- 以自然连唱和人物原声特色的平衡为目标。正式翻唱优先用**自然整句 TTS**（禁用逗号分字；通过 `duration_factor` 放慢），参考音**必查严格单人无 BGM 且音域/发声态匹配**（优先自然胸声口播，建议 `|ref_med_f0 − target_med_f0| ≤ 4 st`，禁把高音喊叫干声硬压低 6+ st；有 BGM 先 `rea-video stems`；禁用混入采访女声的旧 `otto_ref_p27.wav`），清洗**禁用 `loudnorm`**（已改为 `afftdn` + 活跃帧 RMS 归一）。谐音/易吞字梗词可用明确同音字重克隆并实听选片。
- 连续语流用 `scripts/fa_slice.py align`（`fa-zh`）+ `fa_slice.py slice`（限制边距上限 + 清辅音能量谷保护 + 去起音死静音）切字；短尾字吃字须紧裁 `peak − 14 dB` 后的衰减尾、微扩时值并用临时补静音参考副本避免越界。调音推荐 `scripts/pitch_lock_tune.py --tune-preset crisp`（自动启用 `--no-preserve-consonant --smart-long-hold --link-legato --glide-ms 24 --pcenter-align 40 --ref-follow-strength 0.96 --pitch-quantize 0.25 --presence-db 2.6 --vocal-drive 0.22 --level-strength 0.35 --fade-in-ms 3.0 --voiced-ap-scale 0.78 --auto-long-vibrato 0`；含全音节歌唱化辅音压缩+元音延音、字头咬字激励、整句连续 F0 彩带、并联谐波饱和压缩、75% 乐句动态随动与分频去气声；燃曲参考音优先 `你在装什么我就不明白了.wav`，`duration_factor=1.05–1.15` 防“肾虚感”；偏自然唱腔选 `natural`）；低音区超长拖音（`dur ≥ 1.5s`）建议切 `--sustain-mode linear --voiced-ap-scale 0.60 --melisma-formant-follow 0.0`。
- 阅读 [调音参数与手工校准](references/melody-transcription-and-pitch-lock.md)。调音加 `--report articulation.json`。需要时用 `body/hold/curve/melisma/sustain_mode` 精细指定；真实气口在前字设 `join:"rest"`。调性降高时人声与伴奏须用 `rubberband` **同幅度移调**，高音副歌超音域时仅对该段**降整八度**保持合调。多声部动物园人声乐器化用 `scripts/vocal_instrument.py`（内置 `otto_dudu / otto_wao / otto_bass / otto_daoli / otto_oxg / xuandog_aha / shanniruo_bin` 7 大实测预设；原 `scripts/dudu_lead.py` 保留兼容封装）；`otto_dudu` / 嘟嘟嘟段可搭配 `scripts/suona_overlay.py` 与 `assets/suona/suona_alpha_loop.webm` 同步挂吹唢呐动态。
- 原 MV 默认沿用局部磨砂、上下两行错时滚动和逐字高亮。可用 [滚动字幕命令](references/rolling.md) 按原字幕区域和出现时段处理，不覆盖剧情字幕。继续遵守本技能的专属贴图、梗库和画面要求。

## 制作入口

命令示例从技能根目录运行。将素材路径换成本项目的实际路径。用支持对应模块的 Python，先检查命令帮助和本机可用的 ffmpeg、ffprobe。克隆环境与声码器环境可以不同。显式指定包含 pyworld、numpy、librosa、soundfile 的解释器可避免 ABI 冲突。

0. **定词/查梗。** 填词或改词先按上一节走：`meme_dict.py` 查词与归属，`lyric_fill.py worksheet/audit` 出工作单与审稿；定稿保留 `display`（字幕）与 `tts_text`（TTS 源，可同音改写）两栏，并把用到的词条 id/来源写在 notes，便于复核。
1. **选声音。** A 线用 `scripts/otto_mad.py prep-corpus` 建原声切片库。B 线用 `scripts/clone_voice.py` 批量生成新词。两者可混用。`clone_corpus.py` 和 `otto_mad.py tune` 适合快速拼贴、草稿或有意保留原字调的效果。
2. **校对时间。** `scripts/extract_melody.py` 提供候选音高、转音和停顿。其按比例附近找能量谷的切字仅供定位。原唱按实际唱词对齐，改词按用户文本排入目标音窗。分开保存源声区间、目标音符表和歌词显示文本。保留花腔、休止、切分和有意抢拍。严禁在 ASR 漏字/多字时用“拆最长/合最短”硬凑字数；有参考原曲时，严禁按整句时长均分每字 `dur`，须从对齐后的真实参考音频提取逐字边界与停顿。
3. **正式调音。** `scripts/pitch_lock_tune.py --segs-json ... --notes-json ... --pitch-ref ...` 直接使用校对后的源区间。加 `--check-only` 可先验证计划，不合成音频。有旋律参考时必须传 `--pitch-ref`、`--pitch-ref-offset`、`--pitch-transpose`（可加 `--require-pitch-ref` 强拦截），并检查输出的 `ref_follow` 比例。仅在确实没有旋律参考时才按乐谱调音。逐句检查声核、辅音、F0 和气口，按绝对采样位置铺到全长干声，并用 `scripts/check_melody.py` 拿调后纯净干声对照真实参考人声验证。临时试听、局部替换与最终混音分别留档。
4. **混音。** `scripts/otto_mad.py mix` 按人声文件长度补齐或截断伴奏，先给干声预留前奏和尾奏。保留原配乐时检查分轨串音。替换乐器时只输入新配器和选定的环境音效，避免旧旋律或原唱混回；严禁将原唱人声作为低电平铺底（ghost layer）混回干声或伴奏，重编主奏乐器不得在主唱段叠加无关旋律抢频打架。可用 `--adlib "clip.wav@12.3@0.5"` 按秒加插话。检查其与主唱的字头和尾音。
5. **画面。** 简单的跟脸/贴图/歌词预览按原有工具：`scripts/bighead_track.py` 做单素材基线预览，正式多镜头按镜头与人物分配贴图，`scripts/comfy_gen.py` 是可选工作流客户端，`scripts/meme_video.py` 适合歌词预览或用户明确要的随机拼贴。**整片 coding-video 级画面（分镜、动效、艺术风格引擎、生成素材、成片包装）不在本仓库硬写**：先跑 `python scripts/coding_video.py doctor` 看本机可用性，按 [coding-video 引擎集成](references/coding-video-engines.md) 路由到 `D:\program\videomake` 的 `video-studio` 九阶段（Flow D 鬼畜）与 Remotion / OpenFilm / lemo-opuscar / huashu-art-motion / video-shotcraft / cinematic / Manim / motion-prompt / anatomy / ComfyUI；本技能只负责音MAD 声音、调音、梗库与字幕时间轴。保留有剧情作用的动作，默认不绘制任何 AI 标识、常驻角标/横幅、歌词贴字、直白字牌或片尾免责卡。出片前须同时排查背景生成脚本、贴图/精灵脚本与主渲染脚本（含外部引擎脚本），清除所有非白名单文字绘制；道具须核对梗词真实语义（禁对谐音望文生义）；嵌入直播切片前必出紧裁预览图去字幕/水印/黑边；突脸特效须抬高至中上部避开底部歌词；分段重渲前先 `ffprobe` 核实既有切点并强制覆写合并视频。

## 验收及交付

| 要判断的事 | 有用的证据 | 容易误判的地方 |
|---|---|---|
| 字落在哪个音上 | 全曲逐字时值、源声核与目标窗、调后干声反查、重复字和替换段试听 | 字数相同、带提示识别正确、F0 相关高，都可能仍串字。 |
| 停顿与音高 | 干声静音区、原唱谷底与相邻字、用 `scripts/check_melody.py` 对比**调后纯净干声与真实参考人声**的共同有声帧 F0 相关、移调后逐句 MAE、各句移调一致性与原唱铺底泄漏（bleed） | 混音有底乐和混响，不能据其非零推断漏停顿。只拿调后干声比自己手写的 `notes.json` 属于自证闭环，不能证明旋律与唱腔像原曲。 |
| 鼓与人声是否合拍 | 原曲中相同段落的重音分布、各声部起音、干声加鼓及完整混音对比 | BPM 相同仍可能整拍错位。导出延迟接近零也不能证明编曲正确。 |
| 跟脸和字幕 | 实际渲染的连续帧、贴图序列、遮挡及转场、原字淡入淡出和无遮罩区 | 单张预览无法检查闪脸、漂移或露字。 |
| 画面文字与纯净度 | 全片抽帧接触表（contact sheet）与全部生成/渲染脚本排查：除底部歌词字幕和用户显式要求的片头/剧情字幕外，零 AI 标识、零常驻角标/顶栏、零歌词贴字/直白字牌、零片尾免责卡 | 只查主渲染脚本易漏掉背景图生成脚本或预制文字贴图；只查单帧易漏掉间奏或片尾声明卡。 |
| 歌词归属与尺度 | `scripts/lyric_fill.py audit --lyrics … --slots … --people … --safe-only --strict` 的行级报告（字数、归属、敏感、押韵、低可信）；再人工读一遍是否有叙事/人话 | 辞藻顺口≠归属对；只查敏感词≠没有把形象说明写成歌词；`--json` 便于留档。 |
| 最终文件 | ffprobe 流信息、完整解码、回读响度和峰值、`scripts/check_sync.py` 分窗相关、抽听开头中段末尾 | 参数目标与实际交付值分开报告。检查拿到的是最终有声文件。 |

对比同版本素材、同算法、同分母。给出异常、未映射、插值和低可信窗口，保留可复听片段或时间点。按用户需要交付成片、独立音轨或检查记录。未经授权不上传发布。使用合成声音或形象时清楚说明二创及合成情况，不冒充本人；**AI 合成与二创声明默认写在外部简介文案（如 `视频简介.txt`）或交付说明中，不要画入视频帧（除非用户明确要求）**，发布前核对适用的平台标识要求。

## 可选资料

- [原声与克隆路线](references/voice-cloning.md)、[调音参考实例](references/tuning-reference-BV1bV4y1k7tF.md)、[样本统计](references/tuning-data.md) 和 `references/measured_tracks.json` 用于比较听感。样本的音域、密度、响度和移调量不作统一门槛。
- [旧曲样片](references/sample-huangshazi.md) 和 `examples/README.md` 记录早期方法。复用示例前核对命令和当前脚本。`otto_mad.py qa` 可辅助统计，逐字位置、节奏与成片同步需单独检查。
- [动物园梗词典](references/meme-dictionary.md)（`references/meme_dict.json`、`assets/meme_clips/`）与 [填词流程](references/lyric-writing.md)：123 条词条（电棍 97 / 山泥若 11 / 炫狗 15）+ 83 条原声/视频切片 + `assets/suona/` 吹唢呐动态挂件；`scripts/meme_dict.py` / `scripts/lyric_fill.py` / `scripts/suona_overlay.py` 可直接运行。

## 连唱听检

同一声部优先保留连读素材，整句定谱和合成。出字虚时先核对源字头、主元音和清辅音，再查原唱能量低谷与鼻音收口。对照原唱复核自动接通的谱面空隙，真实停顿在前字指定 `join:"rest"`。用同一唱段、同一响度的干声先后试听，检查连续重字能否听清、长音是否拖错位置、转音是否连贯。音准通过后仍要听检。
