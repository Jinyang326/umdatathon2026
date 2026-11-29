# Business-rule map: changes from the final-round tests

The tests of 28 November change the statements below. The [business-rule map](../BUSINESS_RULE_MAP.md) now carries them; the map as submitted on 19 November 2026 is at snapshot `cbaeda1`. Full record: [`reviews/final_round_results_20261128.md`](../reviews/final_round_results_20261128.md); the cards, written before the tests: [`reviews/final_round_test_cards_20261128.md`](../reviews/final_round_test_cards_20261128.md).

| Rule | Group | As submitted | After the final-round tests | Change | Test |
| --- | --- | --- | --- | --- | --- |
| R013 | Time | Weekdays are busier than weekends, and each sender country has its own busy hours. | Each country's week is the United States week moved by a whole number of hours, the same in May, June and July (102 of 102 countries). The shifts equal January time zones (IANA time zone database, version 2026f) for 100 of 102 countries, so the file has no daylight saving time. On the eight holiday dates tested there is no holiday drop beyond other countries: on the Saudi working days of the 2023 Eid al-Adha holiday, Saudi payments ran at 1.14 to 1.63 times nearby weeks, as every other country's did (H1). On each country's own clock, Saturday and Sunday are the two quietest days (83 of 83 countries with one whole-hour offset). | Stronger | T7, H1 |
| R018, with R021 | Currency | The currency is the home currency of the country of the first bank on the route (93.4% of payments). | Adds: another currency is nearly always that of a country on the route, 80.8% of other-currency July payments against 34.7% with routes swapped at random. 57.7% take the currency of the last bank's country. The share rises with the number of banks: 6.0% with two, 11.9% with five or more (P1). | Stronger | T6, P1 |
| R014 | Scams | Romance scams are sent by individuals and CEO scams by businesses; typing mistakes have the largest amounts. | Adds: account replacement scams go to an account the sender never paid (0 of 649). Among victims with an ordinary payment in the file (136 and 503 payments), activity looks like a draw in proportion to ordinary payments (victims' median 20 and 134 earlier payments; the sender of a random payment 23 and 180; P4: Kolmogorov-Smirnov distance 0.0502 and 0.0568, below the 5% limits 0.1166 and 0.0606). With all 508 business payments the distance is 0.0617 against 0.0603, so the business result is sensitive to the victims left out. The draw weights use the ordinary payments of the whole file, so the test looks back over the file. How CEO victims are chosen stays unknown. 1,685 of 2,476 romance scam payments come from accounts with no ordinary payment. | New finding | T4, P4 |
| R012 | Parties | An account keeps its customer type and its country when it appears again in the same role. | Unchanged, and confirmed on the whole file with the exact account strings (0 of 479,239 receiver accounts with two countries). 18.28% of receiver addresses show no country; the text after the account line repeats exactly for 0.44% of repeated receiver accounts. | Confirmed | T4, T9 |
| R003 | Routing | With three or more banks, the first and the last bank together decide whether a payment is Covered or Indirect. | Adds: the start bank's earlier Covered share helps rank new bank pairs (July: 0.77% Covered below 2%, 16.79% at 15% or more). A direct link between the two banks raises the chance (2.46% against 1.72% in July). Inputs known before a pair's first payment rank new pairs better (area under the curve 0.83 against 0.78), with no exact rule (P2). | Narrower limit | T2a, T2b, P2 |
| R006 | Amounts | Around the expected amount, the real amounts are scattered in one bell curve on a logarithmic scale. | Adds: a pair of sender and receiver has no amount level of its own (correlation 0.003 in June and -0.001 in July). | Narrower limit | T5 |
| R015 | Duration | A fitted time for each bank on the route explains the duration (and the trend of R002). | Adds: no batches at slow bank pairs (whole-minute durations 0.97 times chance in July); half of the payments on a known pair are within 4 seconds of its earlier median time. | Narrower limit | T8 |
| Step 11, receivers | Parties | Who pays whom is not recovered. | Still not recovered. Measured: a bank's busiest earlier receiver gets 17.0% of its July payments; busy receivers keep their share (0.97 times the earlier share); senders return to an earlier payee 21.3% of the time; the sender's country matters beyond the bank (14.1 points against 2.0 by chance). Leaving the country out of 18.28% of addresses after the receiver is chosen gives 12.36% to 12.37% for the busiest receiver in a rebuild, but four receiver-country comparisons get worse by up to 0.45 points (P5, not adopted). | Clearer limit | T1, T9, P5 |

## How close the rebuild is

- **As submitted:** the largest gaps are July sender country against receiver country (2.99 points) and against receiver-bank country (2.66 points): who pays whom.
- **After the final-round tests:** two files drawn from the same rules differ by 2.58 and 2.30 points on these two comparisons, so each gap is about 0.4 points above the simulated average. The simulation draws payments independently, while real payments reuse accounts and routes, so the 0.4 points is not a measure of the model's error. 15 of the 44 comparisons are within the simulated range.
- **The largest miss** is how concentrated receivers are: a bank's busiest earlier receiver gets 17.00% of its July payments in the file and 10.13% to 10.16% in version 10. Version 11, which draws the receiver's country for the bank itself, reached 10.69% to 10.72% and was rejected. The receiver repair (P5) reached 12.36% to 12.37% but made four receiver-country comparisons worse by up to 0.45 points and is not adopted; a second version (P5b) reached 12.22% to 12.27% with the same four comparisons worse by up to 1.09 points. A third (receiver history, run by Codex), which reads each receiver's country from its earlier addresses, reached 14.90% to 15.01% with the same four comparisons worse by up to 2.04 points. Version 10 stays.

## Statistical recovery follow-up

These estimates use earlier payment frequencies and a published statistical method. Banking practice is discussed separately below.

- **New bank pairs.** Earlier frequencies estimate 95,956 new July pairs, against 95,890 in the file on routes of at least three banks. The Good–Toulmin estimate uses the observed July volume. The original endpoint choices remain open.
- **New bank–receiver links.** Earlier frequencies estimate 634,147 July links on unlabelled payments, against 633,762 in the file. Ranking by the sender's country reduced top-pick accuracy from 17.00% to 16.75%. The count uses the observed July volume. Individual receiver choice remains open.
- **Covered on new bank pairs.** Adding the first observed route improves July AUC from 0.831 to 0.843. 24.5% of the 1,979 top-ranked new pairs were Covered. This is a conditional ranking on a supplied route.
- **Switching payment currency.** Adding route composition lowers July log loss from 0.2308 to 0.2293. Individual currency switches remain open.

[Reproducible tests and limits](../reviews/recovery_followup_20261129.md).

## Where the file differs from reality

- In the United States, clocks move one hour forward from the second Sunday of March to the first Sunday of November ([NIST](https://www.nist.gov/pml/div688/dst.cfm)). In the file, the hour shifts between countries keep their winter values from May to July.
- Saudi Arabia moved its official weekend to Friday and Saturday in 2013, for its ministries, its central bank and all financial institutions ([Crowell & Moring](https://www.crowell.com/en/insights/client-alerts/saudi-arabia-changes-weekend-to-friday-saturday-from-29-june-2013)). In December 2021 the United Arab Emirates became the only Gulf country without a Friday and Saturday weekend ([Al Jazeera](https://www.aljazeera.com/amp/economy/2021/12/7/uae-announces-changes-to-workweek-for-employees-of-govt-sector)). In the file, Saudi Arabia, Qatar, Bahrain, Kuwait and Oman have their quietest local days on Saturday and Sunday, like every other country.

## References

- Al Jazeera. (2021, December 7). *UAE announces 4.5-day workweek, Saturday-Sunday weekend*. https://www.aljazeera.com/amp/economy/2021/12/7/uae-announces-changes-to-workweek-for-employees-of-govt-sector
- Crowell & Moring. (2013, June 24). *Saudi Arabia changes weekend to Friday/Saturday from 29 June 2013* [Client alert]. https://www.crowell.com/en/insights/client-alerts/saudi-arabia-changes-weekend-to-friday-saturday-from-29-june-2013
- Internet Assigned Numbers Authority. (2026, October 27). *Time zone database* (Version 2026f) [Data set]. https://www.iana.org/time-zones
- National Institute of Standards and Technology. (n.d.). *Daylight saving time (DST)*. https://www.nist.gov/pml/div688/dst.cfm

## Files read

Built by `business_rule_map/final_round.py`. Every number above is read from these files and checked against them.

| File | SHA-256 |
| --- | --- |
| `outputs/final_round_20261128/comparison_noise_floor.json` | `34ec210335e309693b5d4e64381c5fec2013c0cb522cf667880c492f627c2ba8` |
| `outputs/final_round_20261128/generated_checks_v10.json` | `4d48dfb7b916efccb75e1514b0559248fa2293b17bac2c610858338226ab731f` |
| `outputs/final_round_20261128/h1_bank_holidays.json` | `372049586df9ebd5f7b4094620b0308f6c676cf007414f65be51d024ef89e3f4` |
| `outputs/final_round_20261128/p1_currency_choice.json` | `16ca8daac010a99aeb7d4406e05141a74d6621f51a9f93f4aadda6bf42497414` |
| `outputs/final_round_20261128/p2_covered_prior_info.json` | `b619a7d0349992b4aaea225657305b5ed24988ebefd9a58c9c930a29092fb5df` |
| `outputs/final_round_20261128/p4_victim_choice.json` | `0c5fa30369987dab8e7a214761526e777ece13cea5309d0def17ae6c1ab7548a` |
| `outputs/final_round_20261128/p4_victim_choice_all_victims.json` | `083f2626e8a39f45dae6b15e4c23bd4182bcb959e5d3da6610f8a7504f7a7c1f` |
| `outputs/final_round_20261128/p5_report.json` | `9ac62d40a555924fc38ba2155f45bc8b1077c67f466f4133fe34124a3675ed7e` |
| `outputs/final_round_20261128/p5b_report.json` | `f5a1814c9ded21dfc17aa628179f43d82ba3174e928b7176be5589ec13c135d3` |
| `outputs/final_round_20261128/receiver_history_report.json` | `b74f0421083ca7ef7c4354df2760d4e957cdebe7927ffba6d2c2fc598a35d61e` |
| `outputs/final_round_20261128/recovery_followup_covered.json` | `60d3e61c116473aeb896c8dfcd003ad7e1539641c40e7652d445742cfc18c54e` |
| `outputs/final_round_20261128/recovery_followup_currency.json` | `15a679af1039014913212ddbd8eca4fc6ae1b87f0e89fb951a3374d6cc9715a4` |
| `outputs/final_round_20261128/recovery_followup_receivers.json` | `fba7cbc4260067e6d7914514f480ce3c2e61cb0e9985f36051a762e890c2d342` |
| `outputs/final_round_20261128/recovery_pair_occupancy.json` | `451eaff9df1068c3b1af31a3bfa952dd3455e61f34cf808e4750c78de4c0d2b9` |
| `outputs/final_round_20261128/t1_receiver_at_bank.json` | `3bce968c7d3b600daf9280d7831ef9855190ee362ed2b788fa98494989cadf15` |
| `outputs/final_round_20261128/t1b_country_links.json` | `299d9e0ad63e3f654a4e2d842adb7372ca41cf9de9dc145d41d35d2767beccf7` |
| `outputs/final_round_20261128/t2_covered_on_new_pairs.json` | `5935bc092aa5c54729aae4d6a1a69d570ddf765f531defbcb2b6d040ccc02d4f` |
| `outputs/final_round_20261128/t4_scam_victims.json` | `23ccd048d64665a6ee9ab9ef247d4d99d01c7d11774fc5099fc689fd753e5ac8` |
| `outputs/final_round_20261128/t5_pair_amount_level.json` | `9151f212da03f6b5914fd2e2c06f7c37e8fe6cc92324ad61f7fada0cb18df043` |
| `outputs/final_round_20261128/t6_currency_against_chance.json` | `33bac4b2001de2fd852418d2f54ac877a2cd8561a3927199d9268d59df5394a7` |
| `outputs/final_round_20261128/t7_hour_shift_by_country.json` | `37a1ca049741a49ee531d44ccc9b9d27385b14d5174d28dbee1ae90fdaeb6eef` |
| `outputs/final_round_20261128/t7b_shift_against_time_zones.json` | `89fbfdd6b915874d1ef9a5ebee6d9f159d6edfc7fa89f3f03983735ef8c5c68c` |
| `outputs/final_round_20261128/t8_duration_bunching.json` | `5825ef5061940d6b79b14bcbacf179f42b0dc67f04787b73621424799eb8e179` |
| `outputs/final_round_20261128/t9_address_country.json` | `b37fe3891d151fed43439552bb6a53a262ebf58c799a14465afcc599e5aba44c` |
| `outputs/final_round_20261128/v11_report.json` | `4ae4c877203d744288ec24bcd4e71b6a10b168ecb37d855cabdc0d5cc4e0aa03` |
