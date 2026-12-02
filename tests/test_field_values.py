#!/usr/bin/env python3
"""
Tests of a bug of Jasmin 2.4 that pytunia fixes: initial values of fields.

Jasmin 2.4 chooses the type of the constant for the initial value of a field
by the type of the value, not by the type of the field.  So
".field static x D = 1" got an int constant, and the JVM rejected the class
("Inconsistent constant value type").  pytunia converts the value to the type
of the field: every number for a field of type D or F, and an int for a field
of type J.  If the value cannot be converted, pytunia reports an error for a
static field.  The JVM ignores the initial value of a non-static field, so
there it is left as it is.

The cases FieldValues.j and ErrFieldType.j compare this with jasmin.jar with
the bug fixed (tools/fixed_jasmin.py).  This test checks the constants
directly.
"""

import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pytunia  # noqa


def int_cp(x: int) -> bytes:
    return b'\x03' + struct.pack('>i', x)


def float_cp(x: float) -> bytes:
    return b'\x04' + struct.pack('>f', x)


def long_cp(x: int) -> bytes:
    return b'\x05' + struct.pack('>q', x)


def double_cp(x: float) -> bytes:
    return b'\x06' + struct.pack('>d', x)


def assemble(field: str) -> bytes:
    _, class_file = pytunia.assemble_string(
        '.class public V\n'
        '.super java/lang/Object\n'
        '.field public %s\n' % field)
    return class_file


# (field, the constant of its initial value, the constant of Jasmin 2.4)
CONVERTED = [
    ('static x D = 1',          double_cp(1.0),     int_cp(1)),
    ('static x D = 0.1',        double_cp(0.1),     float_cp(0.1)),
    ('static x D = 0.1f',       double_cp(struct.unpack('>f',
                                    struct.pack('>f', 0.1))[0]),
                                                    float_cp(0.1)),
    ('static x D = 5000000000', double_cp(5e9),     long_cp(5000000000)),
    ('static x F = -1.5',       float_cp(-1.5),     double_cp(-1.5)),
    ('static x F = 16777217',   float_cp(16777216), int_cp(16777217)),
    ('static x J = 5',          long_cp(5),         int_cp(5)),
    ('x D = 1',                 double_cp(1.0),     int_cp(1)),
]

UNCHANGED = [
    ('static x I = 5',          int_cp(5)),
    ('static x D = 2.5d',       double_cp(2.5)),
    ('static x F = 1.5',        float_cp(1.5)),
    ('static x J = 5000000000', long_cp(5000000000)),
    ('x I = 1.5',               float_cp(1.5)),
    ('x J = 1.5',               float_cp(1.5)),
]

ERRORS = [
    'static x I = 1.5',
    'static x I = 5000000000',
    'static x J = 1.5',
    'static x D = "text"',
    'static x Ljava/lang/String; = 1',
    'static x Ljava/lang/Object; = "text"',
    'static x [I = 1',
]


class FieldValueTest(unittest.TestCase):

    def test_converted(self):
        for field, constant, jasmin in CONVERTED:
            with self.subTest(field=field):
                class_file = assemble(field)
                self.assertIn(constant, class_file)
                self.assertNotIn(jasmin, class_file)

    def test_unchanged(self):
        for field, constant in UNCHANGED:
            with self.subTest(field=field):
                self.assertIn(constant, assemble(field))

    def test_errors(self):
        for field in ERRORS:
            with self.subTest(field=field):
                with self.assertRaises(pytunia.AssemblyError) as cm:
                    assemble(field)
                self.assertEqual(cm.exception.errors[0].line, 3)


if __name__ == "__main__":
    unittest.main()
