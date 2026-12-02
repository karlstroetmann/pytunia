#!/usr/bin/env python3
"""
Tests of a bug of Jasmin 2.4 that pytunia fixes: doubles without the suffix d.

Jasmin's scanner makes a Float of a number with a dot and without the suffix
d if its value fits into a float, e.g. of 0.1.  Where a double is needed
(ldc2_w and annotation values of type D), Jasmin widens this float to a
double, so "ldc2_w 0.1" loads 0.10000000149011612.  pytunia takes the double
value of the literal instead, unless the literal has the suffix f or F,
which denotes a float.

The case Constants.j contains "ldc2_w 0.1"; its expected class file comes
from jasmin.jar with this bug fixed (tools/fixed_jasmin.py).  This test
checks the constants directly.
"""

import math
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pytunia  # noqa


def float32(x: float) -> float:
    """x rounded to single precision (infinite if it is too large)"""
    try:
        return struct.unpack('>f', struct.pack('>f', x))[0]
    except OverflowError:
        return math.copysign(math.inf, x)


def double_cp(x: float) -> bytes:
    """the constant pool entry CONSTANT_Double for x"""
    return b'\x06' + struct.pack('>d', x)


def float_cp(x: float) -> bytes:
    """the constant pool entry CONSTANT_Float for x"""
    return b'\x04' + struct.pack('>f', x)


def assemble(body: str, annotation: str = '') -> bytes:
    _, class_file = pytunia.assemble_string(
        '.class public Literals\n'
        '.super java/lang/Object\n'
        + annotation +
        '.method public static f()V\n'
        '    .limit stack 2\n'
        + body +
        '    return\n'
        '.end method\n')
    return class_file


# (literal, the double that ldc2_w loads)
LDC2_W = [
    ('0.1',         0.1),
    ('0.1d',        0.1),
    ('0.1D',        0.1),
    ('123456.789',  123456.789),
    ('1.5',         1.5),
    ('-0.1',        -0.1),
    ('1.0e300',     1.0e300),
    ('0.1f',        float32(0.1)),
    ('0.1F',        float32(0.1)),
]


class DoubleLiteralTest(unittest.TestCase):

    def test_ldc2_w(self):
        for literal, value in LDC2_W:
            with self.subTest(literal=literal):
                class_file = assemble('    ldc2_w %s\n    pop2\n' % literal)
                self.assertIn(double_cp(value), class_file)
                if float32(value) != value:
                    self.assertNotIn(double_cp(float32(value)), class_file)

    def test_annotation(self):
        class_file = assemble('', '.annotation visible LA;\n'
                                  '  d D = 0.1\n'
                                  '  f F = 0.1\n'
                                  '.end annotation\n')
        self.assertIn(double_cp(0.1), class_file)
        self.assertNotIn(double_cp(float32(0.1)), class_file)
        self.assertIn(float_cp(0.1), class_file)

    def test_ldc_is_unchanged(self):
        # ldc loads a float: the literal is still rounded to a float
        class_file = assemble('    ldc 0.1\n    pop\n')
        self.assertIn(float_cp(0.1), class_file)


if __name__ == "__main__":
    unittest.main()
