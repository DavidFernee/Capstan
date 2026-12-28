# Decisions of 27 December 2026

David Fernée made these decisions in the Claude project "Capstan" on the morning of 27 December 2026
(times are Melbourne, UTC+11). Quoted words were mostly spoken and transcribed by speech recognition;
the reading given after a quote is ours. None of them approves a merge: each change still needs
David's own yes when its pull request is ready.

The design principle behind them is the one David has set for the language: every vulnerability
should be inexpressible. David restated it at 8:59 AM: "I prefer the more secure option. The less
vulnerabilities expressible, the better."

1. **`unmark()` is removed** (8:46 AM, by choosing "Accept, and remove unmark()"). It goes after the
   concurrency work (#1355), in a pull request of its own.
2. **Struct fields are private unless marked `public`** (8:56 AM): "Struct fields are private unless
   marked public. Let's flip that." This reverses the default of #360, which left unmarked fields
   public only for source compatibility.
3. **Floating point stays out of the language** (8:57 AM): "We do want drawings to come out identical
   on every machine. So in that context, as long as it doesn't break anything else." We read this as:
   arithmetic stays on whole numbers, so that a program gives the same result on every machine,
   provided that this does not hold anything else back. If whole numbers do hold a library back, the
   remedy must also give identical results everywhere, such as a fixed-point type in the standard
   library.
4. **A child type may only add to its parent, never replace** (8:57 AM, by choosing "Never replace,
   only add"). There is no overriding. The design is `docs/proposals/INHERITANCE-V0.1.md` (#1429); it
   is built after concurrency.
5. **What is computed from input may only be compared, except for drawing** (10:09 AM, by choosing
   "Everything, but allow drawing"). This confirms, for the language itself and for
   all arithmetic, the rule approved for the abstract machine on 14 December ("a value derived from
   marked input, a digest included, may only be compared"). A number worked out from input may
   choose what a program does, by a comparison, but may not be printed, stored, sent or otherwise
   leave the program. The drawing library is the
   exception. It is built in #1438, which also adds a type for counting. The cost is that some
   programs must be written another way, for example a menu numbered from 1.
