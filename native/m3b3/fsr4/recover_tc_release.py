"""Rebuild the timecycle table embedded in the public official v1.0.0 ELF.
The output is a local build input, not a standalone release asset.
"""
from pathlib import Path
import hashlib
import struct
import sys
from recover_f4_release import Module, RELEASE_SHA256

ENTRY_OFFSET = 0x13FEA50
ENTRY_COUNT = 0x4538
CYCLE_OFFSET = 0x1421410
CYCLE_COUNT = 27
VAR_OFFSET = 0x1421480
VAR_COUNT = 41


def recover(payload):
    if hashlib.sha256(payload).hexdigest() != RELEASE_SHA256:
        raise ValueError("SHA-256 does not match the official v1.0.0 ELF")
    module = Module(payload).data
    cycles = struct.unpack_from(f"<{CYCLE_COUNT}I", module, CYCLE_OFFSET)
    variables = dict(struct.unpack_from("<H2xI", module, VAR_OFFSET + 8 * i) for i in range(VAR_COUNT))
    entries = [struct.unpack_from("<HBBHH", module, ENTRY_OFFSET + 8 * i) for i in range(ENTRY_COUNT)]
    if len(set(cycles)) != CYCLE_COUNT or len(variables) != VAR_COUNT:
        raise ValueError("Unexpected lighting table")
    if {entry[0] for entry in entries} != set(variables) or {entry[1] for entry in entries} != set(range(CYCLE_COUNT)):
        raise ValueError("Lighting table index mismatch")
    label = b"NH9iG-vi11"
    if label + b"\0" not in module:
        raise ValueError("Lighting table label not found")
    result = bytearray(struct.pack("<4sIII32s", b"TCTG", 1, ENTRY_COUNT, 0, label))
    seen = set()
    for var, cycle, rs, mod_half, game_half in entries:
        region, sample = rs >> 4, rs & 15
        key = (var, cycle, region, sample)
        if var >= 1407 or cycle >= CYCLE_COUNT or region >= 2 or sample >= 13 or mod_half == game_half or key in seen:
            raise ValueError("Invalid or duplicated lighting entry")
        seen.add(key)
        result += struct.pack("<IIHBBHH", cycles[cycle], variables[var], var, region, sample, mod_half, game_half)
    return result


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: recover_tc_release.py <official-v1.0.0.elf> <local-output.tctg>")
    result = recover(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_bytes(result)
    print(f"Recovered {ENTRY_COUNT} lighting entries, {CYCLE_COUNT} cycles, {VAR_COUNT} variables; SHA-256 {hashlib.sha256(result).hexdigest()}")


if __name__ == "__main__":
    main()
