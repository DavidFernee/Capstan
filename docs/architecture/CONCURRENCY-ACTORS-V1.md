# Actors v1: surface and semantics

**Status:** step S1 of the
[concurrency plan](../proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md). The compiler checks
actor declarations (step A9), links, credits and replies (A10), and budgets, spawns and what only
actor Main may do (A11, A8). The C backend builds programs with actors
(P4), with timers, standard input, files and the network (P5), and runs them on several threads (P6). The
native backend does the same without a C compiler (N3, N4). This document makes David's decisions D1 to D29 (plan §5.1 and §5.4) exact enough to implement and test.
Where it goes beyond them, §10 says so. §11 records what David has decided since and what is still open.

The rules in §§4 to 7 and 9 are run by a bounded reference machine,
[`verification/actor_machine.cap`](../../verification/actor_machine.cap) (step S2). §12 says what that
does and does not show.

## 1. Terms

- **Actor:** a record with its own fields, its own heap and one mailbox. Only its own constructor and
  behaviours can name its fields.
- **Handler:** one run of a constructor or a behaviour, for one message. A handler runs to its end
  before the same actor starts another.
- **Message:** the arguments of a send, an answer, a notice, a timer event or an I/O completion.
- **Hops:** a number each message carries. It bounds how long a chain of messages can grow.
- **Steps:** a count each handler starts with. It bounds how long one handler runs.
- **Quiet:** no handler is running and no message is queued.

## 2. Declarations

```capstan
actor struct Counter {
    int total;
    Link<Printer> out;

    new(int start, Link<Printer> printer) { self.total = start; self.out = printer; }

    behaviour add(int n) { self.total += n; }
    behaviour report(Reply<int> r) { r.answer(self.total); }
}
```

1. `actor` is a struct modifier, beside `linear` and `lockable`; `behaviour` declares a method that
   runs only as a handler. An actor has exactly one `new`, which sets every field before anything reads
   one. A behaviour returns nothing. An actor has no type parameters.
2. A field is named only inside the actor's own constructor, behaviours and ordinary methods.
   Ordinary methods are called only from inside the actor.
3. `self` may be used only to reach a field or an ordinary method. It cannot be stored, captured by a
   closure, passed, returned or sent. No type may name an actor, except as the `A` in the runtime types
   of §3, so no variable, field or parameter can hold one.
4. A behaviour cannot be called. It is reached by a send, an answer, a notice, a timer or a completion.
5. Every constructor and behaviour parameter is Static, Copy or Move in the sendable classification
   (`docs/SPEC.md`). A NotSendable parameter is an error.
6. Nothing that may block is reachable from a constructor or behaviour, and none reads a constant that
   is not Static (`docs/SPEC.md`, "the blocks effect" and "constants confined"). Actor Main's
   constructor has the exceptions stated there.
7. A program has either `int main()` or `actor struct Main`, never both. Stage 0 refuses actors.
8. `actor struct Counter limits { mailbox: 8, heap: 1 << 20 } { ... }` sets what one such actor may use:
   `mailbox`, `replies` and `io` slots, `heap` bytes, and `steps` in one handler. A limit not named has
   the default of D21. Hops and batches belong to the whole program, so they are not limits of an actor.

## 3. Linear runtime values

Each is used exactly once on every path. None can be copied, and none is a user type.

| Type | Stands for | Ways to use it up |
|---|---|---|
| `Link<A>` | a pool of credits for one actor | move it, `release()` |
| `Credit<A>` | the right to put one message in A's mailbox | a send, `give_back()`, move it |
| `Reply<T>` | the duty to answer one request | `answer(value)`, `refuse()`, move it |
| `Kept` | the linear arguments of a refused send (§5.1) | move each field out, then `destroy(kept)`; or `release()` |
| `Budget` | the right to create actors, with their heap and slots | a spawn, `give_back()`, move it |

`link.credit()`, `link.split(k)` and `link.notify()` borrow the link. `budget.take(actors, heap, slots)`
borrows the budget and returns a smaller one, or none if it holds too little or is asked for less than
one actor or a negative amount. `budget.take_for(A)` takes one actor with the heap and mailbox that `A`
declares.

