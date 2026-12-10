# Specification design IV — The Art of Precision

This is an implementation proposal for the approved fourth design study. It retains the original brand board, specification text, restrictive CSP, standard-library-only generator, and zero client-side JavaScript. The responsive homepage, reading layout, and evidence register are generated directly from the source builder.

The evidence register is informative, contains four initial records, and is tied to the full revision `042a197b70db0753b94041049351f499f6bd4944`. If the specification's verified revision changes, the old records are withheld until reviewed. Model-only results, tests, known exceptions and open implementation proofs are not interchangeable.

The two artwork crops are generated losslessly as small PNGs from the original board. This differs from the WebP files in the offline design preview; it avoids committing new binary assets or adding a dependency.

## Review and verification

Run `python3 -I tools/site/build.py` and `python3 tests/spec/site_test.py`. The site test checks determinism, links, CSP, text alternatives, grammar line lengths, keyboard focus for scrollable blocks and selected colour contrast. The design IV offline preview passed 384 Chromium layout checks over 24 pages, eight widths and light/dark modes, with 1,700 internal link/anchor checks. Those results apply to the reviewed preview, not automatically to this source integration.

Before merge: require CI success, review the generator and scope of assurance evidence, repeat full browser checks against the generated source build, and verify Safari/WebKit and physical mobile devices. Complete independent accessibility and performance audits before any award submission. Do not merge based solely on the preview.
