# pytunia

**Jasmin, the assembler for the Java Virtual Machine, in Python.**

pytunia is a Python port of [Jasmin 2.4](https://jasmin.sourceforge.net/).
It translates assembly code for the Java Virtual Machine (`.j` files) into
Java class files, and it produces **byte-for-byte the same class files** as
the original `jasmin.jar`, except that it fixes five bugs of Jasmin (see
[Bugs of Jasmin that pytunia fixes](#bugs-of-jasmin-that-pytunia-fixes)).
There are three extensions: class names can be
written with dots, e.g. `java.lang.Object` instead of `java/lang/Object`
(see [Dots in class names](#dots-in-class-names)), types can be written
as in Java, e.g. `main(java.lang.String[]) void` instead of
`main([Ljava/lang/String;)V` (see
[Types in Java notation](#types-in-java-notation)), and local variables can
have names, e.g. `iload sum` instead of `iload 1` (see
[Names of local variables](#names-of-local-variables)).

pytunia is a library written in pure Python. It needs Python 3.12 or newer
and the parser generator [Larkita](https://github.com/karlstroetmann/Larkita),
which is installed with it.

## Installation

```
pip install pytunia
```

The latest development version can be installed from GitHub:

```
pip install git+https://github.com/karlstroetmann/pytunia
```

## Example

`HelloWorld.j`:

```
.class public HelloWorld
.super java/lang/Object

.method public static main([Ljava/lang/String;)V
    .limit stack 2
    getstatic java/lang/System/out Ljava/io/PrintStream;
    ldc "Hello, World!"
    invokevirtual java/io/PrintStream/println(Ljava/lang/String;)V
    return
.end method
```

With dots in the class names and the types in Java notation, the same
program reads:

```
.class public HelloWorld
.super java.lang.Object

.method public static main(java.lang.String[]) void
    .limit stack 2
    getstatic java.lang.System.out java.io.PrintStream
    ldc "Hello, World!"
    invokevirtual java.io.PrintStream.println(java.lang.String) void
    return
.end method
```

```python
import pytunia

pytunia.assemble("HelloWorld.j")    # writes HelloWorld.class
```

```
$ java HelloWorld
Hello, World!
```

## Usage

```python
import pytunia

# assemble a file and write the class file; returns its path
path = pytunia.assemble("Count.j")                       # examples/Count.class
path = pytunia.assemble("Count.j", output_dir="build")   # build/examples/Count.class

# assemble source text in memory; nothing is written to disk
class_name, data = pytunia.assemble_string(source)       # ("examples/Count", b"\xca\xfe...")
```

(Here `Count.j` defines the class `examples.Count`.)

`assemble(source_file, output_dir=None, *, line_numbers=False, encoding="utf-8")`

* Places the class file below `output_dir` (default: the current directory)
  in subdirectories for its package, as Jasmin does. `output_dir` can
  therefore be used directly as a class path:
  `java -cp build examples.Count`. Missing directories are created.
* `line_numbers=True` generates a line number table that refers to the lines
  of the assembly source (option `-g` of Jasmin), so that Java stack traces
  show the line numbers of the `.j` file.
* Returns the path of the class file as a `pathlib.Path`.

`assemble_string(source, name=None, *, line_numbers=False)`

* Returns the class name (in the internal form of the JVM, e.g.
  `"examples/Count"`) and the class file as `bytes`.
* `name` is the file name used in error messages and for the class file's
  `SourceFile` attribute. Without it, error messages show `<string>` and
  the attribute is `<class name>.j`.

### Errors

If the source contains errors, both functions raise `pytunia.AssemblyError`.
Its attribute `errors` is a list of `pytunia.Diagnostic` objects, each with
`filename`, `line`, `message`, `source_line` and `column`. `str(error)` is
the error output of the command line:

```python
try:
    pytunia.assemble("Bad.j")
except pytunia.AssemblyError as e:
    print(e)
```

```
Bad.j:4: Syntax error: unexpected name 'x', expected end of line or integer.
  iinc 1 x
         ^
Bad.j: Found 1 errors
```

Errors that are found while the class is built refer to the statement, so
they show no caret (`column` is `None`):

```
Bad.j:4: JAS Error: bipush value exceed size of byte.
  bipush 300
Bad.j: Found 1 errors
```

pytunia stops at the first syntax error. The error messages are pytunia's
own; they are not the same as those of `jasmin.jar`.

A file that cannot be read or written raises the usual `OSError`, for
example `FileNotFoundError`. The functions print nothing, and they can be
called from several threads at once.

### Command line

The command line of the Java version is installed as the command `pytunia`:

```
pytunia [-d <outpath>] [-g] [-e <encoding>] <file> [<file> ...]
```

For example, `pytunia Hello.j` writes `Hello.class`. `python3 -m pytunia`
does the same; it also works if the directory where pip installs commands is
not in the `PATH`. The options and messages are those of Jasmin, so
`pytunia -help` prints `usage: jasmin ...`.

### Low-level interface

`pytunia.ClassFile` has the methods of the Java class `jasmin.ClassFile`
(`read_jasmin`, `error_count`, `get_class_name`, `write`). Errors are
collected in its list `diagnostics`.

### Syntax highlighting

pytunia registers a lexer `pytunia` for [Pygments](https://pygments.org). It
extends the lexer of Jasmin that comes with Pygments by the
[types in Java notation](#types-in-java-notation): the name of a type is
coloured as a type, and the brackets `[]` of an array type and the commas
between parameters as punctuation. It also knows the
[names of local variables](#names-of-local-variables): `.locals` is
coloured as a directive, and the names after it and in instructions like
`iload n` as variables. Sources written with descriptors and numbers are
coloured as by the lexer of Jasmin. The lexer needs Pygments, e.g.
`pip install pytunia[pygments]`:

```
pygmentize -l pytunia Hello.j
```

In Jupyter, `IPython.display.Code(filename='Hello.j', language='pytunia')`
displays an assembler file with syntax highlighting.

## Compatibility with Jasmin

### Why the output is identical

These details of the Java version had to be reproduced exactly:

* **Parsing.** The grammar in `pytunia/jasmin.g` describes the same language
  as Jasmin's grammar (`parser.cup`), and pytunia's scanner splits the source
  into tokens as Jasmin's scanner does. A source file that Jasmin accepts is
  accepted by pytunia, and vice versa, except for method signatures in Java
  notation and names of local variables, which only pytunia accepts (see
  [Types in Java notation](#types-in-java-notation) and
  [Names of local variables](#names-of-local-variables)). The methods that
  build the class are called in the same order and with the same arguments
  as by the actions of Jasmin's parser.
* **Constant pool order.** Jasmin stores constant pool entries in a
  `java.util.Hashtable` keyed by strings and writes them in the table's
  enumeration order. pytunia reproduces this order (`String.hashCode`, bucket
  layout, rehashing).
* **Number formatting.** Some of these keys contain numbers formatted with
  `Float.toString` and `Double.toString`. These are not always the shortest
  representation, so the JDK 8 algorithm (`sun.misc.FloatingDecimal`) is
  ported as well.
* **Java strings and number types.** Strings are handled as UTF-16 code
  units, and constants are written in modified UTF-8. Numbers keep their
  Java type (Integer, Long, Float, Double), since Jasmin's behaviour depends
  on it. Number parsing follows Java's rules.

Quirks of Jasmin 2.4 that affect the output are kept on purpose, but five
bugs of Jasmin 2.4 are fixed, although this changes the output (see
[Bugs of Jasmin that pytunia fixes](#bugs-of-jasmin-that-pytunia-fixes)).

### Dots in class names

The Java Virtual Machine writes class names with slashes (`java/lang/Object`),
and so do Jasmin's examples. pytunia also accepts the names that Java uses,
with dots (`java.lang.Object`), everywhere: in directives (`.class`,
`.super`, `.field`, `.var`, `.stack`, ...), in the operands of instructions
(`new java.lang.StringBuilder`,
`getstatic java.lang.System.out Ljava.io.PrintStream;`), and in descriptors
(`([Ljava.lang.String;)V`). The dots are converted to slashes, so both forms
give the same class file. The separator between a class and a member of it
can also be a dot or a slash: `java.lang.Object.<init>()V` and
`java/lang/Object/<init>()V` are the same method.

Generic signatures (`.signature "..."`) are not converted, because a dot
separates the name of an inner class there, e.g. `Lpkg/Outer<TT;>.Inner;`.
Strings are of course not converted either.

Jasmin 2.4 converts the dots only in some places: in `.class`, `.super`,
`.implements`, `.throws`, `.catch`, `.inner` and `.annotation`, in the
signatures of methods, and in the method and field references of
instructions, but not in the descriptor of a field reference. Everywhere
else, e.g. in `new`, `checkcast`, `ldc` of a class, and in the descriptors
of `.field` and `.var`, it copies the dots into the class file, which is
then invalid. Only for these sources does pytunia produce a different class
file than Jasmin.

### Types in Java notation

Types can also be written as in Java, with fully qualified class names,
instead of the descriptors of the JVM:

| Java notation | descriptor |
|---|---|
| `int`, `boolean`, `long[]` | `I`, `Z`, `[J` |
| `java.lang.String` | `Ljava/lang/String;` |
| `java.lang.String[][]` | `[[Ljava/lang/String;` |
| `main(java.lang.String[]) void` | `main([Ljava/lang/String;)V` |
| `max(int, int) int` | `max(II)I` |

The parameters of a method are separated by commas, and the return type
follows the closing parenthesis; blanks are allowed, but the signature must
be written on one line. The Java notation can be used

* in the signatures of `.method` and `.enclosing method`,
* in the method references of the `invoke...` instructions, e.g.
  `invokevirtual java.io.PrintStream.println(java.lang.String) void` and
  `invokeinterface java.util.List.size() int 1`,
* for the types of fields and local variables, e.g.
  `getstatic java.lang.System.out java.io.PrintStream` and in `.field` and
  `.var`,
* for array types in the operands of `checkcast`, `instanceof`,
  `anewarray`, `multianewarray` and `ldc`, and in `.stack` frames, e.g.
  `checkcast int[]` and `multianewarray int[][] 2`.

Annotations and generic signatures (`.signature`) keep the notation of the
JVM.

Both notations can be mixed. A word that is a valid descriptor keeps its
meaning, so every Jasmin source is translated as before. This matters only
for classes in the default package:

* `I` is the type `int`. A class whose name is one of the letters `B`, `C`,
  `D`, `F`, `I`, `J`, `S` and `Z` must be written as a descriptor, e.g.
  `LI;`.
* A parameter list without commas is read as a list of descriptors if it is
  one: `(IJ)` has the parameters `int` and `long`. A single parameter whose
  class name consists of these letters only, e.g. a class `ID`, must be
  written as a descriptor: `(LID;)`.

As in the JVM, the name of an inner class contains a `$`:
`java.util.Map$Entry`, not `java.util.Map.Entry`. Generic types
(`java.util.List<java.lang.String>`) and variable arguments
(`java.lang.String...`) are not supported.

Jasmin does not know this notation. It rejects signatures with blanks, and
it copies the other types unchanged into the class file, which is then
invalid.

### Names of local variables

Instead of `.limit locals`, a method can declare the names of its local
variables with the directive `.locals`. The instructions that expect the
number of a local variable then accept its name instead:

```
.method public static sum(int) int
    .locals n, s            ; instead of .limit locals 2
    .limit stack 2
    ldc 0
    istore s                ; the same as istore 1
loop:
    iload n                 ; the same as iload 0
    ifeq finish
    iload s
    iload n
    iadd
    istore s
    iinc n -1               ; the same as iinc 0 -1
    goto loop
finish:
    iload s
    ireturn
.end method
```

* The names stand for the local variables 0, 1, 2, ... in the order in
  which they are listed, and they are separated by commas. As in the JVM,
  the parameters are the first local variables, so the names of the
  parameters come first: in `sum`, `n` is the parameter. In `main`, the
  first name is the one of the array of arguments, e.g.
  `.locals args, i`.
* `.locals` sets the number of local variables, as `.limit locals` does:
  `.locals n, s` stands for `.limit locals 2`. A method has at most one
  `.locals` directive, and not together with `.limit locals`.
* The names can be used in `iload`, `istore`, `aload`, `astore`, `iinc`,
  `ret`, and in the loads and stores of `long`, `float` and `double`
  values, also in their `_w` forms. The numbers can still be used, also in
  a method that declares names. The class file is the same as with the
  numbers.
* The names are valid in the whole method, also before the `.locals`
  directive (like labels), and only there.
* A name is an identifier of Java: letters, digits, `_` and `$`, not
  starting with a digit. A reserved word of Jasmin, e.g. `from`, `to` or
  `stack`, or the name of an instruction is a valid name, too.
* Every name occupies one cell. A `long` or `double` value occupies two
  cells, so a variable of these types needs a second name for its second
  cell, e.g. `.locals x, x_high`.

Jasmin does not know `.locals` and rejects instructions like `iload n`, so
this extension does not change the class file of any source that Jasmin
accepts.

### Bugs of Jasmin that pytunia fixes

pytunia fixes five bugs of Jasmin 2.4. For the sources that they affect, its
class files differ from those of `jasmin.jar`. They are identical to the
class files of `jasmin.jar` with the same bugs fixed in its sources (see
[Comparing with the Java version](#comparing-with-the-java-version)).

#### Methods with a single instruction

Jasmin keeps an instruction without operands (e.g. `return`) and `iinc` in a
buffer, and it creates the code of a method only when the next statement
empties this buffer. If such an instruction is the only statement of a
method, e.g.

```
.method public static nothing()V
    return
.end method
```

Jasmin 2.4 writes the method without code, so the JVM rejects the class file
with the message "Absent Code attribute in method that is not native or
abstract". Moreover, Jasmin adds the instruction to the code of the next
method, or loses it if there is no next method. pytunia adds the instruction
to its own method. The class file is the one that Jasmin writes if the
method contains the directive `.limit stack 1`, which creates the code at
once. With the option `-g`, Jasmin already creates the code at once.

Only for these sources does this fix change the class file.

#### The wide prefix of iinc

The instruction `iinc index increment` has two forms. The short form takes
three bytes: the opcode, the index as one byte and the increment as one
signed byte. The wide form takes six bytes: the prefix `wide`, the opcode,
and the index and the increment as two bytes each. The short form can be
used if the index is at most 255 and the increment lies between -128 and
127. `iinc_w` asks for the wide form.

Jasmin 2.4 tests `constt < 127` instead of `constt < -128` (in
`jas.IincOperand`), so it uses the wide form for every increment except
127, e.g. for `iinc 1 1`. The class files are valid, but every such `iinc`
takes three bytes more than necessary, and `javap` shows it as `iinc_w`.
pytunia uses the wide form only if it is needed:

```
iinc 1 1        ; 84 01 01            (Jasmin: c4 84 00 01 00 01)
iinc 1 -128     ; 84 01 80
iinc 1 128      ; c4 84 00 01 00 80
iinc 256 1      ; c4 84 01 00 00 01
iinc_w 1 1      ; c4 84 00 01 00 01
```

Since the code gets shorter, the offsets of the following instructions
change as well. So this fix changes the class file of almost every source
that uses `iinc`.

#### Doubles without the suffix d

Jasmin's scanner turns a number with a dot into a float if it has no
suffix `d`, is positive and lies in the range of float. Where a double is
needed, i.e. in `ldc2_w` and in annotation values of type `D`, Jasmin 2.4
widens this float to a double. So `ldc2_w 0.1` loads 0.10000000149011612
instead of 0.1, and `ldc2_w 123456.789` loads 123456.7890625; only
`ldc2_w 0.1d` loads 0.1. Negative numbers are not affected, since they never
become a float.

As in Java, pytunia takes the double value of a literal without suffix. A
literal with the suffix `f` or `F` denotes a float, so `ldc2_w 0.1f` still
loads the float 0.1f widened to a double, as `double d = 0.1f;` does in
Java:

```
ldc2_w 0.1      ; 0.1                    (Jasmin: 0.10000000149011612)
ldc2_w 0.1d     ; 0.1
ldc2_w 0.1f     ; 0.10000000149011612
ldc 0.1         ; the float 0.1f, as before
```

Floats, e.g. in `ldc` and in annotation values of type `F`, are not
affected.

#### Initial values of fields

Jasmin 2.4 chooses the type of the constant for the initial value of a field
by the type of the value, not by the type of the field. So
`.field static x D = 1` gets an int constant, `.field static x D = 0.1` a
float constant, and `.field static x F = -1.5` a double constant, since the
scanner turns a negative number with a dot into a double. The JVM rejects
such a class with the message "Inconsistent constant value type".

pytunia converts the value to the type of the field: every number to double
or float for a field of type `D` or `F`, and an int to long for a field of
type `J`. A literal like `0.1` gets its double value (see
[Doubles without the suffix d](#doubles-without-the-suffix-d)):

```
.field public static x D = 1      ; 1.0     (Jasmin: the int 1)
.field public static y D = 0.1    ; 0.1     (Jasmin: the float 0.1f)
.field public static z F = -1.5   ; -1.5f   (Jasmin: the double -1.5)
.field public static n J = 5      ; 5L      (Jasmin: the int 5)
```

If the value cannot be converted, e.g. in `.field static x I = 1.5` or for a
number as the initial value of a `String`, pytunia reports an error for a
static field, since the JVM would reject the class. The JVM ignores the
initial value of a non-static field, so pytunia leaves such a value as it
is, as Jasmin does.

#### Negative floats in annotations

An annotation value of type `F` must be a float in Jasmin 2.4, but its
scanner turns every negative number with a dot and the number 0.0 into a
double, even with the suffix `f`. So Jasmin rejects `x F = -1.5` and
`x F = 0.0` with the message "incompatible value for annotation field
type", and there is no way to write such a value. pytunia converts the
double to float:

```
.annotation visible LA;
  x F = -1.5            ; -1.5f   (Jasmin: an error)
  y F = 0.0             ; 0.0f    (Jasmin: an error)
  a [F = 1.5 -2.5       ; 1.5f and -2.5f
.end annotation
```

An int is still rejected for a value of type `F`, as in Jasmin.

### Known differences

* Class names with dots are converted to slashes in more places than in
  Jasmin (see [Dots in class names](#dots-in-class-names)).
* Types can be written in Java notation (see
  [Types in Java notation](#types-in-java-notation)). So pytunia accepts
  some sources that Jasmin rejects.
* Local variables can have names (see
  [Names of local variables](#names-of-local-variables)): the directive
  `.locals` and names as operands of instructions like `iload` are only
  accepted by pytunia.
* A method that consists of a single instruction without operands or a
  single `iinc` gets this instruction as its code, while Jasmin writes it
  without code (see
  [Methods with a single instruction](#methods-with-a-single-instruction)).
* `iinc` gets the prefix `wide` only if the index or the increment needs
  it, while Jasmin uses it for every increment except 127 (see
  [The wide prefix of iinc](#the-wide-prefix-of-iinc)).
* A number without the suffix `d` that is used as a double (`ldc2_w`,
  annotation values of type `D`, initial values of fields of type `D`) has
  the double value of the literal, while Jasmin widens its float value to a
  double (see [Doubles without the suffix d](#doubles-without-the-suffix-d)).
* The initial value of a field gets the type of the field, and a value that
  does not fit the type of a static field is an error, while Jasmin chooses
  the type of the constant by the type of the value (see
  [Initial values of fields](#initial-values-of-fields)).
* An annotation value of type `F` can be a negative number or 0.0, which
  Jasmin rejects (see
  [Negative floats in annotations](#negative-floats-in-annotations)).
* The error messages are different (see [Errors](#errors)). pytunia
  reports at most one syntax error, while Jasmin tries to continue after a
  syntax error.
* Variable substitution with `.set name value` / `$name` is rejected with an
  error message. (Jasmin 2.4 takes the substituted token as `.method`, so it
  does not work there either.) Without `.set name`, `$name` is an ordinary
  name, as in Jasmin.
* The default source encoding is always UTF-8. Java up to version 17 uses
  the platform encoding instead.
* Java keeps some state of the assembler in static fields. pytunia keeps it
  in the objects of a single assembly instead, so assemblies can run in
  parallel.

## Development

### How the code is organized

The structure follows the Java sources of Jasmin. Class names are kept, and
method names are converted to snake_case.

| Python module | Java original |
|---|---|
| `pytunia/api.py`, `pytunia/diagnostics.py` | the library interface (`assemble`, `assemble_string`, `AssemblyError`); new in pytunia |
| `pytunia/main.py` | `jasmin.Main`: command line handling |
| `pytunia/classfile.py` | `jasmin.ClassFile`: builds the class |
| `pytunia/scanner.py` | `jasmin.Scanner`, `ScannerUtils` |
| `pytunia/jasmin.g` | the grammar (`jasmin/parser.cup`), written for Larkita; its string literals are the reserved words (`jasmin.ReservedWords`) |
| `pytunia/parser.py` | builds the parser from `jasmin.g` with Larkita and feeds it the tokens of the scanner |
| `pytunia/translator.py` | the semantic actions of `parser.cup`: walks the abstract syntax tree and calls the methods of `ClassFile` |
| `pytunia/insninfo.py` | `jasmin.InsnInfo`: instruction table |
| `pytunia/jas/` | the `jas` package that writes class files (constant pool, instructions, Code attribute, annotations, StackMap frames, ...) |
| `pytunia/javacompat.py` | emulation of the Java library behaviour that the output depends on |
| `pytunia/localnames.py` | names of local variables (see [Names of local variables](#names-of-local-variables)); new in pytunia |
| `pytunia/pygments_lexer.py` | the lexer for Pygments (see [Syntax highlighting](#syntax-highlighting)); new in pytunia |

### How a source file is assembled

1. `pytunia.scanner.Scanner` splits the source into tokens (`larkita.Token`
   objects). Reserved words get the terminals of their string literals in
   the grammar; the other tokens are `EOL`, `WORD`, `INSN`, `STR`, `INT`,
   `NUM` and `RELATIVE` (see the comment at the top of `jasmin.g`).
2. `pytunia.parser.join_signatures` joins the words of method signatures in
   Java notation that the scanner has split at blanks, e.g. `max(int,`,
   `int)` and `int` become `max(int, int) int`. `pytunia.parser.name_locals`
   turns reserved words and names of instructions into names where they
   name a local variable, e.g. `from` in `iload from`.
3. `pytunia.parser.parse` parses the tokens with the canonical LR(1) parser
   that Larkita generates from `jasmin.g` when pytunia is imported. The
   result is an abstract syntax tree made of nested tuples, e.g.
   `(".super", ("WORD", "java/lang/Object"), ("EOL", 2))`; an `EOL` token
   holds the line where its statement started.
4. `pytunia.translator.Translator` walks the tree with `match` statements and
   calls the methods of `ClassFile` (`set_class`, `new_method`, `plant`, ...).
   Types in Java notation are translated into descriptors by the functions
   in `pytunia/javatypes.py`, and names of local variables into their
   numbers.
5. `ClassFile.to_bytes` writes the class file with the `jas` package.

To change the syntax, edit `jasmin.g` and the matching case in
`translator.py`. To see the automaton that Larkita builds, including any
conflicts, run

```
python3 -c "from larkita import Larkita; Larkita.open('pytunia/jasmin.g', lexer='basic')"
```

which writes `pytunia/jasmin.out` (ignored by git).

### Tests

```
pip install -e .        # installs Larkita
python3 -m unittest discover -s tests
```

`tests/cases/` contains about 90 Jasmin files. They cover every instruction
form, all directives (fields with constant values, annotations, stack maps,
inner classes, debug information, ...), character encodings, and many kinds
of errors. `tests/expected/` holds the results of `jasmin.jar`, with the
bugs fixed that pytunia fixes, for each case: class files, standard output,
standard error and exit status.

* `tests/test_api.py` assembles every case with `assemble()` and
  `assemble_string()`. The class files must be identical to those of the
  Java version. For sources with errors, `AssemblyError` must be raised, and
  its first error must refer to the line given in
  `tests/expected_errors.py`.
* `tests/test_dots.py` checks the extension
  [Dots in class names](#dots-in-class-names): a source that uses every
  kind of class name and descriptor must give the same class file when all
  its slashes are written as dots.
* `tests/test_java_types.py` checks the extension
  [Types in Java notation](#types-in-java-notation): a class written in
  Java notation must give the same class file as the same class written with
  descriptors.
* `tests/test_local_names.py` checks the extension
  [Names of local variables](#names-of-local-variables): a class that uses
  names must give the same class file as the same class written with
  numbers, and errors in names must be reported.
* `tests/test_single_instruction.py` checks the fix of
  [Methods with a single instruction](#methods-with-a-single-instruction): a
  method that consists of a single instruction without operands or a single
  `iinc` must give the same class file as the same method with the directive
  `.limit stack 1`.
* `tests/test_iinc.py` checks the fix of
  [The wide prefix of iinc](#the-wide-prefix-of-iinc): the bytes of `iinc`
  at the limits of the short form.
* `tests/test_double_literals.py` checks the fix of
  [Doubles without the suffix d](#doubles-without-the-suffix-d): the double
  constants of `ldc2_w` and of annotation values for literals with and
  without a suffix.
* `tests/test_field_values.py` checks the fix of
  [Initial values of fields](#initial-values-of-fields): the constants of
  fields whose initial values are converted or left as they are, and the
  errors for values that do not fit the type of a static field.
* `tests/test_annotation_floats.py` checks the fix of
  [Negative floats in annotations](#negative-floats-in-annotations): the
  constants of annotation values of type `F` that the scanner turns into
  doubles.
* `tests/test_pygments_lexer.py` checks the lexer for Pygments: every case
  must be coloured as by the lexer of Jasmin (except a name after `iload`
  in an error case), the types in Java notation must be coloured as types,
  and the names of local variables as variables. It is skipped if Pygments
  is not installed.
* `tests/test_cli.py` runs the command line (`python3 -m pytunia`) on every
  case and compares the class files, standard output and exit status with
  those of the Java version, and standard error for the cases without
  errors. It also checks the number formatting against Java for about
  10,000 values, and that the command `pytunia` runs `pytunia.main.main`
  (the installed command is only run after `pip install -e .`).

Running the tests needs neither Java nor Jasmin.

### Comparing with the Java version

The following tools need the original Jasmin 2.4 (`jasmin-2.4.zip` from the
[Jasmin project on SourceForge](https://sourceforge.net/projects/jasmin/)).
By default they look for it in a directory `jasmin-2.4` next to the
repository. They also need its sources (the directory `src` next to
`jasmin.jar`, as in `jasmin-2.4.zip`) and `javac`: `tools/fixed_jasmin.py`
compiles a copy of `jasmin.jar` in which the bugs are fixed that pytunia
fixes (see [Bugs of Jasmin that pytunia fixes](#bugs-of-jasmin-that-pytunia-fixes)),
and both tools use this copy.

To regenerate the expected test results (needs `java` and `javac`):

```
python3 tests/make_expected.py ../jasmin-2.4/jasmin.jar
```

`tools/fuzz_compare.py` runs randomly mutated Jasmin files through both
versions and reports any file where the class files, the standard output,
the exit status or the presence of errors differ. Differences caused by the
extensions are expected: a mutation can put a dot into a class name or a
type in Java notation (e.g. `int`) where Jasmin expects a descriptor (see
[Dots in class names](#dots-in-class-names) and
[Types in Java notation](#types-in-java-notation)). The mutations do not
produce names of local variables, which Jasmin rejects anyway.

```
python3 tools/fuzz_compare.py --jar ../jasmin-2.4/jasmin.jar -n 20 tests/cases/*.j
```

`tests/make_expected.py` has to run `jasmin.jar` on Java 8. Since Java 19,
`Float.toString` and `Double.toString` give different results, and the
messages of some Java exceptions that Jasmin prints have changed, so a newer
Java produces different expected results for some cases. A JDK 8 for
Apple silicon is available from conda-forge:

```
conda create -p ~/jdk8 -c conda-forge openjdk=8
PATH=~/jdk8/bin:$PATH python3 tests/make_expected.py ../jasmin-2.4/jasmin.jar
```

## License

Jasmin is distributed under a BSD-style license, and pytunia keeps it; see
[LICENSE.txt](https://github.com/karlstroetmann/pytunia/blob/main/LICENSE.txt), which also lists the credits.
