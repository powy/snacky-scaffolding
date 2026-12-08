# ADR-0024: Server state: TanStack Query

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **TanStack Query (chosen)** | Caching, refetching, loading and error states, invalidation after mutations; de facto standard; generated client produces its query options (ADR-0029) | Concepts to learn (query keys, invalidation) |
| SWR | Lighter, very simple API | Mutations and invalidation less complete |
| `fetch` + `useEffect` + local state | No dependency | Cache, duplicate requests and race conditions handled by hand; classic source of bugs |

**Justification.** All frontend data comes from the API, which is exactly what TanStack Query handles. It also removes the need for a global store (Redux, Zustand) for server data; a small store is added only for real client-only state.

**Discussion.** Query functions throw on an error response; the error arrives as problem details (ADR-0083, ADR-0091). Conventions are set once: query key structure per feature, `staleTime` per kind of data, retry policy (no retries on 4xx responses) and invalidation after each mutation. All cached private data is cleared on logout and on account switch. Router loaders prefetch through the same query options, so a page load does not fetch the same data twice.
