"""Recover the FSR4 generated C tables locally from the official v1.0.0 release.
Only accepts the exact reviewed upstream release; recovered binary data stays gitignored.
Usage: python recover_f4_release.py path/to/ps5-vicefx-1.0.0.elf [output-header]
"""
from pathlib import Path
import hashlib
import json
import re
import struct
import sys


RELEASE_SHA256 = "a1f9216ba68a06be6af0c0767852184b9716e31ec3f2fef65e054606dc7a879f"
MODULE_MAGIC = b"\x7fELF\x02\x01\x01"
SPIRV_MAGIC = b"\x03\x02\x23\x07"
VARIANT_SIZE = 48 + 14 * 80
EXTRA_SHADERS = (
    ("exp", 0x14528A0, 40516),
    ("grain", 0x145C710, 21576),
    ("hal", 0x1461B60, 72524),
    ("rcas", 0x14736C0, 115580),
    ("hist", 0x148FA60, 4220),
    ("dofa", 0x1490B50, 27732),
    ("dofp", 0x14977B0, 11352),
    ("dofg", 0x149A410, 26548),
    ("dofz", 0x14A0BD0, 35840),
    ("pass", 0x14A9850, 3232),
)


class Module:
    def __init__(self, payload):
        offsets = [m.start() for m in re.finditer(re.escape(MODULE_MAGIC), payload)
                   if struct.unpack_from("<H", payload, m.start() + 16)[0] == 0xFE18]
        if len(offsets) != 1:
            raise ValueError("Expected exactly one PS5 module")
        self.data = payload[offsets[0]:]
        phoff = struct.unpack_from("<Q", self.data, 32)[0]
        phnum = struct.unpack_from("<H", self.data, 56)[0]
        phsize = struct.unpack_from("<H", self.data, 54)[0]
        self.ph = [struct.unpack_from("<IIQQQQQQ", self.data, phoff + i * phsize) for i in range(phnum)]
        dynamic = next(p for p in self.ph if p[0] == 2)
        tags = dict(struct.unpack_from("<QQ", self.data, dynamic[2] + i) for i in range(0, dynamic[5], 16))
        if tags[9] != 24:
            raise ValueError("Unexpected ELF relocation format")
        self.rel = {}
        for i in range(0, tags[8], 24):
            address, kind, value = struct.unpack_from("<QQq", self.data, self.offset(tags[7]) + i)
            if kind == 8:
                self.rel[address] = value

    def offset(self, address):
        for t, _, off, va, _, size, _, _ in self.ph:
            if t == 1 and va <= address < va + size:
                return off + address - va
        raise ValueError(f"Address {address:x} not file-backed")

    def address(self, offset):
        for t, _, off, va, _, size, _, _ in self.ph:
            if t == 1 and off <= offset < off + size:
                return va + offset - off
        raise ValueError(f"Offset {offset:x} not file-backed")

    def string(self, address):
        offset = self.offset(address)
        end = self.data.index(0, offset)
        return self.data[offset:end].decode("ascii")


def spirv_words(data):
    if len(data) % 4 or data[:4] != SPIRV_MAGIC:
        raise ValueError("Invalid SPIR-V header")
    words = struct.unpack(f"<{len(data) // 4}I", data)
    i = 5
    while i < len(words):
        size = words[i] >> 16
        if not size or i + size > len(words):
            raise ValueError("Invalid SPIR-V instruction length")
        i += size
    if i != len(words) or words[-1] != 0x00010038:
        raise ValueError("Incomplete SPIR-V function")
    return words


def array(out, name, values, ctype, cols, format_value, align=""):
    out.write(f"{align}static const {ctype} {name}[{len(values)}] = {{\n")
    for i in range(0, len(values), cols):
        out.write("    " + ",".join(format_value(v) for v in values[i:i + cols]) + ",\n")
    out.write("};\n")


