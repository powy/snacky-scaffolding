# ADR-0052: Background work contract: at-least-once execution, idempotent tasks

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Background work

| Option | Pros | Cons |
| --- | --- | --- |
| **At-least-once execution; every task idempotent (chosen)** | Honest about failures: a task is never silently lost; the guarantee every serious engine can provide; failures are recoverable by replaying | Every task must tolerate running twice; external effects need an idempotency key or a check before acting |
| At-most-once (fire and forget, acknowledge before running) | Simplest; never runs twice | A crash loses the task silently; unacceptable for password resets, exports or deletions |
| Exactly-once | What everyone would like | Not achievable across an external system (email provider, model API): the worker can always crash between the external effect and recording it. Engines that claim it provide at-least-once plus deduplication |

**Justification.** If a worker dies after sending an email but before recording success, no mechanism can know whether the email left. The only robust answer is to accept that a task may run again and to make running it again harmless. This moves the problem to where it can be solved: each task's design.

**What the contract requires.** These are requirements on the engine (ADR-0053) and on task code, not separate decisions.

- **Enqueue is durable and atomic with the business write.** There is never a business change without its task, nor a task for a change that was rolled back. Two ways satisfy this: a queue stored in the database, where the task is a row written in the business transaction; or an outbox table written in that transaction and relayed to an external broker. The guarantee is what matters, not the means (ADR-0053 compares them). The email outbox of ADR-0041 uses this mechanism: it is a table of its own, and the sending task is enqueued in the transaction that writes the row and carries only the row's identifier.
- **Recovery of abandoned tasks.** A worker that stops reporting progress (crash, killed container) has its jobs returned to the queue after a timeout; a long task reports progress so it is not mistaken for a dead one.
- **Bounded retries.** A limited number of attempts with growing delays, then a definitive **failed** state, never infinite retries. A raised failure that can never succeed (invalid input) fails immediately without retrying. A business outcome the task returns, such as a resource deleted in the meantime, is not a failure: the job ends as succeeded, without retrying, and logs the outcome (ADR-0050, ADR-0091).
- **Exclusion when needed.** A task can declare a lock key so that two runs for the same subject never overlap (for example one export per account at a time), and a queueing key so the same task is not enqueued twice while one is pending.
- **Context travels with the task.** The organization, the account that triggered it, and the trace context (ADR-0050) are stored with the task, so the trace links the request to its background work and the audit log names the person responsible (ADR-0077).
- **Arguments carry identifiers only.** Never a secret, a link or personal data: arguments are stored with the job, kept with finished jobs (ADR-0079) and displayed by the operations commands (ADR-0074). A task that needs such data reads it from its own table, where its retention is declared. Arguments are a trust boundary (ADR-0047): the task interface parses them with a typed model.
- **What authorizes a task.** Applying the initiator's permissions to every task does not work: account deletion blocks the account first, then runs its cleanup (ADR-0072), so the cleanup would be refused and the deletion would never finish. Removing an organization or a file has the same problem once the membership that allowed it is gone. Each task therefore declares one of two kinds:
  - **Work an account asked for** (an export). The initiator's access is checked again when the task runs (ADR-0045), since it can change in between; if it is gone, the task refuses and delivers nothing.
  - **Completion of a committed intent** (deletion, purge, security email). The task is authorized by the stored operation and its allowed change of state, not by the initiator's current access: it receives the identifier of the operation, such as a deletion request, and checks that the operation exists and is in the state that permits this step. The initiator remains the actor in the audit log.

  | Option | Pros | Cons |
  | --- | --- | --- |
  | **Two declared kinds (chosen)** | An account's lost access stops its work; a decided operation still completes; a task can only finish the operation it names | Each task must declare its kind |
  | Always the initiator's current permissions | One rule | A deletion blocks itself and never completes |
  | Never check again at run time | Simplest | An export is delivered to someone removed in the meantime |
  | A system identity allowed to do everything | Cleanup always runs | A task with altered arguments could delete anything |

  Proof: access removed before an export, nothing is delivered; account blocked before its cleanup, the deletion completes; altered arguments cannot trigger an unrelated cleanup.
- **Scheduling.** Delayed tasks (run at a given time) and periodic tasks (cron-like) use the same mechanism, so they get the same guarantees.
- **Visibility.** Every job has a status (pending, running, succeeded, failed), attempts and last error, so failed work can be inspected and retried.

**Discussion.**

- **What idempotent means in practice.** A task records its effect so a second run detects it (an export already generated, a deletion already done). For external calls, an idempotency key derived from the task is passed when the provider supports it; otherwise the task checks state before acting. The general convention is shared with the API's idempotency keys (ADR-0068).
- **Duplicate side effects that cannot be prevented.** Some providers accept no idempotency key; a rare duplicate email is then accepted and documented rather than hidden.
- **Long tasks.** A multi-step task (a long model call followed by storing the result) is split into steps whose results are saved, so a crash late in the task does not redo the expensive early steps. Whether the engine does this for us (durable workflows) or task code does it by hand is part of ADR-0053.
- **Transactions inside tasks.** The no-external-I/O-in-a-transaction rule of ADR-0009 applies to workers too: a task reads what it needs, calls the external service outside any transaction, then records the result in a short transaction.
- **Testing.** Tests run tasks synchronously in process by default, and dedicated tests simulate a crash after the external effect and check that the replay is harmless. The atomicity of the enqueue is proven separately, against the real engine (ADR-0053).

**Depends on:** ADR-0007, ADR-0009, ADR-0041, ADR-0044, ADR-0045, ADR-0047, ADR-0050, ADR-0053, ADR-0068, ADR-0072, ADR-0074, ADR-0077, ADR-0079, ADR-0091.

## Sources

- [Brandur, Transactionally staged job drains in Postgres](https://brandur.org/job-drain)