An actor may hold linear values in its fields between messages. Its code may move one out, and must
put one back before the handler or method ends, on every path, unless the actor stops (§6.2).

## 4. Links and credits

1. A spawn returns the only `Link` for the new actor, holding one credit for each mailbox slot.
2. `link.credit()` takes a credit out of the pool, or gives `none` when the pool is empty.
   `link.split(k)` moves `k` credits into a new link for the same actor, or gives `none` when the
   pool holds fewer than `k` or `k` is less than 1.
3. **A credit always goes back to the link it came from,** wherever that link now is: when the handler
   of its message ends, on `give_back()`, or when its message is dropped by a stopping actor. If that
   link has been released, the credit retires: it stops existing.
4. So a link may be moved or released while credits from it are in hand, in a field or in a message.
   They stay good: a send with one still reaches the actor.
5. `link.notify()` asks for one `credit_returned` message when the pool has a credit: at once if it has
   one now, or else when the next one comes back. The slot for that message belongs to the link, so
   it is always free. Asking again replaces the request, so a link never has two. Sending the link to
   another actor, or releasing it, cancels the request. The message runs
   `behaviour credit_returned()`, which an actor that calls `notify()` must declare.
6. The message carries one hop fewer than the handler that asked. A handler with none left cannot ask,
   so `notify()` gives an outcome that must be used: `Asked` or `HopsSpent`.

## 5. Messages

### 5.1 Sending

`c.add(5)` consumes the credit `c` and has one linear outcome that must be matched:

- `Sent`: the message is queued.
- `Refused(credit, kept, why)`: nothing was queued. The credit comes back, and `kept` holds the
  message's linear arguments, each in a field with its parameter's name. The sender still has
  everything it would have copied. A `Reply<T>` is kept as `Reply<T>?`, which is `none` when
  `reply_to` made it in this send (§5.3). A `Secret` or host handle is not in `kept`: the sender may use
  its own name for it in the `Refused` case, and nowhere else after the send.

`why` is the first of these that applies, so the same state always gives the same answer:

| Reason | When |
|---|---|
| `NoReplySlot` | the message makes a request and the sender has no reply slot left (§5.3) |
| `Stopped` | the receiver has stopped |
| `HopsSpent` | the sending handler has no hops left |
| `MessageTooLarge` | the copy would not fit in the receiver's whole heap quota |
| `ReceiverHeapFull` | the copy does not fit in what is left of it now |

The copy's size is reserved against the receiver's quota before anything is queued. The queued message
carries one hop fewer than the handler that sent it. A send is one atomic step: no other actor sees
part of it.

### 5.2 Order

Messages from one sender to one receiver start in the order they were sent. Nothing is promised about
the order between different senders.

### 5.3 Requests

1. `reply_to(got_total)` may be written only as an argument of a send. It names one of the sender's own
   behaviours, which takes an `Answer<T>`: `Value(v)` or `Refused(why)`, where `why` is `Declined`
   (the holder called `refuse()`), `Stopped` or `ReceiverHeapFull`.
2. It takes one of the sender's reply slots. With none left, the send is refused with `NoReplySlot`. If
   the send is refused for another reason, the runtime gives the slot back.
3. `answer` and `refuse` queue one message in that slot, so they always have room in the mailbox. An
   answer that does not fit in the requester's heap arrives as `Refused(ReceiverHeapFull)`. The
   request promises the room for a refusal in the requester's own heap, so a refusal always fits. A
   requester without that much room is refused with `NoReplySlot`.
4. A handler with no hops left can still answer or refuse, and the message then also has none. The
   request paid for it. This cannot run on for ever, because a handler with no hops cannot make
   another request.
5. An answer to an actor that has stopped is dropped and its slot given back.

## 6. An actor's life

### 6.1 Spawning

`spawn Counter(0, link) with b` consumes the budget `b` and gives `Spawned(Link<Counter>)` or
`Refused(Budget, kept, why)`. A refusal creates nothing. **A spawn needs a hop, like a send.** The
constructor runs as the new actor's first message, with one hop fewer than the handler that spawned
it. Anything sent to the new actor queues behind it.

