# Patent questions for film and its sound

> **Status: questions only (28 December 2026).** Nobody qualified has reviewed this, and nothing here clears a format.
> `patent_review` stays `not-reviewed` for every format. The notes come from public pages, some of them written by
> people with an interest in the answer. Answer these before Halyard is distributed in a product.

Halyard's decoders are written from the published formats, with none of another decoder's code. That settles
copyright in the code, but not patents: a patent can cover a method however the code was written.

| Format | What its makers grant | Who says that more is owed | What a lawyer has to answer |
|---|---|---|---|
| VP9 | Google's [patent grant for WebM](https://spdx.github.io/license-list-data/Google-Patent-WebM.html) covers "these implementations", which it defines as Google's own | [Sisvel's pool](https://sisvel.com/licensing-programmes/audio-and-video-coding-decoding/video-coding-platform) asks a fee for each consumer product, with or without a screen. Access Advance's pool for streaming services lists VP9 too | Does anything Google grants cover a decoder written anew? The separate licence for the format's description has not been read yet |
| AV1 | The [Alliance for Open Media Patent License 1.0](https://aomedia.googlesource.com/aom/+show/HEAD/third_party/SVT-AV1/PATENTS.md) covers any encoder or decoder, at no charge. It has conditions: the licence goes with the code, one's own needed patents are offered on the same terms, and suing over AV1 ends it | [Sisvel](https://www.streamingmedia.com/Articles/News/Online-Video-News/Sisvel-Launches-Patent-Pools-for-VP9-and-AV1-130840.aspx) since 2019, for each device. [Access Advance](https://www.businesswire.com/news/home/20260825292774/en/) began to form a pool for devices and software in August 2026. Dolby [sued Snap](https://accessadvance.com/2026/03/24/access-advance-licensor-sues-snap-inc-for-av1-and-hevc-patent-infringement/) over AV1 and HEVC in March 2026, in the United States and Brazil, and says it promised nothing about AV1 | Are the licence's conditions met? What do patents held outside the Alliance mean for a decoder given away as source, and for one in a product? |
| Opus | [Xiph, Broadcom and Microsoft](https://opus-codec.org/license/) grant licences at no charge that reach other implementations that comply with the specification | [Vectis](https://ipwatchdog.com/press/vectis-ip-launches-patent-pool-opus-codec/) since 2023, for hardware. It says its programme is not directed at stand-alone software | Does Halyard comply in the sense those licences mean? What applies to a device with Schooner on it? |

What follows for the work:

- AV1's own licence reaches a decoder written anew in plain words, which the grant found for VP9 does not. AV1 is also the
  one with an open lawsuit and a new pool. Neither can be called the safe one from this.
- Writing and testing a decoder in the open is one question, and shipping it in a product is another. Each country has
  its own law. Both go to the lawyer.
- Each decoder stays in files of its own, so that leaving one out of a product stays a small change. Today `film.cap`
  needs VP9 and Opus both.
