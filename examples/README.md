# 仓颉效应处理器实验

课件第 13–45 页的主要示例见 [EffectHandlerNative.cj](./EffectHandlerNative.cj)。在 [main](./EffectHandlerNative.cj#L276-L335) 中可以找到每组实验的入口。先观察一次下载怎样从主站转到备站，再用同一个下载函数遍历路径、计算超时概率。缓存、配置校验和邮件预览三个实验展示了处理器怎样控制副作用。

所有站点回答、异步通知、缓存和邮件发送都由本地程序模拟。实验不会访问业务服务器、写配置文件或发送邮件。

## 在 Linux x86_64 上复现

使用[仓颉 SDK 1.2.1](https://cangjie-lang.cn/download/1.2.1)。把以下路径换成 SDK 实际解压路径，在本目录运行。

```bash
source /path/to/cangjie/envsetup.sh
cjc -v
bash check.sh
```

脚本需要 Bash、curl、sha256sum、diff 和 sed。它在临时目录中从[官方 stdx v1.2.1 源码](https://github.com/cangjielanguage/cangjie_stdx/tree/v1.2.1/src/stdx/effect)取得 effect、common 和 immediate 三个源文件，校验哈希并编译成静态库。仓颉原生效应示例使用 `--experimental --enable-eh`。脚本先运行原生效应实验和补充实验，再自动生成带镜像站的版本。三次输出分别与 `native.expected`、`lab.expected`、`mirror.expected` 逐行比对，最后删除临时目录。

如已在本地取得上述版本的官方源码，可指定目录，跳过联网获取依赖。

```bash
STDX_SRC=/path/to/cangjie_stdx/src/stdx/effect bash check.sh
```

## 对照课件读代码

| 页码 | 阅读入口 | 观察重点 |
| --- | --- | --- |
| 1–12 | 效应与续延 | 找到请求点和处理器边界，判断恢复后还要执行哪些代码。 |
| 13–14 | [Ask、endHere、resumeHere](./EffectHandlerNative.cj#L6-L24) | 直接用 2 结束，得到 2。把 2 交回请求点，余下的加法会算出 12。 |
| 15–20 | [Fetch、download](./EffectHandlerNative.cj#L26-L36)、[stopOnTimeout、backupTest](./EffectHandlerNative.cj#L85-L108) | 主站超时。直接给出 `None` 会结束整个测试调用，`resume with None` 让下载函数继续请求备站。 |
| 21–24 | [Step、Script、append、probe](./EffectHandlerNative.cj#L114-L151) | 用已知回答重放下载，遇到第一个尚无回答的请求就停下。 |
| 25–26 | [describe](./EffectHandlerNative.cj#L153-L160)、[三次调用](./EffectHandlerNative.cj#L291-L294) | 依次传入空清单、一项回答、两项回答，观察主站请求、备站请求和最终结果。 |
| 27–29 | [fetchAsync、drive、show、complete](./EffectHandlerNative.cj#L171-L201)、[requireTrue](./EffectHandlerNative.cj#L229-L231)、[调用与断言](./EffectHandlerNative.cj#L295-L302) | 每次 `complete` 触发一次回调。断言检查下一次请求发给谁，以及下载是否结束。 |
| 30–31 | [visit](./EffectHandlerNative.cj#L162-L169)、[countPaths](./EffectHandlerNative.cj#L221-L227) | 三条路径依次输出 `Some(v2)`、`Some(v2)`、`None`。前两条路径取得相同版本，来源不同。 |
| 32 | [noRetry](./EffectHandlerNative.cj#L110-L112)、[回归测试](./EffectHandlerNative.cj#L286-L290) | 删掉重试后仍能遍历全部现有路径。单独测试“仅备站可用时也要拿到 v2”，就能发现遗漏。 |
| 33–35 | [timeoutRate、risk](./EffectHandlerNative.cj#L203-L219)、[check.sh](./check.sh) | 主站超时率为 10%，转到备站后仍超时的概率为 20%，两站都超时的概率为 2%。 |
| 36–40 | [load、withCache](./EffectHandlerNative.cj#L49-L77)、[simulate](./EffectHandlerNative.cj#L38-L47)、[eachPath](./EffectHandlerNative.cj#L79-L83)、[两种嵌套顺序](./EffectHandlerNative.cj#L311-L318) | 固定三轮网络条件。第三轮断网时，每轮新建缓存读到 v1，三轮共享缓存读到 v2。 |
| 41–43 | [ignoreWrite、stage](./EffectHandlerNative.cj#L233-L251)、[accept、reject](./EffectHandlerNative.cj#L319-L328) | 只跳过写入，`load` 仍会返回 v2。拒绝新版时直接返回 v1，才能跳过 `return data`。校验通过也没有实际写盘。 |
| 44–45 | [Send、sendAll、previewAll](./EffectHandlerNative.cj#L253-L274) | `resume with false` 让循环继续，同时跳过计数。预览列出 Ada、Lin、Kai，发送数为 0。 |
| 46 | 静态效应类型 | `! {Console}` 和 `! {Console, Mail}` 是教学伪代码，仓颉 1.2.1 不使用这两种标注。 |
| 47 | 回顾 | 回到同一个请求点，比较直接结束、稍后继续和尝试不同回答会改变哪些结果。 |

### 第 21–29 页怎样重放一次下载

`plan` 按请求发生的先后保存回答。每次调用 `probe(plan)`，都会新建一个从第一项开始读取的 `Script` 对象 `script`，再从头运行 `download()`。处理器遇到 `Fetch` 时，若清单还有回答，就用 `resume with script.next()` 交回下一项。若清单已经读完，就返回 `Need(host, k)`。下载正常结束时，`Done` 包住最终结果。

| 本轮调用 | 本轮得到的 `Step` | 程序走到了哪里 |
| --- | --- | --- |
| `probe([])` | `Need("primary", k1)` | 尚无回答，等待主站。 |
| `k1(None)` 等价于 `probe([None])` | `Need("backup", k2)` | 主站已经回答超时，程序转向备站。 |
| `k2(Some("v2"))` 等价于 `probe([None, Some("v2")])` | `Done(Some("v2"))` | 两次请求都有回答，下载完成。 |

表中用 `k1`、`k2` 区分两次拿到的普通函数。原生示例用 `describe` 打印三次 `probe` 的结果。各自的 `k` 用 `append` 把新回答加到清单副本末尾，再调用 `probe`。每份原生续延至多恢复一次。重新调用 `k1` 并交回成功值，程序会直接结束，根本不会请求备站。

**为什么重跑没有重复发出网络请求？** `let root = probe([])` 取得第一个问题。`drive(root)` 只为尚无回答的 `Need` 调用 `fetchAsync`。实验里的 `fetchAsync` 只登记回调，`complete(None)` 先清空等待位置，再调用回调。重放时，处理器从清单里取出主站的超时回答，所以只为备站登记新回调。再调用 `complete(Some("v2"))`，`show` 就会显示最终结果。

重放要求同样的回答能重现同样的请求顺序。若代码直接联网或写文件，重跑可能重复这些操作。本例只重放发出 `Fetch` 的 `download()`。包含缓存读写的 `load()` 另用 `simulate` 模拟下载、`withCache` 管理内存状态。

### 第 33–35 页增加镜像站

`check.sh` 在临时副本里改写 `download()`，让两站都超时的请求再试镜像站。`probe`、`visit` 和 `risk` 保持原样，完整路径从 3 条变成 4 条。假设到达镜像站后仍有 25% 的请求超时，读旧缓存的概率就从 2% 降到 0.5%。这些概率来自题设。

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