The new actor gets everything in `b`: its heap quota and its mailbox slots are those of `b`, which is how a
spawn overrides the declared ones. Its reply slots, I/O slots and steps are always the declared ones.
If `b` holds more than one actor, the others stay with it until §6.4 gives them back. `why` is the first
of these that applies:

| Reason | When |
|---|---|
| `HopsSpent` | the handler that spawns has no hops left |
| `BudgetTooSmall` | `b` holds no actor, no mailbox slot, or less heap than an empty actor needs |
| `ArgumentsTooLarge` | the copy of the arguments does not fit in the heap of `b` |

### 6.2 Stopping

`stop()` ends the handler and the actor. It is written only in a behaviour, not in a method or the
constructor. On every path to it, the checker requires that the actor's
linear fields and locals are used up. The runtime then empties the mailbox, using up each linear value
in it: credits go back to their links, a `Reply` is refused with `Stopped`, a `Link` is released, a
`Budget` is given back, a host authority is closed and a `Secret` is wiped. Its timers are cancelled.
Host handles and secrets that the actor's fields hold, directly or in an optional, are closed and wiped too.
A refusal made here for a request that was still queued carries one hop fewer than that request did, as
if a handler had refused it. So a requester can start again elsewhere, and the chain still ends.

### 6.3 Actors nothing can reach

An actor other than Main is **unreachable** when it is idle and has no message, no timer, no pending
I/O, no answer and no notice to come, and no link to it and no credit for it exists. Nothing can ever run
it again. The runtime stops it, using up its linear fields as §6.2 does for a mailbox. (Decided by David, 25 December 2026; §11.)

### 6.4 Giving back the budget

A stopped actor's heap is freed at once. Its record, and its place in the spawn budget, are given back
only when no link to it and no credit for it is left and no answer to it is still to come.

A budget goes back, then or on `give_back()`, to the budget it was taken from, wherever that one now is.
If that one has itself been used up, it goes to the one before it, and so on up to the program's own.

## 7. Bounds

1. **Steps.** Every loop back-edge, function entry and runtime operation costs a step. Running out is a
   trap.
2. **Hops.** Input, network events, I/O completions and timer events start with the full budget. A
   send, a spawn and a notice carry one fewer than the handler that caused them, and are refused at
   zero. So without outside input, all work ends.
3. **Scheduling.** At most one worker runs an actor at a time. A worker handles at most one batch of
   messages from an actor before it moves on. There are as many workers as processor cores, or as
   `CAPSTAN_WORKERS` says, and at most 64. What other actors do may change what a handler sees of them
   while it runs: a receiver may take a message or stop, a credit may come back, and an I/O slot may
   become free.
4. **Timers.** `start_timer(clock, ms, reply_to(b))` never waits. The timer takes one of the actor's I/O
   slots, and a reply slot for its answer. It runs for at least 1 millisecond and at most 366 days, so
   timers cannot renew hops faster than time passes (D28). If nothing was started, the outcome says why:
   the first that applies of `NoReplySlot`, `NoIoSlot`, `OutOfRange`, `ClockFailed` and `NoRoom` (for files and the network). Timers fire in the
   order they are due, then in the order they were started.
5. **Standard input.** `start_read_line(max, reply_to(b))` takes the same two slots. Lines go to those who
   asked, in the order they asked. Each gets a whole line. If one stops while
   part of its line has arrived, the next in order gets all of that line.
6. **Files.** `start_dir_read(d, path, max, reply_to(b))` and the others take the same two slots, and room in
   the actor's heap for what they write. A few threads do the work, on copies: they share nothing with an
   actor. One actor's operations are done in the order it started them. If it stops, they are still done,
   and nobody is answered. The program ends when none is left.
7. **Network.** `start_tcp_connect()`, `start_tcp_send()`, `start_tcp_receive()`, `start_udp_send()` and
   `start_udp_receive()` take the same two slots, and room in the actor's heap for what they send or may
   receive. The scheduler does them, with sockets that never wait. On one stream those that send are done
   in order, and so are those that receive; all wait for one that connects first. Each ends by its deadline once
   those before it have, and at once when its stream or authority is closed. If the actor stops, they end and
   nobody is answered. The answer to a receive is `NetBytes`, which only the network library opens. What the
   network does is not replayed by a seed.
