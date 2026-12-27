# G1 contract manifest

- **Status:** the seven files below are the ones David acknowledged and froze at v0.1.0 on 28 December
  2026 (`G1-DECISION-RECORD.md` §4a), with effect when #1428 merges. Prepared by Claude (G1/G2 readiness
  session).
- **What it pins:** the seven v0.1.0 contracts. A later edit to one of them makes its line here wrong,
  and the command below then fails. Such an edit is a new version, not v0.1.0.
- **Reviewed before:** the second review (26 December 2026) read them at `93b49242c121f7f62c95055bf964ea48258b1612`.
- **Reviewed as pinned here:** the final review (28 December 2026) checked these files against these hashes
  and gave a conditional pass (`G1-DECISION-RECORD.md` §5b). They have not changed since.

## Files

`Order` is the order of freezing (`G1-DECISION-RECORD.md` §6). A blob is git's name for the file's exact bytes.

| Order | Interface | File | Version | Git blob | May freeze |
|---|---|---|---|---|---|
| 1 | I02 CCAM program bytes | `G1-WP1-I02-CONTRACT.md` | v0.1.0 | `b0f717377ad8b08fc63810bad12350d56a886e76` | when the general conditions hold |
| 1 | I04 Memory | `G1-WP4-I04-CONTRACT.md` | v0.1.0 | `ae98c484f8a08094362d52ec19ad8f366a8c92a1` | when the general conditions hold |
| 2 | I01 Checked source | `G1-WP2-I01-CONTRACT.md` | v0.1.0 | `0d56727d5173ab4146cb9d1b806dc7cfc2e9c0c4` | with or after I02 |
| 2 | I03 Terminal result | `G1-WP3-I03-CONTRACT.md` | v0.1.0 | `b8776e36518722bda49edaf395332effe2614104` | with or after I02 |
| 2 | I05 Effects and capabilities | `G1-WP5-I05-CONTRACT.md` | v0.1.0 | `feb3c05323aabc98b5e04774ded22b2755b1d6b9` | when the general conditions hold (G1-C14 is taken) |
| 3 | I06 Executable image | `G1-WP6-I06-CONTRACT.md` | v0.1.0 | `cd6134b5470c8c2da01f0cf0caf5b3f3fb8e8d4d` | with or after I03 |
| 4 | I07 Certificates | `G1-WP7-I07-CONTRACT.md` | v0.1.0 | `487bf8d1f5ffd69f4a2c2229cc3b839c3174769d` | after I06 |

## SHA-256

Run this from the root of the repository. It prints `OK` seven times when every file matches.

```sh
sha256sum -c - <<'EOF'
d8ceef4fdd9707063c99cc6d750f4cd3faebdfe142fd18c80814eabc96a94caf  programme/native-compiler/G1-WP1-I02-CONTRACT.md
82586792223ecc4ae7016416545ac83f5440eabf095cddb59b7b53e61231888c  programme/native-compiler/G1-WP4-I04-CONTRACT.md
eed8d1cb767070e86149b06758778adc28f41896d665e39be2b12a78c7253a1e  programme/native-compiler/G1-WP2-I01-CONTRACT.md
2f0bdba550f41e0f5de8a239cfb7da0d9ce368c4219f0cee9292bc9753e5a7f5  programme/native-compiler/G1-WP3-I03-CONTRACT.md
57f7335fc73f05d1f6b4beb0b8e10d31a7af02cb00e76b9354ce8c4bbec150b6  programme/native-compiler/G1-WP5-I05-CONTRACT.md
670182f94ed7e1def1545cc56d36a8a17bbb6a13dcb06c4d089dd8880480e073  programme/native-compiler/G1-WP6-I06-CONTRACT.md
d1b4dbebccf9887b752dccc309c2192737b6caf472c7741ad1581fd1cb7c3e61  programme/native-compiler/G1-WP7-I07-CONTRACT.md
EOF
```

## Changed since the reviewed commit

| Interface | Blob at `93b49242` | Change |
|---|---|---|
| I01 | `91da1022cbc49aff46feef01cc0657e101c8a74f` | Text corrected to G1-C3 reading (ii) in Status, §2, §6, §10.2, §10.5 and §10.6, and §10.7 added. The trusted base (§6) now names musl and the start-up check |
| I03 | `cf6fc0a2b99a04fee46e475e212ead9c95465f3a` | Text corrected to G1-C3 reading (ii) in §4.2, §14.5 and §14.6; Status says that train 4 has merged |
| I04 | `e18c3e5b15c532ad52feea4904cd5fab2b09bd01` | **The heap promise restated** by David's decision G1-C15: live bytes, live blocks and the size asked for (§4.5; §10 item 11), with the freeze and decision notes that name it |
| I05 | `28f3876f6cb99b58bac8c5b3cc435ece57f7417a` | **Rules changed** by David's decision G1-C14: train 6's labelled numbers and chosen-text rule (§4.5), `unmark()` barred and to be removed (§§3.5, 4.5, 10 item 6), `trust()` removed (§8), and the compiler's own exemption stated (§4.5). Also Status, and findings RG-12 to RG-14 |
| I06 | `0d41a9087d8ae7dd54fdb5fdb5f9436ee766347b` | Status; vector N16 marked existing; the question in R4 marked answered by G1-C13 |

I02 and I07 are the same bytes as at the reviewed commit. To read exactly what changed:

```sh
git diff 93b49242c121f7f62c95055bf964ea48258b1612 -- programme/native-compiler/G1-WP*-CONTRACT.md
```
