# Linux guide (experimental)

**English** | [Русский](../ru/LINUX_GUIDE.md)

`victory-linux` starts VIctory AMD on Linux through Proton. It is one Python file with no dependencies, and does on
Linux what `VIctory.ps1` does on Windows: it looks at the PC, picks the settings, builds the shader cache and starts
the game.

**State: it reaches the 3D world and stays there, at about 20 fps on the test PC.** It used to end in a random freeze after
one to two minutes; the launcher now works around the cause, and three runs of five minutes in the world went through.
Longer sessions have not been tested. It has been tested on [one PC](#the-pc-it-was-tested-on): see the
[results](#results) and the [known problems](#known-problems) before you try it.

This repository and its releases contain no game content. You supply the files yourself.

## What you need

- An AMD RX 6000 or newer with Mesa's RADV driver.
- `umu-launcher`. On CachyOS and Arch: `sudo pacman -S umu-launcher`.
- **GE-Proton**, in Steam's `compatibilitytools.d`. With none there, umu downloads one. In the tester's experience
  other Protons crash, either while compiling shaders or when the 3D world opens.
- Python 3.9 or newer (tested with 3.14), and `lspci` (`pciutils`).
- A game folder with one `.exe` in it. With several, say which: `./victory-linux set GameExe=your_executable.exe`.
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
| `VICTORY_GUARD_ASK=1` | Without it the game [freezes at random](#random-crashes-freezes): the runtime makes memory of the process itself read-only |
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

**Frame rate and freezes.** Frames with at least 500 draws, which leaves menus and loading screens out:

| Run | Profile | Frames | Median | p10 | 1% low | Over 100 ms | End |
|---|---|---|---|---|---|---|---|
| 1 | Windows + `PORT_CBV_PLACE=0`, played | 308 | 22.5 fps | 10.7 | 1.9 | 27 (8.8%) | froze after 62 s |
| 2 | as 1, `PORT_CONSTANTS=0`, `PORT_ALL=0`, played | 604 | 15.6 fps | 10.1 | 4.2 | 58 (9.6%) | froze after 73 s |
| 3 | as 2, started by a script | not recorded | | | | | froze after 50 s |
| 4 | as 2, started by a script | not recorded | | | | | froze after 136 s |
| 5 | as 1, script | 4 | | | | | froze after 32 s |
| 6 | as 1, script | 399 | 15.3 fps | 7.9 | 3.3 | 71 (17.8%) | froze after 69 s |
| 7 | as 1, `GUARD_ASK=1`, script | 5252 | 20.7 fps | 14.6 | 6.9 | 127 (2.4%) | **no freeze**, stopped after 300 s in the world |
| 8 | as 7, script | 5119 | 20.5 fps | 14.3 | 6.5 | 147 (2.9%) | **no freeze**, same |
| 9 | as 7, script | 5006 | 20.3 fps | 14.1 | 7.1 | 128 (2.6%) | **no freeze**, same |

(`PORT_...` and `GUARD_ASK` stand for the switches of those names with the `VICTORY` prefix.) Times are from the start of
the log, loading included. In runs 5 to 9 the script pressed Enter at the start screen and nothing else. In runs 3 and 4 it
pressed nothing; whether somebody at the PC did was not recorded.

Runs 7 to 9 are the same scene and can be compared with each other. Runs 1 to 6 are short and in different places: do not
read them against the others. There is no measurement of this PC under Windows.

## Known problems

### Random crashes (freezes)

**6 of 6 runs in the 3D world without `VICTORY_GUARD_ASK=1` froze**, at a different moment each time. The picture stops for
good while the ambient sound goes on playing. The log ends in mid-run with no error, the process stays alive, and it has
to be killed. With the switch, which the launcher sets, 3 of 3 runs of 300 s in the world did not.

What was seen in frozen runs:

- The card is idle (0% busy) and the kernel logs no GPU reset or hang. There was RAM to spare (5 GB in run 3).
- Private memory of the process below 32 MB had become read-only, in whole 64 KiB blocks: the stack of the first thread
  (`0x20000-0x110000`) and the process heap (`0x160000-0x260000`). It was so in each of the 3 frozen runs looked at
  (4, 5 and 6), and in none of the runs with the switch.
- In run 4, five threads stood in the runtime's write-fault handler waiting for the `GUARDS` lock, two of them interrupted
  by a write to that heap inside `RtlReAllocateHeap`. `victory-submit` and four other `victory-wide` threads waited for the
  same lock. One `victory-wide` thread was asking about the range `0x0-0xC0000`, another about `0x0-0x10000`.

What it comes from, by the code (`guard()` in `crates/victory-gpu/src/watch.rs`): a range whose first block is noted absent
counts as the title's view memory, and `is_view` is not asked. Address 0 is such a hole, and the title has buffers at a null
address. So all of `0x0-0xC0000`, and more, is made read-only. Wine keeps the first stack and the heap just there; Windows
puts them elsewhere. An allocation made while `GUARDS` is held then faults, and the fault handler waits for `GUARDS`. Which
thread held the lock was not seen: that last step is from the code.

`VICTORY_GUARD_ASK=1` makes the runtime ask every time. What that costs in frame rate has not been measured. A fix in the
runtime would be to ask `is_view` when the first block is only absent.

### Others

- `no host pipeline library: pipelines are not kept` in every log: the runtime's pipeline library does not come up, so
  only the driver's cache keeps compiled pipelines.
- `textures picked by index: the card has no room for more` comes up soon after the world loads, with about 8.4 of the
  11.5 GB video memory budget in use.
- `--proton-log` writes hundreds of megabytes a minute and slows the game: never measure with it on.

## Reporting

Attach `run-*.log`, `settings-*.txt` and `frames-*.csv` of the same launch, the output of `./victory-linux doctor`, and
your distro, kernel, Mesa and Proton versions. Do not attach or link game content.
