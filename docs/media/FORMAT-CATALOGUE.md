# Shanty and Deadeye compatibility catalogue

> **Status: Target catalogue (2026-11-25).** No row in this document implies an
> implementation or a licence/patent clearance ([open patent questions](PATENT-QUESTIONS.md)). Decode and encode are separate
> capabilities. Each eventual entry must record exact profiles, versions, platforms,
> test corpus and assurance evidence.

## Shanty — audio

| Family | Formats / codecs | Intended use | Initial status |
|---|---|---|---|
| WAV/RIFF | PCM format tag 1 only; 8/16/24/32-bit integer, 1–8 channels, 1–384 kHz | Offline PCM ingest | Capstan prototype in `lib/halyard/shanty.cap`; 8 MiB/1,024-chunk bound; 9 tests; not fuzzed or release-assured |
| Other PCM containers | RF64, WAVE64, AIFF, AU, CAF | Uncompressed and archival audio | Target |
| FLAC | RFC 9639, 4 to 24 bits, 1 to 8 channels, whole or a frame at a time; tags and pictures left behind; MD5 not checked | Archival, production | Capstan prototype in `lib/halyard/flac_read.cap`; checked against made pieces and damaged copies ([SECURITY-PROOF.md](SECURITY-PROOF.md)) |
| Other lossless | ALAC, WavPack, Monkey's Audio | Archival, production | Target |
| Opus | RFC 6716 and 8251, music, speech and both at once, one or two speakers, every packing; more than two speakers refused | Sound in web film | Capstan prototype in `lib/halyard/opus_read.cap`; checked against libopus ([SECURITY-PROOF.md](SECURITY-PROOF.md)) |
| Other lossy | MP3, AAC, Vorbis | Consumer and streaming | Target |
| Broadcast/pro | BWF, ADM metadata, AC-3, E-AC-3, DTS | Broadcast and delivery | Target |
| High-resolution | DSD/DSF/DFF, DXD | Specialist audio | Target |
| Event/music | MIDI 1.0, MIDI 2.0, MOD, XM, IT, S3M | Synthesis and tracker music | Target |
| Spatial | Ambisonics, channel-based immersive audio, object metadata | Spatial production | Target |
| Streaming | HLS audio, DASH audio, Icecast/Shoutcast-compatible streams | Live and on-demand | Target |

## Deadeye — video and images

| Family | Formats / codecs | Intended use | Initial status |
|---|---|---|---|
| Containers | MP4/ISO BMFF, QuickTime MOV, Matroska (other codecs), AVI, MPEG-TS | Packaging and tracks | Target |
| WebM | Matroska in its web form, read in pieces as they arrive; VP9 or AV1 pictures; index for skipping; pictures and sound in one file or in two; laced and encrypted files refused | Film on the web | Capstan prototype in `lib/halyard/webm_read.cap` and `film.cap`; checked against FFmpeg; plays with its Opus sound |
| VP9 | Profiles 0 and 2: 8 or 10 bits, colours at half size, up to 8,912,896 dots a picture; the brightness curves of HDR film are not applied | Film on the web | Capstan prototype in `lib/halyard/vp9_read.cap`; checked against libvpx and 293 of its test films |
| AV1 | Main profile: 8 or 10 bits, colours at half size or none, with film grain, up to 8,912,896 dots a picture; the brightness curves of HDR film are not applied | Film on the web | Capstan prototype in `lib/halyard/av1_read.cap`; checked against dav1d and 244 of libaom's test films |
| Modern video | AVC/H.264, HEVC/H.265, VVC/H.266 | General and high-efficiency video | Target |
| Open/legacy video | VP8, Theora, MPEG-1/2, Cinepak, Indeo, RealVideo | Compatibility and archival | Target |
| Production | ProRes, DNxHD, DNxHR, JPEG 2000 | Editing and mastering | Target |
| BMP | Strict BI_RGB 24-bit BGR / 32-bit BGRx BITMAPINFOHEADER profile | Still-image ingest | Capstan prototype in `lib/halyard/deadeye.cap`; 16 MiB/2,097,152-pixel bound; 6 tests; not fuzzed or release-assured |
| PNG | Every colour type and depth of ISO/IEC 15948, interlaced or not; 16-bit samples rounded to 8; colour profiles not applied | Still-image ingest | Capstan prototype in `lib/halyard/png_read.cap`; checked against made pictures and damaged copies ([SECURITY-PROOF.md](SECURITY-PROOF.md)) |
| JPEG | Baseline and progressive, 8 bits, grey, YCbCr or RGB; Exif orientation applied; four inks, 12 bits, arithmetic coding and lossless refused; colour profiles not applied | Still-image ingest | Capstan prototype in `lib/halyard/jpeg_read.cap`; checked against made pictures and damaged copies ([SECURITY-PROOF.md](SECURITY-PROOF.md)) |
| GIF | GIF87a and GIF89a, the first picture of an animation, see-through colour, interlaced or not | Still-image ingest | Capstan prototype in `lib/halyard/gif_read.cap`; checked against made pictures and damaged copies ([SECURITY-PROOF.md](SECURITY-PROOF.md)) |
| Other still images | TIFF, WebP, AVIF, JPEG XL | Image ingest | Target |
| High-dynamic-range | OpenEXR, Radiance HDR, DPX | VFX, cinema and scientific imagery | Target |
| Animation | GIF, APNG, animated WebP/AVIF | Animated images | Target |
| Streaming | HLS, MPEG-DASH, fragmented MP4, low-latency profiles | Live and on-demand | Target |
| Ancillary | WebVTT, SRT, TTML, CEA-608/708, chapters, timecode | Captions and production metadata | Target |

## Cross-cutting requirements

- Explicit sample formats, channel layouts, planar/interleaved layouts and sample rates.
- Explicit pixel formats, chroma subsampling, bit depth, alpha, colour primaries,
  transfer characteristics, matrix coefficients and range.
- Variable frame rate, rational timestamps, timecode, discontinuities and seek semantics.
- Multitrack audio/video, metadata, captions, chapters and attachments.
- HDR and wide-gamut handling without silent tone mapping.
- High frame rates, large dimensions, stereo/360-degree and image sequences.
- Software reference implementations and optional hardware acceleration.
- Container support never implies support for every possible codec/profile carried by it.

## Registry record required for every compatibility claim

`id`, `version`, `container`, `codec`, `profile`, `level`, `operation`
(decode/encode/demux/mux), `bit_depth`, `chroma`, `channel_layout`,
`platforms`, `implementation`, `source_revision`, `licence_review`,
`patent_review`, `corpus_revision`, `test_status`, `fuzz_status`,
`assurance_level`, `known_limitations`.

A codec with decode-only support must not be described as encode-capable. A container
with one tested codec must not be described as universal container support.
