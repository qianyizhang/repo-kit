import { gzipSync, gunzipSync } from 'node:zlib';
import type { Snapshot, UsageOverview, UsageRecord } from '../usage/model.ts';
import { overview } from '../usage/overview.ts';
import { timezoneSchema } from './contracts.ts';

export type RetainedSnapshot = {
  metadata: Omit<Snapshot, 'records'>;
  recordChunks: Uint8Array[];
};
export type RetainedHistory = {
  snapshot: RetainedSnapshot;
  overviews: UsageOverview[];
  bytes: number;
};

const chunkSize = 2048;
const chunksPerExportPage = 2;

export function retainHistory(snapshot: Snapshot): RetainedHistory {
  const { records, ...metadata } = snapshot;
  const overviews = timezoneSchema.options.map((timezone) => overview(snapshot, timezone));
  const recordChunks: Uint8Array[] = [];
  // Bound the string and decoded array needed at once, even for evidence in a large history.
  for (let start = 0; start < records.length; start += chunkSize) {
    recordChunks.push(gzipSync(JSON.stringify(records.slice(start, start + chunkSize))));
  }
  const bytes =
    Buffer.byteLength(JSON.stringify({ metadata, overviews })) +
    recordChunks.reduce((total, chunk) => total + chunk.byteLength, 0);
  return { snapshot: { metadata, recordChunks }, overviews, bytes };
}

export function* readUsageRecords(
  snapshot: RetainedSnapshot,
  newestFirst = false,
): Generator<UsageRecord> {
  const chunks = newestFirst ? snapshot.recordChunks.toReversed() : snapshot.recordChunks;
  for (const chunk of chunks) {
    const rows = decodeRecords(chunk);
    if (newestFirst) rows.reverse();
    yield* rows;
  }
}

function decodeRecords(chunk: Uint8Array): UsageRecord[] {
  return JSON.parse(gunzipSync(chunk).toString()) as UsageRecord[];
}

export function readUsagePage(snapshot: RetainedSnapshot, page: number) {
  const chunks = snapshot.recordChunks;
  const start = page * chunksPerExportPage;
  if (page !== 0 && start >= chunks.length) throw new Error('Usage export page is out of range.');
  const end = start + chunksPerExportPage;
  return {
    records: chunks.slice(start, end).flatMap(decodeRecords),
    nextPage: end < chunks.length ? page + 1 : null,
  };
}

export function restoreSnapshot(snapshot: RetainedSnapshot): Snapshot {
  return { ...snapshot.metadata, records: [...readUsageRecords(snapshot)] };
}
