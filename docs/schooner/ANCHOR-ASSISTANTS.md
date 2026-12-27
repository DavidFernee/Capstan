# Anchor and its assistants in Schooner

Draft, 27 December 2026, by David Fernee working with Claude. It builds on
[RFC-schooner-agents.md](RFC-schooner-agents.md) and [Anchor's design](../ANCHOR.md).

David asked for Anchor in Schooner with Capstan AI built in, and for Claude and ChatGPT as well, "but
they won't be on by default". The rest of this page is our proposal and waits for David's review.

## The rules

1. **Capstan AI is on; Claude and ChatGPT are off.** Capstan AI works on the computer, so nothing asked
   of it leaves.
2. **Only the person turns one on**, on Schooner's own sheet. A program holds an end that can ask and
   nothing else, and an assistant holds an end that can answer. Neither has a function to turn one on or
   to press Send, so such a program does not compile.
3. **Every word is shown first.** What would go to an outside company is drawn by Schooner, not by the
   program: the words, the code, where it came from, its marking, the company and the address. If it
   can't all be shown, it can't be sent.
4. **One press sends one request.** There is no "always allow".
5. **Nothing marked PROTECTED or above goes out**, whatever the person presses.
6. **An answer is a suggestion.** It is untrusted text, shown as a change. It is never applied, and
   never run, by itself.
   - **The compiler sees it first**, with all the files. If it finds a problem that wasn't there
     before, or gives no answer, the suggestion can't be accepted. The assistant can be told why.
   - **New powers are named.** If the change uses the network, files or another power the code didn't
     use before, Anchor says so beside it. This is found by the words in the code, so it is a help to
     the reader and not a guarantee.
   - **What an assistant wrote stays marked** until somebody changes the line or says they have read it.
7. **The person's own key.** Each company needs an account key of the person's. It would be kept by that
   company's connection and never shown to Anchor or to an assistant.
8. **An owner can bar an assistant** for good, for an office or a school.

## What an outside assistant costs in safety

Turning one on is safe for the computer: it gains no power there. It is not private. What the person
sends is then kept by another company under that company's rules, and Schooner can't take it back.

## What is built

| Part | State |
|---|---|
| The rules, `lib/mate/helpers.cap` | Built, with tests in `tests/mate/` |
| Anchor's window and the sheets, `examples/shroud/schooner/pilot/` | Built. Capstan AI and ChatGPT give sample answers. On a page whose host can pass words to Claude, Claude really answers |
| Capstan AI behind it | Not joined |
| A connection to Anthropic or OpenAI, and somewhere safe for a key | Not built: Schooner has no network or key store yet |
| Checking a suggestion with the compiler | Built on the page, with Capstan's own language server. Schooner can't run it yet |

A compiler that finds no problem has not shown that a change does what was asked. Somebody still has
to read it, which is why it stays marked.

The rules are tested, not proved. The type checker keeps the three ends apart within one program; in
Schooner they would be three programs, kept apart by the kernel.
