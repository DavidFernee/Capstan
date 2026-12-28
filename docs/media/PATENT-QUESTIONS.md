# Patent questions for film and its sound

> **Status: a questionnaire for legal review (28 December 2026).** It is not a freedom-to-operate opinion, and nobody
> qualified has reviewed it. `patent_review` stays `not-reviewed` for every format. Nothing here says that a format is
> cleared, or that a patent is valid, essential or infringed. David Fernee and Claude wrote it, and neither is a lawyer.

## 1. What is asked, and how to read this

Halyard decodes VP9, AV1 and Opus. Its decoders are written from the published formats, with none of another decoder's
code. That bears on copyright in the code. It does not settle patents, which can cover a method however the code for it was
written.

- **A pool's list, a declaration or a press release is its owner's assertion.** It is not a finding that a patent is
  essential or infringed. Counsel has to examine the claims, who owns them, where they are in force and until when, how
  they are construed, and the terms of any licence.
- **No patent claim has been read against Halyard's code.** That is the first piece of work for counsel, and section 10
  lists where to begin.
- Each source is linked. "Read" means that its own page or document was read on 28 December 2026, some of them through a
  tool that gives extracts. Counsel should go by the originals. What was not read at its source is marked **not verified**.

What Halyard does today: it decodes only. It has no encoder for VP9, AV1 or Opus. It is published as source under the
[Apache License 2.0](../../LICENSE), whose patent grant covers only what its contributors can license, and no product
with it has been released.

## 2. Summary by format

| | VP9 | AV1 | Opus |
|---|---|---|---|
| Offered at no charge | Google, for its own patents, in two separate licences | Each licensor under the Alliance for Open Media Patent License 1.0 | Xiph.Org, Broadcom and Microsoft, each for its own patents |
| May it reach a decoder written anew? | One of the two, on its words. For counsel | Yes, if the decoder conforms fully. **Halyard's does not yet** | Yes, if it complies with the specification. For counsel |
| Who asserts that more is owed | Sisvel; Access Advance for streaming services | Sisvel; Access Advance for streaming services, and it explores a pool for devices and software; Dolby in court | Vectis, for hardware; Dolby in court |
| Decided by a court, as far as we found | Nothing found | Interim orders only | One first-instance judgment, in a case since settled |
| `patent_review` | `not-reviewed` | `not-reviewed` | `not-reviewed` |

## 3. VP9

**Google's two licences differ, and should not be confused.**

