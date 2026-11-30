"""
Names of local variables (new in pytunia, not in Jasmin).

Instead of ".limit locals 3", a method can declare the names of its local
variables:

    .locals n, s, i

The names stand for the local variables 0, 1, 2, ... in this order, so
the parameters of the method come first, and the directive sets the size
of the local variable array as ".limit locals 3" does.  Wherever an
instruction expects the number of a local variable, the name can be used
instead:

    iload n             ; the same as iload 0
    istore s            ; the same as istore 1
    iinc i 1            ; the same as iinc 2 1

The numbers can still be used, also together with the names.  The names
are valid in the whole method (like labels), and every name occupies one
cell: a long or double variable, which occupies two, needs a second name
for its second half.

A name is an identifier of Java.  It may also be a reserved word of Jasmin
or the name of an instruction, e.g. "from" or "pop": parser.name_locals
turns these into words where a name is expected.  Jasmin rejects every
source that uses names, so the class files of its sources do not change.
"""

import re

__all__ = ["INSTRUCTIONS", "split_names"]

# the instructions whose (first) operand is the number of a local variable
INSTRUCTIONS = frozenset("""
iload lload fload dload aload istore lstore fstore dstore astore ret iinc
iload_w lload_w fload_w dload_w aload_w istore_w lstore_w fstore_w dstore_w
astore_w ret_w iinc_w
""".split())

_IDENTIFIER = re.compile(r"(?:[^\W\d]|\$)[\w$]*")


def split_names(words):
    """The names of a .locals directive, given as the words that follow it
    (the scanner splits them at blanks, so the commas may be part of the
    words, e.g. ["n,", "s,", "i"]).  Raises ValueError with a message if
    the names are not separated by commas, if one of them is not an
    identifier, or if a name occurs twice."""
    text = " ".join(words)
    if not text:
        return []
    names = []
    for part in text.split(","):
        name = part.strip()
        if not name:
            raise ValueError("missing name in the list of .locals")
        if " " in name:
            raise ValueError("the names after .locals must be separated by "
                             "commas: '%s'" % name)
        if not _IDENTIFIER.fullmatch(name):
            raise ValueError("'%s' is not a valid name for a local variable"
                             % name)
        if name in names:
            raise ValueError("the local variable '%s' is declared twice"
                             % name)
        names.append(name)
    return names
