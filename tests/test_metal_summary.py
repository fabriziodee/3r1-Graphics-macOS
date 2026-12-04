from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'metal-summary.py'

def record(tag, value='', identifier=None, ref=None, fmt=None):
    if ref is not None:
        return f'<{tag} ref="{ref}"/>'
    attributes = f' id="{identifier}"' if identifier else ''
    attributes += f' fmt="{fmt}"' if fmt else ''
    return f'<{tag}{attributes}>{value}</{tag}>'

def write_table(directory, table, columns, rows):
    schema = ''.join(f'<col><mnemonic>{col}</mnemonic></col>' for col in columns)
    body = ''.join(f'<row>{"".join(row)}</row>' for row in rows)
    (directory / f'{table}.xml').write_text(f'<trace-query-result><node><schema>{schema}</schema>{body}</node></trace-query-result>')

def interval(start, process, buffer, frame):
    return [record('start-time', start), record('duration', 1_000_000),
            record('gpu-channel-name', 'Compute'), record('gpu-state', 'Active'),
            process, record('metal-command-buffer-id', buffer), frame]

class MetalSummaryRegression(unittest.TestCase):
    def run_fixture(self, missing_label):
        with tempfile.TemporaryDirectory() as working:
            directory = Path(working)
            owners = [(9, 1, 42), (9, 2, 42), (9, 3, 42), (9, 4, 42), (9, 4, 99), (10, 4, 42)]
            write_table(directory, 'metal-command-buffer-frame-assignment',
                        ['cmdbuffer-id', 'frame-number', 'pid'],
                        [[record('metal-command-buffer-id', buf), record('uint32', frame), record('uint64', owner)]
                         for buf, frame, owner in owners])
            game = record('process', fmt='Example game (42)', identifier=11)
            same_game = record('process', ref=11)
            other = record('process', fmt='Other (99)')
            unknown = record('sentinel')
            frame = lambda number: record('gpu-frame-number', number, identifier=number)
            intervals = [
                interval(0, game, 9, frame(1)),
                interval(1_000_000, same_game, 9, frame(2)),
                interval(1_500_000, same_game, 9, record('gpu-frame-number', ref=2)),
                interval(3_000_000, same_game, 9, frame(3)),
                interval(5_000_000, unknown, 10, frame(4)),
                interval(7_000_000, other, 9, record('gpu-frame-number', ref=4)),
                interval(9_000_000, unknown, 9, record('gpu-frame-number', ref=4)),
            ]
            if missing_label:
                intervals.append(interval(11_000_000, same_game, 9, record('sentinel')))
            write_table(directory, 'metal-gpu-intervals',
                        ['start', 'duration', 'channel-name', 'state', 'process', 'cmdbuffer-id', 'frame-number'], intervals)
            return subprocess.check_output([sys.executable, SCRIPT, directory, '42'], text=True)

    def test_reused_id_and_explicit_frames(self):
        result = self.run_fixture(False)
        self.assertIn('Attributed Active intervals: 5 / 7', result)
        self.assertIn('Trace frame groups after removing boundaries: 2', result)
        self.assertIn('GPU active time p50: 1.25 ms/group', result)

    def test_incomplete_coverage_suppresses_percentiles(self):
        result = self.run_fixture(True)
        self.assertIn('Intervals with a trace frame label: 5 / 6', result)
        self.assertIn('Insufficient coverage for per-group GPU percentiles', result)
        self.assertNotIn('p50', result)

if __name__ == '__main__':
    unittest.main()
