# Publish selected public files to Vercel Blob

Object Library R2 holds the authoritative staged bytes. The Hong Kong Blob
mirror is temporary and publicly readable. Keep originals, independent
backups and recovery manifests. Use this procedure only for an approved
public distribution selection. Never include private, patient, unlicensed
or local-only material. Keep selection, optimization and site deployment
separate from publication.

1. **Check readiness.** Read the [provider guide](https://r2-object-library.landy123007.chatgpt.site/api-guide.md)
   and [schema](https://r2-object-library.landy123007.chatgpt.site/openapi.json).
   Use that canonical host. Require `configured: true` from
   `GET /api/mirror/status`. Check file count, file and batch sizes and store
   capacity against current limits. Provider quotas can still interrupt access.
2. **Stage.** Inspect the provider's [CLI](https://r2-object-library.landy123007.chatgpt.site/object-library.py)
   before running it. Hash and size each approved file. Run
   `python3 object-library.py upload --folder "mirror/$REPO/$RELEASE" "$FILE1" "$FILE2"`
   with a unique release and explicit files. Use its hidden prompt or pass the
   existing Object Library password only to that host in `x-upload-password`.
   Keep secrets out of arguments, logs, manifests and clients. No Vercel token
   or direct Blob writes. Honor CLI pacing and `Retry-After`. Stop on 403.
   Accept a successful create (201) or reuse only after checking the returned
   key, size, SHA-256 and anonymous R2 readback. Reconcile uncertain uploads
   against the folder inventory before retrying.
3. **Publish.** Save the exact JSON manifest with `repo`, `release` and
   `files`, one `{key, size, sha256}` per verified receipt. Run
   `python3 object-library.py mirror-publish manifest.json` or POST that JSON
   to `/api/mirror/publish` with the same credential. Wait for the synchronous
   response. On uncertain completion replay the identical manifest. Never
   advance a reader on partial results or staging acknowledgments.
4. **Verify.** Require `status: published` for the requested repo and release.
   Match every file back to its exact source key, size and digest. Fetch
   each returned `files[].url` anonymously and compare bytes and SHA-256
   with the local source. Use the receipt URL directly for browser reads,
   reserving `downloadUrl` for attachments. Never construct a URL from a hash.
   Test cross-origin delivery, media type and decoding in the target reader.
5. **Record.** Retain the source identities, manifest and verified receipt.
   For a trial, replay the same manifest and require identical URLs and
   `actualWrites: 0`. Report reuse, failures and separate timings for staging
   (including pacing), publication and independent readback. Keep prior
   routes and both copies. Overwrite, pruning or deletion requires a separate
   decision with exact keys and a reader check.
