# 动物园梗切片库（assets/meme_clips）

本地二创研究用素材：每条按“内容”命名，同时提供 `.mp4`（画面/口型/剪辑参考）与 `.wav`（单声道 44.1k 原声）。索引见 `index.json`，源视频标题/UP 主见 `sources.json`，词条解释见 `references/meme_dict.json` / `references/meme-dictionary.md`。

- 切片总数：**52**（mp4+wav 共 104 个文件；约 90MB，总时长约 8.4 分钟）
- 目录：`otto/`、`shanniruo/`、`xuandog/`
- 来源混合：原视频/直播原声切片、合集剪辑、以及注明性质的二创名场面；每条 `source_bv` 与 `source_start/source_end` 记在 `index.json`。
- 版权归原作者/主播；仅本地二创参考，未上传。公开使用请自行核对授权、平台 AI/二创标注与肖像/隐私要求。
- 高敏切片（`sensitivity` 非空）不要用于大众向歌词或公开传播的恶搞；`卧槽冰/小溜` 涉毒联想、`滕杨天下` 涉真实姓名、`草饲腻的嘛/踩踩背/主播不犯法` 等含粗口或刑案，先看词条说明。

## 用法

```bash
# 查词条对应切片（任选其一）
python scripts/meme_dict.py clip 欧西给
python scripts/meme_dict.py get otto-ouxi-gei
python scripts/meme_dict.py get gou-hanjinliang

## 切片清单（按人物）

### 电棍 otto（31 条）

| 文件名（同名 .mp4/.wav） | 时长 | 来源 | 源内区间 | 词条 | 敏感 | 备注 |
|---|---:|---|---|---|---|---|
| `说的道理_大家好啊我是说的道理` | 6.0s | BV1JB4y1s7Dk | 0.0–5.95s | otto-shuodedaoli | — | 原视频开场白 |
| `欧西给_宝贝主题曲片段` | 8.5s | BV1Ng4y1i7uZ | 64.0–72.5s | otto-ouxi-gei | — | 二创名曲中“欧西给”反复段 |
| `奥利安费_原声还原` | 15.0s | BV17v4116781 | 0.0–15.0s | otto-ao-li-an-fei | — | 倒放“别追了”的还原演示 |
| `古神语_六秒八句` | 14.2s | BV15K4y1v7cj | 0.0–14.2s | otto-ounei-shou, otto-ao-li-an-fei, otto-all-in | — | 快速念出多句古神语 |
| `欧内的手好汉_导演剪辑版` | 12.3s | BV1Cg41167Jv | 0.0–12.3s | otto-ounei-shou | — | 欧内的手，好汉 |
| `古神语起源_倒放片头` | 15.0s | BV1F9Y3eVEDG | 0.0–15.0s | otto-ouxi-gei | — | 2019-12-29 小风儿片头倒放起源 |
| `all_in_突然allin你` | 8.5s | BV1fG41157o8 | 36.0–44.5s | otto-all-in | — | 翻唱中“像好汉似的跳到背后突然all in你” |
| `哈利路大旋风_二创名场面` | 14.0s | BV1SB4y147iA | 0.0–14.0s | otto-penta, otto-halilu | — | 五杀被抢倒放梗的二创名场面 |
| `哇袄_鬼叫素材` | 5.0s | BV1WC4y1S76A | 0.0–5.0s | otto-wao | — | 哇袄鬼叫无水印 |
| `卧槽炫狗` | 9.0s | BV1Lr4y1y73V | 1065.0–1074.0s | otto-wocaoxuangou | — | 2018年直播“卧槽，炫狗”原声 |
| `尊尼获加臭JB杠精` | 14.0s | BV1Lr4y1y73V | 520.5–534.5s | otto-zunni-jia, otto-chou-jiba | vulgar | 2017年与观众尊尼获加对线 |
| `尊尼获加回忆录_聊抬杠往事` | 17.2s | BV15Z421S7C7 | 16.8–34.0s | otto-zunni-jia | — | 电棍回忆“尊尼获加”ID抬杠事件 |
| `我觉得我是_你是职业选手吗` | 4.1s | BV1DV411q72V_p27 | 0.0–4.1s | otto-wojuede | — | 2019 V5纪录片《敬行》 |
| `白银圣经_癌症晚期` | 13.5s | BV1DV411q72V_p01 | 0.0–13.5s | otto-baiji, otto-cancer | insult/medical | 你白银觉得是我的锅/癌症晚期 |
| `我白银我最猛_S8我上我能夺冠` | 7.7s | BV1Bb4y1K7BW | 557.8–565.5s | otto-wozuimeng | — | 白银圣经高光 |
| `打野的走位_刷B三狼` | 14.2s | BV1Bb4y1K7BW | 165.8–180.0s | otto-sanlang, otto-daye | vulgar | 打野的走位NMB离谱/刷B三狼 |
| `刷三狼_吉吉儿歌` | 14.5s | BV14v411a79A | 0.0–14.5s | otto-sanlang | vulgar | 吉吉儿歌版“刷三狼” |
| `你在装什么我就不明白了` | 5.5s | BV1Bb4y1K7BW | 198.5–204.0s | otto-zhuangshenme | — | 你在装什么我就不明白了 |
| `为什么呀为什么` | 4.0s | BV1Bb4y1K7BW | 247.5–251.5s | otto-why | — | 为什么呀，为什么 |
| `草饲腻的嘛_原声` | 3.2s | BV1Bb4y1K7BW | 58.8–62.0s | otto-caosi | vulgar/insult | 高攻击性骂人空耳原声 |
| `队友呢队友呢救一下啊` | 10.7s | BV1DV411q72V_p24 | 0.0–10.7s | otto-duiyou | — | 原版队友呢语录 |
| `猪鼻吧这怎么这么菜啊` | 4.0s | BV1Bb4y1K7BW | 101.5–105.5s | otto-zhubi | — | 猪鼻吧，这怎么这么菜啊 |
| `愉悦送走` | 5.2s | BV1Bb4y1K7BW | 69.8–75.0s | otto-yuyue | vulgar/insult | 给你妈愉悦送走 |
| `干就完了` | 2.2s | BV1Bb4y1K7BW | 91.0–93.2s | otto-ganjiu | — | 干就完了 |
| `冲刺冲刺` | 5.0s | BV1Bb4y1K7BW | 93.0–98.0s | otto-chongci | — | 冲刺冲刺冲 |
| `你不许说他他是我爹` | 3.5s | BV1Bb4y1K7BW | 106.5–110.0s | otto-buxu-shuota | — | 你不许说他，他是我爹 |
| `脑门纹急下巴纹乐` | 10.1s | BV1Bb4y1K7BW | 263.5–273.6s | otto-naomen | insult | 脑门纹个急，下巴纹个乐 |
| `韭菜盒子` | 6.5s | BV1Bb4y1K7BW | 47.5–54.0s | otto-jiucaibaozi | — | 韭菜盒子可老好吃了 |
| `踩踩背_CCB` | 15.0s | BV1B2R3YkEt9 | 0.0–15.0s | otto-caicaiibei | vulgar | 电棍笑传之踩踩背（豌豆笑传二创） |
| `以后就叫你小炫啊` | 10.7s | BV1eK4y1j7cM | 0.0–10.7s | otto-wocaoxuangou, otto-xiaoxuan | insult | 电棍对炫狗的原声片段 |
| `电棍笑声_欸哈哈哈哈` | 12.0s | BV12B4y1s7Bd | 0.0–12.0s | otto-laugh | — | 电棍标志性笑声 |

### 山泥若（9 条）

| 文件名（同名 .mp4/.wav） | 时长 | 来源 | 源内区间 | 词条 | 敏感 | 备注 |
|---|---:|---|---|---|---|---|
| `卧槽冰` | 15.1s | BV1q44y187wM | 0.0–15.1s | ruo-wocaobing | drug-reference | 山泥若“卧槽！冰！”鬼叫（敏感：涉毒梗） |
| `乌兹永远的神` | 9.0s | BV1nJ411s7vQ | 0.0–9.0s | ruo-yongyuan-de-shen | — | 马上又可以看到我的乌兹了/乌兹啊永远的神 |
| `乌兹一个人打五个` | 9.0s | BV1nJ411s7vQ | 17.0–26.0s | ruo-yongyuan-de-shen | — | 乌兹一个人就可以打五个人 |
| `主播不犯法_当庄要被警察抓` | 19.0s | BV1qx4y1J75h | 419.0–438.0s | ruo-bufanfa | — | 被捕前“主播不犯法/当庄要被警察抓” |
| `只能阴间再见了` | 6.8s | BV1qx4y1J75h | 413.5–420.3s | ruo-yinjian | — | 只能阴间再见了 |
| `一坨屎这个芜湖大司马的徒弟` | 5.7s | BV1qx4y1J75h | 199.8–205.5s | ruo-yituoshi | insult | 一坨屎这个芜湖大司马的徒弟 |
| `喂喂喂` | 10.2s | BV1qx4y1J75h | 35.8–46.0s | ruo-weiweiwei | — | 喂喂喂连叫 |
| `滕杨天下_庭审片段` | 4.4s | BV1qx4y1J75h | 578.8–583.2s | ruo-tengyang | privacy/real-name | 公开庭审画面（敏感：真实姓名/个人情况） |
| `卧槽踢得好爽` | 8.0s | BV1qx4y1J75h | 550.5–558.5s | ruo-tihao | — | 看球时“卧槽踢得好爽” |

### 炫狗 / 炫神（12 条）

| 文件名（同名 .mp4/.wav） | 时长 | 来源 | 源内区间 | 词条 | 敏感 | 备注 |
|---|---:|---|---|---|---|---|
| `S6第一个王者` | 11.0s | BV13x421k7jm | 13.5–24.5s | gou-s6-diyige-wangzhe | — | S6登顶/第一个王者的故事 |
| `含金量` | 8.4s | BV13x421k7jm | 68.0–76.4s | gou-hanjinliang | — | 这就是S6和S5的含金量 |
| `龙哥就是龙` | 10.3s | BV13x421k7jm | 86.2–96.5s | gou-longge | — | 龙哥就是龙 |
| `昊龙昊龙在世真龙` | 16.5s | BV13x421k7jm | 110.5–127.0s | gou-haolong | — | 昊龙昊龙，在世真龙 |
| `你的青春由我last炫无限复活` | 8.5s | BV13x421k7jm | 360.5–369.0s | gou-qingchun | — | 你的青春由我last炫来无限复活 |
| `AA又BB_轻轻又松松` | 7.0s | BV13x421k7jm | 276.0–283.0s | gou-aabb | — | AA又BB句式：轻轻又松松 |
| `强者就是要羞辱弱者` | 14.5s | BV1Kb4y1i7Td | 2.5–17.0s | gou-qiangzhe | edgy | 强者就是要羞辱弱者 |
| `啊哈` | 12.3s | BV195ttz9EWs | 0.0–12.3s | gou-aha | — | 炫狗“啊哈”鬼叫 |
| `程璐玩的好极限` | 13.8s | BV1A341177KE | 0.0–13.8s | gou-chenglu-wan-de-hao-jixian | — | 程璐玩的好极限啊 |
| `马头_码头` | 15.0s | BV1gNomYNEon | 0.0–15.0s | gou-matou | — | 炫神连喊“马头”（TheShy） |
| `我是狗_怎么肯定不是狗呀` | 8.0s | BV13x421k7jm | 140.0–148.0s | gou-woshigou | — | 我是狗/怎么肯定不是狗呀 |
| `炫狗_我是狗臭狗` | 4.2s | BV1M441167b9 | 8.8–13.0s | gou-xuangou, gou-chougo | insult/self | 我是狗啊，我是狗臭狗 |

## 增补

1. 先查 `references/meme_dict.json` 是否已有同义条目（合并 `aliases`，不要重复）。
2. 用 `ffmpeg` 同时切 mp4 与 wav，文件名只用内容+必要的下划线，不含空格。
3. 更新 `index.json` 与词条 `clips`，运行 `python scripts/meme_dict.py validate` 到 0 错误。
4. 在词条里写明 `sensitivity` 与 `confidence`；未核实的来源不要写 high。
