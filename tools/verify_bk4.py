"""Verify the A7R VI 1.02 BK4 storage-setting bytes without modifying input files."""

import argparse
import csv
from pathlib import Path
import struct
import sys


BANK_OFFSETS = (0, 0x11C000)
RECORD_ID = 0x00280030
FIELD_OFFSET = 0x06
FIELD_LENGTH = 4


def read_record(bank):
    if bank[12:16] != b"BK4\0":
        raise ValueError("BK4 header missing")

    subsystem_count, _, data_offset, data_size = struct.unpack_from("<IIII", bank, 16)
    data_end = data_offset + data_size
    checksum = struct.unpack_from("<I", bank, 32)[0]
    if data_end > len(bank) or sum(bank[:32]) + sum(bank[36:data_end]) != checksum:
        raise ValueError("BK4 checksum mismatch or truncated data")

    subsystem, item = divmod(RECORD_ID, 0x10000)
    if subsystem >= subsystem_count:
        raise ValueError("storage subsystem missing")
    count, first = struct.unpack_from("<HI", bank, 256 + subsystem * 6)
    entry = 256 + 6 * (subsystem_count + first + item)
    if item >= count or entry + 6 > data_offset:
        raise ValueError("storage record directory entry missing")

    _, pointer = struct.unpack_from("<HI", bank, entry)
    if pointer == 0xFFFFFFFF:
        raise ValueError("storage record is absent")
    size, offset = pointer >> 24, pointer & 0xFFFFFF
    if not data_offset <= offset < data_end:
        raise ValueError("storage record offset outside data")
    if size == 0xFF:
        size = struct.unpack_from("<H", bank, offset)[0]
        offset += 2
    elif size == 0:
        size = struct.unpack_from("<H", bank, offset)[0]
        offset += 4
    if size != 128 or offset + size > data_end:
        raise ValueError("unexpected storage record size")

    field = offset + FIELD_OFFSET
    return size, bank[field:field + FIELD_LENGTH]


def profile_rows(folder):
    profiles = sorted(folder.rglob("*.bin"))
    if not profiles:
        raise ValueError("no configuration .bin files found")
    for profile in profiles:
        data = profile.read_bytes()
        for number, offset in enumerate(BANK_OFFSETS, start=1):
            try:
                size, values = read_record(data[offset:])
            except (ValueError, struct.error) as error:
                raise ValueError(f"{profile.name} bank {number}: {error}") from error
            yield (
                profile.name, number, f"0x{offset:06X}", "valid",
                f"0x{RECORD_ID:08X}", size, f"0x{FIELD_OFFSET:02X}", values.hex(" ").upper(),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="extracted 0110_backup folder")
    args = parser.parse_args()
    try:
        rows = list(profile_rows(args.folder))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow((
        "profile", "bank", "bank_offset", "checksum", "record_id", "record_size",
        "field_offset_in_record", "raw_bytes",
    ))
    writer.writerows(rows)


if __name__ == "__main__":
    main()
