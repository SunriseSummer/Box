# 方寸之间 · 用仓颉解开魔方的循环之谜

![片名与魔方](edit/cover.jpg)

正面转两次，右面转两次。重复这一轮，什么时候第一次回到原点？如果每面只转一次，会更快吗？

这段 8 分钟的短片从一个计数器讲起，逐步写出一个能验证猜想的仓颉程序。影片基于 **仓颉 1.0.6**。三维魔方的颜色和每一步的贴纸位置都来自实际运行结果。片中的代码有些是局部摘录，完整文件保存在 [examples](examples) 目录。

## 运行仓颉示例

本工程在 Linux x86-64 上验证。请先安装 [仓颉 1.0.6](https://cangjie-lang.cn/download/1.0.6)，在此目录中执行下列命令，按本机安装位置替换 SDK 路径。验证还需要 Python 3。

```bash
source /path/to/cangjie/envsetup.sh
cjc --version
bash check.sh
```

脚本依次编译运行七个小程序和一个魔方项目。可对照 [本次编译及输出记录](tests/verified.log) 和 [教学与验证](教学与验证.md)。只试一道题时，直接编译对应的程序即可。

```bash
mkdir -p build
cjc examples/list.cj -o build/list
./build/list
cjc -p examples/cube -o build/cube
./build/cube > build/experiment.txt
head -n 12 build/experiment.txt
```

想试自己的转法？先改 [main.cj](examples/cube/main.cj) 中的 `challenge`，再单独编译运行魔方项目。改动后，同一行输出的标签也要相应修改。全量检查脚本针对影片中的原题，做完实验请恢复原文件再运行检查。

## 重新剪辑

- [edit](edit) 提供封面、简体中文字幕和三条全长分轨。将 narration.flac、score.flac 和 effects.flac 同时从 00:00 放入剪辑软件，就能分别调整人声、音乐和音效。FLAC 为 44.1 kHz、16 位，旁白单声道，其他两轨为立体声。最终混音比例和母带处理见 film/sound.py 与 build.sh。
- [film/script.txt](film/script.txt) 按 00 至 31 分场，每场 15 秒。每个非空正文行对应一条字幕。配音为微软普通话合成声线云扬，原始分场录音与词级时间信息已包含在 assets/takes。直接渲染无需联网。
- [film/visual.py](film/visual.py) 负责构图、源码行号、高亮和动画。更动示例代码时请同步检查引用行号。转动落点与章节由 [film/cues.py](film/cues.py) 控制。三维几何、材质、光照和摄影机在 [film/optic.cpp](film/optic.cpp)。
- 如需重录，可另装 `edge-tts==7.4.2`，修改解说词后运行 `python3 film/narrate.py 3` 重新合成第 03 场。该选项会将修改的文案发往在线语音服务，声音可能随服务更新而变化。改完后检查 15 秒时限及画面节奏。

## 从头重建影片

测试环境为 Linux x86-64、Python 3.12、g++（C++17）、FFmpeg 7.1.6 与 ffprobe。FFmpeg 需支持 libx264、AAC 和 loudnorm。准备好依赖后可用 CPU 离线渲染，建议预留 3 GB 临时空间。没有仓颉工具链时，默认读取随附的验证输出。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
JOBS=5 bash build.sh
python3 film/cover.py
python3 film/verify_movie.py
```

成片位于 build/Cangjie-1.0.6.mp4。时长 480 秒，1920 × 1080，24 帧/秒，11,520 帧，12 章，立体声 48 kHz。画面自带简体字幕，另附 SRT 便于剪辑。跨平台重建的像素、音频和文件哈希可能略有差异。

| 目的 | 命令 |
| --- | --- |
| 构建前重新编译并运行仓颉代码 | `CHECK_CJ=1 bash build.sh` |
| 在全量构建后只重画第 03 和 23 场并重新封装 | `bash build.sh 3 23` |
| 导出无底部字幕的版本 | `CAPTIONS=0 bash build.sh` |
| 查看第 03 场 10.8 秒处和第 16 场 8.5 秒处的样帧 | `python3 film/preview.py 3:10.8 16:8.5` |
| 可选检查字幕、二维码和 AAC 响度 | 安装 `zxing-cpp==3.2.2` 后运行 `python3 film/validate_release.py` |

可参阅 [资料与署名](资料与署名.md) 与 [本版成片检查记录](tests/video-QA.txt)。

## 三维魔方与封面复核

本版保留仓颉程序和原有转动轨迹。绿色和紫色贴纸上的扫光会随亮度减弱，以免高光将它们冲成青色或白色。封面取自片尾 07:57.417，包含原字幕和署名，已作为 JPEG 嵌入 MP4。剪辑或发布平台也可直接使用 [封面文件](edit/cover.jpg)。

执行完整构建后，可运行 `python3 tests/check_render.py` 复核三维镜头。脚本会在临时目录编译一份带坐标记录的渲染器，检查每张贴纸在转动中和落位时的位置、朝向，再从编码成片读取可见贴纸中心的颜色。颜色抽检排除转场、淡入淡出、遮挡、小尺寸缩放和过于倾斜的采样点。[检查记录](tests/render-QA.txt) 列出了各镜头的采样数。镜头编号从 00 开始。
