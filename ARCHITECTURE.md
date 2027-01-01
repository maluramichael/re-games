# Architecture of all games

[![Architecture of all games](architecture.png)](architecture.png)

What every game is built on. Read from the code and the releases by `architecture.py`, several times a day. Newest anvil: 0.57.0. Do not edit this page by hand.

## Look here

| Game | What stands out |
|---|---|
| Freelancer | the release has anvil 0.43.0, the newest is 0.57.0<br>FFmpeg: LGPL 2.1+ |
| Funk-Flitzer | own copy of stb_vorbis, anvil has it |
| Future Cop | films on macOS and Linux need a program that the player installs |
| Gruntz | TimGM6mb sounds: GPL 2 |
| NFS Underground | the release has anvil 0.14.0, the newest is 0.57.0 |
| Robo Rumble | own copy of stb_vorbis, anvil has it<br>films: own code written after the FFmpeg files, tables with their values (LGPL 2.1+) |
| Sacred Gold | the release has anvil 0.8.10, the newest is 0.57.0<br>no download for Windows zip<br>no download for Linux x86_64<br>own copy of dr_mp3, anvil has it<br>own copy of stb_truetype, anvil has it |
| Slave Zero | the code has anvil 0.14.0, the newest is 0.57.0<br>the release has anvil 0.9.3, the newest is 0.57.0<br>no download for Linux x86_64 |
| StarTopia | the code has anvil 0.14.0, the newest is 0.57.0<br>the release has anvil 0.9.3, the newest is 0.57.0<br>no download for Linux x86_64<br>films: own code, the format was learned from FFmpeg files (LGPL 2.1+) |
| Starship Troopers | the release has anvil 0.8.14, the newest is 0.57.0<br>no download for Windows zip<br>no download for Linux x86_64<br>films have no picture |

No game has a download for Linux arm64 and macOS.

