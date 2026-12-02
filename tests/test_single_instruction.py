#!/usr/bin/env python3
"""
Tests of a bug of Jasmin 2.4 that pytunia fixes: a method that consists of a
single instruction without operands (e.g. "return") or of a single "iinc".

Jasmin keeps such an instruction in a buffer and only creates the code of the
method when the next statement flushes the buffer.  If there is no next
statement in the method, Jasmin writes the method without a Code attribute,
so the class file is invalid, and adds the instruction to the code of the
next method (or loses it if there is none).  pytunia adds the instruction to
its own method.

A directive ".limit stack 1" creates the code at once, so Jasmin assembles the
same method correctly if it contains this directive.  As 1 is the default of
".limit stack", the method without the directive must give the same class
file as the method with it.  The expected results in expected/ come from
jasmin.jar with this bug fixed (tools/fixed_jasmin.py), but no case contains
such a method, so this fix is tested here.
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pytunia  # noqa


HEADER = """\
.class public Single
.super java/lang/Object
"""

ONE = """
.method public static one(I)V
{limit}    {insn}
.end method
"""

MAIN = """
.method public static main([Ljava/lang/String;)V
    .limit stack 1
    iconst_0
    invokestatic Single/one(I)V
    return
.end method
"""

LIMIT = "    .limit stack 1\n"

# instructions that are buffered without creating the code of the method
INSTRUCTIONS = ["return", "nop", "iinc 0 1"]


def source(insn, limit, last):
    """The class with the method "one", which consists of insn and, if limit
    is true, the directive ".limit stack 1".  If last is true, "one" is the
    last method, otherwise it is followed by the method "main"."""
    one = ONE.format(limit=LIMIT if limit else "", insn=insn)
    return HEADER + (MAIN + one if last else one + MAIN)


class SingleInstructionTest(unittest.TestCase):

    def test_same_as_with_limit(self):
        """The instruction stays in its own method, whether this method is
        followed by another one or not."""
        for insn in INSTRUCTIONS:
            for last in (False, True):
                with self.subTest(insn=insn, last=last):
                    _, without_limit = pytunia.assemble_string(
                        source(insn, False, last))
                    _, with_limit = pytunia.assemble_string(
                        source(insn, True, last))
                    self.assertEqual(without_limit, with_limit)


if __name__ == "__main__":
    unittest.main()
