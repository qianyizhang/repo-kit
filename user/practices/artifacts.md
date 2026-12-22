# Artifacts and verification

Before tracking an artifact, name the task that needs it after review. Keep the smallest evidence that supports the claim. A still can show a state. A timing or ordering claim needs the sequence. Preserve unresolved defects and the limits of the original review.

| Material | Outcome |
| --- | --- |
| Source code and identities, active contracts, useful fixtures and behavior tests | Keep in Git. Record attribution, rights and the original identity separately from where the bytes live. |
| Reproducible derivatives | Keep the canonical input and recipe. Generate on demand unless a named reader needs a ready copy or replay would cost more than retention. |
| Release, accepted design, consequential finding or usable end-to-end result | One bundle per major outcome. Its README records result, source revision, check summary, limits and retention. Include only supporting files needed to use or verify it. |
| Logs, working captures and intermediate reports | Temporary, under ignored `.artifacts/<outcome>/` where a bundle is useful. A routine check needs only its handoff result. |
| PR review copies | Use [pull request artifacts](github.md#pull-request-artifacts) for selected evidence. Retain required evidence independently of GitHub’s preview. |
| Durable evidence | Track a bundle when requested or needed for an active claim. Otherwise record the outcome in its existing owner. Keep hashes consumed by integrity, installation or provenance checks. |

- **Image format** · Prefer WebP for raster images kept in Git to reduce bandwidth. Use PNG where a consumer or workflow requires it.
- **Acceptance** · Validate the delivered bundle and failure paths through stable interfaces. Recheck changed inputs or failures. Historical paperwork alone does not establish current behavior. [Delivery verification](github.md#final-verification)
- **Scratch workspaces** · Before creating a full review checkout or a repeat build, check for reusable inputs and outputs, estimate additional disk use, and check available space. Default to one pinned baseline and one compatible dependency install per batch, with a fresh output directory per check. Create an isolated checkout when the check requires it and hydrate only the inputs it needs. Record the owner and retirement point for each extra workspace.
- **Closeout** · Promote accepted decisions and unresolved work to their owners. At the planned retirement point, keep the evidence needed for review and replay, then retire recoverable duplicates after checking active readers. Retire spent bundles and superseded records. Review remaining bundles after 30 days and retain only those with an active need and next review date. Preserve licenses and explicit retention duties with their rationale.

## Before removing a tracked copy

Choose the proof for the remaining need. A provenance record describes what was received. The same identity can survive a change in storage.

| Remaining need | Evidence before removal |
| --- | --- |
| Historical context only | Keep the dated finding and its limits with the decision. Link the original revision when useful. If recovery matters, verify the historical contents. For LFS, fetch the objects into an empty cache and check them against the pointers. |
| Rebuild on demand | Regenerate without the old output. Compare using the consumer's contract. Match the original digest for pinned bytes, or test the agreed behavior and tolerances for equivalent outputs. |
| Exact input or rollback | Keep an independent, authorized recovery path. Restore into an empty location, verify identity and exercise the reader before relying on it. Keep the locator and restore instructions with the owner. |

Check active readers and symlink targets. Repair links and routes. Narrow claims that lose necessary evidence. Delete disposable output without creating a new archive or maintaining a reader solely to open it.
