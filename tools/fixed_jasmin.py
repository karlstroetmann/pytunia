#!/usr/bin/env python3
"""
Builds Jasmin 2.4 with the bugs fixed that pytunia fixes.

pytunia fixes five bugs of Jasmin 2.4 (README, "Bugs of Jasmin that pytunia
fixes"), so for some sources its class files differ from those of
jasmin.jar.  The reference for the expected test results
(tests/make_expected.py) and for the differential fuzzing
(tools/fuzz_compare.py) is therefore jasmin.jar with these bugs fixed in
its sources.  Both scripts run this script themselves, so the fixed jar
never has to be built by hand.

build() needs the sources of Jasmin in the directory src next to
jasmin.jar, as in jasmin-2.4.zip, and javac (JDK 8 or newer).

usage: python3 tools/fixed_jasmin.py JASMIN_JAR OUTPUT_JAR
"""

import os
import subprocess
import sys
import tempfile
import zipfile

USAGE = 'usage: python3 tools/fixed_jasmin.py JASMIN_JAR OUTPUT_JAR'

# (source file, text in Jasmin 2.4, fixed text); every text occurs once in
# the file (after the fixes before it); a file can be fixed several times
FIXES = [
    # The wide prefix of iinc: "constt < 127" should be "constt < -128",
    # otherwise every iinc whose increment is not 127 is wide.
    ('jas/InsnOperand.java',
     '                 constt < 127);',
     '                 constt < -128);'),
    # Methods with a single instruction: an instruction without operands
    # (or iinc) is buffered, and the code is only created when the buffer
    # is flushed.  If it is the only instruction of the method, endMethod
    # finds no code, so the method gets no Code attribute and the
    # instruction ends up in the next method.
    ('jasmin/ClassFile.java',
     '        if (code != null) {\n\n            plantLabel(END_METHOD);',
     '        if (code == null)\n            flushInsnBuffer();\n'
     '        if (code != null) {\n\n            plantLabel(END_METHOD);'),
    # Doubles without the suffix d: the scanner makes a Float of a literal
    # like 0.1, and ldc2_w and annotation values of type D widen this float
    # to a double.  DoubleCP.literals keeps the double value of every such
    # literal (unless it has the suffix f or F), and DoubleCP.valueOf
    # returns it.  The scanner passes the Float object itself to the
    # parser, so an IdentityHashMap finds it.
    ('jas/DoubleCP.java',
     '{\n  double val;\n',
     '{\n  double val;\n\n'
     '  public static java.util.IdentityHashMap<Number, Double> literals =\n'
     '      new java.util.IdentityHashMap<Number, Double>();\n\n'
     '  public static double valueOf(Number n)\n'
     '  {\n'
     '    Double literal = literals.get(n);\n'
     '    return literal != null ? literal.doubleValue() : n.doubleValue();\n'
     '  }\n'),
    ('jasmin/ScannerUtils.java',
     '                    return new Float((float)x);',
     '                    Float f = new Float((float)x);\n'
     '                    if (!str.endsWith("f") && !str.endsWith("F"))\n'
     '                        jas.DoubleCP.literals.put(f, dc);\n'
     '                    return f;'),
    ('jasmin/ClassFile.java',
     'new DoubleCP(val.doubleValue())',
     'new DoubleCP(DoubleCP.valueOf(val))'),
    ('jas/AnnotationElement.java',
     'cp = new DoubleCP(((Float)value).floatValue());',
     'cp = new DoubleCP(DoubleCP.valueOf((Float)value));'),
    # Initial values of fields: beginField chooses the type of the constant
    # by the type of the value, not by the type of the field, so e.g.
    # ".field static x D = 1" gets an int constant, and the JVM rejects the
    # class.  fieldValue converts the value to the type of the field, or
    # reports an error for a static field if it cannot (pytunia:
    # classfile._field_value).
    ('jasmin/ClassFile.java',
     "    // called by the .field directive to begin 'prompted' field\n",
     '    static Object fieldValue(short access, String desc, Object value)\n'
     '        throws jasError\n'
     '    {\n'
     '        if (value instanceof Number) {\n'
     '            Number n = (Number)value;\n'
     '            if (desc.equals("D"))\n'
     '                return new Double(DoubleCP.valueOf(n));\n'
     '            if (desc.equals("F"))\n'
     '                return new Float(n.floatValue());\n'
     '            if (desc.equals("J")\n'
     '                && (n instanceof Integer || n instanceof Long))\n'
     '                return new Long(n.longValue());\n'
     '            if (desc.length() == 1 && "ZBCSI".indexOf(desc) >= 0\n'
     '                && n instanceof Integer)\n'
     '                return value;\n'
     '        } else if (value instanceof String\n'
     '                   && desc.equals("Ljava/lang/String;")) {\n'
     '            return value;\n'
     '        }\n'
     '        if ((access & RuntimeConstants.ACC_STATIC) != 0)\n'
     '            throw new jasError(\n'
     '                "initial value does not match the type of the field");\n'
     '        return value;\n'
     '    }\n\n'
     "    // called by the .field directive to begin 'prompted' field\n"),
    ('jasmin/ClassFile.java',
     '        CP cp;\n'
     '        // create a constant pool entry for the initial value\n',
     '        CP cp;\n'
     '        value = fieldValue(access, desc, value);\n'
     '        // create a constant pool entry for the initial value\n'),
    # Negative floats in annotations: an annotation value of type F must be
    # a Float, but the scanner makes a Double of every negative number with
    # a dot and of 0.0.  A Double is converted to float.
    ('jas/AnnotationElement.java',
     '        if(value instanceof Float)\n'
     '          cp = new FloatCP(((Float)value).floatValue());',
     '        if(value instanceof Float || value instanceof Double)\n'
     '          cp = new FloatCP(((Number)value).floatValue());'),
]


