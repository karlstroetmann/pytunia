#!/usr/bin/env python3
"""
Tests of pytunia's extension "Names of local variables": a method can
declare the names of its local variables with

    .locals n, s, i

instead of ".limit locals 3", and the instructions that expect the number
of a local variable accept its name instead, e.g. "iload s".  Jasmin
rejects these sources, so the expected results come from the same source
written with numbers.
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pytunia  # noqa
from pytunia.localnames import split_names  # noqa


# the same class, written with the numbers of the local variables ...
NUMBERS = """\
.class public Locals
.super java.lang.Object

.method public static main(java.lang.String[]) void
    .limit locals 3
    .limit stack 2
    aload 0
    astore 2
    iconst_5
    istore 1
    iload 1
    invokestatic Locals.sum(int) int
    pop
    return
.end method

.method public static sum(int) int
    .limit locals 6
    .limit stack 2
    ldc 0
    istore 1
loop:
    iload 0
    ifeq finish
    iload 1
    iload 0
    iadd
    istore 1
    iinc 0 -1
    iinc_w 2 1
    iload_w 2
    istore_w 3
    aload_w 4
    astore 5
    goto loop
finish:
    iload 1
    ireturn
.end method
"""

# ... and with their names
NAMES = """\
.class public Locals
.super java.lang.Object

.method public static main(java.lang.String[]) void
    .locals args, n, copy
    .limit stack 2
    aload args
    astore copy
    iconst_5
    istore n
    iload n
    invokestatic Locals.sum(int) int
    pop
    return
.end method

.method public static sum(int) int
    .locals n, s, from, to, pop, stack   ; also reserved words and instructions
    .limit stack 2
    ldc 0
    istore s
loop:
    iload n
    ifeq finish
    iload s
    iload 0                 ; numbers can still be used
    iadd
    istore s
    iinc n -1
    iinc_w from 1
    iload_w from
    istore_w to
    aload_w pop
    astore stack
    goto loop
finish:
    iload s
    ireturn
.end method
"""


def method(*lines):
    """A class with a method whose body consists of ``lines``; the first
    line of the body is line 5."""
    return (".class public X\n"
            ".super java.lang.Object\n"
            ".method public static m() void\n"
            "    .limit stack 1\n" +
            "".join("    %s\n" % line for line in lines) +
            "    return\n"
            ".end method\n")


class TestLocalNames(unittest.TestCase):

    def assert_same_class(self, source, expected):
        self.assertEqual(pytunia.assemble_string(source),
                         pytunia.assemble_string(expected))

    def assert_error(self, source, line, text):
        with self.assertRaises(pytunia.AssemblyError) as cm:
            pytunia.assemble_string(source)
        error = cm.exception.errors[0]
        self.assertEqual(error.line, line)
        self.assertIn(text, error.message)

    def test_names_give_the_same_class_file(self):
        self.assert_same_class(NAMES, NUMBERS)

    def test_locals_sets_the_number_of_local_variables(self):
        self.assert_same_class(method(".locals a, b, c"),
                               method(".limit locals 3"))
        self.assert_same_class(method(".locals"), method(".limit locals 0"))

    def test_names_can_be_used_before_locals(self):
        self.assert_same_class(method("iconst_0", "istore b", ".locals a,b"),
                               method("iconst_0", "istore 1", ".limit locals 2"))

    def test_split_names(self):
        for words, names in [
                (["a,", "b,", "c"], ["a", "b", "c"]),
                (["a", ",", "b"], ["a", "b"]),
                (["a,b"], ["a", "b"]),
                (["$x,", "_y,", "z1,", "ä"], ["$x", "_y", "z1", "ä"]),
                ([], [])]:
            with self.subTest(words=words):
                self.assertEqual(split_names(words), names)

    def test_errors_in_locals(self):
        for line, text in [
                (".locals a b", "must be separated by commas"),
                (".locals a,,b", "missing name"),
                (".locals a,", "missing name"),
                (".locals a, a", "declared twice"),
                (".locals a-b", "not a valid name"),
                (".locals 5", "Syntax error")]:
            with self.subTest(line=line):
                self.assert_error(method(line), 5, text)

    def test_only_one_locals(self):
        self.assert_error(method(".locals a", ".locals b"), 6,
                          "only one .locals")

    def test_locals_and_limit_locals(self):
        self.assert_error(method(".locals a", ".limit locals 2"), 6,
                          "cannot have both")
        self.assert_error(method(".limit locals 2", ".locals a"), 6,
                          "cannot have both")

    def test_undeclared_names(self):
        self.assert_error(method("iload a"), 5, "'a' is not declared")
        self.assert_error(method(".locals a", "iload b"), 6,
                          "'b' is not declared")
        self.assert_error(method(".locals a", "iinc b 1"), 6,
                          "'b' is not declared")

    def test_names_are_local_to_their_method(self):
        source = (".class public X\n"
                  ".super java.lang.Object\n"
                  ".method public static f() void\n"
                  "    .locals a\n"
                  "    return\n"
                  ".end method\n"
                  ".method public static g() void\n"
                  "    .limit locals 1\n"
                  "    iconst_0\n"
                  "    istore a\n"
                  "    return\n"
                  ".end method\n")
        self.assert_error(source, 10, "'a' is not declared")

    def test_other_operands_are_not_names(self):
        # only the operands that are numbers of local variables
        self.assert_error(method(".locals a", "bipush a"), 6,
                          "Bad arguments")
        self.assert_error(method(".locals from", "goto from"), 6,
                          "Syntax error")


if __name__ == "__main__":
    unittest.main()