8. **Heap.** An actor that allocates past its own quota, after a collection, traps. A sender can only
   ever cause a refusal.

The starting values are those of D21, still to be measured on Aldis and Seachest. The minimum timer
period is proposed as 1 millisecond, on the same terms.

## 8. Starting and ending

1. Actor Main's constructor takes the program's `Budget`, or nothing. It gets host authorities from
   the issuers that `main` uses today, which it must call itself. It runs with a full hop budget, and
   may wait only before its first spawn. The program's `Budget` is 1,024 actors, 65,536 mailbox slots
   and all of `CAPSTAN_MAX_HEAP` but what Main keeps: the memory the constants use, and Main's own
   declared `heap`.
2. **A trap in any actor stops the whole program** (D3). It is reported once, for the first worker that
   traps, and no other worker prints anything after that.
3. The program ends when it is quiet and no timer or I/O is pending. Its status is the one Main set
   with `set_exit_status(n)`, or 0. Only actor Main's code may call it.
4. If the program would end while a request is still unanswered, it stops with an error (CWE-833) that
   names the requester and the holder of the `Reply`. *See §11.*
5. With `CAPSTAN_SCHED_SEED` set, one worker runs, and the seed chooses the next actor and the order of
   completions. A batch is then one message, so every order the rules allow can happen. The same
   program, inputs and seed give the same run. Without a seed but with one worker, actors take turns in the order they
   became ready; with several workers, no order is promised beyond that of messages from one actor to another. With a seed, time moves only when a timer fires, and the seed chooses how many handlers
   run first. `CAPSTAN_SCHED_TRACE=1` prints what the scheduler does, naming actors and behaviours
   but no values, and `CAPSTAN_SCHED_VERIFY=1` checks the laws of §9 after every message, or with several workers whenever only one of them has an actor.

## 9. Laws

These hold after every step. They are what the runtime is tested against.

1. **Credits.** For each actor, credits in links, in hand, on queued messages, on the message being
   handled and retired add up to its mailbox slots. So a mailbox never overflows.
2. **Replies.** Each reply slot in use is matched by exactly one `Reply` or one queued answer.
3. **Heap.** Memory used and reserved never exceeds an actor's quota.
4. **Budget.** Unused budget and existing actor records add up to what Main was given.
5. **Work.** Every step that is not outside input lowers a finite measure of the work left.
6. **Isolation.** No pointer leads from one actor's heap into another's. *The machine has no pointers,
   so this law is for G1 and P3.*

## 10. What this adds to the plan

Writing the rules out showed places where the plan was silent or where following it literally would
break one of its own promises. Each is filled here in the way the governing rule requires.

| Gap in the plan | What would go wrong | Rule |
|---|---|---|
| Hops are charged for sends only | two actors that spawn each other and stop would run for ever | a spawn costs a hop (§6.1) |
| A `credit_returned` notice has no stated hops | with full hops, two actors could wake each other for ever | it carries one fewer than the handler that asked (§7) |
| "Hops strictly decrease" is false for refusals at zero hops | the termination argument (G4) has a hole | the request pays for its answer (§5.3) |
| Messages left in a stopped actor's mailbox | their replies, credits and budgets would be lost | stopping uses each one up (§6.2) |
| The budget returns at `stop()` | records kept alive by old links would no longer be counted | it returns when nothing names the actor (§6.4) |
| Credit conservation (G2) has no term for released links | the law is false as written | credits can retire (§4) |
| No way to give up an unused `Credit`, `Link` or `Budget` | a linear value with no way to use it up | `give_back()` and `release()` (§3) |
| No name for the behaviour a notice runs | `notify()` could ask for a message nobody handles | `credit_returned()` (§4) |
| Main's parameter, and how it sets the exit status | not stated | §8 |
| Who gets a budget back when its spawner holds several, or none | "the spawner's `Budget`" could name two or nothing | the one it was taken from (§6.4) |
| How a declared default and a spawn's budget fit together | two sources for one quota | `take_for(A)` reads the declaration; the spawn uses what it is given (§6.1) |
| Mailbox slots in Main's `Budget` | D21 gives actors and heap only | 1,024 mailboxes of the default size (§8) |

