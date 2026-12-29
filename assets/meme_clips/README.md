# 动物园梗切片库（assets/meme_clips）

本地二创研究用素材：每条按“内容”命名，同时提供 `.mp4`（画面/口型/剪辑参考）与 `.wav`（单声道 44.1k 原声）。索引见 `index.json`，源视频标题/UP 主见 `sources.json`，词条解释见 `references/meme_dict.json` / `references/meme-dictionary.md`。

- 切片总数：**83**（mp4+wav 共 166 个文件；约 189.7MB，总时长约 16.0 分钟）
- 人物分布：电棍 otto **62** 条 / 山泥若 **9** 条 / 炫狗 **12** 条
- 另有电棍吹唢呐透明动态挂件包：`assets/suona/`（配合 `scripts/suona_overlay.py` 与 `otto_dudu` 音轨同步联动）
- 目录：`otto/`、`shanniruo/`、`xuandog/`
- 来源混合：原视频/直播原声切片、高播放量嘴臭对线剪辑、以及注明性质的二创名场面；每条 `source_bv` 与 `source_start/source_end` 记在 `index.json`。
- 版权归原作者/主播；仅本地二创参考，未上传。公开使用请自行核对授权、平台 AI/二创标注与肖像/隐私要求。
- 高敏切片（`sensitivity` 非空）不要用于大众向歌词或公开传播的恶搞；`卧槽冰/小溜` 涉毒联想、`滕杨天下` 涉真实姓名、`草饲腻的嘛/踩踩背/主播不犯法` 等含粗口或刑案，先看词条说明。

## 用法

```bash
python scripts/meme_dict.py clip 欧西给
python scripts/meme_dict.py get otto-ouxi-gei
python scripts/meme_dict.py get otto-jiutong-kaida
python scripts/meme_dict.py get gou-hanjinliang
```

## 切片清单（按人物）

### 电棍 otto（62 条）