def extract(module, output):
    blob = module.data
    marker = struct.pack("<IIIII", 0, 2560, 1440, 1920, 1080)
    pos = [m.start() - 16 for m in re.finditer(re.escape(marker), blob)]
    if len(pos) != 1:
        raise ValueError("Ambiguous FSR4 variant table")
    attrs = []
    kernels = {}
    for i in range(24):
        offset = pos[0] + i * VARIANT_SIZE
        va = module.address(offset)
        name, what = module.string(module.rel[va]), module.string(module.rel[va + 8])
        fields = struct.unpack_from("<7I", blob, offset + 16)
        family, ow, oh, lw, lh, scratch, count = fields
        if family not in (0, 1) or count != 13 + family:
            raise ValueError("Invalid variant")
        rows = []
        for k in range(count):
            ko = offset + 48 + k * 80
            kva = module.address(ko)
            label = module.string(module.rel[kva])
            shader = module.rel[kva + 8]
            words, gx, gy, nb = struct.unpack_from("<4I", blob, ko + 16)
            if not 1 <= nb <= 12 or not gx or not gy:
                raise ValueError("Invalid kernel descriptor")
            bindings = [struct.unpack_from("<HBB", blob, ko + 32 + j * 4) for j in range(nb)]
            if any(kind > 4 for _, kind, _ in bindings):
                raise ValueError("Unknown binding kind")
            spv_offset = module.offset(shader)
            data = blob[spv_offset:spv_offset + 4 * words]
            if shader not in kernels:
                kernels[shader] = (f"f4_recovered_spv_{len(kernels)}", spirv_words(data))
            elif len(kernels[shader][1]) != words:
                raise ValueError("Inconsistent shader size")
            rows.append((label, kernels[shader][0], words, gx, gy, bindings))
        attrs.append((name, what, fields, rows))
    weights = []
    for address, target in sorted(module.rel.items()):
        try:
            name = module.string(target)
        except (ValueError, UnicodeDecodeError):
            continue
        if not name.startswith("w_") or not name.endswith(".bin") or address + 8 not in module.rel:
            continue
        data_offset = module.offset(module.rel[address + 8])
        size = struct.unpack_from("<I", blob, module.offset(address) + 16)[0]
        if not 0 < size <= 1000000:
            raise ValueError("Invalid weight length")
        weights.append((address, name, blob[data_offset:data_offset + size]))
    if len(weights) != 87 or any(b[0] - a[0] != 24 for a, b in zip(weights, weights[1:])):
        raise ValueError("Weight table layout mismatch")
    notes = {}
    for m in re.finditer(rb"[\x20-\x7e]{8,1000}\x00", blob):
        line = m.group()[:-1].decode("ascii")
        if line.startswith("S3: ") and "trained scales" in line:
            notes["F4_WEIGHTS"] = line
        if line.startswith("FULL: FSR4-Lite FP16"):
            notes["F4_TEACHER"] = line
    if len(notes) != 2:
        raise ValueError("Missing network provenance")
    extras = [(name, spirv_words(blob[off:off + size])) for name, off, size in EXTRA_SHADERS]
    with output.open("w", encoding="utf-8", newline="\n") as out:
        out.write("/* Recovered locally from verified official ViceFX v1.0.0 ELF. Do not commit. */\n#pragma once\n")
        for name, value in notes.items():
            out.write(f"#define {name} {json.dumps(value)}\n")
        out.write("#define F4_STU_NATIVE 1\n#define F4_TEACHER_NATIVE_N 1\n#define F4_TEACHER_ULTRA_4U 1\n")
        out.write(f"#define F4_NW {len(weights)}\n#define F4_NVAR {len(attrs)}\n#define F4_MAXK 14\n")
        for name, words in extras:
            array(out, "f4_spv_" + name, words, "uint32_t", 12, lambda value: f"0x{value:08x}u")
        for name, words in kernels.values():
            array(out, name, words, "uint32_t", 12, lambda value: f"0x{value:08x}u")
        for i, (_, _, data) in enumerate(weights):
            array(out, f"f4_w_{i}", data, "uint8_t", 24, str, "alignas(16) ")
        out.write("static const f4_blob f4_w_tab[F4_NW] = {\n")
        for i, (_, name, data) in enumerate(weights):
            out.write(f"    {{{json.dumps(name)}, f4_w_{i}, {len(data)}u}},\n")
        out.write("};\nstatic const f4_variant f4_var_tab[F4_NVAR] = {\n")
        for name, what, fields, rows in attrs:
            out.write("    {" + json.dumps(name) + ", " + json.dumps(what) + ", " +
                      ",".join(map(str, fields)) + ", {\n")
            for label, shader, words, gx, gy, bindings in rows:
                binding_text = ", ".join("{%d,%d,%d}" % binding for binding in bindings)
                out.write("        {" + json.dumps(label) + f", {shader}, {words}u, {gx}u, {gy}u, {len(bindings)}u, " +
                          "{" + binding_text + "}},\n")
            out.write("    }},\n")
        out.write("};\n")
    print(f"Recovered {len(attrs)} variants, {len(kernels)} unique chain shaders, {len(extras)} standalone shaders, "
          f"{len(weights)} weights ({sum(len(w[2]) for w in weights)} bytes).")
    print(output)


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    payload = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(payload).hexdigest() != RELEASE_SHA256:
        raise SystemExit("SHA-256 does not match the official v1.0.0 auto-launcher release.")
    output = Path(sys.argv[2]) if len(sys.argv) == 3 else Path(__file__).with_name("fsr4_f4_data.h")
    extract(Module(payload), output)


if __name__ == "__main__":
    main()
