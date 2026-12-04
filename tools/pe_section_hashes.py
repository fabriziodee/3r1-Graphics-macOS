"""SHA-256 of each section of a PE image, and of its headers with the fields that vary per link set to zero.

    python -I tools/pe_section_hashes.py victory.exe [other.exe]

Used by `scripts/graphics-v5-repro-check.sh` to say *where* two builds of the runtime differ, apart from whether
the whole files match. With two files it prints the sections whose hashes differ and exits 1 if any does.

"Normalized headers" are the bytes up to the end of the section table, with the COFF TimeDateStamp, the optional
header CheckSum and the COFF symbol table pointer and count set to zero. The symbol table itself is outside every
section; `objcopy --strip-all` removes it. Standard library only; reads only the files it is given.
"""
import hashlib
import struct
import sys


class PEError(ValueError):
    pass


def section_hashes(data):
    """[(name, sha256 hex)]: ("headers", ...) first, then each section by its raw data, in table order."""
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise PEError("not an MZ image")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if pe + 24 > len(data) or data[pe:pe + 4] != b"PE\0\0":
        raise PEError("no PE signature")
    coff = pe + 4
    nsections, = struct.unpack_from("<H", data, coff + 2)
    opt_size, = struct.unpack_from("<H", data, coff + 16)
    opt = coff + 20
    table = opt + opt_size
    end = table + 40 * nsections
    if end > len(data):
        raise PEError("section table past the end of the file")
    headers = bytearray(data[:end])
    struct.pack_into("<I", headers, coff + 4, 0)   # TimeDateStamp
    struct.pack_into("<I", headers, coff + 8, 0)   # PointerToSymbolTable
    struct.pack_into("<I", headers, coff + 12, 0)  # NumberOfSymbols
    if opt_size >= 68:
        struct.pack_into("<I", headers, opt + 64, 0)  # CheckSum (same offset in PE32 and PE32+)
    out = [("headers", hashlib.sha256(headers).hexdigest())]
    for i in range(nsections):
        at = table + 40 * i
        raw_name = data[at:at + 8].rstrip(b"\0")
        name = raw_name.decode("ascii", "replace") or f"#{i}"
        raw_size, raw_ptr = struct.unpack_from("<II", data, at + 16)
        if raw_ptr + raw_size > len(data):
            raise PEError(f"section {name} past the end of the file")
        out.append((name, hashlib.sha256(data[raw_ptr:raw_ptr + raw_size]).hexdigest()))
    return out


def differences(a, b):
    """Names whose hashes differ, or that only one of the two images has (by position and name)."""
    names = [n for n, _ in a]
    if names != [n for n, _ in b]:
        return sorted(set(names) ^ {n for n, _ in b}) or ["section table"]
    return [na for (na, ha), (_, hb) in zip(a, b) if ha != hb]


def main(argv):
    if len(argv) not in (1, 2):
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    tables = []
    for path in argv:
        with open(path, "rb") as f:
            tables.append(section_hashes(f.read()))
    for path, table in zip(argv, tables):
        print(f"# {path}")
        for name, digest in table:
            print(f"{digest}  {name}")
    if len(tables) == 2:
        diff = differences(*tables)
        print("differ: " + (", ".join(diff) if diff else "none"))
        return 1 if diff else 0
    return 0


if __name__ == "__main__":
    try:  # a redirected stdout is strict ANSI code page under -I; write '?' for what it cannot encode
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError, OSError):
        pass
    sys.exit(main(sys.argv[1:]))
