"""tools/pe_section_hashes.py on hand-built PE images (no game files, no toolchain).

    python -I tests/test_pe_section_hashes.py
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import pe_section_hashes as pe  # noqa: E402


def image(stamp=0, checksum=0, text=b"\x90" * 16, data=b"abcd", symbols=(0, 0)):
    """A minimal PE32+ image: MZ stub, PE header, a 240-byte optional header and two sections."""
    opt_size = 240
    sections = [(b".text", text), (b".data", data)]
    head = 0x40 + 4 + 20 + opt_size + 40 * len(sections)
    out = bytearray(b"MZ" + b"\0" * 0x3A + struct.pack("<I", 0x40))
    out += b"PE\0\0"
    out += struct.pack("<HHIIIHH", 0x8664, len(sections), stamp, symbols[0], symbols[1], opt_size, 0x22)
    optional = bytearray(opt_size)
    struct.pack_into("<H", optional, 0, 0x20B)
    struct.pack_into("<I", optional, 64, checksum)
    out += optional
    at = head
    for name, body in sections:
        out += name.ljust(8, b"\0") + struct.pack("<IIII", len(body), 0, len(body), at) + b"\0" * 16
        at += len(body)
    for _, body in sections:
        out += body
    return bytes(out)


class SectionHashes(unittest.TestCase):
    def test_names_and_order(self):
        self.assertEqual([n for n, _ in pe.section_hashes(image())], ["headers", ".text", ".data"])

    def test_link_varying_fields_are_normalized(self):
        a = pe.section_hashes(image(stamp=1, checksum=2, symbols=(0x1000, 7)))
        b = pe.section_hashes(image(stamp=99, checksum=5))
        self.assertEqual(pe.differences(a, b), [])

    def test_a_changed_section_is_named(self):
        a = pe.section_hashes(image(data=b"abcd"))
        b = pe.section_hashes(image(data=b"abce"))
        self.assertEqual(pe.differences(a, b), [".data"])

    def test_not_a_pe(self):
        with self.assertRaises(pe.PEError):
            pe.section_hashes(b"\0" * 128)
        broken = bytearray(image())
        broken[0x40:0x44] = b"XXXX"
        with self.assertRaises(pe.PEError):
            pe.section_hashes(bytes(broken))


if __name__ == "__main__":
    unittest.main()
