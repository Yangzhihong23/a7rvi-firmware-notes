# 机身与 CFexpress 卡如何形成实际写速

CFexpress Type A 使用单通道 PCIe 承载 NVMe。插卡后，机身和卡建立 PCIe 链路，再由 NVMe 及上层文件系统处理数据。显式配置、训练结果和照片持续写速对应三个不同的观测点。[CompactFlash Association 的 CFexpress 4.0 说明](https://compactflash.org/wp-content/uploads/2023/08/2023-08-21_CFexpress_4.0_Press_Release.pdf)

```mermaid
flowchart TD
    A["插卡检测与复位"] --> B["主机设定目标代际"]
    C["卡端能力"] --> D["PCIe 链路训练"]
    B --> D
    D --> E["当前速率与协商宽度"]
    E --> F["枚举与 NVMe 队列"]
    F --> G["文件系统与照片异步写入"]
```

该图表示从识别卡到提交写入的概念顺序。设备枚举期间也可能再次请求提速或重新训练。两端有效能力、目标设置和链路训练共同决定最终代际与宽度。只知道卡支持 CFexpress 4.0，仍需要核对机身端与实际协商结果。

## 固件和公开源码可核验的地方

| 观测点 | 字段或路径 | 能说明什么 |
| --- | --- | --- |
| 能力 | `LnkCap` 与 `LnkCap2` 支持速率向量 | 读取两端能力。Sony 的 DesignWare 初始化代码也可能修改主机侧能力字段，需注明读数时点。 |
| 目标 | `LnkCtl2.Target Link Speed` | `pcie_dwc_set_speed()` 有 8 和 16 GT/s 的映射，可向驱动发起速率变更。 |
| 当前状态 | `LnkSta.Current Link Speed` 与 `Negotiated Link Width` | `pcie_dwc_get_speed()` 从链路状态解码包括 8 和 16 GT/s 的当前代际。固件媒体组件也有 `currentLinkSpeed` 和 `negotiatedLinkWidth` 诊断字段。 |
| 写入吞吐 | NVMe 队列、媒体层提交和完成回调 | 需要给出写入总字节和持续时间。写速受协议、文件系统、卡内缓存、持续写入能力和机身写入策略影响。 |

公开源码定位在 `drivers/pci/controller/dwc/pcie-lin.c` 的 `pcie_dwc_set_speed()`、`pcie_dwc_get_speed()`，以及 `pcie-designware.c` 的 `dw_pcie_link_set_max_speed()`。另可查看 `drivers/nvme/host/pci.c` 的探测、队列初始化与请求提交路径。[Sony 开源组件目录](https://oss.sony.net/Products/Linux/DI/ILCE-7RM6_Ver102.html) · [Linux PCIe 寄存器定义](https://github.com/torvalds/linux/blob/v5.15/include/uapi/linux/pci_regs.h)

## 驱动追踪过程

| 检查点 | 怎样定位 | 可验证的行为 |
| --- | --- | --- |
| 写目标 | `pcie-lin.c:1798–1872`，从 `pcie_dwc_set_speed()` 的代际分支追到 DBI 寄存器操作 | Gen3 和 Gen4 选择不同的 TLS 值，更新 `LNKCTL2` 后发起速率变更。此处的返回值与链路状态应分开保存。 |
| 读状态 | `pcie-lin.c:1877–1921`，查看 `pcie_capability_read_word()` 的寄存器参数 | 从 `LNKSTA` 取值并按当前速率字段解码。连接实测时也应读取协商宽度。 |
| 核对报告对象 | 将该卡的 NVMe 设备映射到对应上游 Root Port，按卡槽分别记录 | 插卡前后和写入过程中各读一次。这样能区分启动预置、训练之后的当前值，以及可能出现的再次训练。 |

受标注为原厂固件 1.02 的媒体库诊断里，`currentLinkSpeed` 与 `negotiatedLinkWidth` 一同出现。现有资料还需要同机、同卡、同槽下的实际读数，才能把代码里的这些字段和真实卡槽表现对上。

## x1 链路上限与实拍写速

| 链路 | 每通道传输率 | 单向编码后理论上限 |
| --- | ---: | ---: |
| PCIe Gen3 ×1 | 8 GT/s | 约 985 MB/s |
| PCIe Gen4 ×1 | 16 GT/s | 约 1,969 MB/s |

用 `GT/s × (128/130) ÷ 8` 计算每通道的十进制 GB/s，表中换算成 MB/s。这个上限尚未扣除 PCIe、NVMe 和文件系统等开销。驱动能解读 16 GT/s，表明代码能读出这种状态。A7R VI 卡槽是否实际出现该状态仍待实机记录。

拍摄控制中已经看到申请 RAW 缓冲失败后的重试路径，以及记录层异步写入完成后更新计数的路径。高速连拍的第一段峰值受机内缓冲吸收，缓冲持续积压后才更明显受卡速影响。要把协商代际和写速对上，应使用同一机身卡槽，分别测量启动峰值、持续写入和缓存排空。电脑读卡器上的 `LnkSta` 只对应读卡器那条链路。
