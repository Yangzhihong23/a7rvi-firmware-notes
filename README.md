# Sony A7R VI 1.02 固件研究笔记

[English](README.en.md)

**[下载 A7R VI 1.02 固件研究资料包 · v0.2.0](https://raw.githubusercontent.com/Yangzhihong23/a7rvi-firmware-notes/downloads/A7R-VI-1.02-Research-Notes-v0.2.0.zip)** · [版本说明](https://github.com/Yangzhihong23/a7rvi-firmware-notes/releases/tag/v0.2.0)

围绕 Sony α7R VI（ILCE-7RM6）官方 1.02 更新包，记录镜头兼容性、连拍时序、对焦与检测调度，以及 CFexpress Type A 存储链路。欢迎在 Issues 提交不同镜头、RAW 档位和卡槽的对照结果。

## 目前能确认什么

| 主题 | 已有证据 | 待验证 |
| --- | --- | --- |
| [镜头白名单与连拍](docs/01-lens-and-burst.md) | Sony 公布了 AF-C 的 30、20 和 15 张/秒镜头档位。固件可追到镜头信息读取、Hi+ 请求编码和两个间隔取较大值。 | 名单外镜头在哪一步触发 15 张/秒，实际曝光采用了哪个间隔。 |
| [AF 链条](docs/02-autofocus.md) | 已定位 AF 处理线索和局部重算／复用分支。 | 同一启动点的实机频率，以及镜头或 RAW 是否改变频率上限。 |
| [AE 与 AED 链条](docs/03-ae-and-aed.md) | AED 检测可直接发起，也可暂存后检查等待量。模拟复现了边界处跳过请求。 | 检测请求和新结果各自的频率，以及到 AE 曝光参数写回的完整调用链。 |
| [Gen3 配置](docs/04-cfexpress-gen3.md) | 14 份文件各有两段 BK4。28 段同一位置均为 `03 01 03 01`，按现有解释，两槽均预置 Gen3 ×1。 | BK4 字段由谁取用，何时交给 PCIe 驱动。 |
| [链路协商与写速](docs/05-link-and-write-throughput.md) | 公开内核源码有目标速率写入、当前速率读取和 NVMe 请求路径。 | 两槽的实机协商结果、持续写速和通道映射。 |

## 分析对象与复核

- 官方 `BODYDATA.DAT` 为 338,327,032 字节，SHA-256 为 `831fa09a2839840cd0066fec2cc7ad68c0bb574ecd28ecd4305a64690eb454e9`。[Sony 中国固件页面](https://service.sony.com.cn/download/firm/00003255.html)
- 拍摄控制镜像 `cpapp-b.bin` 为 19,746,528 字节，SHA-256 为 `f1dc9fc587584dd8c0785dddfab80941508ac992beb034465dfad86a19bd1ef0`。技术页注明文件偏移和映射虚拟地址。
- 内核部分以 Sony 为 ILCE-7RM6 1.02 发布的 Linux 5.15.179 源码为参考，并与固件启动数据对照。[Sony 开源组件目录](https://oss.sony.net/Products/Linux/DI/ILCE-7RM6_Ver102.html)

文中注明 Sony 公布的规格、静态数据流、原指令模拟和实拍现象。局部模拟使用构造输入，验证的是所选分支。仓库随附实验 CSV 与只读配置核验脚本，固件输入由读者从官方渠道自行获取。

核验脚本的运行方式见 [Gen3 配置复核](docs/04-cfexpress-gen3.md#只读复核)，对应的输出见 [28 段 BK4 核验表](data/bk4-gen3.csv)。

v0.2.0 补齐了从诊断字符串、交叉引用和字段读写追到结论的过程。可用 [局部指令复核脚本](tools/reproduce_cpapp_checks.py) 检查两个已定位分支，运行方法见 [曝光标记](docs/01-lens-and-burst.md#复跑曝光标记) 和 [AED 请求](docs/03-ae-and-aed.md#局部指令验证)。

## 提交对照结果

| 方向 | 建议记录 |
| --- | --- |
| 镜头与连拍 | 机身固件、镜头型号及固件、快门、AF 模式和优先级、连拍与 RAW 档。注明测速在缓冲满之前还是之后。 |
| AF 与 AED | 给出时间戳对应的事件，例如计算启动、新结果、检测请求或曝光。一次只变更镜头或 RAW 档。 |
| PCIe 与写速 | 卡槽、卡型号和容量、主机及卡端能力、目标代际、当前速率和宽度。若只有文件写速，注明写入字节、耗时和计时范围。 |