Own code where [anvil](https://github.com/maluramichael/anvil) has a part:

| Part | Games with their own |
|---|---|
| Window on Windows | Freelancer, Future Cop, NFS Underground, Sacred Gold, Slave Zero, StarTopia, Starship Troopers |
| Sound output on Windows | Freelancer, Future Cop, NFS Underground, Sacred Gold, Slave Zero, StarTopia, Starship Troopers |
| Mixer | Freelancer, Funk-Flitzer, Future Cop, NFS Underground, Robo Rumble, Sacred Gold, Slave Zero, StarTopia, Starship Troopers |

## Graphics and sound

On Windows the first one is the default. macOS and Linux have their window, keys and sound from SDL2 (2.0.16 or newer) through anvil.

| Game | Window on Windows | Windows | macOS | Linux | Sound on Windows | Mixer |
|---|---|---|---|---|---|---|
| Secret of Evermore | anvil | Direct3D 9, GDI | Software, shown by SDL | Software, shown by SDL | DirectSound, anvil | sound chip |
| Freelancer | own | Direct3D 9, GDI | Metal | OpenGL 3.3 | waveOut, own | own |
| Funk-Flitzer | anvil | Direct3D 9, GDI | Software, shown by SDL | Software, shown by SDL | DirectSound, anvil | own |
| Future Cop | own | Direct3D 9 | OpenGL 4.1 | OpenGL 4.1 | waveOut, own | own |
| Gruntz | anvil | GDI | Software, shown by SDL | Software, shown by SDL | DirectSound, anvil, MIDI | anvil |
| NFS Underground | own | Direct3D 9, OpenGL 3.3 | OpenGL 3.3 | OpenGL 3.3 | DirectSound, own | own |
| Robo Rumble | anvil | Direct3D 9, GDI | OpenGL 3.3 | OpenGL 3.3 | DirectSound, anvil | own |
| Sacred Gold | own | Direct3D 9, GDI | Metal | OpenGL 3.3 | DirectSound, own | own |
| Silver | anvil | GDI, Direct3D 9 | Software, shown by SDL | Software, shown by SDL | DirectSound, anvil | anvil |
| Slave Zero | own | Direct3D 9, GDI | Software, shown by SDL | Software, shown by SDL | waveOut, own | own |
| StarTopia | own | Direct3D 9, GDI | Software, shown by SDL | Software, shown by SDL | waveOut, own | own |
| Starship Troopers | own | OpenGL 2.1 | OpenGL 2.1 | OpenGL 2.1 | waveOut, own | own |

## Films

| Game | Format | Windows | macOS and Linux | Licence |
|---|---|---|---|---|
| Secret of Evermore | none |  |  |  |
| Freelancer | WMV2, WMA 2 | Windows Media (wmvcore.dll) | FFmpeg libraries, in the Linux download, on macOS from Homebrew | FFmpeg: LGPL 2.1+ |
| Funk-Flitzer | AVI, Cinepak | own decoder | own decoder | own code |
| Future Cop | MPEG-1 | DirectShow | program ffmpeg, the player installs it | nothing included |
| Gruntz | Smacker | anvil | anvil | own code |
| NFS Underground | EA MAD | own decoder | own decoder | own code, behaviour checked against FFmpeg |
| Robo Rumble | AVI, Indeo 5 | own decoder | own decoder | own code written after the FFmpeg files, tables with their values (LGPL 2.1+) |
| Sacred Gold | WMV3, WMA 2 and WMA Pro | DirectShow | FFmpeg libraries of the system, without them no films | FFmpeg: LGPL 2.1+, not included |
| Silver | Smacker; Theora (GOG); Indeo 3.2 only after conversion to Motion JPEG | anvil, libtheora, own JPEG decoder | anvil, libtheora, own JPEG decoder | own code, libtheora: BSD |
| Slave Zero | none |  |  |  |
| StarTopia | Bink | own decoder | own decoder | own code, the format was learned from FFmpeg files (LGPL 2.1+) |
| Starship Troopers | AVI, Indeo 5 | sound only, no picture | sound only, no picture | decoder removed, its tables came from FFmpeg (LGPL) |

## Third-party code

Besides SDL2 (zlib licence) and what the launcher of anvil brings: the Archivo fonts (SIL Open Font License 1.1) and stb_truetype (public domain).

| Game | Code and licence |
|---|---|
| Secret of Evermore | S-DSP after ares (ISC)<br>LakeSnes (MIT) |
| Freelancer | dr_mp3 0.7.5 (public domain or MIT-0)<br>FFmpeg 9.1 (LGPL 2.1+) |
| Funk-Flitzer | stb_vorbis 1.25 (public domain or MIT) |
| Future Cop | none |
| Gruntz | Lua 5.4.9 (MIT)<br>TimGM6mb sounds (GPL 2)<br>TinySoundFont (MIT) |
| NFS Underground | dr_mp3 0.7.5 (public domain or MIT-0) |
| Robo Rumble | stb_vorbis 1.25 (public domain or MIT) |
| Sacred Gold | dr_mp3 0.7.5 (public domain or MIT-0)<br>Lua 5.4.9 (MIT)<br>stb_truetype 1.28 (public domain) |
| Silver | Lua 5.4.9 (MIT)<br>libtheora 1.2.0 (BSD)<br>libogg 1.3.6 (BSD) |
| Slave Zero | zlib 1.4 (zlib) |
| StarTopia | none |
| Starship Troopers | Lua 5.4.9 (MIT) |

## Versions and downloads

Every Windows program is 32 bit and made for Windows XP SP3 and later.

| Game | Release | anvil in the code | anvil in the release | Compiler | C++ | SDL2 in the Linux download | Windows setup | Windows zip | Linux x86_64 | Linux arm64 | macOS |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Secret of Evermore | 0.11.0 | 0.55.1 | 0.55.1 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| Freelancer | 0.9.0 | 0.56.0 | 0.43.0 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| Funk-Flitzer | 0.3.0 | 0.55.1 | 0.55.1 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| Future Cop | 0.6.0 | 0.56.0 | 0.56.0 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| Gruntz | 0.12.0 | 0.55.1 | 0.55.1 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| NFS Underground | 0.8.0 | 0.56.0 | 0.14.0 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| Robo Rumble | 0.1.0 | 0.55.1 | 0.55.1 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| Sacred Gold | 0.19.0 | 0.55.1 | 0.8.10 | v141_xp | 17 |  | yes | **no** | **no** | **no** | **no** |
| Silver | 0.18.0 | 0.55.1 | 0.55.1 | v141_xp | 17 | 2.32.10 | yes | yes | yes | **no** | **no** |
| Slave Zero | 0.3.2 | 0.14.0 | 0.9.3 | v141_xp | 17 |  | yes | yes | **no** | **no** | **no** |
| StarTopia | 0.3.0 | 0.14.0 | 0.9.3 | v141_xp | 17 |  | yes | yes | **no** | **no** | **no** |
| Starship Troopers | 0.4.1 | 0.56.0 | 0.8.14 | v143 with XP thunks | 20 |  | yes | **no** | **no** | **no** | **no** |
