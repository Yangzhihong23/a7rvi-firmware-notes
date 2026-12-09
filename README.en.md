# Sony α7R VI firmware 1.02 research notes

[简体中文](README.md)

**[Download the A7R VI 1.02 research package · v0.2.1 ZIP](https://raw.githubusercontent.com/Yangzhihong23/a7rvi-firmware-notes/downloads/A7R-VI-1.02-Research-Notes-v0.2.1.zip)** · [Release notes](https://github.com/Yangzhihong23/a7rvi-firmware-notes/releases/tag/v0.2.1)

Independent analysis of the official ILCE-7RM6 firmware 1.02 update. The notes cover lens-dependent burst rates, autofocus and detection scheduling, and CFexpress Type A storage. The detailed notes linked below are in Simplified Chinese.

## Findings and open questions

| Topic | Evidence in this repository | Open question |
| --- | --- | --- |
| [Lens compatibility and burst timing](docs/01-lens-and-burst.md) | Sony publishes 30, 20, and 15 fps AF-C lens groups. Static analysis identifies lens information retrieval and Hi+ request encoding. Isolated emulation shows how the longer of two intervals is selected and how 66 ms maps to speed code 15. | Where does changing the attached lens affect the request or interval, and which interval ultimately controls physical exposures? |
| [Autofocus](docs/02-autofocus.md) | A local AF processing branch can recompute a result or reuse existing data. The trigger, new result, lens movement, and image capture can be timed as separate events. | Does lens identity or RAW format change the maximum rate at the same AF calculation entry point? |
| [AE and AED](docs/03-ae-and-aed.md) | A detection request can start directly or wait. The isolated comparison skips a deferred request once its wait counter reaches the test threshold. | How often does this happen on the camera, and where are the resulting exposure parameters applied? |
| [CFexpress configuration](docs/04-cfexpress-gen3.md) | All 28 checksummed BK4 banks across 14 profile files contain the same four bytes at the same record offset. Under the working field interpretation, they represent two Gen3 ×1 presets. | Which component reads the preset and passes the target speed to the driver? |
| [PCIe negotiation and write throughput](docs/05-link-and-write-throughput.md) | The published driver provides distinct target-speed and negotiated-link readings. NVMe requests and camera buffering also affect sustained file throughput. | What speed and width does each physical slot negotiate, and what sustained write rate follows? |

## How the findings were reached

- **Burst timing.** Trace `set_cap_mode` from the application enum to message offset `+0x12`, then check the corresponding capture-side copy with values 30 and 15. An isolated run starting at `0x0B776082` selects the longer interval. A 33 ms primary interval produces speed code 30. Pairing 33 ms and 66 ms produces 15 in either order. This gives two distinct places to observe when swapping lenses.
- **AF.** Resolve the `AfCalc` string address using the image load base, then follow its Thumb reference near `0x0B579246`. Keep counts for calculation entry, recomputation, new results, and lens commands. Counting only new published results can miss calls that reuse cached data.
- **AED.** Follow the deferred start and send diagnostic strings to the wait comparison at `0x0B3B3538`. In the isolated check with a synthetic threshold of 10, wait 9 reaches the send branch and waits 10 and 11 reach the skip branch. An in-camera exposure-update trace is still needed.
- **Storage.** Validate both BK4 banks in each of 14 files, locate record `0x00280030`, and read four bytes at record offset `+0x06`. All 28 banks contain `03 01 03 01`. This supports the working Gen3 ×1 interpretation for both slots. Follow up by reading the actual `LnkSta` speed and width on the target path and measuring sustained writes after the camera buffer fills.

## Reproduce the configuration check

Run this read-only check against the extracted `0110_backup` directory from the official 1.02 update:

```bash
python tools/verify_bk4.py /path/to/firmware-unpacked/0110_backup
```

The [reference CSV](data/bk4-gen3.csv) lists the bank offsets, checksum results, and verified bytes. The [Chinese README](README.md#分析对象与复核) identifies the input by size and SHA-256. The original firmware is available through [Sony support](https://service.sony.com.cn/download/firm/00003255.html).

The [CP instruction check](tools/reproduce_cpapp_checks.py) reproduces 12 exposure-marker cases and three AED wait cases using an original 1.02 `cpapp-b.bin`. It requires Python and Unicorn 2.1.4. See the [Chinese README](README.md) for the full walkthrough, including the sources and limits of each measurement.

For comparisons, include the body firmware, relevant lens or card details, capture settings, and the event you measured. Timing traces are most useful when a single variable changes between runs. Please remove device serial numbers from shared logs.
