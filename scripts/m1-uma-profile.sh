# Opt-in M1 Max / 32 GB quality-first candidate. No native dispatch substitution.
# Keep the patched runtime and restore the upstream residency/texture guards.
# Explicit zeros matter: several #34 optimizations default to ON in the binary.
m1_uma_profile() {
    export VICTORY_WAIT_RESIDENT=1 VICTORY_TEXTURE_NO_WAIT=0
    export VICTORY_M1_MAPPING_BATCH=1
    export VICTORY_THIN=0 VICTORY_THIN_MAC=0 VICTORY_LIST_FAST=0
    export VICTORY_SKIP_TABLED_MIRROR=0 VICTORY_LIST_VIEWS_PERSIST=0
    # Local M1 trace showed 106.4 ms waits at the 256-list limit.
    # Restore the #34 limit for an isolated comparison; retain all other guards.
    export VICTORY_INDIRECT_BATCH=1 VICTORY_LATE_WAIT_LISTS=1024
    unset VICTORY_WIDE_SPIN VICTORY_PIPELINE_EVERY_DRAW
    unset VICTORY_HEAP_SYNC_EARLY VICTORY_EARLY_TEXTURES_MS VICTORY_THIN_THREADS
    export VICTORY_PORT_CBV=0 VICTORY_PORT_CBV_PLACE=0 VICTORY_PACKED_DYNAMIC_SLOTS=0
    # Limit concurrent view/map work on a 10-core M1 Max; this is a hypothesis.
    export VICTORY_MAP_THREADS=4 VICTORY_VIEW_THREADS=4
}

m1_uma_report() {
    printf '%s\n' 'Profile: m1-uma candidate (not a measured FPS improvement)'
    local key
    for key in VICTORY_M1_MAPPING_BATCH VICTORY_WAIT_RESIDENT VICTORY_TEXTURE_NO_WAIT VICTORY_THIN \
        VICTORY_THIN_MAC VICTORY_LIST_FAST VICTORY_SKIP_TABLED_MIRROR \
        VICTORY_LIST_VIEWS_PERSIST VICTORY_INDIRECT_BATCH VICTORY_LATE_WAIT_LISTS \
        VICTORY_PORT_CBV VICTORY_PORT_CBV_PLACE VICTORY_PACKED_DYNAMIC_SLOTS \
        VICTORY_MAP_THREADS VICTORY_VIEW_THREADS; do
        printf '%s=%s\n' "$key" "${!key}"
    done
}
