# 给照片改名，为什么要用效应处理器？

相册原有山景 `01.jpg`。现在要导入海景 `01.jpg` 和猫照 `02.jpg`。不能覆盖已有照片。重名时，程序从原编号往后找第一个空号，让你选“另存”或“跳过”。假如要保留三张照片，至少得改几个名字？

先亲自选一遍，再让同一段导入代码替你比较两种顺序。实验只操作内存中的相册，不读取或改动你的照片，也不会发送邮件。

## 快速上手

在 Linux x86_64 安装[仓颉 1.2.1](https://cangjie-lang.cn/download/1.2.1)，进入本目录。将第一行路径换成 SDK 的实际路径。

```bash
source /path/to/cangjie/envsetup.sh
cjc -v
bash check.sh --play
```

脚本在临时目录编译实验，完成后清理。需 Bash、GNU coreutils、sed、diff 和 curl。默认从[仓颉扩展标准库](https://github.com/cangjielanguage/cangjie_stdx/tree/5dbb8184d13ce512e8751bd895857508a32899a5/src/stdx/effect)获取三个源文件，验证 SHA-256，再用 `--experimental --enable-eh` 编译。已有对应版本源码时，可在运行脚本前设置 `export STDX_SRC=/path/to/cangjie_stdx/src/stdx/effect`，跳过联网下载。

## 第一次实验，返回上一步

按下表顺序输入，每行按一次回车。终端中 Mountain、Sea、Cat 分别表示山景、海景和猫照。预览按 01、02、03 的顺序显示，`-` 表示该编号空着。

| 输入 | 观察接下来的变化 |
| --- | --- |
| `save` | 海景改用 02，程序询问能否把猫照改为 03。 |
| `back` | 回到海景的问题。 |
| `skip` | 跳过海景后，猫照可直接用 02。原来要问的第二个问题消失了。 |
| `accept` | 接受预览，结果为 `Mountain, Cat, -`。 |

也可以在预览时输入 `back`。输入 `cancel` 或结束输入会放弃整批预览。每次启动都从初始状态开始，`accept` 只影响这次进程里的内存对象。

## 第二次实验，能少改一个名字吗？

```bash
bash check.sh --play
bash check.sh --play --cat-first
```

每轮遇到重名就输入 `save`，出现预览后输入 `accept`。

| 导入顺序 | 01.jpg | 02.jpg | 03.jpg | 改名数 |
| --- | --- | --- | --- | ---: |
| 先海景 | 山景 | 海景 | 猫照 | 2 |
| 先猫照 | 山景 | 猫照 | 海景 | 1 |

第一轮，海景抢先占用了猫照原本可以沿用的文件名。第二轮，猫照先保住原名，海景自动找到 03。山景和海景原名相同，因此至少有一张要改名。第二轮达到了这个下限。

## 对照课件读源码

先打开 [EffectHandlerNative.cj](EffectHandlerNative.cj)。从 `importOne` 开始，看它怎么找空号，再沿着下面的顺序看不同的处理器怎样接手。

| 页码 | 函数或类型 | 值得观察的地方 |
| --- | --- | --- |
| 13–14 | `endHere`、`resumeHere` | 同样给出 2，加法是否继续决定结果是 2 还是 12。 |
| 15–20 | `importOne`、`importAll`、`withAlbum`、`skipAll`、`cancelAll` | `resume with false` 只跳过一张。直接返回 `false` 会跳过整批剩余工作。 |
| 21–24 | `cancelOnCat`、`staged` | 直接写入时，第二问取消仍留下海景。让查询和保存共用一份草稿，取消后原相册只剩山景。 |
| 25–29 | `Step`、`probe`、`checkBack`、`play` | 每遇到一个没有答案的问题，返回 `Need`。界面保留这个问题，随时可以换一个答案再算。 |
| 30–35 | `visit`、`countComplete`、`cost`、`minCost`、`recommend` | 同一棵选择树，既可以列举预览，又可以统计可行方案，还可以按改名数选最优顺序。 |
| 36 | [EffectHandlerLab.cj](EffectHandlerLab.cj) 中的 `walk` | 普通仓颉用闭包显式保存待处理列表、索引和相册状态。这个版本无须重放。 |
| 37–38 | `sendAll`、`previewAll` | 预览打印三个名字，计数仍是 0。第 39 页的效应类型标注只用于讲解。 |

### 三处容易混淆的地方

- **界面等待和原生恢复**。仓颉 1.2.1 的一份原生续延至多恢复一次。`Need` 里的 `k` 是普通函数，记住回答和顺序。每次调用都在新草稿上重跑，消费完已有回答后再提问。见 [Capturing the Future by Replaying the Past](https://doi.org/10.1145/3236771)。
- **取消和撤销写入**。在 `cancelOnCat` 中，直接返回会跳过余下的导入。在交互模式下，程序已经返回了问题或预览，`cancel` 可以直接丢弃草稿。两者都不会自动撤回已发生的真实写入。
- **完整路径和不同相册**。两种顺序分别有 3 条和 2 条路径，都跳过海景时会出现相同的相册。取消不产生完成路径。缺任一照片就记为不可行。本例只有两张新照片，实际改名次数最多为 2，所以用 3 表示不可行。

## 自动验证

```bash
bash check.sh
```

脚本分别编译两个含 `main` 的源文件，核对 [native.expected](native.expected) 和 [lab.expected](lab.expected)，逐项比对两种实现的五条完成路径，再检查六种终端交互，包括返回重选、取消、改变输入顺序和提前结束输入。

可以在副本里将 `staged` 的 `original.snapshot()` 改成 `original` 再运行。取消时，原相册也会出现海景，相关断言会失败。实验由此区分了“换一个变量名”和“隔离写入”。

本例固定为三张不同的照片和三个可用编号。重放要求输入顺序和初始状态可复现，所有会影响以后的读写都要隔离。真实大相册可先对文件名等元数据做规划，确认后再执行文件操作。还需单独处理并发修改、写入失败和崩溃恢复。冲突多时穷举成本增长很快，适合用这个小实验研究控制流，不宜直接照搬成批量文件工具。

