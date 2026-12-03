# Business-rule map of the submitted package

What acts when [`submission/PEARSEN_generator.zip`](submission/README.md) writes a payment (SHA-256 beginning `c11f11ed`, 4,950,690 bytes, 17 files). Built by [`business_rule_map/package_map.py`](business_rule_map/package_map.py) from the model inside the ZIP and a traced run of 50,000 rows; the register is [`business_rule_map/package_rules.json`](business_rule_map/package_rules.json). [BUSINESS_RULE_MAP.md](BUSINESS_RULE_MAP.md) describes the 761 MB generator of the first round, with the evidence behind each rule.

## Summary

- **20 of the 21 numbered rules act in the package.** Replaced: R022.
- **53 final-round additions** write the columns as the file writes them and add new bank pairs and regular receivers.
- **13 first-round tables are off**: they did not fit in 5 MB. In the package: 4. Replaced: 4.
- **2 entries run on smaller tables** than in the first round.

## How a payment is built

```mermaid
flowchart TB
  subgraph G0["Route and customers"]
    direction LR
    S1["1 · Route<br/>6 in the package, 1 off"]
    S2["2 · Customer banks<br/>2 in the package, 1 off"]
    S3["3 · Customer types<br/>1 in the package"]
    S1 --> S2 --> S3
  end
  subgraph G1["The payment"]
    direction LR
    S4["4 · Currency<br/>2 in the package, 2 off"]
    S5["5 · Day and hour<br/>5 in the package"]
    S6["6 · Accounts<br/>7 in the package, 2 off"]
    S7["7 · Amount<br/>9 in the package, 1 off"]
    S8["8 · Duration<br/>6 in the package, 2 off"]
    S4 --> S5 --> S6 --> S7 --> S8
  end
  subgraph G2["Events, receivers and fields"]
    direction LR
    S9["9 · Hidden route parts<br/>2 in the package"]
    S10["10 · Anomalies<br/>8 in the package, 4 off"]
    S11["11 · Receiver's country<br/>2 in the package, 2 off"]
    S12["12 · Route fields<br/>4 in the package"]
    S13["13 · Party details<br/>25 in the package, 2 off"]
    S9 --> S10 --> S11 --> S12 --> S13
  end
  G0 --> G1
  G1 --> G2
```

### Step 1: Route

Sets: the first and last bank, the number of banks and the banks in between.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
|  | Routes seen before July: the first and the last bank | First-round table | before July | Replaced: every bank pair with two or more payments in the whole file, with its number of payments | `endpoint_p`, `endpoint_a`, `endpoint_b`, `endpoint_pc` |
|  | Every pair of first and last bank with two or more payments in the file is stored with its number of payments, packed by first bank | Final round | whole file | In the package | `bank_network`; calls `unpack` |
|  | A pair with one payment in the file is drawn by rule: the first bank by what it sends on such pairs, the country of the last bank by the first bank's country, the last bank by its weight in that country, never a stored partner | Final round | whole file | In the package | `bank_network.rule`; calls `unlisted_pairs` |
|  | The stored pairs are drawn by binomial counts of their payments, as in a sample of the file, and a pair outside the list is used only once | Final round | the stored pair counts, by a teammate | In the package | `bank_network.binomial_pair_draw`, `bank_network.dedup_unlisted`; calls `draw_route_indices` |
|  | Banks in between, drawn bank by bank from the next-bank steps | First-round table | before July | Replaced: each middle bank is drawn by how busy it is as a middle bank | `middle_v4` |
|  | The number of banks is two plus further banks, each added with probability 0.368, whatever the end banks | Final round | whole file | In the package | `route_rule` |
|  | Each middle bank is drawn on its own by how busy the bank is as a middle bank | Final round | whole file | In the package | `middle_weights` |
|  | New bank pairs: part of the payments draw an unused pair in the same country corridor, ending at banks by how much they receive; pairs used once are drawn apart from pairs that recur | Final round | before July | Replaced: a pair's payments fall on days independently of the pair, so the stored pairs and the rule for pairs with one payment give the new pairs of July without a step of their own | `endpoint_novelty`, `endpoint_novelty.by_popularity`; calls `replace` |
|  | Pairs with one payment are rewired inside the same pair of countries until banks that share partners close triangles as often as in the file; every bank keeps its number of partners and of payments back | Final round | whole file: average clustering 0.457 of the network of first and last banks | In the package | `bank_clustering_swap_s16`, `bank_network.rule`; calls `_prepare_clustered_unlisted` |
|  | Three-bank routes drawn as whole routes | First-round table | before July | Off: table left out of the 5 MB model (119.4 MB in the first-round model) | `three_bank_tables` |

