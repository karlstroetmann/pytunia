# pytunia

pytunia is a Python port of Jasmin 2.4, the assembler for the JVM. It turns
`.j` files into class files that are **byte-for-byte identical** to those of
the original `jasmin.jar`. That is the one hard requirement: every change must
keep the class files identical. Error messages do *not* have to match Jasmin's.
However, the author decided (2026-12-02) that a bug of Jasmin is fixed even if
the class files then differ from Jasmin's.

There are eight deliberate exceptions. First (README, "Dots in class names"):
class names may be written with dots (`java.lang.Object`) everywhere, also in descriptors.
Jasmin converts the dots to slashes only in some places and copies them into
the class file elsewhere, which makes it invalid; pytunia converts them
everywhere except in generic signatures (`.signature`) and strings. So only
sources for which Jasmin writes invalid class files give different output.
The conversion happens with `convert_dots` where names enter: in
translator.py (like Jasmin's parser actions), in the `plant_*` methods of
classfile.py (operands of instructions) and in jas/annotation.py (`c`
values). `tests/test_dots.py` tests it.

Second (README, "Types in Java notation"): types may be written as in Java,
e.g. `main(java.lang.String[]) void` or `getstatic java.lang.System.out
java.io.PrintStream`. `parser.join_signatures` joins the words of a method
signature that the scanner split at blanks (only after `.method`,
`.enclosing method` and the invoke instructions); javatypes.py translates the
types into descriptors at the same places as `convert_dots` (but not in
annotations). A word that is a valid descriptor keeps its meaning, and a word
that is neither stays unchanged, so every source that Jasmin accepts gives
the same class file as before, unless Jasmin's is invalid. Jasmin rejects the
joined signatures, so this is one of the two places where pytunia accepts
more than Jasmin. `tests/test_java_types.py` tests it.

Third (README, "Names of local variables"): `.locals n, s, i` declares the
names of the local variables 0, 1, 2 and stands for `.limit locals 3`; the
instructions in `localnames.INSTRUCTIONS` (`iload`, `istore`, `iinc`, ...)
accept a name instead of the number. The grammar has the rule `".locals"
WORD*`; `parser.name_locals` turns reserved words and instruction names into
WORDs after `.locals` and after these instructions, so `from` or `pop` can be
names; translator.py collects the names of a method before translating it
(`declared_locals`) and plants the number. Jasmin rejects every source that
uses `.locals` or a name, so this is the other place where pytunia accepts
more than Jasmin. `tests/test_local_names.py` tests it.

Fourth (README, "Methods with a single instruction"), a bug fix: an
instruction without operands and `iinc` are buffered without creating the
code of the method (`plant`, `plant_int_int`). If such an instruction is the
only statement of a method, Jasmin's `endMethod` finds no code, writes the
method without a Code attribute (an invalid class file) and leaves the
instruction in the buffer, so it ends up in the next method.
`ClassFile.end_method` flushes the buffer first. The result equals Jasmin's
class file for the same method with `.limit stack 1`.
`tests/test_single_instruction.py` tests it. The cases `Iface.j` and
`Names.j` contained such methods (so their expected class files were
invalid); they got a `.limit stack 1`.

Fifth (README, "The wide prefix of iinc"), a bug fix: Jasmin's
`IincOperand` tests `constt < 127` instead of `constt < -128`, so every
`iinc` whose increment is not 127 got the prefix `wide`. `jas/insn.py`
tests `constt < -128`. This changes the class file of almost every source
with `iinc`. `tests/test_iinc.py` tests it.

Sixth (README, "Doubles without the suffix d"), a bug fix: the scanner makes
a Float of a literal like `0.1` (no suffix `d`, positive, in the range of
float), and Jasmin widens this float to a double in `ldc2_w` and in
annotation values of type `D`, so `ldc2_w 0.1` loaded 0.10000000149011612.
`scanner.convert_number` keeps the double value of the literal in
`JavaFloat.literal` (not for the suffixes `f` and `F`, which denote a
float), and `javacompat.literal_double_value` returns it (used in
`ClassFile.plant_num` and `jas/annotation.py`). `tests/test_double_literals.py`
tests it; the case `Constants` (`ldc2_w 0.1`) was regenerated.

Seventh (README, "Initial values of fields"), a bug fix: Jasmin's
`beginField` chooses the type of the constant by the type of the value, so
`.field static x D = 1` got an int constant and the JVM rejected the class
("Inconsistent constant value type"). `classfile._field_value` converts the
value to the type of the field (any number for `D` and `F`, an int for `J`)
and raises a JasError for a value that does not fit a static field; for a
non-static field, whose initial value the JVM ignores, such a value stays
as it is. `tests/test_field_values.py` and the cases `FieldValues.j` and
`ErrFieldType.j` test it. In `Fields.j`, the field `withsig` (a `List` with
the value `"x"`) is no longer static, since that is now an error.

Eighth (README, "Negative floats in annotations"), a bug fix: Jasmin's
`AnnotationElement` accepts only a Float for a value of type `F`, but the
scanner makes a Double of every negative number with a dot and of 0.0, so
`x F = -1.5` was an error that could not be avoided. `jas/annotation.py`
converts a Double to float (an int is still an error).
`tests/test_annotation_floats.py` and the case `AnnFloatNeg.j` (formerly the
error case `ErrAnnFloatNeg.j`) test it.

The expected results in `tests/expected/` and the differential fuzzing use
`jasmin.jar` with these bugs fixed (the fourth to the eighth exception):
`tools/fixed_jasmin.py` patches Jasmin's sources (the list `FIXES`) and
compiles them. A new bug fix needs an entry there, and the cases it
affects must be regenerated.

It needs Python 3.12+ and one dependency, the parser generator
[Larkita](https://github.com/karlstroetmann/Larkita) (by the same author as
pytunia).

## Layout

```
pytunia/
  __init__.py      public API: assemble, assemble_string, AssemblyError, Diagnostic, ClassFile
  api.py           assemble() / assemble_string(); turns errors into AssemblyError
  main.py          command line (pytunia or python3 -m pytunia), port of jasmin.Main;
                   pyproject.toml installs main.main as the command pytunia
  diagnostics.py   Diagnostic and AssemblyError
  jasmin.g         the grammar (Larkita syntax); string literals = reserved words
  parser.py        builds the Larkita parser from jasmin.g at import; parse(scanner);
                   join_signatures joins signatures in Java notation (new in pytunia),
                   name_locals makes reserved words names of local variables (new)
  javatypes.py     types in Java notation -> descriptors (new in pytunia)
  localnames.py    names of local variables: .locals, iload <name> (new in pytunia)
  scanner.py       hand-written tokenizer (port of jasmin.Scanner), yields larkita.Token
  translator.py    walks the AST and calls ClassFile (= the semantic actions of parser.cup)
  classfile.py     ClassFile: builds the class (port of jasmin.ClassFile), reports errors
  insninfo.py      instruction table (jasmin.InsnInfo)
  javacompat.py    Java behaviour the output depends on (Hashtable order, Float.toString, ...)
  pygments_lexer.py  Pygments plugin 'pytunia': Pygments' JasminLexer plus the types in
                   Java notation and the names of local variables (only imported by
                   Pygments; Pygments is optional)
  jas/             port of Jasmin's jas package: constant pool, instructions, attributes
tests/
  cases/*.j        ~90 test sources; a line "; ARGS: -g" gives command line options
  expected/        results of jasmin.jar with the fixed bugs per case (generated, do not
                   edit by hand)
  expected_errors.py  line of the first error for every case with errors
  test_api.py, test_cli.py, make_expected.py
  test_dots.py     the extension "Dots in class names" (no jasmin.jar results)
  test_java_types.py  the extension "Types in Java notation" (no jasmin.jar results)
  test_local_names.py  the extension "Names of local variables" (no jasmin.jar results)
  test_single_instruction.py  the fix "Methods with a single instruction" (no jasmin.jar results)
  test_iinc.py     the fix "The wide prefix of iinc": the bytes of iinc at the limits
  test_double_literals.py  the fix "Doubles without the suffix d": constants of ldc2_w
                   and of annotation values
  test_field_values.py  the fix "Initial values of fields": converted values and errors
  test_annotation_floats.py  the fix "Negative floats in annotations"
  test_pygments_lexer.py  the lexer; every case must lex as with JasminLexer (except
                   a name after iload in ErrGloups.j, which is a local variable)
tools/fuzz_compare.py   differential fuzzing against jasmin.jar (with the fixed bugs)
tools/fixed_jasmin.py   builds jasmin.jar with the bugs fixed that pytunia fixes
```

Class and method names follow the Java sources of Jasmin (methods in
snake_case), so the Java original stays easy to compare.

## How a file is assembled

1. `Scanner` (scanner.py) produces tokens. Reserved words get the terminal
   names that Larkita gives the literals of `jasmin.g` (`parser.KEYWORDS`).
   The other token types are `EOL WORD INSN STR INT NUM RELATIVE`. An `EOL`
   stands for one or more line breaks and comments; its value is the line
   where the current statement started.
2. `parser.parse` runs Larkita's canonical LR(1) parser on these tokens and
   returns the AST as nested tuples, following Larkita's rules: string literals
   form the head, named tokens become `(TYPE, value)`, `-> "name"` sets the
   head. `parse` uses `Larkita.parse_tokens` and `Larkita.literals`
   (new in Larkita 0.8). The parser is built with `out_file=False`, so it
   writes no `.out` report.
3. `Translator` (translator.py) pattern-matches the tuples and calls the
   `ClassFile` methods. Their **order and arguments must stay exactly as in
   Jasmin's parser.cup actions**: the constant pool order (and so the bytes)
   depends on it. `_line(node)` (the first `EOL` in a node) sets
   `ClassFile.line_num`, which feeds the `-g` line number tables and error
   messages.
4. `ClassFile.to_bytes()` writes the class with the `jas` package.

Syntax errors (`larkita.UnexpectedToken`) are reported at the token, and
parsing stops at the first one. Scanner errors (`JasError`) are reported at
the scanner position. Errors found while translating refer to the current
statement.

## Changing the grammar

Edit `jasmin.g` and the matching `case` in translator.py. The language must
stay the same as Jasmin's: anything Jasmin accepts must be accepted, and
anything it rejects must be rejected (except the method signatures in Java
notation and the names of local variables, see above). To check for
conflicts, run

    python3 -c "from larkita import Larkita; Larkita.open('pytunia/jasmin.g', lexer='basic')"

and read `pytunia/jasmin.out` (git ignores it).

## Tests

    pip install -e .                       # Python 3.12+, installs larkita
    python3 -m unittest discover -s tests

Valid cases compare class files, stdout and stderr with `tests/expected/`.
Error cases check that no class file is written, the shape of the report, and
the line in `expected_errors.py`. New error cases need an entry there.
Regenerating `tests/expected/` and running `tools/fuzz_compare.py` need
`jasmin.jar` (the original Jasmin 2.4, expected in `../jasmin-2.4/`). It is
not in the repository; in iCloud Drive it is
`Box/Software/jasmin-2.4/jasmin.jar`, so pass its path to `make_expected.py`.
Both scripts compile the sources in `src/` next to `jasmin.jar` with the
fixes of `tools/fixed_jasmin.py` (needs `javac`) and use this jar.
`make_expected.py` must run `jasmin.jar` on Java 8: since Java 19,
`Float.toString` and `Double.toString` give different results (pytunia
reproduces Java 8), and so do the messages of some Java exceptions that Jasmin
prints, so a newer Java changes
`Constants`, `numbers.txt` and the `stderr.txt` of some error cases. With a
newer Java, regenerate only the cases that you changed, and only if they
contain neither floating point numbers nor errors. Only Java 21 is installed
on the author's Mac; a JDK 8 for Apple silicon comes from conda-forge:
`conda create -p <dir> -c conda-forge openjdk=8`, then put `<dir>/bin`
first in `PATH` (for `java` and `javac`) when running `make_expected.py` or
`fuzz_compare.py`. With it, `make_expected.py` reproduces every expected
result.

## Conventions

- Quirks of Jasmin 2.4 that affect the output are kept on purpose (README,
  "Compatibility with Jasmin"). Do not "fix" them, unless they are bugs: the
  author wants bugs fixed even if the class files then differ from Jasmin's.
  Describe such a fix in the README ("Known differences" and a section under
  "Bugs of Jasmin that pytunia fixes"), add the same fix of Jasmin's sources
  to `FIXES` in `tools/fixed_jasmin.py`, regenerate the affected cases, and
  test it in a test file of its own.
- Java semantics live in javacompat.py: strings are UTF-16 code unit
  sequences, numbers keep their Java type (JavaInteger, JavaLong, ...).
- `ClassFile` keeps no global state, so assemblies can run in parallel
  threads.
- The lecture notes "Formal Languages and Their Applications" contain a copy
  of the class `PytuniaLexer` (`Lecture-Notes/pytunia_lexer.py`), which minted
  loads, since the Pygments of TeX Live cannot load plugins. Keep both copies
  of the class identical.
- iCloud Drive may create conflict copies ("name 2.py"). They are
  git-ignored; don't commit them.
