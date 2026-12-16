# 仓颉效应处理器实验

先读 `EffectHandlerNative.cj`。课件第 13 至 38 页的代码都能在这里找到。沿着 `main` 看，同一个 `download()` 先接受一次定向测试，再交给路径遍历和概率计算。最后两组实验把同样的思路用于配置校验和群发预览。

所有站点回答、异步通知、缓存和邮件发送都由本地程序模拟。实验不会访问业务服务器、写配置文件或发送邮件。

## 在 Linux x86_64 上复现

使用[仓颉 SDK 1.2.1](https://cangjie-lang.cn/download/1.2.1)。把以下路径换成 SDK 实际解压路径，在本目录运行。

```bash
source /path/to/cangjie/envsetup.sh
cjc -v
bash check.sh
```

脚本需要 Bash、curl、sha256sum 和 diff。它在临时目录中从[官方 stdx v1.2.1 源码](https://github.com/cangjielanguage/cangjie_stdx/tree/v1.2.1/src/stdx/effect)取得 effect、common 和 immediate 三个源文件，校验哈希并编译成静态库。仓颉原生效应示例使用 `--experimental --enable-eh`。脚本先运行原生效应实验和补充实验，再自动生成带镜像站的版本。三次输出分别与 `native.expected`、`lab.expected`、`mirror.expected` 逐行比对，最后删除临时目录。

如已在本地取得上述版本的官方源码，可指定目录，跳过联网获取依赖。

```bash
STDX_SRC=/path/to/cangjie_stdx/src/stdx/effect bash check.sh
```

## 对照课件读代码

| 页码 | 在 EffectHandlerNative.cj 中查找 | 如何读结果 |
| --- | --- | --- |
| 13–14 | `endHere`、`resumeHere` | 直接用 2 结束，得到 2。把 2 交回请求点，剩下的加法会算出 12。 |
| 15–20 | `download`、`stopOnTimeout`、`backupTest(download)` | 让主站超时。直接以 `None` 结束，下载就停了。用 `resume with None`，程序才能去备站取到 v2。 |
| 21–24 | `Step`、`probe`、`Script`、`append` | 空清单表示还没回答。清单 `[None]` 表示主站已经超时。再加上备站的成功回答，才能从等待变为完成。 |
| 25–26 | `drive`、`complete`、`visit` | 先用两次回调完成一条路径，再让每个请求分别成功和超时。三个终点依次输出 `Some(v2)`、`Some(v2)`、`None`。 |
| 27 | `backupTest(noRetry)` | 刻意删除重试，遍历依然能走完错误程序里的每条路。拿“备站能提供 v2”这条独立要求去检查，才会发现实际得到的是 `None`。 |
| 28–29 | `risk`、`countPaths`、`timeoutRate` | 轮到各站时，假设超时概率依次为 10%、20%、25%。增加镜像站，完整路径从 3 条变成 4 条，读旧缓存的概率从 2% 降到 0.5%。 |
| 30–34 | `load`、`simulate`、`eachPath`、`withCache` | 第三轮断网。每轮新建缓存就读到 v1，三轮共享缓存就读到上轮写入的 v2。两种安排分别用来测试单次启动和连续启动。 |
| 35–36 | `ignoreWrite`、`stage` | 只跳过写入，调用者仍会收到 v2。校验不通过时直接交回 v1，才能跳过返回新版的那行代码。 |
| 37–38 | `Send`、`sendAll`、`previewAll` | 逐一列出 Ada、Lin、Kai。用 `resume with false` 表示这次没有发送，循环能继续，成功数仍为 0。 |
| 39 | 静态效应类型 | `! {Console}` 和 `! {Console, Mail}` 是教学记号，仓颉 1.2.1 不使用这两种标注。 |

### 为什么能给同一次选择尝试不同的回答

`probe` 每次都从头运行 `download()`。已知的回答由清单提供。遇到新请求时，处理器交回 `Need(host, k)`。这个 `k` 是一个普通函数。它把下一条回答追加到清单的副本里，再发起一次重放。每次运行中，仓颉原生续延至多恢复一次。

同样的回答必须能重现同样的请求顺序。这里将遍历限制在只发出 `Fetch` 的下载函数内。若直接把含有真实写入的函数放进重放，前面的写入也可能重复。缓存实验改用内存状态，另行检验写入在哪些运行之间可见。

脚本会在临时副本里给 `download` 增加镜像站，并更新路径数和概率的预期值。`probe`、`visit` 和 `risk` 保持原样。概率来自题设，不能当作线上可用性统计。

## 三个动手练习

建议先跑通原版。每次复制一份实验目录，只改其中一处，再执行 `bash check.sh`。改动会触发输出差异或断言错误，借此核对预测。

1. 在 `endHere` 和 `resumeHere` 中把 10 改为 100。输出变成 2 和 102。只有恢复后才会执行加法。
2. 把 `stage` 校验失败时的 `old` 改为 `resume with ()`。第一条校验结果从 v1 变为 v2，说明 `load` 继续执行了 `return data`。
3. 把 `previewAll` 中的 `resume with false` 改为 `resume with true`。三个名字都能列出，计数却从 0 变成 3。最后一条断言 `sent == 0` 会失败。

## 可选扩展

`EffectHandlerLab.cj` 用普通仓颉函数把两个站点之后的步骤手写为 `k1`、`k2`，供对照续延的含义。课件里的路径测试直接运行原生版的 `download()`，无需维护这套手写步骤。两个文件各有自己的 `main`，分别编译。

```bash
cjc EffectHandlerLab.cj -o lab
./lab
```

进一步阅读可参阅 [Capturing the Future by Replaying the Past](https://doi.org/10.1145/3236771)。
