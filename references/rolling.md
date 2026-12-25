# 按旧字幕区域覆盖新词

从作品的最终时间轴导出 score.json。每个事件有 line（同一句用同一行号）、char、start、end，时间为画面起点算起的绝对秒。duration 为成片总秒数。多人合唱同字只记一次。旧字幕遮盖与新歌逐字高亮独立。例子如下。

```json
{"duration":5.0,"events":[{"line":1,"char":"说","start":1.0,"end":1.25},{"line":1,"char":"的","start":1.25,"end":1.41},{"line":2,"char":"道","start":1.41,"end":2.0},{"line":2,"char":"理","start":2.0,"end":2.6}]}
```

按[分镜与字幕](visual-style.md)复查原字幕的实际边界，写 layout.json。用画幅比例表示左、上、宽、高。area 是新词区域，covers 可逐段指定不同覆盖框，包含原字描边及淡出。没有烧字时设空数组。贴图跟脸先处理，交替滚动歌词最后合成。

```json
{"area":[0.12,0.75,0.76,0.22],"covers":[{"start":0.88,"end":2.93,"area":[0.18,0.81,0.64,0.15]}]}
```

```powershell
python scripts/lyrics_mv.py --mv original.mp4 --score score.json --audio master.wav --layout layout.json --out final.mp4
```

使用带 OpenCV、Pillow 的 Python 和 PATH 中的 ffmpeg、ffprobe。按源视频平均帧率输出恒定帧率，传入已对齐的完整混音。变帧率、旋转标记、剧情插段先复查。抽看上下行交接、片头尾、原字幕消失和间奏，确保无露字和长时间无意义遮罩。
