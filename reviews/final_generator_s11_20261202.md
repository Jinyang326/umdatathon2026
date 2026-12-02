# Package 10 adds sender layouts and piece lengths by account rank

S11 starts from S10 (Package 9). It fits layouts for 380 frequent business-account ranks across 57 sending banks using payments dated before 1 July 2023. The fit applies to non-IBAN accounts whose sender layout appears on at least 90% of payments for that rank. A piece length is used when it appears on at least 90% of payments with the selected layout.

The layout table stores rank, layout index and lengths. The generator still constructs names and addresses from its synthetic pools. The account mask, numeric fields and CSV entry point use the existing rules.

## July comparison

The source has 1,063,796 July payments from business senders with non-IBAN accounts. The 87-character sender token occurs in 2.71% of them. Jensen–Shannon distance measures the full token-length distribution. Lower is closer.

| Seed | S10 share at 87 characters | S11 share at 87 characters | S10 length distance | S11 length distance | S10 local score | S11 local score |
|---:|---:|---:|---:|---:|---:|---:|
| 2026 | 0.71% | 2.66% | 0.1474 | 0.1058 | 93.7952 | 93.8058 |
| 7 | 2.77% | 2.74% | 0.1437 | 0.1014 | 93.7868 | 93.7935 |
| 42 | 0.72% | 2.75% | 0.1743 | 0.1048 | 93.7461 | 93.7674 |

The package-wide score uses 70 local distribution checks with weights of 65% for features, 20% for graph properties and 15% for text. The exact leaderboard score is unknown.

The bank-only layout fit worsened the party-text distance on two seeds. Fitting layout by account rank recovered the dominant Isle of Man pattern, and fitting piece lengths corrected its city token. The 75% ordinary bank-volume blend kept the anomaly–currency gap at S10 levels on all three seeds. Its anomaly–sending-bank gap improved on seeds 7 and 42 and worsened on the default seed from 0.0363 to 0.0377, so the release uses S10's romance rule.

## Release checks

The exact ZIP weighs 4,756,098 bytes uncompressed. In the local Linux judging image it generated 1,000,000 rows in 82 seconds. A second user read the CSV and verified all 20 Swift column types. Across seeds 2026, 7 and 42 no record matched any of the 10 million Swift rows across all 20 fields. All 111 unit tests passed.

[Submission package](../submission/README.md) · [Verification](../outputs/final_round_20261202/package_10/verification.json) · [Experiment data](../outputs/final_round_20261202/package_10/comparison.json)
