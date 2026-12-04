# Graphics V5 — installation and launch on macOS

[Italiano](graphics-v5-tutorial.it.md) · [English README](../README.md) · [README italiano](../README.it.md)

This is an experimental compatibility launcher, not a native macOS port or a guarantee of playability. Use only authorized local installations. No game files are distributed.

## 1. Prepare your Mac

- Apple Silicon Mac with Rosetta, Xcode command-line tools, [Homebrew](https://brew.sh/) and [Rustup](https://rustup.rs/).
- Install [CrossOver](https://www.codeweavers.com/crossover). The reference is CrossOver 26.3 with D3DMetal. Create a 64-bit Windows 10 bottle named `GraphicsV5`, select **D3DMetal** in its graphics settings and close any applications running in that bottle.
- Have an authorized compatible Xbox Series installation already available as readable local files. Choose the directory containing `game_scarlett_master.exe` and its associated data. The launcher uses the directory in place; it does not duplicate the game.
- Download the Windows x64 package from the [official DirectX Shader Compiler releases](https://github.com/microsoft/DirectXShaderCompiler/releases), extract it and locate `bin/x64`, containing `dxcompiler.dll` and `dxil.dll`.

Install the Windows cross-compiler in Terminal:

```bash
brew install mingw-w64
```

## 2. Build the runtime and save your paths

```bash
git clone https://github.com/fabriziodee/3r1-Graphics-macOS.git
cd 3r1-Graphics-macOS
bash Setup.command
```

When prompted, paste the absolute paths, one per line without quotes. Alternatively, provide them directly:

```bash
bash Setup.command \
  --game-dir "/path/to/game directory" \
  --dxc-dir "/path/to/DXC/bin/x64" \
  --bottle GraphicsV5
```

Setup fetches the pinned VIctory revision, applies both Graphics V5 patches, builds the Windows x64 GNU release with Rust 1.98.1, and installs the runtime and DLLs under `~/Library/Application Support/3r1/Graphics-V5/bin`. It records local SHA-256 hashes for launch-time integrity checks. Running setup again with an intact installation updates the saved game path or bottle without rebuilding. An initial online build requires network access and disk space for the source and Cargo build outputs.

For advanced options, run `bash Setup.command --help`. Offline setup requires a local checkout supplied through `--source-repo`, the toolchain/target and cached Cargo dependencies.

## 3. Validate and launch

```bash
bash Play.command --check
bash Play.command
```

The check validates paths, bottle and installed runtime integrity without starting the game. After setup, you can also open `Play.command` from Finder. The first launch populates the shader cache; initial loading may take time and some scene elements may be incomplete while pipelines compile. Some launcher prompts and errors are currently in Italian.

| Setting | Default profile |
| --- | --- |
| Compatibility | CrossOver, D3DMetal with Metal 4, Rosetta AVX |
| Console profile | Series S |
| Output / rendering scale | 1920×1080 / 50% |
| Texture budget | 70% |
| Transfers | ZeroCopy aliases, pools and tiles; grouped copies |
| Rendering / audio | VIctory upscaler, Wave32 pairs, mesh and water recovery, audio downmix |

Compare the 55% texture budget with the same build:

```bash
bash Play.command --texture-budget 55
```

For the merged opt-in Rosetta/CPU/UMA runtime and GPTK overlay, see the [experimental profiles guide](graphics-v5-experimental.md). Keep the standard profile for comparison.

## 4. Optional FastWine 26.3

Start with standard CrossOver. The reference performance trial used a patched wineserver for CrossOver 26.3. Close other applications in the bottle before using it. Save its absolute executable path with setup to retain the option when launching from Finder.

```bash
bash Setup.command --game-dir "/path/to/game directory" \
  --bottle GraphicsV5 --fast-server "/path/to/FastWine/bin/wineserver"
bash Play.command --check
bash Play.command
```

The example assumes an existing intact runtime; for a fresh installation also provide `--dxc-dir`.

### Building FastWine 26.3

Download and extract the [official CrossOver 26.3.0 source](https://www.codeweavers.com/crossover/source). Use a clean, separate source copy containing `sources/wine`. The following reproduces the documented RBTree wineserver build from an Apple Silicon Terminal:

```bash
cx_src="/path/to/extracted/source"
fastwine_dir=$(mktemp -d "$HOME/3r1-FastWine-26.3.XXXXXXXX")
patch_url="https://raw.githubusercontent.com/Ahmet-Dedeler/VIctory/d28238f9da092b4d6a851de01ff5191cfaf295c1/mac/patches/wineserver-views-rbtree.patch"

curl -fL "$patch_url" -o "$fastwine_dir/wineserver-views-rbtree.patch"
(
  set -e
  cd "$cx_src/sources/wine"
  git apply --check "$fastwine_dir/wineserver-views-rbtree.patch"
  git apply "$fastwine_dir/wineserver-views-rbtree.patch"
  mkdir "$fastwine_dir/build" "$fastwine_dir/bin" "$fastwine_dir/share"
  cd "$fastwine_dir/build"
  "$cx_src/sources/wine/configure" \
    --build=x86_64-apple-darwin --host=x86_64-apple-darwin \
    --enable-archs=x86_64 --without-x --without-freetype --without-gnutls \
    --without-vulkan CC="/usr/bin/clang -arch x86_64" CXX="/usr/bin/clang++ -arch x86_64"
  make -j4 server/wineserver
  cp server/wineserver "$fastwine_dir/bin/"
  ln -s "/Applications/CrossOver.app/Contents/SharedSupport/CrossOver/share/wine" "$fastwine_dir/share/wine"
)
printf '%s\n' "$fastwine_dir/bin/wineserver"
```

If CrossOver is installed elsewhere, adjust the `share/wine` symlink. Supply the printed executable path to setup using `--fast-server`. [Patch attribution and upstream instructions](https://github.com/Ahmet-Dedeler/VIctory/blob/d28238f9da092b4d6a851de01ff5191cfaf295c1/mac/README.md#two-wine-patches-optional-both-for-crossovers-263-source).

## 5. Configuration, logs and troubleshooting

| Symptom | What to check |
| --- | --- |
| Executable not found | Select the directory containing the expected executable, not the executable itself. |
| CrossOver or bottle not found | Check the app location and create the named 64-bit bottle. |
| DXC DLL missing or wrong architecture | Use the official Windows x64 package, not ARM64 or x86. |
| Build failure | Read the reported build log; check Rustup, Homebrew, MinGW and available disk space. |
| Runtime integrity check fails | Restore the original files or create an isolated installation. Do not skip the hash check. |
| Slow loading or incomplete rendering | Record the stage, cache state and logs; graphics compatibility is still experimental. |
| Session lock after a forced stop | Confirm no session is running, then use `rmdir` on the empty lock directory only. |
| `could not find …victory.exe in …drive_c` at launch, exit 2 | CrossOver 26.3's `--cx-app` looks up a path without a drive letter inside the bottle's `drive_c`. Use a launcher that passes the runtime as `Z:/…/victory.exe`; the game path already uses `Z:`. |

- Default local state: `~/Library/Application Support/3r1/Graphics-V5`. Configuration, runtime, cache, data and logs remain there. Each launch writes a separate log and prints its exact path.
- For a custom CrossOver installation, set `GRAPHICS_V5_CROSSOVER_APP` and `GRAPHICS_V5_BOTTLES` to absolute paths. Use the same values for setup and launch.
- Set `GRAPHICS_V5_HOME` to a different absolute directory before both setup and launch to isolate a new build or profile without overwriting the current one.
- A normal launcher exit removes `session.lock`. Never remove it while another session is active.

## 6. Report results

Report chip, RAM, macOS and CrossOver versions, backend, exact revision, texture budget, cache state, scene, duration, real presentation FPS/frame times and any stalls. Separate menus and loading from world rendering. Share only sanitized measurements and original synthetic fixtures; never share game files, keys, executables or private paths.

[Performance issue #22](https://github.com/fabriziodee/3r1-Graphics-macOS/issues/22) · [Measured checkpoint](graphics-v5-checkpoint.md) · [Roadmap](../ROADMAP.md)