### Step 2: Customer banks

Sets: the bank named for each customer, which is sometimes not on the route.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R017 | The customer's own bank is missing from the route about 1 time in 20, at each end | First-round rule | before July | In the package | `omissions` |
|  | The bank named instead is drawn by how busy each bank of that country is on that side | Final round | before July | Replaced: the missing customer's bank is drawn on its own, by how often each bank is named so in the file | `bank_popularity` |
|  | A customer's bank that is missing from the route is drawn on its own, by how often each bank is named so in the file; 1 in 20 shares the first bank's country. The currency and the hour stay with the first bank, the amount and the account go with the customer's bank | Final round | whole file | In the package | `missing_customer_bank_weights` |
|  | The bank named instead, from the fitted table of replacements | First-round table | before July | Off: table left out of the 5 MB model (10.6 MB in the first-round model) | `omission_sender`, `omission_receiver` |

### Step 3: Customer types

Sets: individual or business, for the sender and for the receiver.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R012 | How often the customer is a business, at each customer bank | First-round rule | before July | In the package | `roles`, `role_probability_by_bank` |

### Step 4: Currency

Sets: the currency of the payment.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R018 | The currency is the home currency of the first bank's country; part of the payments get another currency | First-round rule | before July | In the package | `currency`, `currency_home_v4` |
|  | Currency along the route | First-round table | before July | In the package | `currency_v4`; calls `draw_route_currency` |
|  | Currency of two-bank payments from the bank pair | First-round table | before July | Off: table left out of the 5 MB model (84.5 MB in the first-round model) | `two_bank_currency_tables` |
|  | Second currency refinement by route | First-round table | before July | Off: table left out of the 5 MB model (9.3 MB in the first-round model) | `v7_currency`; calls `route_currency` |

### Step 5: Day and hour

Sets: the day, the hour and the second.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
|  | Daily volumes of the whole file, 93 days | Final round | whole file | In the package | `day_counts` |
| R022 | Each weekly total lies near a round target | First-round rule | before July | Replaced: the daily volumes of the file carry its 13 weekly totals | `v8_weeks` |
| R013 | Weekdays are busier than weekends; each sender-bank country has its own busy hours | First-round rule | before July | In the package | `hour`, `weekday_hours`; calls `clock_hours` |
|  | The hour follows the country of the first bank on the route, not the country of ORDERING_BIC8 | Final round | before July | In the package | `hour_fit` |
|  | The day of a payment follows the weekday profile of the first bank's country, matched to the file's daily volumes | Final round | before July, by a teammate | In the package | `country_weekday_calendar`, `weekday_hours`; calls `chunk` |
|  | The file ends at its last timestamp, and the last day has its own hours | Final round | whole file: its last timestamp, 31 July 2023; hours of the last day by the s21 build | In the package | `source_end`, `last_day_hour_p`; calls `chunk` |

### Step 6: Accounts

