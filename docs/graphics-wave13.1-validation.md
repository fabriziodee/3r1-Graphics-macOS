# Wave 13.1 - M1 Max atomic compatibility

## Physical GPU validation

- Apple M1 Max, MSL 3.1.
- Atomic U32 ADD: PASS.
- UINT64 arithmetic: PASS.
- Atomic U64 ADD and MAX: rejected.
- Two-pass UINT64 MAX reduction: 4/4 PASS.
- Parallel reduction: 65,536 elements.

## Shader translator diagnostics

- Wide image atomic diagnostics implemented.
- Patch reversibility: PASS.
- Cargo check: PASS (8.89 seconds).
- Release build: PASS (39.06 seconds).
- Compiler errors: 0.
- Warnings: 11.

## Limitations

The reduction prototype is not a generic atomic
replacement. Previous-value semantics and resource
synchronization must be preserved.

No production fallback or FPS improvement is claimed.
Original runtime and caches remain unchanged.
