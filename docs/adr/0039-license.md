# ADR-0039: License: MIT

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

**What is being decided.** What other people may legally do with the code. Without a license file, code is under exclusive copyright by default: on GitHub others may view and fork a public repository, but not reuse, modify or redistribute it. Adding no license is therefore a choice too (all rights reserved). Not legal advice.

**What is common practice.**

- **Permissive licenses dominate.** MIT is the most used license by a wide margin, Apache-2.0 second. A scan of about one million open-source packages found MIT in about 66% and Apache-2.0 in about 13%. On the OSI website in 2025, the MIT page drew about 1.5 million views against about 340,000 for Apache-2.0.
- **It varies by ecosystem.** On PyPI (Python), MIT and Apache-2.0 are close (about 29% and 24% in 2023); on npm, MIT leads clearly (about 53%), followed by Apache-2.0 and ISC. Code published by large companies on GitHub uses Apache-2.0 far more than anything else.
- **Copyleft is a minority.** GPL and AGPL keep a small share, mostly for projects that want every modification to stay open.
- **Startups protecting a product** increasingly use source-available licenses. Sentry's Functional Source License (FSL) lets anyone read and use the code except to build a competing product, and converts automatically to Apache-2.0 or MIT after two years; the Business Source License (BUSL) works similarly with a default of four years.

| Situation | Common practice | Why |
| --- | --- | --- |
| Public personal or learning project | MIT | Simplest; signals the code may be reused |
| Library or tool aimed at wide adoption, including by companies | Apache-2.0 (or MIT) | Explicit patent grant reassures company legal teams |
| Template or starter code meant to be copied | MIT-0 or 0BSD (no conditions), or MIT (notice kept in copies) | Depends on whether copies must keep the notice |
| Self-hosted product whose community changes must stay open | AGPL-3.0, often with a paid commercial license | Anyone offering it as a network service must publish modifications |
| Startup publishing its core product's code | FSL or BUSL ("fair source") | Code visible and usable, but competitors cannot resell it; becomes open later |
| Private commercial product | No public license, private repository | Full control; nothing to publish |

| Option | Pros | Cons |
| --- | --- | --- |
| **MIT (chosen)** | Most recognized license; three short paragraphs; compatible with everything; allows closed-source reuse, including by the owner | Anyone may reuse the code commercially, including competitors; no patent clause |
| Apache-2.0 | Permissive with an explicit patent grant and patent-retaliation clause; preferred by companies | Longer; modified files must be marked; NOTICE file to maintain |
| MIT-0 or 0BSD | No conditions at all, not even keeping the notice | Less known; attribution lost |
| AGPL-3.0 | Anyone offering a modified version as a network service must publish its source; it does not forbid commercial competition | Many companies forbid AGPL dependencies; limits adoption; contributions need an agreement to keep a commercial license option |
| FSL (fair source) | Protects the product commercially while keeping the code public; converts to MIT or Apache-2.0 after two years | Not open source by the OSI definition; less familiar; competitors' use must be judged case by case |
| No license (all rights reserved) | Maximum control; no decision needed now | Code cannot legally be reused or contributed to, even if public; looks like an oversight unless stated in the README |

**Justification.** The license follows from the intended reuse. For this codebase, reused as a foundation for other projects, MIT fits if copies should keep the copyright notice and MIT-0 if they should not. The license of a future product built from it is a separate decision. A permissive license cannot be withdrawn for versions already distributed, so it does not keep every option open; it is chosen knowing that.

**Discussion.**

- **Question 1: will the repository be public?** If it stays private, the license matters less, but anyone who receives the code (a client, a contractor) gets the rights the license grants, and those cannot be withdrawn later.
- **Question 2: could this code become a product someone could compete with?** If yes, a permissive license lets a competitor reuse it legally; FSL protects against that directly; AGPL does not forbid competition but forces a competitor's modifications to be published. Both reduce adoption.
- **The owner can relicense later.** The copyright holder can publish future versions under a different license; versions already published keep the license they were released with. This is simple as long as all code has one owner; outside contributions would need a contributor agreement to keep that freedom.
- **Asymmetry.** Going from closed to open is easy at any time; going from open to closed only affects future versions. Starting more restrictive is the more reversible choice, starting permissive is the more welcoming one.
- **Copyright holder.** The notice names whoever owns the code: a person, or the legal entity that will own the product if the work is done professionally.
- **Dependencies.** The licenses of the actual dependencies, transitive ones included, are inspected before claiming compatibility; the proposed stack is expected to be mostly permissive (MIT, BSD, Apache-2.0). A license check in CI prevents an incompatible dependency from entering unnoticed: the license option of OSV-Scanner, already used for vulnerabilities (ADR-0078), with a list of accepted licenses. No tool is added. Confirmed with the scanner installed (version 2.7.1): the option refuses any license outside the list and fails the scan.
- **Accepted licenses.** The permissive ones: MIT, MIT-0, 0BSD, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, PSF-2.0 and Python-2.0. And MPL-2.0, whose obligations stop at the files of the dependency itself: using it unmodified asks for nothing. The list is the `--licenses` option of the `scan:dependencies` task in `mise.toml`; a license is added to it by a pull request that says why.
- **When the scanner's data is missing or wrong** (the repository's own unpublished package; a package whose license text it does not recognize), `osv-scanner.toml` states the real license, with a reason. The stated license still has to be in the list, so this is a correction and carries no expiry date, unlike an exception (ADR-0078).

**Depends on:** none.

## Sources

- [Choose a License: no license means no permission](https://choosealicense.com/no-permission/)
- [License share across one million packages](https://checkmarx.com/blog/open-source-licenses-insights-and-metrics/)
- [Most popular licenses per package manager, 2023](https://opensource.org/blog/the-most-popular-licenses-for-each-language-2023)
- [OSI top licenses in 2025](https://opensource.org/blog/top-open-source-licenses-in-2025)
- [Licenses used by companies on GitHub](https://solutionshub.epam.com/blog/post/examining-open-source-license-usage)
- [Fair source and the Functional Source License](https://techcrunch.com/2024/09/22/some-startups-are-going-fair-source-to-avoid-the-pitfalls-of-open-source-licensing/)