def build(jasmin_jar: str, output: str) -> str:
    """Writes the fixed jar to output and returns output."""
    src = os.path.join(os.path.dirname(os.path.abspath(jasmin_jar)), 'src')
    with tempfile.TemporaryDirectory() as tmp:
        texts: dict[str, str] = {}
        for rel, old, new in FIXES:
            if rel not in texts:
                # the sources are ASCII; latin-1 keeps every byte as it is
                with open(os.path.join(src, rel), encoding='latin-1',
                          newline='') as f:
                    texts[rel] = f.read().replace('\r\n', '\n')
            if texts[rel].count(old) != 1:
                raise RuntimeError('%s: the text to fix was found %d times'
                                   % (rel, texts[rel].count(old)))
            texts[rel] = texts[rel].replace(old, new)
        sources = []
        for rel, text in texts.items():
            path = os.path.join(tmp, 'src', rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='latin-1', newline='') as f:
                f.write(text)
            sources.append(path)
        classes = os.path.join(tmp, 'classes')
        os.makedirs(classes)            # javac 8 does not create it
        # no --release: javac 8 does not know it, and the jar runs on the
        # same Java as the javac that compiles it
        subprocess.run(['javac', '-nowarn', '-XDsuppressNotes',
                        '-encoding', 'ISO-8859-1', '-cp', jasmin_jar,
                        '-d', classes] + sources, check=True)
        compiled = {}
        for root, _, files in os.walk(classes):
            for fn in files:
                path = os.path.join(root, fn)
                name = os.path.relpath(path, classes).replace(os.sep, '/')
                with open(path, 'rb') as f:
                    compiled[name] = f.read()
        with zipfile.ZipFile(jasmin_jar) as zin, \
                zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename not in compiled:
                    zout.writestr(item, zin.read(item.filename))
            for name in sorted(compiled):
                zout.writestr(name, compiled[name])
    return output


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(USAGE)
    print(build(sys.argv[1], sys.argv[2]))
