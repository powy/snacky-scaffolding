# ADR-0082: Serving the frontend in production: one image with the API

- **Status:** Accepted, subject to the acceptance test named below
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

*Reviewed by a second opinion, whose corrections are included: missing files after a deployment occur with a single instance too, exact caching rules, a fallback that excludes missing files, the limits of "one image", and the checks of the cookie test.*

**What is decided.** The frontend is a set of static files produced by a build (ADR-0022). This decides which program sends them to the browser in production, given that ADR-0018 requires the pages and the API at the same address, with the API under `/api`. It also decides how the frontend receives its configuration.

| Option | Pros | Cons |
| --- | --- | --- |
| **The API serves the built frontend (chosen as the default).** One image contains the API and the built files; FastAPI sends the files and answers under `/api` | One combined artifact to build, version and deploy; the single address holds by construction; security headers set in one place; end-to-end tests run what is deployed | Python is slower than a specialized server at sending files; the image build needs Node as well as Python |
| A separate proxy container (Caddy or nginx) that sends the files and forwards `/api` | Fast at sending files; a classic layout | Two images to build and deploy together; the forwarding rules are a second place where the single address can break |
| A CDN in front | The fastest for distant visitors | Depends on the host (ADR-0040); the CDN's own behavior can only be tested once deployed |

**Justification.** Simple and correct by default, faster when a measurement asks for it. The options are not exclusive: a CDN or a proxy can sit in front of this image. Moving the serving of files later changes no business code, but it is not free: the caching, routing and security-header rules below must be applied by whichever layer then serves the page.

**Scope and limits.** "One image" means one combined frontend and API artifact; the worker, the database and the HTTPS layer still exist. The choice holds for a static frontend; a frontend rendered on the server (ADR-0022's trigger for revisiting) would need another answer.

**The image.** A multi-stage build: Node builds the frontend; the final image contains Python and the built files, without Node or the frontend's build dependencies. The frontend calls the API with relative addresses under `/api`, so it needs no host name per environment.

**Caching.**

| Resource | Rule |
| --- | --- |
| Files whose name contains a fingerprint of their content, served successfully | `Cache-Control: public, max-age=31536000, immutable` |
| The HTML page | `Cache-Control: no-cache`: it may be stored but is checked with the server before each use |
| API responses | Their own rule, `private, no-store` (ADR-0054) |
| A "not found" answer for a file | No long caching |

The long cache applies only to files whose address changes with their content. None of this updates a tab that is already open.

**Routing.**

- The API, the health checks (`/healthz`, `/readyz`) and any other reserved backend address are handled before the fallback. An unknown address under `/api`, or an unsupported method, returns the API's proper error, never the HTML page.
- A missing file among the built files returns a real `404`. Returning the HTML page there would hide the failure behind a parsing error in the browser.
- Only a page navigation (`GET` or `HEAD`) to an unknown address receives the HTML page, since the frontend handles its own pages.
- Starlette's `StaticFiles(html=True)` does not provide this fallback; it is written and tested.

**After a deployment: an open tab runs the previous frontend.**

- **Missing files.** A tab opened before a deployment can ask for a piece of JavaScript that the new version no longer contains, since some pieces are loaded only when a page is first visited. This happens with a single instance too, and a CDN does not fix it by itself. By default the frontend detects a piece that fails to load (Vite's load-error event) and offers a controlled reload, without a reload loop and without discarding unsaved input unannounced.
- **Projects that need uninterrupted sessions or deploy over several instances** keep the files of previous versions in a storage every instance can reach, publish files before any page refers to them, and state how long they are kept. This is decided per project with its hosting (ADR-0040).
- **API compatibility.** Shipping one image does not make the frontend and the API the same version in every browser. An API change stays compatible with the frontend of the previous release, as ADR-0075 requires for the database: add first, remove one release later.

**The frontend's configuration.** Some values differ between environments or projects and are needed by the frontend: the enabled languages (ADR-0076), the active sign-in providers (ADR-0017), the publisher's details of the legal pages (C09), the upload size limit (ADR-0058), the feature flags the frontend needs (ADR-0089). The backend reads its configuration from environment variables at start (ADR-0040); the frontend runs in the browser and cannot.

| Option | Pros | Cons |
| --- | --- | --- |
| **A public API address, `GET /api/config` (chosen).** The frontend asks the API for its configuration when it starts | One image for every environment, so the image that passed the tests is the one in production; each value exists once, in the backend's configuration; works whoever serves the files; the answer is in the API's schema, so the frontend receives it with checked types (ADR-0029) | One small request before the first screen is complete; a public address, which must never return a secret |
| Values written into the files at build time | Nothing to load; the simplest frontend code; common practice with Vite | One build per environment, so production runs a build nobody tested; a change of value needs a rebuild; values shared with the backend exist twice and can disagree (a sign-in button shown for a provider the backend has not enabled) |
| The server writes the values into the HTML page when it sends it | No extra request | Works only when the API serves the page, which rules out a proxy or a CDN later; a script written into the page conflicts with the security headers of C10 |
| A configuration file generated when the container starts | Works with any file server; a known pattern | A script that runs before the application at each start; values not checked by types; a second mechanism beside the backend's configuration |

- **Why one build.** Building once and configuring at start is the established practice for deployable software: the Twelve-Factor App keeps configuration in the environment and separates build from run, and continuous delivery asks to build an artifact only once. For frontends, building per environment is nevertheless widespread, because the build tools make it the easy path. The principle is the recognized practice; the public address is one accepted way to apply it to a frontend, not a universal standard.
- **An explicit list.** The answer is built from a dedicated typed description that names each field, never from the backend's settings with some fields removed: a new secret setting would otherwise leak by default. A test checks that the answer contains only the declared fields.
- **Build-time values** stay allowed for what belongs to the build itself, such as the version shown in the interface.
- **If the request shows as a visible delay,** writing the values into the page is added for the page the API serves, with the public address remaining the reference. Not built until measured.

**End-to-end tests and the production cookie.** The end-to-end stack (ADR-0034) runs this image in its production settings, with the worker and the database, behind a small HTTPS proxy, with test credentials of its own. Playwright accepts the test certificate (`ignoreHTTPSErrors`), so nothing is installed on a machine. The application trusts forwarded HTTPS information only from that proxy. This tests the application artifact and its HTTPS integration; it does not validate each future host's configuration. Daily development keeps the plain cookie of ADR-0018.

**Acceptance test, written first.** In Chromium, Firefox and WebKit: sign in through the real flow; the browser stores `__Host-session`; the response sets `Secure`, `HttpOnly`, `Path=/`, no `Domain` and the chosen `SameSite`; the cookie authenticates the next request; sign-out removes it. This record is validated subject to that test, which could not be run before the code exists.

- The test address is `https://localhost`. A dedicated host name was suggested, to avoid depending on browsers' exceptions for localhost; it must be declared on each machine, with administrator rights, and those exceptions concern `http://localhost`, not a real HTTPS address. If the test fails on `https://localhost`, the browsers run inside Docker, where a host name costs nothing.
- If a browser refuses the cookie with an accepted certificate, the next step is a test certificate authority trusted inside an isolated test environment. A check against a real deployment is extra coverage, not the first fallback.

**Depends on:** ADR-0017, ADR-0018, ADR-0022, ADR-0029, ADR-0034, ADR-0040, ADR-0054, ADR-0058, ADR-0075, ADR-0076, ADR-0080, C09, C10.