## 11. Decided and open points

1. **Unreachable actors (§6.3): decided.** D22 says an actor ends only by `stop()`. Then one whose last
   link is released keeps its heap and its place in the budget until the program ends, and a
   long-running server can leak until every spawn is refused. On 25 December 2026 David chose to have
   the runtime stop such an actor, which amends D22. It needs no search, only counts the runtime
   already keeps. It does not find a group of actors that only link to one
   another; that still needs the collector D22 rejected.
2. **Requests never answered (§8.4): our choice, accepted with the merge of #1355 on 27 December 2026; David did not decide it separately.** Linearity forces a `Reply` to be used up, but an actor may keep
   it in a field for ever. The reference machine reaches such states, so the class can be expressed.
   The rule makes it a safe stop at the end of the program. A server that never becomes quiet would
   not notice.

3. **How an actor asks for a timer or input: our choice, accepted with the merge of #1355 on 27 December 2026; David did not decide it separately.** The plan leaves the
   wording open. The other form considered was a link to a built-in actor, asked by messages.

A refusal also tells a sender whether a receiver is full or stopped. That is a channel between actors,
and noninterference is not claimed (plan §4.7).

## 12. What the reference machine shows

It explores every reachable state of small systems and checks laws 1 to 5 on each. A handler may take
any allowed action in any order, so each scenario covers every handler that uses that scenario's
actions. It also removes seven rules one at a time and checks that a law then fails, and removes the
rule of §6.3 and checks that unreachable actors appear.

- **Bounds:** three actors, three links, one or two mailbox slots, one reply slot, up to three hops, up
  to five steps and two outside events. Every scenario finishes; one that hit its limit would fail.
- **Left out:** credits carried in messages, heap quotas drawn from the budget, refused spawns, `kept` values, I/O slots, batches,
  `Budget` values in messages, and memory itself.
- **The runtime against the machine (P4):** `tests/actors/differential.c` has the runtime take random
  steps, with several spawned actors, links, requests, notices and stops, and prints its whole state after each.
  `tests/actors/replay.cap` checks that the machine allows each step. The same test breaks seven
  rules of the runtime, one at a time, and must find each.
- **Every small program (P7):** `tests/actors/stress.py` has the same driver try every action in every state,
  up to five actions (six in a full run) with at most three actors and three links, and the machine checks
  each step. It also runs the actor programs with ThreadSanitizer, seeds and collections, and refuses each
  credit, slot, split, message, answer and spawn in turn.
- **Not a proof:** it is a check of these rules within those bounds, and of the runtime on the programs
  that were run.

**The workers.** `verification/actor_scheduler.cap` is a second machine, for how several workers share the work: how
they sleep, wake each other, look after the timers and end. It checks, in every state that a few workers, actors, messages and
timers can reach, that no actor is run twice at once, that no wake-up is lost, and that the program ends when nothing is
left. It has the rules of both runtimes, and shows that each is needed.

**What is proved** (in HOL, `lib/hol/`), for any number of actors, links, messages and slots, and about
models of these rules, not about the runtimes' code:

| Statement | Library |
|---|---|
| Credits are conserved. A mailbox never holds more than its slots, and whoever holds a credit finds one free | `actor_credits.cap` |
| A message is a separate copy of the same shape. If no heap refers into another before a send, none does after | `actor_copy.cap` |
| What one outside event causes is bounded, so without news all work ends | `actor_hops.cap` |
| An actor with n others before it in the queue is taken after n batches. It is in the queue once or run by one worker, never both | `actor_turns.cap`, `actor_credits.cap` |
| The same choices give the same run, if each step leads one way | `actor_replay.cap` |

That the runtimes follow these models is tested, not proved.

The November task and channel models stay in the test run for now. The plan retires them in a separate
change.
