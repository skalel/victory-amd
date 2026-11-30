# Linux guide (experimental)

`victory-linux` starts VIctory AMD on Linux through Proton. It is one Python file with no dependencies, and does on
Linux what `VIctory.ps1` does on Windows: it looks at the PC, picks the settings, builds the shader cache and starts
the game.

**State: it reaches the 3D world with a picture, but every run so far has ended in a random freeze after one to two
minutes. It is not playable yet.** It has been tested on [one PC](#the-pc-it-was-tested-on). See the
[results](#results) and the [known problems](#known-problems) before you try it.

This repository and its releases contain no game content. You supply the files yourself.

## What you need

- An AMD RX 6000 or newer with Mesa's RADV driver.
- `umu-launcher`. On CachyOS and Arch: `sudo pacman -S umu-launcher`.
- **GE-Proton**, in Steam's `compatibilitytools.d`. With none there, umu downloads one. In the tester's experience
  other Protons crash, either while compiling shaders or when the 3D world opens.
- Python 3.9 or newer (tested with 3.14), and `lspci` (`pciutils`).
- Microsoft's 64-bit `d3dcompiler_47.dll` **of Windows 10**. Many Steam games ship it, and `setup` looks for it there.
  The one winetricks installs is of Windows 8.1 and has no `cs_5_1`: with it, some of the game's passes do not compile.

## First run

1. Extract the release zip to a folder on an SSD, and put `victory-linux` (from `release/`) beside `victory.exe`.
2. Run:

```sh
chmod +x victory-linux
./victory-linux setup                      # makes the Proton prefix (once)
./victory-linux set GameDir=/path/to/your/files
./victory-linux doctor                     # says what is missing, and how to fix it
./victory-linux warm                       # builds the shader cache (long the first time)
./victory-linux play
```

When `setup` finds no usable compiler, give it one:
`./victory-linux setup --d3dcompiler /path/to/d3dcompiler_47.dll`.

## Commands

| Command | What it does |
|---|---|
| `setup` | Makes the Proton prefix, installs vcrun2022 and the HLSL compiler, and moves files that the unzip tool left with `\` in their names |
| `doctor` | Checks the PC, the files, the prefix and the Proton |
| `play` | Builds what is missing of the shader cache and starts the game. `--dry-run` prints the settings and stops |
| `warm` | Builds the shader cache ahead of time |
| `fix-shaders` | Moves the shader cache aside so it is rebuilt; run `warm` next |
| `set KEY=VALUE` | Changes `victory.ini`, the same file the Windows launcher uses. With nothing given, shows it |
| `fps` | Frame rate in the 3D world of the last run (menus and loading are left out) |

The prefix is `~/.local/share/victory-linux/prefix`, and the Proton is the newest GE-Proton found. `WINEPREFIX` and
`PROTONPATH` choose others. `VKD3D_CONFIG`, `MANGOHUD` and the like pass through.

Each `play` writes `run-*.log`, `settings-*.txt` and `frames-*.csv` to `logs/`.

## What is different from Windows

The profiles are those of `VIctory.ps1` (v2026.11.30.4). `release/tests` runs the original `Get-Tier` in PowerShell and
compares the two. On top of them, on Linux:

| Setting | Why |
|---|---|
| `VICTORY_PORT_CBV_PLACE=0` | With constants read in place (`VICTORY_PORT_CONSTANTS=1` and `VICTORY_PORT_CBV=1`) every frame is black on the test PC. Copied, the picture is there, and compiled shaders stay valid |
| `VICTORY_FILE_PHYSICAL=0` | A committed section is already a sparse file under Wine; a second file on the disk only adds writes |
| `d3dcompiler_47=n`, `d3d12,d3d12core=n` | Microsoft's compiler and vkd3d-proton, not Wine's own |
| `MESA_SHADER_CACHE_MAX_SIZE=10G` | Mesa keeps 1 GB by default and drops the rest: not enough for about 60,000 pipelines |

Anything in `Extra` of `victory.ini` wins over these, for example `./victory-linux set "Extra=VICTORY_SKIP_INTRO=1"`.

Not there yet: a window, Import Save, Updates, and the ultrawide mod.

## The PC it was tested on

| | |
|---|---|
| CPU | AMD Ryzen 7 5700X, 8 cores, 16 threads |
| GPU | AMD Radeon RX 6750 XT, 12 GB (RDNA2, Navi 22). The runtime's log calls it RX 6700 XT |
| RAM | 24 GB (23.4 GiB usable), and 23.4 GiB of zram swap |
| Disk | NVMe SSD, btrfs with `compress=zstd:1` |
| Screen | 1920x1080, 165 Hz |
| Distro | CachyOS (rolling, updated November 2026) |
| Kernel | 7.3.6-3-cachyos, with ntsync |
| Desktop | Hyprland 0.57.2 (Wayland; the game runs in XWayland) |
| Driver | Mesa 26.3.1, RADV |
| Proton | GE-Proton11-15, umu-launcher 1.4.3 |
| `vm.max_map_count` | 1048576 |

## Results

Release v2026.11.30.4, 2026-11-30, warm shader cache, no Proton log. The profile picked by Auto: Medium quality, 1080p
Series S, FSR 3, locked 30, no frame generation. Intro skipped (`VICTORY_SKIP_INTRO=1`).

**Picture.** With the Windows profile unchanged the window stays black: 0% of it lit at the menu, in repeated runs.
With `VICTORY_PORT_CBV_PLACE=0`, 99.9% is lit. Only brightness was measured; whether every mesh and texture in the 3D
world is right has not been checked.

**Frame rate.** Frames with at least 500 draws, which leaves menus and loading screens out:

| Run | Changed | Frames | Median | p10 | 1% low | Over 100 ms | Froze after |
|---|---|---|---|---|---|---|---|
| 1 | nothing | 308 | 22.5 fps | 10.7 | 1.9 | 27 (8.8%) | 62 s |
| 2 | `VICTORY_PORT_CONSTANTS=0`, `VICTORY_PORT_ALL=0` | 604 | 15.6 fps | 10.1 | 4.2 | 58 (9.6%) | 73 s |
| 3 | as run 2, nobody at the controls | not recorded | | | | | 50 s |
| 4 | as run 2, nobody at the controls | not recorded | | | | | 136 s |

Times are from the start of the log, loading included. These runs were short and in different places, so do not read
run 1 against run 2 as a comparison, nor either of them as a benchmark.

## Known problems

### Random crashes (freezes)

**4 of 4 runs that reached the 3D world with a picture froze**, at a different moment each time (50 to 136 s). The
picture stops for good while the ambient sound goes on playing. The log ends in mid-run with no error, the process
stays alive, and it has to be killed.

What was seen in runs 3 and 4, with the threads looked at while frozen:

- The card is idle (0% busy), and the kernel logs no GPU reset or hang. Run 3 had 5 GB of RAM to spare.
- One or two threads of the title were busy; almost all of the others were waiting.
- In run 4, five threads stood in the runtime's own exception handler, waiting to take one lock for reading. Two of them
  had been interrupted inside the Windows heap (`RtlReAllocateHeap`): `victory-records` and a `victory-wide` thread.
  `victory-submit` and four other `victory-wide` threads were waiting for that same lock.

So it looks like a deadlock on the CPU. Which thread holds the lock, and why the heap's memory faults, is not known
yet. Turning `VICTORY_PORT_CONSTANTS` and `VICTORY_PORT_ALL` off does not avoid it.

### Others

- `no host pipeline library: pipelines are not kept` in every log: the runtime's pipeline library does not come up, so
  only the driver's cache keeps compiled pipelines.
- `textures picked by index: the card has no room for more` comes up soon after the world loads, with about 8.4 of the
  11.5 GB video memory budget in use.
- `--proton-log` writes hundreds of megabytes a minute and slows the game: never measure with it on.

## Reporting

Attach `run-*.log`, `settings-*.txt` and `frames-*.csv` of the same launch, the output of `./victory-linux doctor`, and
your distro, kernel, Mesa and Proton versions. Do not attach or link game content.
