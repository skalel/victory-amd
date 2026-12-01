# Linux guide (experimental)

**English** | [Русский](LINUX_GUIDE.ru.md) | [Português (Brasil)](LINUX_GUIDE.pt-BR.md)

`victory-linux` starts VIctory AMD on Linux through Proton. It is one Python file, and does on Linux what
`VIctory.ps1` does on Windows: it looks at the PC, picks the settings, builds the shader cache and starts the game, from a
window or from the terminal.

**State: it runs in the 3D world with a picture, at about 15 fps on the test PC.** Random freezes and a black 3D world are
worked around by the launcher. A session of 44 minutes went through that way, but with
[missing and flickering textures](#textures-and-lights). It has been tested on [one PC](#the-pc-it-was-tested-on): see the [results](#results) and the
[known problems](#known-problems) before you try it.

This repository and its releases contain no game content. You supply the files yourself.

## What you need

- An AMD RX 6000 or newer with Mesa's RADV driver.
- `umu-launcher`. On CachyOS and Arch: `sudo pacman -S umu-launcher`.
- **GE-Proton**, in Steam's `compatibilitytools.d`. With none there, umu downloads one. In the tester's experience
  other Protons crash, either while compiling shaders or when the 3D world opens.
- Python 3.9 or newer (tested with 3.14), and `lspci` (`pciutils`). For the window, GTK 4.10 or newer and PyGObject: on
  CachyOS and Arch, `sudo pacman -S gtk4 python-gobject`. The commands need neither.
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

All but the first can be done in the window too: `./victory-linux`.

When `setup` finds no usable compiler, give it one:
`./victory-linux setup --d3dcompiler /path/to/d3dcompiler_47.dll`.

## The window

`./victory-linux`, or `./victory-linux config`, opens it. It has the options of the Windows launcher and writes the same
`victory.ini`. PLAY starts the game and turns into STOP, which ends the game at once, a frozen one too. The game goes on when
the window is closed. Output shows what the last command said (kept in `logs/launcher.log`).

It is drawn on the CPU, so that it takes no video memory from the game. `GSK_RENDERER` chooses another renderer.

## Commands

| Command | What it does |
|---|---|
| none, `config` | Opens the window |
| `setup` | Makes the Proton prefix, installs vcrun2022 and the HLSL compiler, and moves files that the unzip tool left with `\` in their names |
| `doctor` | Checks the PC, the files, the prefix and the Proton |
| `play` | Builds what is missing of the shader cache and starts the game. `--dry-run` prints the settings and stops |
| `warm` | Builds the shader cache ahead of time |
| `fix-shaders` | Moves the shader cache aside so it is rebuilt; run `warm` next |
| `set KEY=VALUE` | Changes `victory.ini`, the same file the Windows launcher uses. With nothing given, shows it |
| `fps` | Frame rate in the 3D world of the last run (menus and loading are left out) |

The prefix is `~/.local/share/victory-linux/prefix`, and the Proton is the newest GE-Proton found. `WINEPREFIX` and
`PROTONPATH` choose others. `VKD3D_CONFIG`, `MANGOHUD` and the like pass through.

The folders may be anywhere on the PC. Proton runs in a container that sees little outside your home, so the launcher shares
its own folder and the game folder with it. If one of them holds links to files elsewhere, add that place:
`PRESSURE_VESSEL_FILESYSTEMS_RW=/place ./victory-linux`. A folder with `:` in its path cannot be shared.

Each `play` writes `run-*.log`, `settings-*.txt` and `frames-*.csv` to `logs/`. **Write logs** in the window, or
`./victory-linux set Logs=Off`, turns that off: nothing is written and the game says only errors. In a session with the logs
on it logged 80 lines a second, and up to 2,895 while an area loaded, each of them written twice; what that costs in fps has
not been measured. `fps` needs them on.

## What is different from Windows

The profiles are those of `VIctory.ps1` (v2026.11.30.8). `release/tests` runs the original `Get-Tier` in PowerShell and
compares the two. On top of them, on Linux:

| Setting | Why |
|---|---|
| `VICTORY_PORT_CONSTANTS=0` | With the title's 32-bit graphics heap used in place, the 3D world is [black](#black-screen) on the test PC. The rest of its memory stays in place (`VICTORY_PORT_ALL=1`) |
| `VICTORY_GUARD_ASK=1` | Without it the game [freezes at random](#random-crashes-freezes): the runtime makes memory of the process itself read-only |
| `Upscaler`: Auto is FSR 3 on RX 6000 | FSR 4 makes the [picture go black](#the-picture-goes-black-for-moments-fsr-4) there. Picked by hand, it is kept |
| `VICTORY_FILE_PHYSICAL=0` | A committed section is already a sparse file under Wine; a second file on the disk only adds writes |
| `d3dcompiler_47=n`, `d3d12,d3d12core=n` | Microsoft's compiler and vkd3d-proton, not Wine's own |
| `MESA_SHADER_CACHE_MAX_SIZE=10G` | Mesa keeps 1 GB by default and drops the rest: not enough for about 60,000 pipelines |

Anything in `Extra` of `victory.ini` wins over these, for example `./victory-linux set "Extra=VICTORY_SKIP_INTRO=1"`.

Not there yet: Import Save, Updates, and the resolution and ultrawide mod. Without the mod, `Resolution` sets only
the size the window is told; the game renders at its profile's own (Series S 1080p, Series X 4K).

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

2026-11-30, `victory.exe` of release v2026.11.30.4, warm shader cache, no Proton log, intro skipped
(`VICTORY_SKIP_INTRO=1`). The profile picked by Auto: Medium quality, 1080p Series S, locked 30, no frame generation. Runs 11
to 14 use the profiles of v2026.11.30.5, on the same `victory.exe`; releases v2026.11.30.5 to v2026.11.30.7 themselves have not been run here. v2026.11.30.8 has, in [the comparison of upscalers](#the-picture-goes-black-for-moments-fsr-4).

Frame rates count frames with at least 500 draws, which leaves menus and loading screens out. "Lit" is the share of the middle
of the window that is not black, every 20 s in the world.

| Run | Profile | Lit in the world | Frames | Median | p10 | Over 100 ms | End |
|---|---|---|---|---|---|---|---|
| 1 | Windows + `PORT_CBV_PLACE=0`, FSR 3, played | not measured (a) | 308 | 22.5 fps | 10.7 | 8.8% | froze after 62 s |
| 2 | as 1, `PORT_CONSTANTS=0`, `PORT_ALL=0`, played | not measured | 604 | 15.6 fps | 10.1 | 9.6% | froze after 73 s |
| 3, 4 | as 2, started by a script | not measured | not recorded | | | | froze after 50 s, 136 s |
| 5 | as 1, script | not measured (a) | 4 | | | | froze after 32 s |
| 6 | as 1, script | not measured (a) | 399 | 15.3 fps | 7.9 | 17.8% | froze after 69 s |
| 7, 8, 9 | as 1, `GUARD_ASK=1`, script | not measured (a) | 5252, 5119, 5006 | 20.7, 20.5, 20.3 fps | 14.6, 14.3, 14.1 | 2.4%, 2.9%, 2.6% | no freeze in 300 s |
| 10 | as 7, 100 s | **0%** (7% once) | | | | | |
| **11** | **the launcher's**: `PORT_CONSTANTS=0`, `GUARD_ASK=1`, FSR 4 | 65-100% | 4138 | 15.7 fps | 11.2 | 6.4% | no freeze in 300 s |
| **12** | same | 43-100%, one 0% (b) | 3398 | 14.4 fps | 9.4 | 12.0% | no freeze in 300 s |
| **13** | same, FSR 3 | 56-100%, one 0% (b) | 3261 | 14.3 fps | 8.2 | 15.3% | no freeze in 300 s |
| 14 | as 11, without `GUARD_ASK=1` | not measured | 19 | | | | froze after 28 s |
| **15** | the launcher's, `PORT_ALL=0` and more texture memory (c), played | not measured | 28925 | 13.8 fps | 9.1 | 15.8% | closed by the player after 44 min |
| 16 | as 15, `VICTORY_KEEP_SHOWN=0`, played | not measured | 1569 | 12.5 fps | 9.4 | 13.5% | closed by the player |
| 17 | as 15, `VICTORY_PORT_DESCRIPTORS=0`, played | not measured | 647 | 12.3 fps | 8.4 | 23.2% | closed by the player |
| 18 | as 17, `VICTORY_RELAY=0`, played | not measured | 748 | 6.3 fps | 5.1 | 100% | closed by the player |

(a) Run 10 has the same profile as 7 and shows a black world, so take these frame rates as those of black frames. An earlier
version of this guide gave run 7 to 9's 20 fps as the result; the world had not been looked at.
(b) At a loading screen: 0 to 9 draws a frame there, and the world after it.

(c) `VICTORY_TEXTURE_MAX=512`, `VICTORY_TEXTURE_ROOM_PERCENT=91`, `VICTORY_TEXTURE_KEEP_PERCENT=84`,
`VICTORY_CARD_ROOM_FOR_TARGETS_MB=1280`.

(`PORT_...` and `GUARD_ASK` stand for the switches of those names with the `VICTORY` prefix.) Times are from the start of
the log, loading included. In runs 5 to 14 the script pressed Enter at the start screen and nothing else. In runs 3 and 4 it
pressed nothing; whether somebody at the PC did was not recorded.

Runs 11 to 13 went through different scenes in their five minutes, so they do not compare FSR 4 with FSR 3. There is no
measurement of this PC under Windows. "Lit" says that there is a picture, not that it is right: see
[textures and lights](#textures-and-lights).

## Known problems

### Black screen

With the Windows profile unchanged everything is black, the menu too (0% lit, in repeated runs). One switch at a time, in the
world, over 80 s:

| Changed | Lit in the world |
|---|---|
| `PORT_CBV_PLACE=0` (the menu is 99.9% lit, though) | 0% |
| `PORT_CBV_PLACE=0`, `PORT_ALL=0` | 0% |
| `PORT_CBV_PLACE=0`, `PORT_CONSTANTS=0` | 95-100% |
| `PORT_CBV_PLACE=0`, `PORT_CONSTANTS=0`, `PORT_ALL=0` | 71-100% |
| `PORT_CONSTANTS=0` | 50-100% |

With only the 32-bit graphics heap in place (second line: 1 region, 185 MB) the world is black; with everything but that heap
in place it is not. So it is that heap, and the launcher keeps it out of place. Why the card does not read it
right through vkd3d-proton and RADV is not known. FSR 3 and FSR 4 make no difference to this one.

### Random crashes (freezes)

**7 of 7 runs in the 3D world without `VICTORY_GUARD_ASK=1` froze** (runs 1 to 6 and 14), at a different moment each time. The
picture stops for good while the ambient sound goes on playing. The log ends in mid-run with no error, the process stays
alive, and it has to be killed. With the switch, which the launcher sets, 6 of 6 runs of 300 s in the world did not, nor did
a session of 44 minutes (run 15).

What was seen in frozen runs:

- The card is idle (0% busy) and the kernel logs no GPU reset or hang. There was RAM to spare (5 GB in run 3).
- Private memory of the process below 32 MB had become read-only, in whole 64 KiB blocks: the stack of the first thread
  (`0x20000-0x110000`) and most of the process heap (`0x160000-0x260000`). It was so in each of the 4 frozen runs looked at
  (4, 5, 6 and 14), and in none of the runs with the switch.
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

### The picture goes black for moments (FSR 4)

**Use FSR 3 on RX 6000.** With FSR 4 the 3D picture goes black for one frame of the game, and then for seconds; the HUD and the
F3 overlay stay. The middle of the window was measured five times a second, same house, one session each, all with
`PORT_ALL=0`:

| Release | Upscaler and extra switches | Pictures seen | Black |
|---|---|---|---|
| v2026.11.30.4 | FSR 4 | 228 | 7 |
| v2026.11.30.4 | FSR 4, `VKD3D_CONFIG=single_queue` | 283 | 2 (and one as the game closed) |
| v2026.11.30.4 | FSR 4, `single_queue`, `RADV_DEBUG=nodcc,nohiz,zerovram`, `DISABLE_LSFGVK=1` | 311 | 5 |
| v2026.11.30.4 | FSR 4, all of the above and `RADV_DEBUG=syncshaders` | 207 | 0 (a) |
| v2026.11.30.4 | **FSR 3** | 292 | **0** |
| v2026.11.30.4 | **Off** | 193 | **0** |
| v2026.11.30.8 | FSR 4 | 123 | 10 stretches, 6.7 s of 31 s |
| v2026.11.30.8 | **FSR 3** | 148 | **0** |
| v2026.11.30.8 | **FSR 3**, three sessions, out of the house too (b) | 788 | **0** |

(a) It ended before the part of the route where most of the black frames of the two lines above came, so it says nothing about `syncshaders`.
(b) Two of them with `VICTORY_AMBIENT_REFLECT=0` and `VICTORY_AMBIENT=0`: see [below](#textures-and-lights).

With FSR 4 there were 24 black frames or stretches in 1152 pictures; with FSR 3 or Off, none in 1421. The sessions were short (31 to
132 s in the world). A black frame has as many draws as its neighbors. `single_queue` costs three quarters of the frame rate (2.3 fps). The FSR DLLs of
v2026.11.30.4 and v2026.11.30.8 are the same byte for byte. Whether the DLL, vkd3d-proton or RADV is at fault is not known.
Reports from Windows with FSR 4.1.2 on an RX 6800 XT (#50, #72) do not mention it, which points to the Linux side; that is not a
measurement. RX 7000 and 9000 were not tested, so Auto is as on Windows on those.

### Textures and lights

Seen by the player: with `PORT_ALL=1`, faces of which only the eyes and the mouth are drawn. In run 15 (`PORT_ALL=0`) the faces
were there, with eyes, foreheads and brows that move and a mouth that does not; after a while, textures came and went and
popped in late, and lights changed color like strobes. **The cause is not known.**

**Faces or other textures missing? Try `VICTORY_PORT_ALL=0`**: add it to **Advanced switches** in the window (separated by `;`
from what is there), or run `./victory-linux set Extra=VICTORY_PORT_ALL=0`, which replaces what is there. Faces were there in
all three sessions with it whose faces the player reported on. They were missing in the run just before run 15, whose settings differ in nothing
else. So the title's memory used in place is the suspect; why is not known. It does not cure the pop-in, the strobes or the
still mouth.

The faces do not come from video memory refused to textures (a short run with no refusal at all had none), nor from the
translated shaders that could be compared (25,709 translated again are the same byte for byte; 1,629 that later runs added
were not compared).

In run 15, video memory was full for most of the time (10.7 to 10.9 of 11.5 GB). Texture refusals came in bursts in minutes
2 to 14 and 42 to 44, and there were none in the 28 minutes between. Slots that went on showing their old texture while the new
one was not ready (`VICTORY_KEEP_SHOWN=2`) grew from about 60,000 every two minutes (minutes 14 to 22) to about 140,000 (minutes 36 to 44).

In a video of 18 seconds of run 17 the scene is black for 4.6 s, in 14 stretches of up to 1.1 s, often right beside bursts of white, and a
light turns red and blue from one frame of the game to the next. Single red or blue frames are in a video of run 16 too. The black is
[FSR 4's](#the-picture-goes-black-for-moments-fsr-4). The red and blue come from glass and shiny surfaces, by the player, and are there with FSR 3 and Off
too: their cause is not known. Tried against all of it, one run each, with FSR 4, and **none is a cure**:

- `VICTORY_KEEP_SHOWN=0` (run 16): textures pop in at each turn of the camera, more than before.
- `VICTORY_PORT_DESCRIPTORS=0` (run 17). With `1`, 168 to 260 descriptor records a frame are missed and found later, if their page
  is among the 16 of about 280 looked at. A real fault, and not this one.
- `VICTORY_RELAY=0` (run 18), which makes the runtime wait for the card at every step: no difference seen, at half the frame rate.
- `VICTORY_AMBIENT_REFLECT=0` and `VICTORY_AMBIENT=0` (v2026.11.30.8, FSR 3): the red and blue frames were too few to tell the sessions apart (4, 1 and 0 red and 2, 4 and 3 blue, the first being without the change). With `VICTORY_AMBIENT=0` a room turned almost all white.

The pop-in of those three sessions is not memory refused to textures: none was. What sets its pace is not known.

### Others

- `no host pipeline library: pipelines are not kept` in every log: the runtime's pipeline library does not come up, so
  only the driver's cache keeps compiled pipelines.
- `textures picked by index: the card has no room for more` comes up soon after the world loads, with about 8.4 of the
  11.5 GB video memory budget in use.
- `--proton-log` writes hundreds of megabytes a minute and slows the game: never measure with it on.

## Reporting

With **Write logs** on, attach `run-*.log`, `settings-*.txt` and `frames-*.csv` of the same launch, the output of `./victory-linux doctor`, and
your distro, kernel, Mesa and Proton versions. Do not attach or link game content.
