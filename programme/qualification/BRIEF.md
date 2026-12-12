# Independent assessment enquiry

Draft for individual enquiries. No recipient has been contacted. Start with the functional safety bodies. Request separate quotations for preparation and independent decisions to preserve impartiality.

**Subject — Feasibility and gap assessment for the Capstan native compiler**

We are preparing an independent qualification programme for [Capstan](https://github.com/DavidFernee/Capstan), a self-hosting programming language toolchain. Our proposed first profile is Linux x86-64 native compilation with the Capstan runtime. The present bootstrap starts with a C-built compiler. We intend to document the provenance of the native seed and evaluate a release path without a C compiler.

Our initial pilot covers integer expressions. We have preliminary evidence of compiler reproducibility and scoped theorem replay. We have outstanding release checks for replay integration, coverage collection, compiler mutation testing and native array performance. We are seeking an initial scope and gap review before commissioning a formal assessment.

1. Which assessment route, edition, product boundary and intended-use information would you require? Can your organisation issue the decision, or would a separate body be needed?
2. How would you assess a new language with a project-maintained specification and test suite? What independent tests, tool confidence evidence and target hardware would be required?
3. What evidence would support removal of the C backend from scope while preserving bootstrap provenance? How would you assess the formal model, proof checker and correspondence to delivered code?
4. What quality records, reviewer independence, change controls and post-release obligations would apply?
5. Please distinguish the initial review from formal evaluation in your estimate of deliverables, costs, lead times, prerequisites and renewal arrangements.

## Tailoring before sending

- Accredited functional-safety assessor — request separate IEC 61508 and ISO 26262 proposals and identify any reusable evidence.
- Aviation partner and verification provider — ask about DO-330 planning, DO-178C project integration and object-code verification.
- Railway partner — confirm the intended EN 50716 use and accepted assessor.
- Licensed Common Criteria laboratory — request scheme eligibility screening before deciding on a security target.
- Compiler test provider — ask whether it can develop independent native Capstan cases. Request C testing only for retained C dependencies.

Share only approved public evidence at first contact. Record the written response and any restrictions before publishing findings.
