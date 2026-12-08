# ADR-0058: File transfer path

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** File storage

| Option | Pros | Cons |
| --- | --- | --- |
| **Uploads and downloads through the API (chosen as the default)** | Authorization, size limit, type detection and logging in one place; identical on local disk and object storage; single origin, no CORS (C10) | Bandwidth and connections go through the API; unsuited to very large files (video, hundreds of megabytes) |
| Direct browser-to-storage upload with a signed URL, then confirmation to the API | Bytes never reach the API; free scaling; resumable large uploads (multipart) | The bucket must accept cross-origin requests (bucket CORS); size and type can only be checked afterward; two steps to keep consistent; local disk must emulate signed URLs |
| Download by redirect to a short-lived signed URL | Relieves the API | The URL stays valid for a few minutes after access is removed; it can leak into logs and browser history |

**Chosen: both modes, behind one protocol, the API by default.** The frontend never knows which mode is used; the server decides per use.

**One two-step protocol for every upload.**

1. The browser asks the API to upload a file (name, announced size and type, target). The API checks permissions, announced size and allowed type, creates the `files` row in state `pending` (ADR-0059), and answers `{file_id, upload_url, method, headers}`.
2. The browser sends the bytes to `upload_url`.
3. The browser tells the API the upload is complete. In direct mode, the API copies the object to its final key, checks that copy and sets the row to `ready` (see "Published bytes are immutable").

| Mode | `upload_url` points to | Checks |
| --- | --- | --- |
| **API (default)** | The application's own route `PUT /api/orgs/{organization_id}/files/{file_id}/content` | While streaming: cut as soon as the size limit is exceeded (`Content-Length` is not trusted), type detected from the first bytes; the row becomes `ready` in the same request |
| **Direct** | A signed URL to the bucket, valid a few minutes, bound to one staging key | Afterward, at step 3, on the copy at the final key: real size read from object metadata, type detected from the first bytes; out of limits, the objects are deleted and the upload refused |

**Details of the protocol.**

- **Completion is always allowed.** The browser calls step 3 in both modes and does not need to know which one is used; in API mode the call is harmless and answers that the file is ready.
- **API mode reads the raw request stream** and counts the bytes as they arrive. FastAPI's `UploadFile` writes the whole body to disk first, so the size limit would apply too late.
- **Content hash in direct mode.** The server never sees the bytes, so it cannot compute the hash during the upload. A task computes it from the final object after completion; the column is empty until then. Leaving it empty for good was the alternative: two kinds of files would exist, and anything relying on the hash would have to handle both.

**Published bytes are immutable.** A signed upload URL stays valid for its lifetime and can be used more than once. If the object it points to were the one served, a client could upload an allowed file, complete the upload, then write other bytes to the same key: the recorded type, size and hash would no longer describe what is served. The portable core of ADR-0056 has no conditional write that could refuse the second upload.

- In direct mode the signed URL points to a **staging key**. On completion, the server copies the object to a **final key** that no signed URL ever pointed to, validates that copy (real size, type from the first bytes), then sets the row to `ready`. The staging object is deleted; one left behind is removed with the abandoned uploads (ADR-0059).
- In both modes, a `ready` object is never rewritten. Replacing a file creates a new file.
- Proof: using the upload URL again after completion changes neither the served content nor its metadata.

| Option | Pros | Cons |
| --- | --- | --- |
| **Both modes built, direct mode through a staging key and a copy (chosen)** | The difficult mechanism exists once, tested, before any project needs it; no project builds its own variant in a hurry or without the copy | More to build now, for a mode the foundation's own example does not need; a large file is stored twice for a moment; one more operation in the storage interface (copy) |
| Only the API mode built; direct mode recorded as a later addition | The flaw cannot exist; less to build and test | The first project with large files builds direct mode itself, under pressure, with the risk of a second way of doing it |
| Direct mode unchanged, with a very short URL lifetime | Nothing to build | The replacement stays possible during the lifetime |

The reason for the choice is the purpose of the foundation: a mechanism that is tedious and easy to get wrong is provided ready and in one form, even if not every project uses it.

**Upload policies.** The mode is chosen per use, on the server, with the limits:

```python
UPLOAD_POLICIES = {
    "item_attachment": UploadPolicy(max_size=25 * MB, types=DOCUMENTS, transfer="api"),
    "video":           UploadPolicy(max_size=4 * GB,  types=VIDEOS,    transfer="direct"),
}
```

A project adding a use with large files declares a policy in `direct` mode: no new route, no frontend change, since the upload component follows `upload_url`.

**Downloads.** Through the API by default (permission checked on every request). A policy can choose a redirect to a short-lived signed URL instead, accepting that the URL stays valid a few minutes after access is removed and can leak into logs or browser history.

**What direct mode costs.**

- **Local disk** has no bucket. Its implementation issues an HMAC-signed URL pointing to an application route, so direct mode works in development without an emulator, even though the bytes go through the API.
- **Bucket CORS.** The browser sends to another origin, so the bucket must allow the application's origin. `mise run storage:setup` applies the rule on the configured bucket and `storage:check` (ADR-0057) verifies it. It is provider configuration, done once.
- **Checks happen after the upload.** A client can send a larger file or another type than announced; it is detected and deleted at step 3, but it was stored briefly. This is the accepted trade-off of the mode.
- **Abandoned uploads** (bytes sent, step 3 never called) leave a `pending` row; the cleanup task of ADR-0059 removes the row and the object.
- **Tests.** Direct-mode integration tests run against the emulator, with the `storage_s3` marker (ADR-0057). The end-to-end journey stays in API mode, so the emulator needs no browser CORS setup.

**Not in the foundation: resumable and multipart uploads.** One signed URL allows one single upload (up to 5 GB per object on AWS; other providers set their own limits). Resuming an interrupted upload or going beyond that needs multipart upload: one signed URL per part, then a final assembly, and a browser library such as Uppy. It is left to projects that need it (heavy video); the two-step protocol accepts it without breaking anything, since step 1 would return several URLs instead of one.

**Reversibility.** Each use switches mode by changing its policy. Removing direct mode later only removes code paths; nothing in business code depends on it.

**Depends on:** C10, ADR-0055, ADR-0056, ADR-0057, ADR-0059.

## Sources

- [Google Cloud, HMAC keys](https://docs.cloud.google.com/storage/docs/authentication/hmackeys)
