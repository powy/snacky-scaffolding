# ADR-0005: Decision records: Architecture Decision Records in `docs/adr/`, one file per decision

- **Status:** Accepted
- **Date:** 2026-12-05 (rewritten at the conversion from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

**Why it matters.** A decision record explains why the code is the way it is, which the code alone cannot do. Kept in the repository, records are versioned, reviewed in pull requests and readable by agents, so the intent stays visible to the people and agents who change the code. A record documents a choice; it does not prevent a regression, which is the job of tests and lint rules.

| Option | Pros | Cons |
| --- | --- | --- |
| **Architecture Decision Records in `docs/adr/`, one file per decision, `NNNN-<slug>.md` (chosen)** | The format of the owner's project kit, shared by all the owner's projects and widely known; one independent file per decision, so a record is linked, reviewed and superseded on its own; two pull requests rarely edit the same file | Many files; reading by topic goes through the index |
| One file per decision inside the earlier `docs/decisions/`, keeping the `D58` identifiers | No renaming of references | A format of its own, unlike the owner's other projects |
| One file per category, holding several decisions (the earlier register) | Reading by topic in one file | Long files; parallel pull requests edit the same file; a decision cannot be linked or superseded on its own |
| An external wiki (Notion, Confluence) | Comfortable editing and commenting | Not reviewed or versioned with the code, so it drifts; agents need a connector to read it |
| No written record | No effort | Choices cannot be explained months later; an agent may revert a deliberate choice |

**Justification.** The owner's project kit already sets Architecture Decision Records as the standard of every project. Converting before any project starts from this foundation costs one mechanical change; converting later would cost it in every project. The records' content already matched the format (context, options, justification, consequences), so no decision's content was rewritten.

**Rules.**

1. **One decision per file**, `docs/adr/NNNN-<slug>.md`, from `_template.md`: a title stating the decision, a status, a date, a topic, then the context, the options in a table (chosen option first), the justification, a discussion when the trade-off needs depth, a *Depends on* line and the sources.
2. **The index.** `docs/adr/README.md` lists every record with its choice, a short reason and its status, grouped by topic, in the same pull request as the record. Agents read the index line of a domain before touching it, and the record when in doubt (ADR-0004).
3. **Numbers.** Numbers are permanent and never reused. The earlier identifiers were kept (D58 became ADR-0058), so 0002 and 0015 stay retired and 0051 reserved. A new record takes the next free number shown in the index. When two branches take the same number, the second to merge renumbers; a CI check refuses two records with the same number.
4. **Changing a decision.** An accepted record is not rewritten: a change of mind is a new record that supersedes it and links to it, and the old record's status becomes *Superseded by ADR-NNNN*. Corrections that change no decision (a typo, a broken link, a clarified sentence) are allowed.
5. **References.** Text and code comments cite a record by its number: `ADR-0044`, `# ADR-0044: …`. A feature spec's own decisions are cited `RFD-D3` (ADR-0004); a decision that matters beyond its feature is promoted to a record.
6. **History.** The [changelog](changelog.md) lists the changes made to the register before its conversion to one file per decision. After it, git history and superseding records carry the history.
7. **A project started from this foundation** keeps the records as its own and continues the numbering (see `docs/starting-a-project.md`).
8. **A new tool, library or pattern** not covered by a record gets one first, accepted before it is used. It is never added silently.

**Depends on:** ADR-0004.
