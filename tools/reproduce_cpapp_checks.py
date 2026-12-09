"""Reproduce two isolated Thumb instruction checks on the stock A7R VI 1.02 image."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path
from struct import pack

from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB, Uc
from unicorn.arm_const import (
    UC_ARM_REG_CPSR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R2,
    UC_ARM_REG_R5,
    UC_ARM_REG_R6,
    UC_ARM_REG_R8,
)


BASE = 0x0AE00000
IMAGE_SHA256 = "f1dc9fc587584dd8c0785dddfab80941508ac992beb034465dfad86a19bd1ef0"
SCRATCH = 0x20000000
DATA = Path(__file__).resolve().parents[1] / "data"


def make_cpu(image):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    cpu.mem_map(BASE, (len(image) + 4095) & ~4095)
    cpu.mem_write(BASE, image)
    cpu.mem_map(SCRATCH, 0x10000)
    return cpu


def check_exposure_marker(cpu):
    current = SCRATCH
    state = SCRATCH + 0x1000
    associated = SCRATCH + 0x4000
    end = 0x0B7760B2
    with (DATA / "exposure-marker-tests.csv").open(encoding="utf-8-sig", newline="") as stream:
        for case in csv.DictReader(stream):
            secondary = case["secondary_ms"]
            cpu.reg_write(UC_ARM_REG_CPSR, 0x33)
            cpu.reg_write(UC_ARM_REG_R5, current)
            cpu.reg_write(UC_ARM_REG_R6, state)
            cpu.reg_write(UC_ARM_REG_R1, associated if secondary else 0)
            cpu.mem_write(current + 0xC94, pack("<I", int(case["primary_ms"])))
            cpu.mem_write(state, pack("<I", int(case["state"])))
            cpu.mem_write(associated + 0x4478, pack("<I", int(secondary or "0")))
            cpu.emu_start(0x0B776082 | 1, end, timeout=1_000_000, count=40)
            result = cpu.reg_read(UC_ARM_REG_R2)
            expected = int(case["result_r2"])
            if cpu.reg_read(UC_ARM_REG_PC) != end or result != expected:
                raise ValueError(f"unexpected exposure-marker output for {case}: {result}")
            print(f"exposure marker: {case['primary_ms']} / {secondary or '-'} ms -> {result}")


def check_aed_wait(cpu):
    destinations = {0x0B3B353A: "send", 0x0B3B356A: "skip"}

    def stop_at_branch(emulator, address, _size, _data):
        if address in destinations:
            emulator.emu_stop()

    hook = cpu.hook_add(UC_HOOK_CODE, stop_at_branch)
    try:
        for age, expected in ((9, "send"), (10, "skip"), (11, "skip")):
            cpu.reg_write(UC_ARM_REG_CPSR, 0x33)
            cpu.reg_write(UC_ARM_REG_R8, 100 + age)
            cpu.reg_write(UC_ARM_REG_R6, 0)
            cpu.reg_write(UC_ARM_REG_R1, 100)
            cpu.reg_write(UC_ARM_REG_R2, 0)
            cpu.reg_write(UC_ARM_REG_R0, 10)
            cpu.emu_start(0x0B3B352A | 1, 0, timeout=1_000_000, count=16)
            result = destinations.get(cpu.reg_read(UC_ARM_REG_PC))
            if result != expected:
                raise ValueError(f"unexpected AED branch at wait {age}: {result}")
            print(f"AED wait: {age}, test threshold 10 -> {result}")
    finally:
        cpu.hook_del(hook)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="stock 1.02 cpapp-b.bin")
    args = parser.parse_args()
    image = args.image.read_bytes()
    if sha256(image).hexdigest() != IMAGE_SHA256:
        parser.error("input SHA-256 does not match the stock A7R VI 1.02 image")
    cpu = make_cpu(image)
    check_exposure_marker(cpu)
    check_aed_wait(cpu)


if __name__ == "__main__":
    main()
