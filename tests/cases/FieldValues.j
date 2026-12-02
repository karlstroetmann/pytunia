; initial values of fields get the type of the field (pytunia fixes Jasmin,
; README "Initial values of fields")
.class public FieldValues
.super java/lang/Object

.field public static final D1 D = 1
.field public static final D2 D = 0.1
.field public static final D3 D = 0.1f
.field public static final D4 D = 5000000000
.field public static final D5 D = 9007199254740993
.field public static final D6 D = 2.5d
.field public static final F1 F = -1.5
.field public static final F2 F = 1
.field public static final F3 F = 16777217
.field public static final F4 F = 9223372036854775807
.field public static final F5 F = 0.1d
.field public static final F6 F = 0.0
.field public static final F7 F = 1.0e300
.field public static final J1 J = 5
.field public static final J2 J = -1
.field public static final J3 J = 5000000000
.field public static final I1 I = 42
.field public static final B1 B = -128
.field public static final C1 C = 65535
.field public static final S1 S = 32767
.field public static final Z1 Z = 1
.field public static final T1 Ljava/lang/String; = "text"
.field public static M D = 2
  .signature "D"
.end field

; the JVM ignores the initial value of a non-static field: a value that does
; not fit stays as it is, one that fits is converted
.field public n1 I = 1.5
.field public n2 Ljava/lang/Object; = "s"
.field public n3 J = 1.5
.field public n4 D = 1
