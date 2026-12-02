#!/usr/bin/env python3
"""
Tests of a bug of Jasmin 2.4 that pytunia fixes: the wide prefix of iinc.

The instruction iinc has a short form (opcode, an index of one byte and an
increment of one byte) and a wide form (the prefix wide, the opcode, an
index of two bytes and an increment of two bytes).  The wide form is only
needed if the index is greater than 255 or the increment is not in the
range from -128 to 127; iinc_w asks for it explicitly.  Jasmin 2.4 tests
"increment < 127" instead of "increment < -128", so it uses the wide form
for every increment except 127.

The expected results of the cases with iinc come from jasmin.jar with this
bug fixed (tools/fixed_jasmin.py).  This test checks the encoding directly.
"""

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pytunia  # noqa


# .limit locals 300 makes max_locals = 0x012c, which marks the Code
# attribute: max_stack (1, the default), max_locals, code_length, code
SOURCE = """\
.class public Iinc
.super java/lang/Object

.method public static f()V
    .limit locals 300
    {insn}
    return
.end method
"""

_CODE_RE = re.compile(rb'\x00\x01\x01\x2c(....)', re.S)

SHORT, WIDE, RETURN = b'\x84', b'\xc4\x84', b'\xb1'

CASES = [
    ('iinc 1 1',      SHORT + b'\x01\x01'),
    ('iinc 1 127',    SHORT + b'\x01\x7f'),
    ('iinc 1 -128',   SHORT + b'\x01\x80'),
    ('iinc 255 -1',   SHORT + b'\xff\xff'),
    ('iinc 1 128',    WIDE + b'\x00\x01\x00\x80'),
    ('iinc 1 -129',   WIDE + b'\x00\x01\xff\x7f'),
    ('iinc 256 1',    WIDE + b'\x01\x00\x00\x01'),
    ('iinc_w 1 1',    WIDE + b'\x00\x01\x00\x01'),
]


def code(insn: str) -> bytes:
    """The code of the method f, which consists of insn and return."""
    _, class_file = pytunia.assemble_string(SOURCE.format(insn=insn))
    m = _CODE_RE.search(class_file)
    assert m is not None
    length = int.from_bytes(m.group(1), 'big')
    return class_file[m.end():m.end() + length]


class IincTest(unittest.TestCase):

    def test_encoding(self):
        for insn, expected in CASES:
            with self.subTest(insn=insn):
                self.assertEqual(code(insn), expected + RETURN)


if __name__ == "__main__":
    unittest.main()
