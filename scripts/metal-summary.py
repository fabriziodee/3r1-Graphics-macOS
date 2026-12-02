#!/usr/bin/env python3
"""Summarize attributed GPU intervals from an Instruments XML export."""

import argparse
import collections
import re
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


PROCESS_PID = re.compile(r'\((\d+)\)$')


def rows(path, wanted):
    values = {}
    for _, node in ET.iterparse(path, events=('end',)):
        identifier = node.get('id')
        if identifier is not None:
            if node.tag == 'process':
                values[identifier] = node.get('fmt', '')
            elif node.tag in ('start-time', 'duration', 'uint64', 'uint32', 'gpu-state', 'metal-command-buffer-id', 'gpu-channel-name', 'gpu-frame-number'):
                values[identifier] = node.text if node.text is not None else node.get('fmt', '')
        if node.tag == 'schema':
            columns = {column.findtext('mnemonic'): index for index, column in enumerate(node.findall('col'))}
            indexes = [columns[name] for name in wanted]
        if node.tag == 'row':
            result = []
            for index in indexes:
                element = node[index]
                key = element.get('ref', element.get('id'))
                result.append(values.get(key, element.text))
            node.clear()
            yield result


def union_ns(intervals):
    total = 0
    left = right = 0
    for start, stop in sorted(intervals):
        if start > right:
            total += right - left
            left, right = start, stop
        else:
            right = max(right, stop)
    return total + right - left


def load_owners(path):
    owners = collections.defaultdict(set)
    names = ('cmdbuffer-id', 'pid')
    for buffer_id, pid in rows(path, names):
        if buffer_id and buffer_id != '0' and pid and pid != '0':
            owners[buffer_id].add(pid)
    return owners


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('pid', type=int)
    args = parser.parse_args()
    target_pid = str(args.pid)
    owners = load_owners(args.directory / 'metal-command-buffer-frame-assignment.xml')
    matched, active_count = [], 0
    unlabelled_count = 0
    by_frame, by_engine = collections.defaultdict(list), collections.defaultdict(list)
    names = ('start', 'duration', 'channel-name', 'state', 'process', 'cmdbuffer-id', 'frame-number')
    for start, duration, engine, state, process, buffer_id, frame_id in rows(
        args.directory / 'metal-gpu-intervals.xml', names
    ):
        if state != 'Active' or not duration or not start:
            continue
        active_count += 1
        pid = PROCESS_PID.search(process or '')
        # A trace process label takes precedence over a reused buffer ID.
        interval_owners = {pid[1]} if pid else owners.get(buffer_id)
        if interval_owners != {target_pid}:
            continue
        span = int(start), int(start) + int(duration)
        matched.append(span)
        by_engine[engine].append(span)
        # One command buffer ID can appear in many frame assignments.
        if frame_id and frame_id.isdecimal() and int(frame_id) > 0:
            by_frame[int(frame_id)].append(span)
        else:
            unlabelled_count += 1
    print(f'Attributed Active intervals: {len(matched)} / {active_count}')
    if not matched:
        raise SystemExit('No GPU activity could be attributed to the target')
    print(f'Attributed overlap-adjusted GPU active time: {union_ns(matched)/1e9:.3f} s')
    print(f'Observed target activity span: {(max(end for _,end in matched)-min(start for start,_ in matched))/1e9:.3f} s')
    for engine, spans in sorted(by_engine.items(), key=lambda item: -union_ns(item[1])):
        print(f'  {engine}: {union_ns(spans)/1e9:.3f} s ({len(spans)} intervals)')
    print(f'Intervals with a trace frame label: {len(matched) - unlabelled_count} / {len(matched)}')
    interior = sorted(by_frame)[1:-1]
    if interior and not unlabelled_count:
        per_frame = [union_ns(by_frame[frame])/1e6 for frame in interior]
        print(f'Trace frame groups after removing boundaries: {len(interior)}')
        print(f'  GPU active time p50: {statistics.median(per_frame):.2f} ms/group')
        print(f'  GPU active time p90: {sorted(per_frame)[(len(per_frame)*9-1)//10]:.2f} ms/group')
    else:
        print('Insufficient coverage for per-group GPU percentiles')


if __name__ == '__main__':
    sys.stdout.reconfigure(errors="replace")
    main()
