# M1 Max UMA candidate (Graphics V6 research, no release)

Opt-in launcher experiment using the existing four-patch Graphics V5 performance executable. No new runtime binary, no native dispatch substitution. The Native Metal V41.2 public checkpoint is compile-only; its native resource import and end-to-end FPS gain are unverified. See [Native Metal architecture](https://github.com/fabriziodee/3r1-Native-Metal/blob/main/docs/ARCHITECTURE.md).

The candidate follows the native project's ownership/lifetime principle: restore residency waits, avoid nonblocking texture refresh, turn off forced thin recording and two descriptor-cache shortcuts, restore indirect batching, and try four view/map workers. This is a grouped quality-recovery hypothesis, not an isolated optimization or a claimed speedup. The four compiled patches still contain other default-on changes; it is not a recreation of the original binary. Texture budget defaults to 55 (the local quality reference); use explicit 70 for same-budget comparison. Output resolution and render scale are unchanged.

Use a dedicated checkout of this branch, with the existing performance state and no active session. Run:

```bash
python3 -m unittest discover -s tests -p 'test_m1_uma_profile.py' -v
bash Play.command --macos-perf --m1-uma --check
bash Play.command --macos-perf --m1-uma
```

The save and cache of the existing performance profile are reused. To revert, omit --m1-uma. Never run both profiles simultaneously. No change to the standard runtime, Native Metal repository, or game files is required.

For comparison, use the same scene, camera, weather, warm cache, explicit texture budget and backend. Report at least four minutes of actual input-confirmed gameplay, sample count, frame times, dropped pipelines, texture backlog and system swap; separately record visual correctness. If quality improves, isolate changes before adopting them. If FPS falls, retain the original profile and use a short CPU/Metal trace to identify the actual critical path. No FPS improvement verified.

## Local follow-up — December 1, 2026

Developer log of candidate a50df1bc9: 41 FPS samples; 34 with at least 3,000 draws/frame, median 4.8 FPS, range 2.8–7.5 FPS, median 208.55 ms/frame. The 256-list limit caused measured waits of up to 106.4 ms; 27 unsupported i64 atomic operation error messages also occurred. This is not a matched scene comparison, and error messages are not counts of unique pipelines. Restore 1024 as the sole candidate profile change, retaining the other guards and settings. Monitor memory pressure; do not disable synchronization or claim a speedup without evidence. No change to main or Native Metal.
