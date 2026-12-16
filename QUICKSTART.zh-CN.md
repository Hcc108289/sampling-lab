# Sampling Lab 中文快速开始

## 不安装，先学一节

解压经过核对的发布包，双击 **`lab/index.html`**。网页离线运行，不改现有站点，不登录、不记录你的答题数据。

1. 先拖时间格滑杆（键盘可用方向键）。采样率 10 Hz 就是每 0.1 秒记一笔，点之间没有自动测到的值。
2. 选一次「能确定／不能确定」，再叠上两条候选余弦。将采样率从 10 改为 20，观察同一题中两条候选的取样点是否仍相同。对照中的发信源没有被换掉。
3. 选择「去做独立迁移题」，填两项频率与理由才会显示核对内容。另有一题独立复习演练，可自行隔一阵打开。它不计时、不提醒、不记正式成绩，也不能证实你真的隔天掌握。

关掉脚本时，起始页仍有正文和样本表，练习页也能写完在纸上的答案后展开核对。图适用于无噪声、均匀采样、同相单位余弦。不要直接推广到任意相位、带噪信号或任意输入。

## 只在需要进度凭据时，从终端用

在可信源码目录，以 Python 3.12 或 3.13 构建与验证本地便携文件：

```sh
python -B tools/portable.py build . Athena.pyz
python -B tools/portable.py install Athena.pyz TRUSTED_SHA256 NEW_INSTALL_DIR
```

把 `TRUSTED_SHA256` 换成你可信的本地输出摘要或独立核对的摘要。之后换到**所有 Git 仓库与共享目录之外的私有位置**。记录、答卷和快照只留那里，不放进源码或安装目录。下面把路径和占位符换成真实路径及你自己的答案；有空格时保留引号。

```sh
python -B "/absolute/new-install-dir/Athena.pyz" init MY_LOCAL_LESSON
python -B "/absolute/new-install-dir/Athena.pyz" prompt MY_LOCAL_LESSON
python -B "/absolute/new-install-dir/Athena.pyz" answer MY_LOCAL_LESSON APPARENT_HZ
python -B "/absolute/new-install-dir/Athena.pyz" status MY_LOCAL_LESSON
```

按 `prompt` 指定的当前题面继续；判别题另写 `--source SOURCE_HZ`。独立题用 `--reason fold-to-band`、`subtract-once`、`remainder-is-source` 或 `unsure` 表达你的理由。反馈出现在提交之后，旧作答不会被覆盖。正式延时入口依赖该电脑的本地时钟，达到 24 小时才解锁。不能把这道题的结果当成真人学习提升或跨设备可信的留存证据；不想等时用单独的 `rehearse-delay`，它明确不生成计时证据。

复盘用 `verify`；另存用 `freeze WORKSPACE NEW_PRIVATE_DIR` 与 `restore SNAPSHOT NEW_WORKSPACE`。升级应用另装新目录。要卸载可用可信源码的 `python -B tools/portable.py uninstall INSTALL_DIR TRUSTED_SHA256`（只接受专用安装，不会删除答卷）。想重建网页时，从源码运行 `python -B examples/build_lesson.py ANOTHER_NEW_DIR`。