| 文件名（同名 .mp4/.wav） | 时长 | 来源 | 源内区间 | 词条 | 敏感 | 备注 |
|---|---:|---|---|---|---|---|
| `说的道理_大家好啊我是说的道理` | 6.0s | BV1JB4y1s7Dk | 0.0–6.0s | otto-shuodedaoli | — | 原视频开场白 |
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
| `一得阁拉米` | 10.8s | BV1qH4y1Z7cM | 0.0–10.8s | otto-yidegelami | vulgar | 一得阁拉米倒放古神语（实听清晰） |
| `小炮跳脸名场面` | 14.0s | BV1iT4y1u7nH | 0.5–14.5s | otto-xiaopao-tiaolian | — | 38.1万播放：小炮跳脸名场面 |
| `吃俩韭菜盒子_吃饱饱的` | 15.6s | BV1yV411E76G | 0.0–15.6s | otto-jiucaibaozi | — | 暖心电棍：吃俩韭菜盒子吃饱饱的（实听清晰，含“贼JB好吃/营养这一块的”，剪辑节奏偏快） |
| `阿米诺斯_阐述你的梦_什么B动静` | 15.0s | BV1D6tjeZEYK | 34.0–49.0s | otto-aminuos, otto-chanshu-meng, otto-b-dongjing | vulgar/insult | 80.5万播放：牛魔酬宾/一得阁拉米/阿米诺斯/阐述你的梦 |
| `电棍出溜ber_外号由来` | 15.0s | BV1XN411y7En | 26.5–41.5s | otto-chuliuber | — | 电棍出溜ber外号由来 |
| `电棍日语流道歉` | 15.0s | BV1Hw4m1X7Fc | 16.0–31.0s | otto-riyu-daoqian | — | 老头杯后日语流道歉名场面 |
| `轮椅梗由来_太空舱` | 15.0s | BV18x4y1y7J4 | 23.5–38.5s | otto-lunyi | — | 深蹲抽筋买太空舱轮椅梗由来 |
| `电竞经理otto嘴臭语音` | 15.0s | BV1tF411x7kV | 16.5–31.5s | otto-djjl-yuyin | insult | 113.5万播放：电竞经理otto嘴臭语音 |
| `衣服饱饱_给你换新的` | 13.0s | BV12d4y177TW | 27.5–40.5s | otto-yifu-baobao | — | 93.7万播放：国玉说唱“衣服饱饱，给你换新的” |
| `牛魔酬宾` | 12.0s | BV1xN4y1F7ia | 7.5–19.5s | otto-niumo-choubin | vulgar/insult | 47.4万播放：牛魔酬宾梗百科 |
| `啤酒人咋就拉了胯呢_酒桶` | 14.0s | BV1bh411i7c3 | 7.5–21.5s | otto-jiutong-kaida | — | 酒桶拉胯啤酒人二次剪辑片段（实听含游戏音效与“哎，这玩意太慢了”，作副切片使用） |
| `哈比一直下_哈比下` | 14.0s | BV1434y1z76r | 13.5–27.5s | otto-habixia | — | 210.7万播放：哈比一直下（二创名曲） |
| `纳尔孩子_没受过这么大委屈` | 14.0s | BV11U4y1X7kT | 41.5–55.5s | otto-naer-haizi, otto-meishouguo-weiqu | — | 23.6万播放：纳尔孩子/没受过这么大委屈出处 |
| `一个镀层两句话三秒钟四个草五个马` | 15.0s | BV1Zf4y1i796 | 25.0–40.0s | otto-yige-duceng | vulgar/insult | 216.7万播放：一个镀层两句话三秒钟四个草五个马（实听0:07–0:14s为高强度消音连喷） |
| `吉吉圣经新约_高强度骂观众` | 15.0s | BV1a4411m7BJ | 26.0–41.0s | otto-baizi-duixian | vulgar/insult | 152.5万播放：高强度骂观众/无视超管警告 |
| `暴力回喷麻辣香锅_辣香老师` | 15.0s | BV1WT421Q7zQ | 27.5–42.5s | otto-laxxiang-laoshi | vulgar/insult | 101.5万播放：老头杯暴力回喷麻辣香锅 |
| `剑圣惩罚队友_嘴臭破防` | 15.0s | BV1H441197XF | 21.0–36.0s | otto-jiansheng-chengfa | vulgar/insult | 73.8万播放：剑圣惩罚队友嘴臭破防 |
| `怒喷脑残粉_输SKT就是TheShy问题大` | 15.0s | BV1A4411J7H1 | 48.0–63.0s | otto-theshy-wentida | insult | 72.1万播放：怒喷脑残粉输SKT就是TheShy问题大 |
| `虚空卡比兽圣经` | 15.0s | BV1c24y1B7nw | 7.0–22.0s | otto-xukong-kabishou | vulgar/insult | 64.3万播放：白银晚期/尊尼获加/虚空卡比兽无消音 |
| `练功房雪人_谜语人盲僧` | 15.0s | BV1gV411771c | 57.5–72.5s | otto-liangongfang-nunu, otto-miyuren-mangseng | — | 54.9万播放：练功房努努与谜语人盲僧回顾 |
| `大师晋级赛_一秒十喷` | 15.0s | BV1HL411s7Ui | 26.5–41.5s | otto-yimiaoshipen | vulgar/insult | 54.6万播放：大师晋级赛一秒十喷四个队友 |
| `又是酒桶_酒桶开大啊` | 15.0s | BV1S4411K7at | 5.5–20.5s | otto-jiutong-kaida | vulgar/insult | 27.3万播放：酒桶拉胯气到破防（实听“酒桶这波是什么B操作啊…真JB气人…怎么就拉了胯了”） |
| `打野空W_破防狂喷` | 15.0s | BV1nq4y1N7yk | 6.0–21.0s | otto-daye-kongw | vulgar/insult | 50.3万播放：打野空W当场破防狂喷一局 |
| `百名房管无人生还_棍元璋` | 15.0s | BV1tD4y1S75G | 5.0–20.0s | otto-gunyuanzhang | insult | 17.2万播放：百名房管无人生还棍元璋 |
| `V5复出_四个王者靠钻一C` | 15.0s | BV1Gi4y1T7Gq | 34.0–49.0s | otto-v5-fuchu | — | 157.9万播放：电棍V5复出四个王者靠钻一C |
| `白字不是狗_传话太监` | 15.0s | BV1xd4y167GD | 5.0–20.0s | otto-chuanhua-taijian | vulgar/insult | 白字传话太监源直播片段（注：实听5.0–20.0s片段实为尖叫/游戏音乐“啊！我心态崩了”，未精准落到“传话太监”原句，使用前请按源BV重切） |
| `回家给你马出殡` | 15.0s | BV1St411u7q1 | 9.0–24.0s | otto-chubin | vulgar/insult | 喷大司马粉丝直播切片（注：实听9.0–24.0s片段实为嘴臭抬杠弹幕段“有啥可复盘的呀…这帮崽种”，未精准落到“回家给你马出殡”原句，使用前请按源BV重切） |
| `皮克斯尾兽化` | 14.0s | BV1oiXWB8ECC | 21.0–35.0s | otto-pikes-weishou | — | 15.3万播放：抓皮克斯尾巴尾兽化名场面 |
| `求求你别切红牌了` | 15.0s | BV1VB4y1w7u5 | 72.5–87.5s | otto-qie-hongpai | — | 127.4万播放：LDL求求你别切红牌了 |
| `单手操作怒秀中野` | 15.0s | BV1yi4y1N7Bz | 20.5–35.5s | otto-danshou-caozuo | — | 111.5万播放：LDL单手操作怒秀中野 |
| `定时爆破Korol` | 15.0s | BV1ox411X7eK | 29.0–44.0s | otto-dingshi-baopo | edgy | 68.7万播放：EDG.korol首播定时爆破事件 |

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
4. 在词条里写明 `sensitivity` 与 `confidence`；未核实的来源不要写 high；能量窗未精准命中原句的须在 `note` 如实注明。
