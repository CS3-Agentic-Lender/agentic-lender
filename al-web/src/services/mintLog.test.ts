import { Timestamp } from 'firebase/firestore';
import { describe, expect, it } from 'vitest';
import { toMintLog } from './loanFileService';

describe('toMintLog', () => {
  it('keeps readable lines and drops unknown steps, bad times and missing text', () => {
    const log = toMintLog({
      status: 'running',
      startedAt: Timestamp.fromDate(new Date('2026-12-01T10:00:00Z')),
      lines: [
        { at: '2026-12-01T10:00:01Z', step: 'note_sent', text: 'Note sent', txHash: '0xabc' },
        { at: '2026-12-01T10:00:02Z', step: 'warp', text: 'Unknown' },
        { at: 'yesterday', step: 'note_confirmed', text: 'Bad time' },
        { at: '2026-12-01T10:00:03Z', step: 'note_confirmed' },
        null,
      ],
    });
    expect(log).toEqual({
      status: 'running',
      startedAt: new Date('2026-12-01T10:00:00Z'),
      lines: [{ at: new Date('2026-12-01T10:00:01Z'), step: 'note_sent', text: 'Note sent', txHash: '0xabc' }],
      error: null,
    });
  });

  it('reads an unknown status as no log, and a missing lines field as no lines', () => {
    expect(toMintLog({ status: 'paused', lines: [] })).toBeNull();
    expect(toMintLog({ status: 'failed', error: 'Out of gas' })).toEqual({ status: 'failed', startedAt: null, lines: [], error: 'Out of gas' });
  });
});
