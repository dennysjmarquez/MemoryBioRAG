"""Private append-only state for manual route reviews; no memory client."""
from contextlib import contextmanager
import fcntl
import json
import os
import stat
import time
from uuid import uuid4

LIMIT = 5
WEEK = 7 * 86400


@contextmanager
def open_journal(path):
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+', encoding='utf-8') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError('Journal is not a private file')
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield Journal(file)


class Journal:
    def __init__(self, file):
        self.file = file
        self.started = None
        self.stopped = False
        self.records = {}
        self.pending_close = False
        self.audited = 0
        self.native_verdicts = self.promotions = 0
        for line in file:
            if not line.endswith('\n'):
                raise ValueError('Incomplete journal frame')
            self._apply(json.loads(line))

    def _apply(self, row):
        kind = row['event']
        if kind == 'start' and self.started is None and type(row['at']) is int:
            self.started = row['at']
            return
        if self.started is None or self.stopped:
            raise ValueError('Invalid journal sequence')
        if kind == 'stop':
            self.stopped = True
            return
        if kind == 'session_start' and not self.pending_close:
            self.pending_close = True
            return
        if kind == 'session_end' and self.pending_close:
            self.pending_close = False
            self.audited += 1
            self.native_verdicts += row['native_verdicts']
            self.promotions += row['promotions']
            return
        ident = row['review']
        if kind == 'shown' and ident not in self.records and len(self.records) < LIMIT:
            self.records[ident] = {k: row[k] for k in ('target', 'stamp', 'question', 'reformulation')}
            return
        if ident not in self.records:
            raise ValueError("Unknown or excess review")
        record = self.records[ident]
        if kind == 'decision' and set(record) == {'target', 'stamp', 'question', 'reformulation'} and row['value'] in (
                'would_use', 'would_not_use', 'no_decision'):
            record[kind] = row['value']
        elif kind == 'complete' and 'decision' in record and not {'complete', 'stale'} & record.keys() and (
                row['useful'] in ('yes', 'no') and type(row['interruption']) is int and row['interruption'] in (0, 1, 2)):
            record[kind] = (row['useful'], row['interruption'])
        elif kind == 'stale' and kind not in record:
            record[kind] = True
        elif kind == 'correction' and record.get('decision') == 'would_use' and 'stale' not in record:
            record[kind] = True
            self.stopped = True
        else:
            raise ValueError('Invalid journal sequence')

    def append(self, event, **fields):
        row = dict(event=event, **fields)
        self._apply(row)
        self.file.write(json.dumps(row, ensure_ascii=False) + '\n')
        self.file.flush()
        os.fsync(self.file.fileno())

    def shown(self, target, stamp, question, reformulation):
        ident = uuid4().hex
        self.append('shown', review=ident, target=target, stamp=stamp, question=question, reformulation=reformulation)
        return ident

    def state(self, now=None):
        now = int(time.time()) if now is None else now
        records = self.records.values()
        summary = dict(shown=len(records), completed=sum('complete' in r for r in records),
                       incomplete=sum('complete' not in r for r in records),
                       stale=sum('stale' in r for r in records), corrections=sum('correction' in r for r in records),
                       useful=sum(r.get('complete', (None,))[0] == 'yes' for r in records),
                       very_disruptive=sum(r.get('complete', (None, None))[1] == 2 for r in records))
        summary.update({choice: sum(r.get('decision') == choice for r in records)
                        for choice in ('would_use', 'would_not_use', 'no_decision')})
        if self.stopped or self.native_verdicts or self.promotions:
            status = 'stopped'
        elif self.pending_close:
            status = 'inconclusive_unverified_close'
        elif self.started is not None and now < self.started:
            status = 'invalid_clock'
        elif summary['shown'] == LIMIT or self.started is not None and now - self.started >= WEEK:
            status = 'inconclusive' if summary['completed'] < LIMIT or summary['stale'] else (
                'threshold_met' if summary['useful'] >= 3 and summary['very_disruptive'] <= 1 else 'threshold_not_met')
        else:
            status = 'open'
        return dict(status=status, audited_sessions=self.audited, native_verdicts=self.native_verdicts,
                    promotions=self.promotions, **summary)
