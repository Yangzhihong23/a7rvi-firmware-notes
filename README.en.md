# Sony α7R VI firmware 1.02 research notes

[简体中文](README.md)

**[Download the A7R VI 1.02 research package (ZIP)](https://raw.githubusercontent.com/Yangzhihong23/a7rvi-firmware-notes/downloads/A7R-VI-1.02-Research-Notes.zip)** · [Release notes](https://github.com/Yangzhihong23/a7rvi-firmware-notes/releases/tag/v0.2.0)

Independent analysis of the official ILCE-7RM6 firmware 1.02 update. The notes cover lens-dependent burst rates, autofocus and detection scheduling, and CFexpress Type A storage. The detailed notes linked below are in Simplified Chinese.

## Findings and validation status

| Topic | Evidence in this repository | Remaining validation |
| --- | --- | --- |
| [Lens compatibility and burst timing](docs/01-lens-and-burst.md) | Sony publishes 30, 20, and 15 fps AF-C lens groups. Static analysis identifies lens information retrieval and Hi+ request encoding. Isolated emulation shows how the longer of two intervals is selected and how 66 ms maps to speed code 15. | The point where a lens changes the request or interval, and the interval that controls physical exposures. |
| [Autofocus](docs/02-autofocus.md) | The traced AF path has no fixed 60-to-30 Hz limiter. Interrupt or scheduler events advance processing, and a local branch can recompute a result or reuse existing data. | Event intervals, processing times, and publication rates under controlled capture conditions. |
| [AE and AED](docs/03-ae-and-aed.md) | A detection request can start directly or wait. The isolated comparison skips a deferred request once its wait counter reaches the test threshold. | The in-camera skip rate and exposure-parameter update point. |
| [Regional CFexpress presets](docs/04-cfexpress-gen3.md) | All 28 checksummed BK4 banks across 14 regional or shared profile files contain the same four bytes at the same record offset. Under the working field interpretation, they represent two Gen3 ×1 presets. | Runtime profile selection and the component that passes the target speed to the driver. |
| [PCIe negotiation and write throughput](docs/05-link-and-write-throughput.md) | The published driver provides distinct target-speed and negotiated-link readings. NVMe requests and camera buffering also affect sustained file throughput. | The speed, width, and sustained write rate of each physical slot. |

## Analysis workflow and evidence

- **Burst timing.** Trace `set_cap_mode` from the application enum to message offset `+0x12`, then check the corresponding capture-side copy with values 30 and 15. An isolated run starting at `0x0B776082` selects the longer interval. A 33 ms primary interval produces speed code 30. Pairing 33 ms and 66 ms produces 15 in either order. This gives two distinct places to observe when swapping lenses.
- **AF.** Resolve the `AfCalc` string address using the image load base, then follow its Thumb reference near `0x0B579246`. The observed cadence depends on interrupt or scheduler event timing, processing time, and capture timing. Timestamp the event, calculation entry, recomputation, new results, and lens commands separately. Counting only new results can miss calls that reuse cached data.
- **AED.** Follow the deferred start and send diagnostic strings to the wait comparison at `0x0B3B3538`. In the isolated check with a synthetic threshold of 10, wait 9 reaches the send branch and waits 10 and 11 reach the skip branch. An in-camera exposure-update trace is still needed.
- **Storage.** Validate both BK4 banks across the six `CX85300` and eight `CX85301` profile files. Locate record `0x00280030` and read four bytes at record offset `+0x06`. All 28 banks contain `03 01 03 01`, including both `ALLLANG` profiles. The tested regional and shared profiles therefore carry the same bytes, consistent with the working Gen3 ×1 interpretation for both slots. Verify the actual `LnkSta` speed and width on the target path and measure sustained writes after the camera buffer fills.

## Reproduce the configuration check

Run this read-only check against the extracted `0110_backup` directory from the official 1.02 update:

```bash
python tools/verify_bk4.py /path/to/firmware-unpacked/0110_backup
```

The [reference CSV](data/bk4-gen3.csv) lists the bank offsets, checksum results, and verified bytes. The [firmware checksum list (TXT)](firmware-checksums.txt) identifies the inputs. The original firmware is available through [Sony support](https://service.sony.com.cn/download/firm/00003255.html).

The [CP instruction check](tools/reproduce_cpapp_checks.py) reproduces 12 exposure-marker cases and three AED wait cases using an original 1.02 `cpapp-b.bin`. It requires Python and Unicorn 2.1.4. See the [Chinese README](README.md) for the full walkthrough, including the sources and limits of each measurement.

For comparisons, include the body firmware, relevant lens or card details, capture settings, and the event you measured. Timing traces are most useful when a single variable changes between runs. Please remove device serial numbers from shared logs.
