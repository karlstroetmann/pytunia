#!/usr/bin/env python3
"""
Tests of a bug of Jasmin 2.4 that pytunia fixes: negative floats in
annotations.

An annotation value of type F must be a Float in Jasmin 2.4, but its scanner
makes a Double of every negative number with a dot and of 0.0, so Jasmin
rejects "x F = -1.5" and "x F = 0.0" ("incompatible value for annotation
field type").  pytunia converts a Double to float.  An int is still rejected,
as in Jasmin.

The case AnnFloatNeg.j compares this with jasmin.jar with the bug fixed
(tools/fixed_jasmin.py).  This test checks the constants directly.
"""

import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pytunia  # noqa


def float_cp(x: float) -> bytes:
    """the constant pool entry CONSTANT_Float for x"""
    return b'\x04' + struct.pack('>f', x)


def assemble(value: str) -> bytes:
    _, class_file = pytunia.assemble_string(
        '.class public A\n'
        '.super java/lang/Object\n'
        '.annotation visible LT;\n'
        '  %s\n'
        '.end annotation\n' % value)
    return class_file


# (annotation value, the floats that it contains)
CASES = [
    ('x F = -1.5',          [-1.5]),
    ('x F = 0.0',           [0.0]),
    ('x F = -1.5f',         [-1.5]),
    ('x F = 2.5d',          [2.5]),
    ('x F = 1.5',           [1.5]),
    ('x [F = 1.5 -2.5 0.0', [1.5, -2.5, 0.0]),
]


class AnnotationFloatTest(unittest.TestCase):

    def test_floats(self):
        for value, floats in CASES:
            with self.subTest(value=value):
                class_file = assemble(value)
                for x in floats:
                    self.assertIn(float_cp(x), class_file)

    def test_int_is_rejected(self):
        with self.assertRaises(pytunia.AssemblyError):
            assemble('x F = 1')


if __name__ == "__main__":
    unittest.main()
