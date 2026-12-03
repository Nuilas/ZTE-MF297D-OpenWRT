#!/usr/bin/env python3
"""Safe opt-in patcher for ZTE MF297D QCN6122 5 GHz BDF/caldata TX power tables.

Raises the 5 GHz target power entries (0x47be..0x4cb2) in Qualcomm QCN6122
board.bin / cal-ahb-b00a040.wifi.bin files from the stock bdwlan.b60 ceiling
(0x20..0x3e = 8.0-15.5 dBm/chain, ~18.5 dBm total) to a safer hardware ceiling
(default +4.0 dB, capped at 19.5 dBm/chain = ~22.5 dBm 2x2 MIMO) and updates
the 16-bit XOR checksum at offset 0x0a..0x0b so xor16 == 0xFFFF.
"""

from __future__ import annotations

import argparse
import hashlib
import math
import pathlib
import struct
import sys

EXPECTED_SIZE = 131072
CHECKSUM_OFFSET = 0x0A
TARGET_POWER_START = 0x47BE
TARGET_POWER_END = 0x4CB2  # inclusive
STOCK_MIN_ENTRY = 0x01
STOCK_MAX_ENTRY = 0x3E  # 15.50 dBm/chain
HARD_CAP_STEPS = 0x54   # 21.00 dBm/chain (~24.0 dBm 2x2 MIMO)


def compute_xor16(buf: bytes | bytearray) -> int:
    """Compute little-endian 16-bit XOR over the full BDF buffer."""
    acc = 0
    for off in range(0, len(buf) - (len(buf) % 2), 2):
        acc ^= struct.unpack_from("<H", buf, off)[0]
    return acc


def dbm_to_quarter_steps(dbm: float, name: str) -> int:
    """Validate and convert a dB/dBm value into exact 0.25 dB steps."""
    scaled = dbm * 4.0
    steps = round(scaled)
    if not math.isclose(scaled, steps, abs_tol=1e-6):
        raise ValueError(f"{name} must be a multiple of 0.25 (got {dbm})")
    return steps


def validate_bdf(data: bytes) -> int:
    """Verify BDF size and 16-bit XOR checksum, returning current checksum word."""
    if len(data) != EXPECTED_SIZE:
        raise ValueError(f"Expected {EXPECTED_SIZE} bytes, got {len(data)}")
    if compute_xor16(data) != 0xFFFF:
        raise ValueError(
            f"Invalid BDF XOR16 checksum (expected 0xffff, got {compute_xor16(data):#06x})"
        )
    return struct.unpack_from("<H", data, CHECKSUM_OFFSET)[0]


def patch_target_power_table(
    data: bytes, boost_steps: int, max_steps: int
) -> tuple[bytes, dict[str, int]]:
    """Apply boost_steps to low-power 5 GHz target entries and update checksum."""
    buf = bytearray(data)
    before_vals: list[int] = []
    after_vals: list[int] = []

    for off in range(TARGET_POWER_START, TARGET_POWER_END + 1):
        val = buf[off]
        if STOCK_MIN_ENTRY <= val <= STOCK_MAX_ENTRY:
            new_val = min(val + boost_steps, max_steps)
            before_vals.append(val)
            after_vals.append(new_val)
            buf[off] = new_val

    if not before_vals:
        raise ValueError("No stock target power entries (0x01..0x3e) found to patch")

    struct.pack_into("<H", buf, CHECKSUM_OFFSET, 0x0000)
    new_cksum = compute_xor16(buf) ^ 0xFFFF
    struct.pack_into("<H", buf, CHECKSUM_OFFSET, new_cksum)

    patched = bytes(buf)
    if compute_xor16(patched) != 0xFFFF:
        raise AssertionError("Post-patch XOR16 checksum verification failed")

    stats = {
        "modified": len(before_vals),
        "before_min": min(before_vals),
        "before_max": max(before_vals),
        "after_min": min(after_vals),
        "after_max": max(after_vals),
        "new_cksum": new_cksum,
    }
    return patched, stats


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify or conservatively patch QCN6122 5 GHz BDF/caldata TX power."
    )
    parser.add_argument("input_file", type=pathlib.Path, help="Input 131072-byte BDF/caldata file")
    parser.add_argument(
        "-o",
        "--output",
        type=pathlib.Path,
        help="Output path for patched file (must differ from input_file)",
    )
    parser.add_argument(
        "--boost-db",
        type=float,
        default=4.0,
        help="TX power increase per chain in dB, 0.25 step (0.25..6.0, default: 4.0)",
    )
    parser.add_argument(
        "--max-chain-dbm",
        type=float,
        default=19.5,
        help="Per-chain ceiling in dBm, 0.25 step (15.5..21.0, default: 19.5)",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify file size, XOR16 checksum, and target power range",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    in_path: pathlib.Path = args.input_file
    if not in_path.is_file():
        print(f"Error: input file not found: {in_path}", file=sys.stderr)
        return 1

    try:
        raw = in_path.read_bytes()
        orig_cksum = validate_bdf(raw)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    orig_sha = hashlib.sha256(raw).hexdigest()
    print(f"Input : {in_path} ({len(raw)} bytes, cksum@0x0a={orig_cksum:#06x}, xor16=0xffff)")
    print(f"SHA256: {orig_sha}")

    if args.verify_only:
        vals = [
            b
            for b in raw[TARGET_POWER_START : TARGET_POWER_END + 1]
            if STOCK_MIN_ENTRY <= b <= HARD_CAP_STEPS
        ]
        if vals:
            print(
                f"5G target range (0x47be..0x4cb2 non-zero): "
                f"min={min(vals):#04x} ({min(vals)*0.25:.2f} dBm/chain), "
                f"max={max(vals):#04x} ({max(vals)*0.25:.2f} dBm/chain)"
            )
        return 0

    if args.output is None:
        print("Error: --output is required unless --verify-only is set", file=sys.stderr)
        return 1

    out_path: pathlib.Path = args.output
    if out_path.exists() and out_path.resolve() == in_path.resolve():
        print("Error: refusing in-place overwrite; choose a separate --output path", file=sys.stderr)
        return 1

    try:
        boost_steps = dbm_to_quarter_steps(args.boost_db, "--boost-db")
        max_steps = dbm_to_quarter_steps(args.max_chain_dbm, "--max-chain-dbm")
        if not (1 <= boost_steps <= 24):
            raise ValueError("--boost-db must be between 0.25 and 6.0 dB")
        if not (STOCK_MAX_ENTRY <= max_steps <= HARD_CAP_STEPS):
            raise ValueError("--max-chain-dbm must be between 15.5 and 21.0 dBm")
        patched, stats = patch_target_power_table(raw, boost_steps, max_steps)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(patched)
    out_sha = hashlib.sha256(patched).hexdigest()

    print(
        f"Patched {stats['modified']} bytes in 0x47be..0x4cb2: "
        f"{stats['before_min']:#04x}..{stats['before_max']:#04x} "
        f"({stats['before_min']*0.25:.2f}..{stats['before_max']*0.25:.2f} dBm/chain) -> "
        f"{stats['after_min']:#04x}..{stats['after_max']:#04x} "
        f"({stats['after_min']*0.25:.2f}..{stats['after_max']*0.25:.2f} dBm/chain)"
    )
    print(f"Output: {out_path} (new cksum@0x0a={stats['new_cksum']:#06x}, xor16=0xffff)")
    print(f"SHA256: {out_sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