Sets: which sender and which receiver account.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R012 | An account keeps its customer type and its country | First-round rule | exact | In the package | `slots` |
|  | Regular receivers: 68% of a bank's payments go to a few receivers chosen by rank, the rest spread over the bank's accounts | Final round | six numbers fitted on the seven account checks by scripts/fit_account_reuse.py (first set from a teammate's package) | Replaced: receivers drawn by bank and customer type replace the six shared numbers | `receiver_popularity`; calls `popular_slots` |
|  | Regular senders: most of a bank's payments come from a few senders chosen by rank, the rest spread over the bank's accounts; in a package fitted with the ranked shares the share of regulars falls with the size of the bank | Final round | six numbers fitted on the seven account checks by scripts/fit_account_reuse.py (first set from a teammate's package) | Replaced: senders drawn by bank and customer type replace the six shared numbers | `sender_popularity`; calls `popular_slots` |
|  | Receivers by bank and customer type: the busiest receiver takes its own share of the bank's payments, the others follow a long tail, and a sender often goes back to a receiver it paid before | Final round | before July, three numbers per bank and customer type, by a teammate (fit record in the model) | In the package | `receiver_structure`; calls `receiver_structure_slots` |
|  | A bank's receiver accounts include its sender accounts, coupled by rank: its busiest senders are its busiest receivers | Final round | before July, by a teammate (fit record pkg10_s13_fit in the model) | In the package | `rank_coupled_accounts`, `sender_structure`, `receiver_structure`, `role_probability_by_bank`; calls `chunk` |
|  | Receivers are swapped between payments of the same sending bank, receiving bank and receiver country, so that the account network has the file's payments back, triangles and groups of two and three accounts; every account keeps its number of payments | Final round | Swift sample of one million payments: payments back 0.83% of account pairs, triangles, groups of two and three accounts, rank correlation (s21 build) | In the package | `account_swap_s16`; calls `plan_account_swaps` |
|  | Senders by bank and customer type: each bank has a fitted number of senders, and the busy ones send most of its payments | Final round | before July, two numbers per bank and customer type, by a teammate (fit record in the model) | In the package | `sender_structure`; calls `sender_structure_slots` |
|  | A share of senders appear once only, apart from the fitted senders of their bank | Final round | before July, by a teammate (fit record in the model) | In the package | `sender_structure.q_tail`; calls `sender_structure_slots` |
|  | A sender goes back to one of the busiest receivers and to the tail at different rates, with a tail exponent and a scale | Final round | before July, by a teammate (fit record in the model) | In the package | `receiver_structure.repeat_prob_whale`, `receiver_structure.repeat_prob_tail`; calls `receiver_structure_slots` |
|  | Senders from the fitted roster of sender accounts and their activity | First-round table | before July | Off: table left out of the 5 MB model (29.8 MB in the first-round model) | `global_sender`, `sender_activity` |
|  | Receivers from the fitted roster, with the payees a sender returns to | First-round table | before July | Off: table left out of the 5 MB model (187.3 MB in the first-round model) | `global_receiver`, `receiver_activity` |

### Step 7: Amount

Sets: the amount in the payment currency and in usd.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R005 | Each sender country has its typical amount; a business sender or receiver multiplies it | First-round rule | before July | In the package | `levels`, `amount` |
| R001 | Payments between two businesses are the largest, between two individuals the smallest | First-round rule | follows from R005 | In the package | `levels`, `amount` |
| R006 | A sender-bank effect, and one bell curve on a logarithmic scale around the expected amount | First-round rule | before July | In the package | `bank_mu`, `amount` |
| R008 | Many amounts have no cents or are round in the payment currency | First-round rule | before July | In the package | `amount`; calls `generate_amounts` |
| R007 | Amounts are converted with one rate per currency and day | First-round rule | every day of the file: rates are reference data, read from round amounts; May and June as fitted before July, July from July payments (s19_fit) | In the package | `v7_rates`, `v7_amount_offset`; calls `reprice_ordinary` |
|  | Amount offset by sender country and customer types; share of one-cent amounts | First-round table | before July | In the package | `v7_amount_offset`, `v7_cent`; calls `reprice_ordinary` |
|  | Each payment's exchange rate varies by up to 0.2% around the day's rate | Final round | before July, by a teammate (fit record in the model) | Off: set to zero in the model; tested, left out: one rate per currency and day, as in the file | `fx_row_jitter`; calls `reprice_ordinary` |
|  | Round amounts: a leading figure under 3.25 rounds to 1, under 7.55 to 5, otherwise to 10 | Final round | before July, by a teammate (fit record in the model) | In the package | `amount.cut_15`; calls `generate_amounts` |
|  | Whole USD amounts are rounded to tens and hundreds at rates that depend on the size of the amount | Final round | before July, by a teammate (fit record pkg11_s16_fit in the model) | In the package | `amount.usd_round_10_by_mag`, `amount.usd_round_100_by_mag`; calls `generate_amounts` |
|  | Some non-USD amounts are written with two significant digits or as whole units | Final round | before July, by the s21 build (not re-derived in this repository) | In the package | `amount.p_sig2_nonusd`, `amount.p_whole_nonusd`; calls `generate_amounts` |

### Step 8: Duration

Sets: seconds from the first bank to the last.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R015 | Each bank on the route adds its own time; some bank pairs add a fixed delay | First-round rule | before July | In the package; fixed delays kept only for the bank pairs left in the route catalogue | `bank_time`, `pair_delay_keys`, `pair_delay_values`, `noise`, `correction`; calls `duration` |
|  | Durations of 1 to 60 seconds without an anomaly label are spread as in the file, by number of banks | Final round | before July | In the package | `short_duration_curves`; calls `redistribute_short_durations` |
| R002 | With more banks on the route, the typical duration is longer | First-round rule | follows from R015 | In the package | `bank_time`; calls `duration` |
|  | Calibration of durations by number of banks | First-round table | before July | In the package | `v7_duration`; calls `calibrate_duration` |
|  | Duration curves fitted again for the 5 MB model and applied to labelled payments too | Final round | before July | In the package | `duration_calibration_fit`, `calibrate_labelled_durations`; calls `calibrate_duration` |
|  | Timing of each bank and its next bank, from all route lengths | First-round table | before July | Off: table left out of the 5 MB model (9.2 MB in the first-round model) | `additive_timing` |
|  | Timing on routes seen before July | First-round table | before July | Off: table left out of the 5 MB model (4.5 MB in the first-round model) | `supported_routes` |
|  | Durations of Covered payments are set by number of banks, 3 to 6 | Final round | before July, by the s21 build (not re-derived in this repository) | In the package | `v7_duration_covered`; calls `copy_core` |

### Step 9: Hidden route parts

Sets: places on the route that the file does not show.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R011 | A hidden part appears at each place with a 5% chance; the flag is N exactly when a route has one | First-round rule | before July | In the package | `gap_prob` |
|  | A hidden place hides a further bank again with the same 5% chance, written as ;...;...; | Final round | whole file | In the package | `hidden_repeat_share` |

### Step 10: Anomalies

Sets: scam series, duplicates, typing mistakes and recalls.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R016 | Duplicates and romance scams come in groups, with fitted group sizes and time gaps | First-round rule | before July | In the package | `duplicate_sizes`, `romance_sizes`, `label_rates`, `v7_event_gaps`; calls `event_times` |
|  | A romance series opens with its own small amount, then grows about 1.5 times per payment | First-round table | before July | In the package | `v10_fit`; calls `first_amount` |
|  | A romance-scam victim banks where the victims live: the country of the first bank is drawn from the file's 500 series (India 96, China 86), then a bank of that country, and the currency and the hour of that country | Final round | whole file | Off: not in this package | `romance_victim_countries`; calls `romance_victim_bank` |
|  | A romance-scam victim banks where the victims live: the country of the first bank is drawn from the 341 series before July, then a bank of that country, and the home currency in 95% of series | Final round | before July, 80 countries, by a teammate | Off: not in this package | `romance_sender_country`; calls `chunk` |
|  | A romance-scam victim banks at one of the 215 banks of the 341 romance series before July, drawn by its number of series, and pays in the home currency in 94.7% of series | Final round | before July, by a teammate (fit record in the model) | In the package | `romance_victim_banks`, `romance_home_currency_prob`; calls `romance_victim_bank` |
|  | A CEO-scam amount is the expected amount for its banks and customer types plus a deviation drawn from the file's CEO scams | Final round | before July, by a teammate (fit record pkg11_s16_fit in the model) | In the package | `ceo_amount_res_q`; calls `chunk` |
| R014 | Romance scams are sent by individuals, CEO scams by businesses | First-round rule | before July | In the package | `label_rates` |
| R019 | The three scam types pay into one shared pool of receiver accounts | First-round rule | before July | In the package | `scam_activity`; calls `assign_scam_receiver` |
| R020 | A typing mistake moves the decimal point of an ordinary amount | First-round rule | before July | In the package | `typo_k`, `typo_p` |
|  | Scam senders chosen among the senders seen before | First-round table | before July | Off: table left out of the 5 MB model (20.8 MB in the first-round model) | `v9_fit`, `global_sender` |
|  | Scam routes by event type | First-round table | before July | Off: table left out of the 5 MB model | `event_routing` |
|  | Scam payments keep the routes and the durations of their kind | Final round | before July, by the s21 build (not re-derived in this repository) | In the package | `event_routing_s16`, `scam_duration_quantiles`; calls `copy_core` |

### Step 11: Receiver's country

Sets: where the receiver lives.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
|  | The receiver's country, given the country of the receiving bank | First-round table | before July | Replaced: the receiver's customer type is added to the bank's country | `residence` |
|  | The receiver's country is drawn by the country of the receiving bank and the receiver's customer type | Final round | before July, 452 keys, by a teammate (fit record in the model) | In the package | `residence_by_type`; calls `chunk` |
|  | The 12 busiest receivers of each bank and customer type keep the country seen at their rank in the file | Final round | before July, 1,163 banks and customer types, by a teammate (fit record pkg11_s16_fit in the model) | In the package | `receiver_rank_residence`; calls `chunk` |
|  | The receiver's country, given the countries of both banks | First-round table | before July | Off: table left out of the 5 MB model (7.2 MB in the first-round model) | `joint_residence` |
|  | Receivers who also use a second bank | First-round table | before July | Off: table left out of the 5 MB model (2.0 MB in the first-round model) | `affiliation_fit`, `receiver_multibank_v4` |

### Step 12: Route fields

Sets: payment type, number of conversions, flag and bank count.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
| R003 | With three or more banks, the first and the last bank together decide Covered or Indirect | First-round rule | whole file | In the package; the type is stored with every stored bank pair that has a payment on three or more banks; other pairs draw from their first bank's Covered share | `bank_network`, `pcovered`; calls `unpack` |
|  | A bank pair without a stored type is Covered with its first bank's share of Covered pairs | Final round | whole file | In the package | `covered_pair_share` |
| R004 | The number of conversions is the number of currency-zone changes along the route | First-round rule | exact | In the package | `zones` |
| R011 | The bank count and the flag follow from the hidden parts | First-round rule | exact | In the package | `gap_prob` |

### Step 13: Party details

Sets: bank codes, accounts, names and addresses as the file writes them.

| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |
|---|---|---|---|---|---|
|  | Bank codes of the Swift file: four digits, the country and two characters | Final round | before July | In the package | `bank_codes` |
| R009 | Accounts follow the masked account formats of the file | First-round rule | before July | In the package | `account_formats`, `format_catalog`; calls `account_representations` |
|  | Every bank writes all its accounts in one format: IBAN, or one masked format, the same for senders and receivers | Final round | whole file | In the package | `bank_format`, `bank_second_format`, `bank_second_format_share`; calls `account_representations` |
|  | A bank's second account format is never its first account | Final round | before July, 465 banks, by a teammate | In the package | `second_format_tail_only`; calls `account_representations` |
|  | An IBAN is the country, two check digits, the bank's four digits, eight zeros and six digits | Final round | whole file | In the package | `iban_bank_body` |
|  | The digits of an account are one six-digit number, padded with zeros on the left; IBAN check digits run from 00 to 96 | Final round | whole file | In the package | `account_serial_digits` |
|  | The first digit of a receiver's six-digit number follows the file | Final round | before July, by a teammate (fit record pkg11_s16_fit in the model) | In the package | `recv_iban_d0_cdf`; calls `account_representations` |
|  | The six-digit account number lies within the range seen for the bank's country | Final round | before July, 228 of 229 countries, by a teammate | In the package | `country_serial_lo`, `country_serial_hi`; calls `serial_pattern` |
|  | Every account starts with _FAKE_ | Final round | whole file | In the package | `swift_account_prefix` |
|  | A short account format is written as it stands, so accounts in that format can share their text, as in the file | Final round | whole file | In the package | `account_mask_as_written` |
| R010 | Numbered name and address lines break after 33 characters; running text is cut every 35; the spaces at the cut are dropped and TOKENS marks a cut only inside a piece | First-round rule | whole file | In the package | `party_text`, `party_text.cut_between_pieces`; calls `render` |
|  | A sender's business name is drawn to one of 128 lengths of business names in the file; the first name is kept when the new one would change the lines or the cuts | Final round | table in the code, by a teammate; scripts/business_name_lengths.py rebuilds 109 of its 128 values | Replaced: business names on both sides take the file's lengths for their side and customer type | `party_text`; calls `render` |
|  | Business names, company keywords and free words take the file's lengths for their side and customer type (128 lengths each) | Final round | whole file | In the package | `party_text.piece_lengths`; calls `render` |
|  | A text that is one short code is the bank code of the party's own bank | Final round | whole file | In the package | `party_text.bank_code_share`; calls `render` |
|  | Party text in the layouts of the file: uppercase, 2,500 layouts per side and customer type and 1,000 for a third detail line, Faker names and places of the party's country | Final round | before July, 3,000,000 payments, by a teammate | In the package | `party_text`; calls `render`, `build_pool` |
|  | Post codes, words next to the street and free words follow the masks and lengths of the party's country | Final round | before July, 1,500,000 payments, by a teammate | In the package | `party_text.country_post_code_masks`, `party_text.adj_street_masks_by_country`, `party_text.other_body_masks_by_country`, `party_text.country_piece_lengths`; calls `render` |
|  | Senders of banks in Arab countries carry Arabic-script names, and company names come from the full pool | Final round | before July, by a teammate | In the package | `party_text.swift_v5_locales`, `party_text.full_company_pool`; calls `render` |
|  | Words between two pieces of party text take the length and kind of the pieces beside them | Final round | before July, 18 groups, by a teammate (fit record in the model) | In the package | `party_text.other_words_ctx_lengths`; calls `render` |
|  | TOKENS mark a line break wherever a cut splits two characters that are not spaces; sender layouts follow the customer type and whether the account is an IBAN; countries are written with Swift's own names | Final round | before July, by a teammate (fit record in the model) | In the package | `party_text.exact_line_breaks`, `party_text.swift_v5_text`; calls `render` |
|  | The 20 busiest senders of each bank write every piece of their name and address with the layout, length and character shape seen at their rank in the file, for every customer type and account format | Final round | before July, about 1,800 banks, by a teammate (fit records pkg10_s13_fit, pkg10_s14_fit and pkg11_s16_fit in the model) | In the package | `party_text.sender_rank_layouts_all`; calls `render` |
|  | Swiss, Luxembourg and Belgian parties take German and French names; company names are cut only between whole words | Final round | before July, by a teammate (fit record pkg11_s16_fit in the model) | In the package | `party_text.swift_v7_pools`, `party_text.safe_prefix_pool`; calls `build_pool` |
|  | A fitted piece length that no name or word of the pool has is written exactly, with a longer single word cut to that length | Final round | rule (s19_fit) | In the package | `party_text.exact_cut_lengths`; calls `by_length` |
|  | A company keyword longer than any word of the pool is two surnames joined by a hyphen, at its fitted length | Final round | rule (s20_fit) | In the package | `party_text.exact_join_lengths`; calls `by_length` |
|  | A sender's reference line of characters or numbers is on every payment or on none and changes its characters per payment; free words come on some payments only | Final round | Swift file, sender side, a tenth of the payments | Off: not in this package; tested on three seeds and left out: the per-account pattern matched the file, but sender digits and token letters moved away from it | `party_text.sender_t3_split`; calls `render` |
|  | Business names keep their punctuation; numbered pieces, fixed characters and the third detail line as in the file | Final round | before July, by a teammate (fit record pkg10_s14_fit in the model) | In the package | `party_text.preserve_business_punct`, `party_text.exact_t3_index`, `party_text.fix_numbered_ow1`; calls `render` |
|  | Text layouts of the first round | First-round table | before July | Replaced: the layouts counted in the file replace them | `v7_text` |
|  | Long city layouts | First-round table | before July | Off: table left out of the 5 MB model (0.4 MB in the first-round model) | `city_layout_fit`, `long_city_counts` |
|  | The two check digits of an IBAN are its last six digits modulo 97, and each account of a bank has its own serial inside the country's range | Final round | exact rule: in all 10,847,666 IBAN places of the file the check digits are the last six digits modulo 97 (s21) | In the package | `iban_mod97_s21`; calls `account_representations` |
|  | Numbered lines of the party text by country | Final round | before July, by the s21 build (not re-derived in this repository) | In the package | `party_text.country_numbered_prob`; calls `render` |

## First-round tables that are not in the 5 MB model

| Step | Left out | Megabytes in the first-round model |
|---|---|---:|
| 1 | Three-bank routes drawn as whole routes | 119.4 |
| 2 | The bank named instead, from the fitted table of replacements | 10.6 |
| 4 | Currency of two-bank payments from the bank pair | 84.5 |
| 4 | Second currency refinement by route | 9.3 |
| 6 | Senders from the fitted roster of sender accounts and their activity | 29.8 |
| 6 | Receivers from the fitted roster, with the payees a sender returns to | 187.3 |
| 8 | Timing of each bank and its next bank, from all route lengths | 9.2 |
| 8 | Timing on routes seen before July | 4.5 |
| 10 | Scam senders chosen among the senders seen before | 20.8 |
| 10 | Scam routes by event type | under 0.1 |
| 11 | The receiver's country, given the countries of both banks | 7.2 |
| 11 | Receivers who also use a second bank | 2.0 |
| 13 | Long city layouts | 0.4 |

## How the marks are decided

An entry is **in the package** when every table it needs is in `model.pkl` and every function it names was called in the traced run. It is **replaced** when a table in the model takes its place, and **off** when a table is missing, a switch or size it names is zero in the model, or the code is never reached. Which tables and functions belong to an entry is our reading of `synthetic_generator.py`; the tables and the calls are read from the package itself.

Rebuild after any change of the package:

```bash
python business_rule_map/package_map.py
```
