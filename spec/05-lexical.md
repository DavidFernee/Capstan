# 5 Lexical structure

## 5.1 Source text

### Syntax

{{grammar: any-byte white-space}}

### Constraints

A source file is a sequence of bytes. Outside comments, string literals, character literals and
the text of interpolated strings, every byte of a source file shall be one that the lexical
grammar allows at that place; every such byte has a value below `#x80`.

A source file shall not contain, anywhere (comments and literals included), the UTF-8 encoding
of any of the following code points: U+061C; U+200B to U+200F; U+202A to U+202E; U+2060; U+2066
to U+2069; U+FEFF.

NOTE 1 These are the bidirectional controls and invisible characters that can make source text
display differently from how it is translated ("Trojan Source"). The reference implementation
reports the violation as `CWE-1007`.

NOTE 2 A file that begins with the byte-order mark U+FEFF is rejected: at the start of a file
the three bytes are not allowed by the lexical grammar, and they are one of the code points
above.

### Semantics

Source text has no character encoding as far as the language is concerned: a string literal
denotes the bytes written between its quotes (§5.8), and a comment is skipped byte by byte.

White space separates tokens and is otherwise ignored, except that it prevents two `>` tokens
from forming a shift operator (§5.10). A line ends at each line feed (`#x0A`); a carriage return
(`#x0D`) is white space and does not end a line.

## 5.2 Tokens

### Semantics

A source file is divided into tokens from its first byte to its last. At each position, after
any white space and comments have been skipped, the next token is the first of the following
that applies:

1. if the bytes at the position are `html"`: an HTML literal (not yet stable);
2. if the byte is a `letter`: the longest `word` (§5.4);
3. if the bytes are `0x` or `0X`: a `hex-literal` (§5.6);
4. if the byte is a `digit`: the longest `decimal-literal` (§5.6);
5. if the bytes are `$"`: an interpolated string (§5.9);
6. if the byte is `"`: a `string-literal` (§5.8);
7. if the byte is `'`: a `character-literal` (§5.7);
8. otherwise the longest `punctuator` (§5.10).

### Constraints

If none of the cases applies, or the case that applies cannot be completed, the program is
rejected.

## 5.3 Comments

### Syntax

{{grammar: line-comment block-comment}}

### Constraints

A block comment shall be closed by `*/` before the end of the source file.

### Semantics

A line comment extends to, and does not include, the next line feed or the end of the file. A
block comment extends to the first `*/` after its opening `/*`; block comments do not nest. A
comment is equivalent to white space. The sequences `//` and `/*` do not begin a comment inside
a string literal, a character literal or the text of an interpolated string.

## 5.4 Identifiers and keywords

### Syntax

{{grammar: letter digit word keyword identifier contextual-word}}

### Constraints

An identifier shall be at most 255 bytes long.

### Semantics

A `word` that is spelled as a keyword is that keyword. Any other word is an identifier.
Identifiers that differ in any byte, including in the case of a letter, are different.

The contextual words are identifiers. Each has a meaning at particular places of the syntactic
grammar and can be used as a name elsewhere, subject to the constraints on declarations (§7.1).

NOTE The keywords `protected`, `policy`, `public`, `opaque`, `test`, `authorize`,
`assert_denied`, `assert_granted`, `sensitive`, `route`, `linear`, `lockable`, `locking`,
`lock_order`, `import` and `decreases` belong to features that are not yet stable. They are
reserved: a conforming program cannot use them as names. So does the punctuator `..` and the
contextual word `in`, which appear only in a range `for`.

## 5.5 Literals

An integer literal is a decimal literal, a hexadecimal literal or a character literal; each has
type `int` (§6.2). A string literal has type `string` (§6.4). The words `true`, `false` and
`none` are keywords, specified in §13.3.

## 5.6 Decimal and hexadecimal literals

### Syntax

{{grammar: decimal-literal hex-literal hex-digit}}

### Constraints

The value of a decimal literal shall be at most *INT_MAX*.

A hexadecimal literal shall have at most 16 hexadecimal digits after any leading zeros, and
shall not be followed immediately by a `letter` or a `digit`.

### Semantics

A decimal literal denotes its value in base ten. Leading zeros do not change the value and do
not select another base.

A hexadecimal literal denotes the 64-bit two's-complement integer whose bit pattern its digits
spell, the letters `a` to `f` and `A` to `F` standing for ten to fifteen. Its value is the
number written, if that is at most *INT_MAX*, and otherwise that number minus 2^64.

There is no negative literal: `-1` is the unary operator `-` applied to the literal `1`
(§13.5).

NOTE *INT_MIN* cannot be written as a decimal literal. It can be written `0x8000000000000000`.

## 5.7 Character literals

### Syntax

{{grammar: character-literal escape-sequence}}

### Semantics

A character literal denotes the `int` value of the single byte between its quotes (0 to 255),
or the value of its escape sequence:

| Escape | Value |
|---|---|
| `\n` | 10 |
| `\t` | 9 |
| `\r` | 13 |
| `\0` | 0 |
| `\\` | 92 |
| `\"` | 34 |
| `\'` | 39 |

## 5.8 String literals

### Syntax

{{grammar: string-literal}}

### Constraints

A string literal shall end, with `"`, on the line on which it begins.

### Semantics

A string literal denotes the sequence of bytes between its quotes, in order, each escape
sequence contributing the one byte that §5.7 gives. The sequence may be empty and may contain
the byte 0.

## 5.9 Interpolated strings

### Syntax

{{grammar: interp-open interp-text interp-piece hole-open hole-close interp-close interpolated-string}}

### Constraints

An interpolated string shall end, with `"`, on the line on which it begins.

In the text of an interpolated string, a `{` that is not part of `{{` begins a *hole*. The hole
ends at the first later `}` on the same line that is neither inside a string literal of the
hole nor matched by a `{` of the hole; there shall be one. A `}` in the text that is not part
of `}}` and does not end a hole is a violation.

The bytes between the braces of a hole are divided into tokens as a source file is (§5.2), and
those tokens shall form exactly one `expression`. Its type shall be `int`, `bool` or `string`.
Nothing in a hole can close, continue or add to the expression in which the interpolated string
stands.

### Semantics

An interpolated string is an expression of type `string`. Its value is the concatenation, in
order, of its pieces: a run of text contributes its bytes, where `{{` contributes one `{`,
`}}` one `}` and an escape sequence its byte (§5.7); a hole contributes the text of its
expression's value: a `string` contributes its bytes, an `int` the bytes `int_to_str` gives
(§14.5), and a `bool` the bytes of `true` or `false`.

The expressions of the holes are evaluated once each, from left to right. The conversion of a
hole is the one given here whatever names the program declares: no variable or function stands
in for it (see also §11.3).

NOTE An interpolated string whose holes have types other than `int`, `bool` and `string` is
outside the stable core.

## 5.10 Punctuators

### Syntax

{{grammar: punctuator no-space shift-operator arrow}}

### Semantics

Each punctuator is one token. `>>` and `>>>` are not tokens: the right-shift operators are
formed in the syntactic grammar from two or three `>` tokens that are adjacent in the source
(§13.7), so that the `>>` closing two type-argument lists, as in `List<List<int>>`, is two
tokens. The `arrow` of a function type or closure is the two tokens `-` and `>`.

## 5.11 Examples

{{example: lexical_literals.cap}}

{{example: reject/lexical_unknown_escape.cap}}

{{example: reject/lexical_hole_not_expression.cap}}

{{example: reject/lexical_arrow_space.cap}}
