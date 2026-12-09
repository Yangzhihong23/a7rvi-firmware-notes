# CFexpress 两槽的 Gen3 配置

1.02 更新包的 `0110_backup` 有 **14 份区域或交付配置文件**。每份文件在 `0x000000` 和 `0x11C000` 各有一段可通过校验的 BK4，共 **28 段备份**。文件包含两份 `ALLLANG` 配置，计数单位是配置文件和 BK4 段。

| 核验项 | 结果 |
| --- | --- |
| 配置文件 | 14 份 |
| BK4 | 28 段通过校验 |
| 记录号 | `0x00280030`，各段数据长度 128 字节 |
| 记录内位置 | 从偏移 `0x06` 起的 4 字节 |
| 读出值 | 28 段一致，`03 01 03 01` |
| 字段解释 | 现有分析将两组 `03 01` 分别解释为两个卡槽的 `Gen3 ×1` 预置值 |

四个字节可从原始记录复核。卡槽字段的解释沿用既有固件追踪，仍需要设置消费者的调用链确认。记录证明的是更新包内的持久化配置，实际启动时的目标和链路状态还需逐槽观测。

## 与启动参数和驱动的关系

本版机内 `kemco.txt` 只为 CH0 指定了 `pcie.speed0=1`，同时为 CH1／CH2 配置插卡检测及复位。已核对的 `linux.dtb` 中，CH1／CH2 均启用，且这两个节点无 `max-link-speed` 属性。依据插卡 GPIO 和设备树，CH1／CH2 是卡槽通道候选。实体卡槽与通道的顺序待验证。

公开驱动 `pcie-lin.c` 正常启动时先读通道参数，再回退到设备树。DesignWare 公共代码在有有效目标代际时设置目标字段。接下来需要把 **BK4 记录 → 机身读取者 → 驱动目标速率** 连起来，才能确定 Gen3 预置值何时生效。[Sony 1.02 开源组件目录](https://oss.sony.net/Products/Linux/DI/ILCE-7RM6_Ver102.html)

## 只读复核

已有官方 1.02 更新包的离线目录时，用 Python 3 运行以下检查。脚本按 BK4 目录查记录、校验每段并输出 CSV。

```bash
python tools/verify_bk4.py /path/to/firmware-unpacked/0110_backup
```

随仓库提供 [28 段核验结果](../data/bk4-gen3.csv)。BK4 布局参考公开的只读解析器，A7R VI 的段偏移依本次数据核对。[BK4 布局参考](https://github.com/leogenot/sony-a7iv-feature-research/blob/main/scripts/bk4.py)
