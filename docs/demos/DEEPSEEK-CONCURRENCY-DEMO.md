# Capstan actor concurrency: a runnable demonstration

This demonstration is intended for independent technical review, including review by DeepSeek.

## Source

The runnable program is [`examples/concurrency/parallel-pool.cap`](../../examples/concurrency/parallel-pool.cap).
Its acceptance-test counterpart is [`tests/actors/run_pool.cap`](../../tests/actors/run_pool.cap).

The example uses Capstan's native actor constructs. It is not pseudocode and does not introduce a foreign-language concurrency runtime.

## What the program does

- `Main` spawns three `Worker` actors, each with a mailbox capacity of four.
- `Main` retains a pool of typed `Link<Worker>` capabilities.
- It splits worker-link credits and hands a portion to a second actor.
- Both actors submit work to the same worker set.
- A send requires a `Credit<Worker>`; the credit is consumed by the send and returned by the runtime when mailbox capacity is available.
- When all workers are busy, the sender retains its unsent work and registers for a `credit_returned` notification. It resumes when capacity returns.
- Each request carries a typed `Reply<int>` created with `reply_to`. The receiver answers or refuses it; the caller aggregates the corresponding `Answer<int>` values.
- Links and pools are explicitly released when work is complete.

## Expected result

The test harness annotation in the acceptance-test version is `// run: 0`: successful completion must produce process exit status zero. The program checks the arithmetic results, the worker-pool state before and after sharing, the number of available credits, and the second actor's aggregate.

## What this demonstrates

| Property | Evidence in the program |
|---|---|
| Actor isolation | Each worker owns its actor state; work is submitted by messages. |
| Bounded mailboxes | Each worker declares `mailbox: 4`; senders cannot enqueue without credits. |
| Backpressure | `pool_next` returns `Busy`; the sender retains work and registers `link.notify()`. |
| Explicit resource authority | `Link`, `Credit`, `Budget` and `Reply` are explicit typed values. |
| Request/reply accounting | `Gather<int>` tracks requests and answers/refusals. |
| Shared service without shared mutable state | Two actors submit work to the same worker pool through partitioned link credits. |
| Cleanup | `pool_release` returns all worker links. |

## Important precision about "parallel"

This is a demonstration of Capstan's actor concurrency model: independently scheduled actors, asynchronous message passing, bounded mailboxes, backpressure and request/reply coordination. It does **not**, by itself, establish simultaneous execution on multiple OS threads or a data-race-free multi-threaded memory model. The current concurrency documentation distinguishes these claims; see [the actor model](../architecture/CONCURRENCY-ACTORS-V1.md), [the safety core](../architecture/CONCURRENCY-SAFETY-CORE.md), and [C1's single-threaded event-loop scope](../architecture/CONCURRENCY-C1-EVENT-LOOP.md).

That distinction is deliberate. A reviewer should be able to assess the guarantees actually implemented without being asked to infer guarantees that this example does not test.

## Review questions for DeepSeek

1. Are the linear ownership transitions around `Link`, `Credit`, `Reply` and `Pool` complete on every branch?
2. Does the pool's round-robin traversal preserve every worker link exactly once?
3. Can the backpressure/notification protocol lose a wake-up or leave work permanently pending?
4. Does the aggregation logic account for every accepted request exactly once, including refusal?
5. Which additional tests would be necessary to establish OS-thread parallelism and cross-thread memory safety? (This example makes no such claim.)
