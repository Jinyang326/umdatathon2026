# Test card: the teammate's package s5 against package 6 (1 December 2026)

Written before the runs.

## Source
`PEARSEN_generator_pkg4_s5.zip` (SHA-256 fae216cd56fb02965476a99432fbc6bfc24f9de27c212b389ed0136706fd5a5f,
4,572,808 bytes, 16 files). Against his s3 package (the tables of package 6) it changes three code files and adds:
the day of a payment drawn by the weekday profile of the first bank's country (`country_weekday_calendar`); romance
victims by country with the home currency in 95% of series, fitted on 341 series before July (`romance_sender_country`);
a bank's second account format only after its first account (`second_format_tail_only`); cents, rates and whole
amounts fitted again, duration tables fitted again (`delay_values` 85,801 bytes to 127); party text with post-code,
street and free-word masks and piece lengths by country (`party_text_v3_fit`).

## Variants
- s5: his package as sent (AnyAscii spelling).
- s5u: s5 with the Unidecode spelling of package 6.

## Pass rule against package 6 (`93c2eae4`)
1. Mean of our scale over seeds 2026, 7 and 42 above package 6 (93.389), and Theil's U mean gap no worse than
   package 6 (0.00125) by more than 0.0002.
2. No group (features, graph, text) worse than package 6 by more than 0.05 points on any seed.
3. Judging image with Unidecode, network off: under 60 minutes; three ways of calling `main.py` agree; no record equal
   to a Swift record on the three seeds; at most 5,000,000 bytes.
Seed 7 in the cloud first; the Mac checks only for a variant that passes rule 1 on seed 7.
