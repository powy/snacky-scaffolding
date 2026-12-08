# ADR-0022: Frontend rendering model: SPA (Vite + React)

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **Client-side SPA built with Vite and React (chosen)** | One backend (FastAPI) and one runtime in production; static build served by any CDN; simple same-site cookie auth (ADR-0018); fast dev loop | No server rendering: public pages are not reliably indexed and link previews need extra work; slower first paint |
| Next.js | SSR, static generation and SEO built in; huge ecosystem; very common in job offers | A second backend (route handlers, server actions, middleware) competing with FastAPI; auth split across two servers; heavier to host outside Vercel |
| TanStack Start | SSR framework built on TanStack Router (ADR-0023); version 1.0 stable since 13 October 2026; can render some routes on the server and keep others client-side | A Node server to run in production; young ecosystem; same two-runtime cost as Next.js |
| React Router v7 in framework mode (formerly Remix) | SSR with a clear loader/action model | Same second-backend issue; more concepts for limited benefit here |

**Justification.** Almost everything the project ships by default sits behind a login (the sign-in, sign-up, password and invitation pages and the legal pages are public, and need no search-engine visibility), where server rendering brings nothing. SSR from day one would add a second server, a second runtime and a split auth model before any public page exists, and possibly for pages that never will.

**Discussion: what if the project succeeds and needs public pages?** It is likely, so the choice must hold up in that case. Public pages come in three kinds, each with a better answer than making the whole app SSR:

1. **Marketing pages** (landing, pricing, blog, docs). The common pattern is a separate static site on the root domain (`example.com`, built with Astro or a CMS) while the app lives on `app.example.com`. Marketing changes then never touch the app, and the static site gets perfect SEO and performance. Most SaaS products are built this way.
2. **Link previews** (Open Graph tags when a page is shared on social networks or chat). Crawlers do not run JavaScript, but this only needs the `<head>` to be rendered: a small server-side handler (or edge function) can inject the right meta tags into the SPA's HTML for shareable URLs.
3. **Public, indexable application content** (public profiles, shared documents, listings). This is the case that truly needs SSR. Because routing uses TanStack Router (ADR-0023), these routes can move to TanStack Start, which is built on the same router, with less rework than changing framework, although data loading, hydration, cookies and deployment still need rework. The SSR layer stays a rendering layer that calls the same FastAPI endpoints; business logic does not move into it.

Search engines can render client-side JavaScript, but with delays and less reliability, so the SPA alone should not be relied on for SEO. The trigger for revisiting this decision is the first feature of kind 3.

SSR is not only for SEO: it can also speed up the first render of logged-in pages, and Next.js can be used as a pure rendering layer over the same API without duplicating business logic. The objection to SSR here is operational (a second runtime to run, secure and deploy), not a principle. This decision is revisited before any dynamic public content is implemented.

## Sources

- [TanStack Start 1.0 (Cloudflare overview)](https://www.cloudflare.com/learning/serverless/what-is-tanstack-start/)