1. The [Additional IP Rights Grant](https://spdx.github.io/license-list-data/Google-Patent-WebM.html) goes with Google's
   code. It covers "these implementations", which means those that Google distributes as part of the WebM Project. **It
   does not extend to Halyard's decoder.**
2. The [WebM Bitstream Specification License](https://www.webmproject.org/license/bitstream/) is separate. It licenses
   Google's patent claims that are necessarily infringed by implementing the "WebM Specifications", which it defines as the
   specifications of the WebM codecs as embodied in the source code or in any written description, "as distributed by
   Google". On its words it is not limited to Google's own implementations. It ends for whoever sues over an
   implementation of those specifications.

Neither is assumed to benefit Halyard. For counsel:

- Does the second licence reach an independent decoder, and is the VP9 specification that Halyard was written from
  (version 0.6) among the "WebM Specifications"? The text does not name VP9.
- Must a decoder implement all of the specification? Halyard reads only 8-bit film with colours at half size.
- Both cover Google's patents only. Whose others matter?

**Sisvel** runs a pool for VP9. Its [published agreement](https://www.sisvel.com/xlin7ipl485u/30SszzMNvdKikYhupDEyrE/c6a84f896b47e7e4c5aab64e9e63ffc0/VP9_Sublicense_Agreement_running.pdf) sets
fees for each "VP9 Product", with or without a display.

- **Consumer products.** A VP9 Product is a "finished hardware or products" suited to private consumer use. It names
  personal computers and streaming players.
- **Components.** Chipsets, modules and firmware are "Intermediate Products" and are not VP9 Products. That leaves a
  component outside the licence, which is not the same as saying that it needs none.
- **Software.** We did not find that it says how software distributed on its own is treated. Is a downloaded player a
  finished product? What of a library inside somebody else's product?
- The agreement gives no warranty that its patents are valid, or that they are all that VP9 needs.

## 4. AV1

**The [Alliance for Open Media Patent License 1.0](https://aomedia.org/license/patent-license/)** is the clearest of the
grants to a decoder written anew. It licenses an "Implementation", which is any encoder or decoder and not only the
Alliance's own. A "Decoder" is "any decoder that conforms fully with all non-optional portions of the Specification". It
does not use the words "independently developed", but nothing we read limits it to code from the Alliance.

| Condition | Halyard today |
|---|---|
| The decoder conforms fully with all non-optional portions | **Not shown.** The [specification](https://aomediacodec.github.io/av1-spec/) requires a Main profile decoder to read 8 and 10 bits a sample, and Halyard now reads both. It agreed on all of the 244 test films we took from those the makers of libaom publish. No full conformance suite has been run, pictures of more than 8,912,896 samples are refused, and lists of tiles are not read. The text we worked from is the one on the web, which says that the PDF is the approved version |
| The licensee makes its own necessary claims available on the same terms (1.2.1) | David has to decide this, with advice |
| The licence goes with the implementation: in the root of source, or in the documentation or legal notices of another form (1.2.1) | Not done. It waits for the decision above |
| No suit over an implementation, except in answer to one (1.3) | No suit is known to the authors |

So, until the decoder is shown to conform, **no benefit from this licence should be assumed**. Counsel should say how "conforms fully" is
judged, whether a decoder that refuses what it does not support can qualify, and what holds for source published before then.

**Who is bound.** A "Licensor" is an entity bound through its membership of the Alliance or its part in the working group,
or anyone who takes the licence and distributes an implementation. The commitment covers their claims. **It does not bind
others.** Somebody who is neither may hold patents and promise nothing. Dolby
[says that it made no commitment for AV1](https://accessadvance.com/2026/03/24/access-advance-licensor-sues-snap-inc-for-av1-and-hevc-patent-infringement/).
Whether any such patent is valid, and needed for AV1, is a separate question for each.

**Three programmes that are often run together:**

| Programme | What it is | State |
|---|---|---|
| [Sisvel's AV1 pool](https://www.sisvel.com/licensing-programmes/audio-and-video-coding-decoding/video-coding-platform-av1/) | A fee for each consumer device. Components such as chipsets are excluded, and the page does not address software or content | Running. It lists 21 patent owners. Its agreement was **not read** |
| Access Advance's [Video Distribution Patent Pool](https://accessadvance.com/video-distribution-patent-pool-qa/) | For a branded service that sends HEVC, VVC, VP9 or AV1 video over the internet for others to watch. Devices and software are licensed elsewhere | Running since January 2025 |
| Access Advance's [device and software pool for AV1 and AV2](https://accessadvance.com/2026/08/25/access-advance-launches-exploration-phase-for-an-av1-av2-device-and-software-patent-pool-invites-participation-of-potential-licensors/) | An **exploration**, announced on 25 August 2026. Patent owners were invited to discuss its scope, structure and terms | We found no licence on offer. Check again before any release, because it names software |

## 5. Opus

Opus is **comparatively favourable, and not legally cleared**.

[Xiph.Org, Broadcom and Microsoft](https://opus-codec.org/license/) license their own patents without royalty, and their
terms reach other implementations.

- Xiph.Org and Broadcom cover an implementation that complies with the specification. Their grants end for whoever files a
  patent claim against one.
- Microsoft's [terms](https://datatracker.ietf.org/ipr/1914/) cover a conformant decoder with every required part of the
  specification. A licensee that holds necessary claims must first make a binding public commitment to license them without
  royalty.
- Halyard has not run the official test vectors, and refuses sound with more than two speakers, which a later document
  (RFC 7845) adds. Does it comply?

**Vectis** announced a [pool for Opus](https://ipwatchdog.com/press/vectis-ip-launches-patent-pool-opus-codec/) in January
2023, focused on hardware devices and said that it "will not be directed towards stand-alone software,
applications, services, or content".
The [pool's page](https://www.opuspool.com/) words this more narrowly now: it excludes open source software, apps or content
distributed independently of a hardware device. Neither is a licence or a promise not to sue. Software that comes on a
device is a different case, and Schooner on a television or a laptop would be one.

**Courts have dealt with Opus.** See Dolby against Beko and against Acer in section 6. An account that mentions only the free
grants is incomplete.

## 6. Litigation

An allegation, an interim order and a final decision are different things. **That a suit exists does not show that a format
infringes a valid patent.** This list is what we found, and is not complete.

| Case | Format | What has happened | What it is |
|---|---|---|---|
| Dolby against Snap, Delaware (United States), from March 2026 | HEVC or AV1 | Two claims for damages, one with a request for an injunction | **Allegation** |
| Dolby against Snap, Rio de Janeiro (Brazil), from March 2026 | HEVC, for the order made | A [preliminary injunction](https://www.daniel.com.br/en/articles/dolby-v-snap-the-continuing-strength-of-sep-enforcement-in-brazil/) on 22 September 2026, over two HEVC patents. Validity and infringement are still to be decided | **Interim relief** |
| Dolby and other owners against Snap, Unified Patent Court | HEVC | Six claims, in Munich and Mannheim | **Allegation** |
| [Snap Inc & Anor v Dolby Laboratories, Inc & Ors [2026] EWHC 2757 (Pat)](https://3newsquare.co.uk/wp-content/uploads/Snap-v-Dolby-Judgment-on-RAND-Trial-Listing-2026-EWHC-2757-Pat.pdf), Mellor J, heard 15 October and handed down 28 October 2026 | Terms for a pool of HEVC, VVC, VP9 and AV1 | The court listed a first trial, on fair and non-discriminatory terms, for 15 days from 1 November 2027. The judge made no finding on disputed facts (paragraph 5), and we found none on validity, infringement or essentiality. Snap says that it uses mostly HEVC and very little AV1. Dolby says that it gave no such undertaking for AV1 | **Case management** |
| Dolby against Skyworth, Rio de Janeiro, May 2026 | AV1 | A [preliminary injunction](https://ipfray.com/rio-court-grants-dolby-preliminary-injunction-in-av1-patent-dispute-against-skyworth/), on a likelihood of success. Reported by the press; the order was not read | **Interim relief** |
| Dolby against two TPV companies, Unified Patent Court, Hamburg, [filed 28 May 2026](https://ipverse.greyb.com/unified-patent-court/cases/case-details/dolby-video-compression-v.-tp-vision-europe--upc-cfi-0001899-2026) | AV1, EP 2 721 819 | TPV asked for revocation. The case is [reported](https://www.streamingmeme.com/articles/dolby-av1-lawsuit-pushes-tpv-into-sisvel-patent-license) as stayed in December 2026 while terms with Sisvel are settled | **Allegation**, probably ending by agreement |
| Dolby against Beko and Arçelik, Unified Patent Court, Düsseldorf, [18 March 2026](https://www.bristows.com/app/uploads/2026/04/2026-03-18-Dolby-v.-Beko-Entscheidung-final_redacted_signed_all-en-GB-1.pdf) | Opus, EP 3 605 534, in televisions | The court held the claim essentially well founded and refused to revoke the patent. An injunction for four states is [reported](https://www.dhenne-avocats.fr/en/upc-litigation-watch/case-law/dolby-international-v-beko-germany-a-o-cfi-2026-03-18/). Beko appealed, Arçelik took a licence in September, and the actions were withdrawn on 9 October 2026 | **First-instance judgment**, never tested on appeal. Its standing after the withdrawal is for counsel |
| Dolby against Acer, Unified Patent Court, The Hague, [from December 2025](https://www.vectis.com/media/vectis-opus-patent-pool-licensor-enforces-against-acer-before-the-upc) | Opus, EP 3 079 153, in laptops and tablets | [Procedural orders](https://upcintelligence.hoyngrokhmonegier.com/cases/upc-cfi-1536-2025-upc-cfi-982-2026-upc-cfi-168-2026-dolby-v-acer) only, as far as we found | **Allegation** |

Every case we found is against a maker of devices or a large service. None is against somebody who publishes a decoder as
source. That is an observation, not a safe harbour.

## 7. By way of distribution

The same decoder raises different questions in different hands. The first column is what is done, and by whom matters too.

| What is done | Questions |
|---|---|
| **Publishing source** (today) | Is publishing source the making, supply or offer of anything claimed, in each country? Is it a means supplied for putting an invention into effect? Do developing and testing fall under an exception for experiments, given that these differ and that the aim is a working decoder? What do the free grants ask of source: a notice, a licence file, conformance? |
| **Distributing programs** (a download, an app) | Is the program a "finished product" to a pool? Does a method claim reach the distributor through what users do? Do we give notices with the program? Does it matter that it is free? |
| **A commercial runtime or library** (in others' products) | Who takes a licence: we, or the maker of the product? What do we promise customers about patents, and what does Apache 2.0 already say? Do the free grants pass to the customer? The Alliance's comes directly from each licensor, and is not sublicensed |
| **Hardware with it inside** (a television, a laptop with Schooner) | The programmes of Sisvel and Vectis are aimed here, and so are the cases on Opus above. Does a licence of the chip's maker cover what we add? Beko's argument that the chips were licensed is reported to have failed |
| **Editing and transcoding** | These need encoders, which Halyard does not have. Encoding claims are often separate, and the grants word encoders differently. Who performs the method: the program's user or its maker? This must be asked again before any encoder is written |
| **A hosted streaming service** | Access Advance's streaming pool is aimed here. Where is the act done if the servers, the operator and the viewer are in different countries? Which of preparing, encoding and sending are covered? |
| **Video that customers make and distribute** | Who distributes, the customer or the platform? Do a pool's terms reach the content, or only the service? Do we need to tell customers anything in our terms? |

## 8. By country

Patents are territorial. What counts is where each act takes place: making, using, offering, supplying, importing. A server,
a developer, a buyer and a viewer may each be somewhere else. The provisions below were read so that the questions could be
put. How courts apply them is for counsel in each country.

| | Direct acts | Supplying others | Exceptions to ask about | Also ask |
|---|---|---|---|---|
| **Australia**, where David lives and works | [Patents Act 1990](https://www.legislation.gov.au/C2004A04014/2023-10-18/2023-10-18/text/original/epub/OEBPS/document_1/document_1.html), s 13: the exclusive right to "exploit". Schedule 1 defines it as to make, hire, sell, offer, use, import or keep a product, or to use a method | s 117: supplying a product whose use would infringe, with tests for a sole reasonable use, for reason to believe, and for instructions ([text in a High Court judgment](https://www.hcourt.gov.au/sites/default/files/eresources/2008/HCA/49.pdf)) | s 119C, experiments (**not verified** at its source). Is there any exception for private use? | Is the source "supplied" from Australia to the world? |
| **United States** | [35 U.S.C. § 271(a)](https://www.law.cornell.edu/uscode/text/35/271): make, use, offer, sell or import | § 271(b), inducing. § 271(c), a component especially made for infringing. § 271(f), components sent abroad | Whether any exception for experiments helps here (**not verified**) | The repository is hosted by an American company. Damages for knowing infringement, and what reading patents does to that |
| **United Kingdom** | [Patents Act 1977, s 60(1)](https://www.legislation.gov.uk/ukpga/1977/37/section/60) | s 60(2): means relating to an essential element, where it is known or obvious that they are suited and intended for it. s 60(3): staple products | s 60(5)(a), private and not commercial. s 60(5)(b), experiments relating to the subject matter | It is outside the Unified Patent Court. What will the trial of November 2027 mean for others? |
| **States in the Unified Patent Court** (18, Germany, France, Italy and the Netherlands among them) | [Agreement](https://www.unifiedpatentcourt.org/sites/default/files/upc_documents/agreement-on-a-unified-patent-court.pdf), Article 25 | Article 26 | Article 27(a), private and not commercial. 27(b), experiments. 27(k), some uses of software under Directive 2009/24/EC | One judgment can cover many states (Article 34). The cases on Opus and AV1 in section 6 are here |
| **Germany**, in its own courts | [Patentgesetz, § 9](https://www.gesetze-im-internet.de/englisch_patg/englisch_patg.html) | § 10 | § 11 nos. 1 and 2 | Which patents are opted out of the Unified Patent Court? |
| **Other European countries** (Spain, Poland, Ireland, Switzerland, Norway) | **Not reviewed** | **Not reviewed** | **Not reviewed** | Which of them matter to a release? |
| **Brazil** | **Not reviewed** | **Not reviewed** | **Not reviewed** | It was not on the list we were asked to cover. The interim orders in section 6 were made there, one of them on AV1 |

For each patent that matters, counsel should record: number, owner and chain of title, country, date of expiry, status, the
claims in question, how they are construed, whether they are needed for decoding or only for encoding, and the licences
that cover them.

## 9. Architecture and releases

**Each decoder stays by itself.** VP9, AV1 and Opus have files of their own. No file of one is used by another, and the
rest of Halyard reaches each through one file. A test refuses anything else.

**A record for machines.** [`CODEC-COMPLIANCE.json`](CODEC-COMPLIANCE.json) holds, for each codec: the specification and
its version, the version of our implementation, its conformance and what it leaves out, the patent licences and their
conditions, the notices, the limits on distribution, and the state of legal review. `scripts/media-codecs.py check` refuses
a record that is incomplete, that says "conforms" with parts left out or without the official suite, or that says
`reviewed-clear` without naming who reviewed it. The [format registry](FORMAT-REGISTRY.md) remains the record of what each
format supports.

**A release can leave out any codec, and nothing that calls Halyard changes.** `scripts/media-codecs.py stage DIR --without
av1` lays out the library with a stand-in for that decoder. The stand-in has the same functions and answers `left_out`, so
a program is told so and can say so. A film whose sound is left out still shows its pictures. `tests/media/test_codecs.py`
builds and plays each case.

**The strict choice is there for releases.** With `--release`, every codec that is not `reviewed-clear` is left out. Today
that is all three.

What this does not do yet: the repository's release workflow does not call it, because nothing it releases is built with
Halyard. Source archives hold the decoders' source, as the public repository does. That is the first row of section 7. The
stand-ins are tested, and are not part of the [proof](SECURITY-PROOF.md).

## 10. For counsel, in order

1. Should the source stay published as it is while this is reviewed?
2. Do the grants from Google (the second licence), the Alliance, Xiph.Org, Broadcom and Microsoft reach Halyard, as it is and
   once it conforms? What would we have to do, and what would we give in return?
3. Which claims should be read against the code first? The lists of [Sisvel](https://www.sisvel.com/licensing-programmes/audio-and-video-coding-decoding/video-coding-platform-av1/) and
   [Vectis](https://www.opuspool.com/), and the patents named in section 6, are the known places to begin.
4. Who should read them? In some countries, knowing of a patent can matter to damages. We have read no claims, and will not
   without advice.
5. What may be released first, in which form of section 7 and which countries of section 8?
6. What should our licence, notices and customer terms say about patents?
7. What should be watched, and how often: the pool being explored, the trial of November 2027, and the cases above?
