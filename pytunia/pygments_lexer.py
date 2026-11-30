"""
A lexer for Pygments that highlights the assembler code of pytunia.

pytunia registers this lexer as a Pygments plugin with the name 'pytunia',
so it can be used as in `pygmentize -l pytunia Hello.j` or, in Jupyter, as
in `display(Code(filename='Hello.j', language='pytunia'))`.  Pygments is not
a requirement of pytunia; this module is only imported when Pygments looks
for its lexers.

The lexer extends the lexer of Jasmin that comes with Pygments by the types
in Java notation (README, "Types in Java notation").  The lexer of Jasmin
only knows the descriptors of the JVM, e.g. "[Ljava/lang/String;".  It
colours the "[" of "java.lang.String[]" as punctuation, but the "]" as a
type, it counts the comma between two parameters as part of a type, and it
splits a class name at every capital "L".  Here, the name of a type is
coloured as a type and the brackets "[]" of an array type as punctuation, as
in the lexer of Java.  Sources that only use descriptors are coloured as by
the lexer of Jasmin.

It also knows the names of local variables (README, "Names of local
variables"): the directive ".locals" is coloured as a directive, the names
after it as variables and the commas between them as punctuation, and a name
as the operand of iload, istore, iinc, ... is coloured as a variable.

The lecture notes "Formal Languages and Their Applications" use a copy of
this class with minted (pytunia_lexer.py), since the Pygments of TeX Live
cannot load plugins.  Keep the classes identical.
"""

from pygments.lexer import bygroups, default, include, inherit, words
from pygments.lexers.jvm import JasminLexer
from pygments.token import Keyword, Name, Punctuation, Whitespace

# an identifier of Java, and a primitive type or a class name, whose parts
# are separated by "." or "/"
_IDENTIFIER = r'(?:[^\W\d]|\$)[\w$]*'
_TYPE_NAME = rf'{_IDENTIFIER}(?:[./]{_IDENTIFIER})*'

# a type in Java notation ends before a blank, a comma, a closing
# parenthesis, or the end of the line
_TYPE_END = r'(?=[\s,)]|$)'

# a type in Java notation, and an array type in Java notation
_JAVA_TYPE = (rf'({_TYPE_NAME})((?:\[\])*){_TYPE_END}',
              bygroups(Keyword.Type, Punctuation), '#pop')
_ARRAY_TYPE = (rf'({_TYPE_NAME})((?:\[\])+){_TYPE_END}',
               bygroups(Keyword.Type, Punctuation), '#pop')

# the end of a word, as in the lexer of Jasmin
_BREAK = JasminLexer._break

# the instructions whose operand is the number or the name of a local
# variable
_LOCAL_VARIABLE_INSTRUCTIONS = words((
    'aload', 'aload_w', 'astore', 'astore_w', 'dload', 'dload_w', 'dstore',
    'dstore_w', 'fload', 'fload_w', 'fstore', 'fstore_w', 'iinc', 'iinc_w',
    'iload', 'iload_w', 'istore', 'istore_w', 'lload', 'lload_w', 'lstore',
    'lstore_w', 'ret', 'ret_w'), suffix=_BREAK)


class PytuniaLexer(JasminLexer):
    """The assembler code of pytunia: the syntax of Jasmin together with
    the types in Java notation and the names of local variables."""
    name = 'Pytunia'
    url = 'https://github.com/karlstroetmann/pytunia'
    aliases = ['pytunia']
    filenames = ['*.j', '*.jas']

    tokens = {
        # the type of a parameter, of a return value, of a field, or of a
        # local variable
        'descriptor/convert-dots': [_JAVA_TYPE, inherit],
        'descriptor/no-dots': [_JAVA_TYPE, inherit],
        # the parameters of a method, which are separated by commas
        'descriptors/convert-dots': [(r'[ \t]+', Whitespace),
                                     (r',', Punctuation), inherit],
        # the operand of checkcast, instanceof, anewarray, and ldc, and a
        # class in a .stack frame
        'class/no-dots': [_ARRAY_TYPE, inherit],
        # the directive .locals, and the instructions whose operand can be
        # the name of a local variable
        'default': [(rf'\.locals{_BREAK}', Keyword.Reserved, 'local-names'),
                    (_LOCAL_VARIABLE_INSTRUCTIONS, Keyword.Reserved,
                     'local-variable'),
                    inherit],
        # the names after .locals, which are separated by commas; they may
        # be reserved words, e.g. "from"
        'local-names': [(r'[ \t\r]+', Whitespace),
                        (r',', Punctuation),
                        (_IDENTIFIER, Name.Variable),
                        include('default')],
        # the operand of iload, istore, iinc, ...: a name is a variable, and
        # a number is left to the rules of Jasmin
        'local-variable': [(rf'([ \t\r]+)({_IDENTIFIER}){_BREAK}',
                            bygroups(Whitespace, Name.Variable), '#pop'),
                           default('#pop')],
    }
