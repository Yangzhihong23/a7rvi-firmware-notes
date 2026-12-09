# Sony α7R VI firmware 1.02 research notes

[简体中文](README.md)

**[Download the A7R VI 1.02 research package · v0.2.0 ZIP](https://raw.githubusercontent.com/Yangzhihong23/a7rvi-firmware-notes/downloads/A7R-VI-1.02-Research-Notes-v0.2.0.zip)** · [Release notes](https://github.com/Yangzhihong23/a7rvi-firmware-notes/releases/tag/v0.2.0)

Independent analysis of the official ILCE-7RM6 firmware 1.02 update. The notes cover lens-dependent burst rates, autofocus and detection scheduling, and CFexpress Type A storage. The detailed notes linked below are in Simplified Chinese.

## Findings and open questions

| Topic | Evidence in this repository | Open question |
| --- | --- | --- |
| [Lens compatibility and burst timing](docs/01-lens-and-burst.md) | Sony publishes 30, 20, and 15 fps AF-C lens groups. Static analysis identifies lens information retrieval and Hi+ request encoding. Isolated emulation shows how the longer of two intervals is selected and how 66 ms maps to speed code 15. | Where does changing the attached lens affect the request or interval, and which interval ultimately controls physical exposures? |
| [Autofocus](docs/02-autofocus.md) | A local AF processing branch can recompute a result or reuse existing data. The trigger, new result, lens movement, and image capture can be timed as separate events. | Does lens identity or RAW format change the maximum rate at the same AF calculation entry point? |
| [AE and AED](docs/03-ae-and-aed.md) | A detection request can start directly or wait. The isolated comparison skips a deferred request once its wait counter reaches the test threshold. | How often does this happen on the camera, and where are the resulting exposure parameters applied? |
| [CFexpress configuration](docs/04-cfexpress-gen3.md) | All 28 checksummed BK4 banks across 14 profile files contain the same four bytes at the same record offset. Under the working field interpretation, they represent two Gen3 ×1 presets. | Which component reads the preset and passes the target speed to the driver? |
| [PCIe negotiation and write throughput](docs/05-link-and-write-throughput.md) | The published driver provides distinct target-speed and negotiated-link readings. NVMe requests and camera buffering also affect sustained file throughput. | What speed and width does each physical slot negotiate, and what sustained write rate follows? |

## Reproduce the configuration check

Run this read-only check against the extracted `0110_backup` directory from the official 1.02 update:

```bash
python tools/verify_bk4.py /path/to/firmware-unpacked/0110_backup
```

The [reference CSV](data/bk4-gen3.csv) lists the bank offsets, checksum results, and verified bytes. The [Chinese README](README.md#分析对象与复核) identifies the input by size and SHA-256. The original firmware is available through [Sony support](https://service.sony.com.cn/download/firm/00003255.html).

Version 0.2.0 adds the analysis trail behind each finding, including diagnostic-string references, the Hi+ property and message flow, and selected PCIe driver reads and writes. The [CP instruction check](tools/reproduce_cpapp_checks.py) reproduces the exposure-marker conversion and the AED wait comparison using an original 1.02 `cpapp-b.bin`. It requires Python and Unicorn 2.1.4.

For comparisons, include the body firmware, relevant lens or card details, capture settings, and the event you measured. Timing traces are most useful when a single variable changes between runs. Please remove device serial numbers from shared logs.
