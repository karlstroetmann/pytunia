#!/usr/bin/env python3
"""
Builds Jasmin 2.4 with the bugs fixed that pytunia fixes.

pytunia fixes two bugs of Jasmin 2.4 (README, "Bugs of Jasmin that pytunia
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

# (source file, text in Jasmin 2.4, fixed text); every text occurs once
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
]


def build(jasmin_jar: str, output: str) -> str:
    """Writes the fixed jar to output and returns output."""
    src = os.path.join(os.path.dirname(os.path.abspath(jasmin_jar)), 'src')
    with tempfile.TemporaryDirectory() as tmp:
        sources = []
        for rel, old, new in FIXES:
            # the sources are ASCII; latin-1 keeps every byte as it is
            with open(os.path.join(src, rel), encoding='latin-1',
                      newline='') as f:
                text = f.read().replace('\r\n', '\n')
            if text.count(old) != 1:
                raise RuntimeError('%s: the text to fix was found %d times'
                                   % (rel, text.count(old)))
            path = os.path.join(tmp, 'src', rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='latin-1', newline='') as f:
                f.write(text.replace(old, new))
            sources.append(path)
        classes = os.path.join(tmp, 'classes')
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
