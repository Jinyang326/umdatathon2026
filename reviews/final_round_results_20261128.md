# Final-round test results (28 November 2026)

The test cards are in [`final_round_test_cards_20261128.md`](final_round_test_cards_20261128.md). Cards T1 to T8
were committed before any test ran (commit `62347f8`). The scripts are in
[`scripts/final_round_20261128/`](../scripts/final_round_20261128/) and the aggregate results in
[`outputs/final_round_20261128/`](../outputs/final_round_20261128/). Figures use payments without an anomaly
label unless a label is named. June and July were both seen during the preliminary round, so a pass means that
a rule written down first also holds on later payments.

## How each gap ends

| # | Gap | Test | Result | The gap ends as |
|---|---|---|---|---|
| 1 | Who pays whom | T1, V11, T9 | None of the three ways of drawing the receiver passes; generator change V11 rejected | Stated limit, with four measured facts and the cause of version 10's miss (T9) |
| 2 | Covered routes on new bank pairs | T2a | Rejected: the difference has the opposite sign | Rejected hypothesis |
| 2 | | T2b | Not passed | Stated limit: only the start bank's own Covered share tells anything |
| 3 | Weekly volume targets | none | No order found (preliminary round) | Stated limit |
| 4 | Scam victims | T4 | Name rule rejected; victim activity measured | Rejected hypothesis and a new finding for R014 |
| 5 | Amounts | T5 | Rejected | Rejected hypothesis; the rest of the amount is a fresh random draw |
| 6 | Currency | T6 | Passed | New rule, added to R018 and R021 |
| 7 | Time | T7 | Passed | New rule, added to R013 |
| 8 | Duration | T8 | Rejected | Rejected hypothesis; R015 holds |
| 9 | Recalls | none | The file records no reason or outcome | Stated limit |

## T6 (gap 6). Another currency is nearly always the currency of a country on the route: passed

| | June | July |
|---|---|---|
| Payments in a currency other than the home currency of the first bank's country | 266,404 (6.58%) | 191,165 (6.60%) |
| Their route passes a bank in a country with that currency | 80.74% | 80.79% |
| The same share when routes are swapped at random (same first-bank country, same number of banks) | 34.66% | 34.66% |
| Difference (pass mark: 10 points or more) | 46.09 points | 46.13 points |

Second step of the card. A route that passes a country with another home currency carries another currency
in 7.23% of June payments and 7.25% of July payments. A route that stays among countries with the first
bank's home currency does so in 1.24% in both months.

Which bank carries the currency (reported after the pass mark was met):

| The payment's currency is the home currency of | June | July |
|---|---|---|
| the last bank's country | 153,536 (57.6%) | 110,324 (57.7%) |
| a bank in the middle of the route only | 61,563 (23.1%) | 44,121 (23.1%) |
| no bank on the route | 51,305 (19.3%) | 36,720 (19.2%) |

When no bank matches, the currency is the euro (23,372 in June) or the US dollar (16,365) in 77% of cases.
When the last bank is in a country with another home currency, the payment is still in the first bank's
currency 92.6% of the time.

## T7 (gap 7). One whole-hour shift for each country, and the same two quiet days: passed

- 102 sender-bank countries qualify. The largest is the United States.
- For 102 of 102 countries, the shift found in May is within one hour of the shifts found in June and in July,
  and the two quietest days after the shift are the same in the three months (pass mark: 90%).
- The lowest match between a shifted country profile and the United States profile is 0.884 (1 is identical).
- Before the shift, 12:00 to 18:00 is not busier than 00:00 to 06:00 in 20 countries. After the shift, in none.
- After the shift, the two quietest days are Saturday and Sunday in every country, as in the United States.
- The shifts run from 5 hours behind the United States to 18 hours ahead.

Added after the result (`t7b_shift_against_time_zones.py`): the shifts were compared with the time zones of
each country in the IANA time zone database (version 2026f, released on 27 October 2026; the copy installed
with the operating system), with the
United States on New York time. The database is used to read the result, not as data.

| Offsets taken on | Countries whose shift equals a time zone of the country |
|---|---|
| 15 January 2023 | 100 of 102 |
| 15 June 2023 | 50 of 102 |

For 61 countries the difference from New York changes with the season. 51 fit January only, 1 fits June only,
9 fit both.

On each country's own clock (its offset of 15 January 2023), Saturday and Sunday are the two quietest days in
all 83 countries whose zones share one whole-hour offset. In the United States and six Gulf countries, 9.88% to
10.54% of payments fall on those two days. The file runs from 30 April to 31 July 2023, yet its hours follow the January offsets: daylight
saving time is not applied. The two countries that do not fit January are Jordan (one hour off) and Kosovo
(no entry in the database's country list).

## T5 (gap 5). A pair of sender and receiver has no amount level of its own: rejected

| On payments to an earlier payee | June | July |
|---|---|---|
| Payments | 626,342 | 611,605 |
| Variation explained by the expected amount and the sender's bank | 34.37% | 34.71% |
| With the pair's own level added | -0.24% | 2.95% |
| With the pair's level shrunk towards zero | 28.21% | 28.69% |
| Correlation between a payment's distance from its expected amount and its pair's earlier level | 0.003 | -0.001 |

The pass mark was a rise of five percentage points. The share explained falls instead. On all payments the
script reproduces R006: 35.18% and 38.33% in July. The part of an amount that the rules do not explain is drawn
again for every payment, also between the same two accounts.

## T8 (gap 8). Durations at slow bank pairs do not bunch: rejected

| | Slow pairs, 16 to 31 May | June | July | Fast pairs, July |
|---|---|---|---|---|
| Payments | 238,587 | 660,705 | 545,367 | 887,857 |
| Durations that are whole minutes, as a multiple of chance | 0.95 | 0.95 | 0.97 | 0.10 |
| Completion in the first minute after a five-minute mark, as a multiple of chance | 1.01 | 1.00 | 1.00 | 1.00 |
| Typical distance from the pair's earlier median duration | 4 seconds | 4 seconds | 4 seconds | 4 seconds |

The pass mark was twice chance. Slow pairs do not process in batches. Half of the payments on a known pair
are within 4 seconds of the pair's earlier median time (0.4% of the median for slow pairs, 18% for fast
pairs), which is what R015 describes: fitted bank times plus a few seconds of chance. May has no earlier month
in the file, so its test uses 16 to 31 May with the days before as history.

## T4 (gap 4). Account replacement scams: the name rule is rejected; victims are active senders

First check of the card. Among 567,583 receiver accounts with two or more payments, the beneficiary text
after the account line is the same every time for 0.44%. R012 had already found that the text changes
(its hypothesis H5); this gives the share. The name key is the same every time for 10.19% of
these accounts (1.75% of their payments). Names and addresses are written again for every payment, so the file
cannot show a payee whose name is kept while the account changes.

| | May | June | July |
|---|---|---|---|
| Account replacement scam payments | 194 | 252 | 203 |
| To an account the sender paid before | 0 | 0 | 0 |
| Name key equal to that of an earlier payee with another account | 0 | 2 (0.79%) | 3 (1.48%) |
| Same match among the senders' ordinary payments to a new account | 15.09% | 17.24% | 17.88% |

The pass mark was 90% or more. The control is counted by payment, so senders with long histories weigh most in
it; it is not a like-for-like rate. The rule is rejected either way.

Victim activity: the number of ordinary payments the victim's account made before the day of the scam payment.

| Scam type, sender type | Scam payments | Victims' median | A random account of that type | The sender of a random payment of that type |
|---|---|---|---|---|
| Account replacement, individual | 141 | 20 | 1 | 23 |
| Account replacement, business | 508 | 134 | 2 | 180 |
| CEO scam, business | 945 | 35 | 2 | 167 |
| Romance scam, individual | 2,476 | 1 | 1 | 24 |

- Account replacement victims are active senders: their medians are close to those of the sender of a random
  payment (20 against 23; 134 against 180) and far from a random account (1; 2). That fits taking an ordinary
  payment and replacing its receiver account, but a median does not show how victims are chosen (card P4).
- CEO scam victims lie between the two reference draws.
- 1,685 of the 2,476 romance scam payments come from accounts with no ordinary payment in the file.

## T2a (gap 2). Bank pairs with a direct link are Covered more often, not less: rejected

| New bank pairs | June | July |
|---|---|---|
| New pairs, of which Covered | 191,551, 4,727 | 95,890, 1,979 |
| Covered share with an earlier two-bank route in the same direction | 3.12% (73,076 pairs) | 2.46% (44,508 pairs) |
| Covered share without one | 2.06% (118,475 pairs) | 1.72% (51,382 pairs) |
| Difference | +1.06 points | +0.74 points |
| Middle 95% of 999 shuffles inside each country pair | -0.04 to +0.22 | +0.03 to +0.36 |

The rule on the card predicted fewer Covered pairs where the two end banks have an earlier two-bank route, read as a sign that they can settle directly.
The file shows more, in both months and in either direction (+0.89 and +0.61 points). The rule is rejected.

R003 had already counted this clue for July: earlier direct traffic flagged 44,508 new pairs and found 1,095
Covered ones (2.46%). T2a adds June, the comparison with the pairs without a direct link, and the shuffle
test.

## T2b (gap 2). One Covered tendency for each bank: not passed

| | June (fitted on 16 to 31 May) | July (fitted on June) |
|---|---|---|
| Card model, tendencies as they are: expected against observed Covered pairs | 4,853 against 4,727 | 2,012 against 1,979 |
| Groups of ten inside the 95% range (pass mark: nine) | 1 | 2 |
| Same model on the logit scale (added, not on the card): expected against observed | 4,690 against 4,727 | 1,931 against 1,979 |
| Groups of ten inside the 95% range | 5 | 9 |
| Covered pairs among the 1% with the highest predicted chance (logit scale) | 483 of 1,916 | 222 of 959 |

What the fit shows:

- The start bank's tendency carries the signal (fitted weight 0.89 and 0.95 on the logit scale). The end
  bank's tendency adds nothing once the start bank is known (-0.03 and 0.00).
- In July, new pairs of a start bank with an earlier Covered share below 2% are Covered 0.77% of the time;
  with a share of 15% or more, 16.79%.
- Covered pairs are the busier pairs. Before June, 2.73% of pairs used once are Covered, and 20.85% of pairs
  used 30 times or more. Busy pairs are seen early, so new pairs are Covered less often than the same bank's
  earlier pairs (2.06% against 3.72% in July).

Beyond the start bank's own share, nothing tested tells which new pairs are Covered.

## T1 (gap 1). The receiver at the beneficiary's bank: none of the three mechanisms passes

A: every earlier receiver of the bank equally likely. B: in proportion to earlier payments received.
D: with a fitted probability one of the sender's own earlier payees at that bank, otherwise B.

| July, 2,847,043 payments | File | A | B | D |
|---|---|---|---|---|
| S1: to a payee the sender paid before | 21.26% | 0.89% | 11.03% | 19.62% |
| S2: to an account not seen before at that bank | 22.64% | 27.26% | 27.26% | 24.59% |
| S3: to the bank's busiest earlier receiver | 17.00% | 0.17% | 12.45% | 12.86% |
| S4: to the bank's ten busiest earlier receivers | 41.72% | 1.46% | 31.01% | 32.11% |
| S5: sender country against receiver country, distance in points | | 21.42 | 12.21 | 11.03 |

| June, 3,909,161 payments | File | A | B | D |
|---|---|---|---|---|
| S1 | 15.90% | 0.92% | 8.01% | 14.59% |
| S2 | 27.07% | 32.12% | 32.12% | 29.79% |
| S3 | 16.91% | 0.32% | 11.86% | 12.20% |
| S4 | 41.43% | 2.52% | 29.52% | 30.46% |
| S5 | | 19.32 | 12.07 | 11.19 |

Pass mark: S1, S3 and S4 within one point and S5 below one point. No mechanism meets it. Using the test
month's own share of new accounts instead of the month before does not change the verdict (B in July: S3
13.05%, S4 32.67%).

Four facts the test measures:

1. **An even draw is ruled out.** The busiest receiver of a bank gets 17.0% of the bank's payments; an even
   draw gives 0.2%.
2. **A bank's busy accounts keep their share.** For the 17,212 accounts with 20 or more payments before June,
   the share of their bank's payments in June is 0.97 times the earlier share (correlation 0.988). New
   accounts do not take payments away from them, which is why B, which scales every earlier receiver down by
   the share of new accounts, comes out too low on S3 and S4.
3. **Senders return to their own payees more often than a bank's popularity gives.** 21.26% against 11.57%
   in July. The fitted probability of D rises with the length of the history (0.156 from late May, 0.179
   from June, 0.205 from July), so a single fixed probability is not the rule.
4. **The sender's country matters beyond the bank.** On payments whose address shows a country other than
   the bank's, drawing the receiver's country from the beneficiary bank alone leaves a distance of 14.13
   points in July (chance alone: 2.00; no link at all: 18.00). Before June, senders in the United States pay
   receivers in Brazil twice as often as all senders do, and senders in Switzerland pay receivers in Ukraine
   and senders in the United Kingdom pay receivers in Japan 3.2 times as often (`t1b_country_links.json`).

S5 in the two tables uses the receiver country of the calibration database. That field holds the bank's
country when the address shows no country (18.3% of payments, see T9), so fact 4 is measured without those
payments.

How the receiver account is drawn stays a stated limit.

## Version 10 against the facts measured above

`generated_checks.py` runs the same queries on the payment file and on the three files of the final version
10 model (`model_sha256` beginning `76d23791`; results in `generated_checks_v10.json`).

| July | File | Version 10 (three runs) |
|---|---|---|
| Other-currency payments whose route passes a bank of that currency's country (T6) | 80.79% | 80.45% to 80.48% |
| Other-currency payments in the currency of the last bank's country (T6) | 57.71% | 57.25% to 57.48% |
| Countries with the same hour shift as in the file (T7) | | 105 of 105 |
| Typical distance from a pair's earlier median duration (T8) | 4 seconds | 4 seconds |
| To a payee the sender paid before (S1) | 21.26% | 20.91% to 20.95% |
| To an account not seen before at that bank (S2) | 22.64% | 22.54% to 22.58% |
| To the bank's busiest earlier receiver (S3) | 17.00% | 10.13% to 10.16% |
| To the bank's ten busiest earlier receivers (S4) | 41.73% | 30.49% to 30.55% |
| New bank pairs on routes of three or more banks | 95,890 | 40,995 to 41,489 |
| Covered share of those new pairs | 2.06% | 2.34% to 2.45% |
| Median earlier payments of account replacement scam victims | 96 | 111 to 128 |
| Median earlier payments of CEO scam victims | 31 | 128 to 158 |

Version 10 already reproduces the two rules that passed (T6, T7) and the duration fact of T8. It misses three
things: the share of a bank's payments that goes to its busiest receivers (see V11 and T9 below), the number
of new bank pairs in July, and how active CEO scam victims are.

## How much of the 44 comparisons is chance

Each of the 44 comparisons measures the distance between the payment file and a generated file. Two files drawn
from the very same rules would also differ. `comparison_noise_floor.py` draws two random samples of the
compared sizes from the file's own shares, 20 times, for every comparison.

| July comparison | Version 10 (largest of three runs) | Chance alone (typical, largest of 20) | The file's June against its July |
|---|---|---|---|
| Sender country against receiver country | 2.99 | 2.58, 2.63 | 2.53 |
| Sender country against receiver-bank country | 2.66 | 2.30, 2.34 | 2.26 |
| Sender country against currency | 1.24 | 0.76, 0.80 | 0.87 |
| Hour of the day | 0.54 | 0.16, 0.19 | 0.43 |
| Amount curve | 0.55 | 0.07, 0.11 | |

- 15 of the 44 comparisons are within chance. For the whole file, the two country comparisons are below it
  (1.16 against 1.28; 1.23 against 1.44).
- The two comparisons reported as the largest gaps of version 10 are 1.2 times chance. Their excess over
  chance is about 0.4 points each.
- The comparisons furthest above chance are small in points: the amount curve (0.55 against 0.07 in July), the
  duration bands (0.23 against 0.05) and the hour of the day (0.54 against 0.16).
- Chance distances are drawn from the shares seen in the file, so the true chance distance is a little larger.

The target set earlier for version 11, both country comparisons below one point, cannot be met by any
generator: chance alone gives 2.58 and 2.30 points.

## V11. Drawing the receiver's country for the bank itself: rejected

The card was added before any version 11 file was generated. The change gives 41,439 pairs of sender country
and bank their own shares of receiver countries; these pairs hold 6,235,545 of the 7,095,842 payments before
July. Three files of 10,000,000 payments were generated and checked (`v11_report.json`).

| July | File | Version 10 | Version 11 | Pass mark |
|---|---|---|---|---|
| S3: to the bank's busiest earlier receiver | 17.00% | 10.13% to 10.16% | 10.69% to 10.72% | 13.6% or more |
| S4: to the bank's ten busiest earlier receivers | 41.73% | 30.49% to 30.55% | 31.30% to 31.37% | 36.1% or more |
| S1: to a payee the sender paid before | 21.26% | 20.91% to 20.95% | 21.42% to 21.46% | within one point |
| S2: to an account not seen before at that bank | 22.64% | 22.54% to 22.58% | 22.09% to 22.13% | within one point |

- Part 1: the 26 structural checks pass in the three runs.
- Part 2: not met. S3 and S4 move by 0.6 and 0.8 points; they needed 3.4 and 5.6.
- Part 3: met. Four of the 44 comparisons change, all on the receiver's country; the largest rise is 0.135
  points. The other 40 are identical.

The change is rejected and version 10 stays the reference. The code is kept in
[`scripts/final_round_20261128/v11_rejected/`](../scripts/final_round_20261128/v11_rejected/); the generator
files in the repository root are unchanged.

## T9. Why version 10 spreads a bank's payments over too many receivers

Run after V11 failed, on the organisers' CSV (`t9_address_country.json`, `receiver_concentration.json`).

What the file shows:

- 18.28% of receiver addresses and 18.50% of sender addresses show no country.
- A sender's address that shows a country always shows the country of the sender's bank (212,800 accounts
  with two or more payments that show a country, no exception). R009 already states this.
- A receiver account has one home country. Of 479,239 receiver accounts with two or more payments that show
  a country, 470,433 show one country other than their bank's, 8,806 show only their bank's, and none shows
  two countries. R012 already states this, with the same 479,239 accounts.
- The receiver's country equals the country of the receiver's bank in 0.99% of the addresses that show a
  country (0.19% when the account is written as an IBAN, 1.66% otherwise).

What this means for the generator:

- The calibration database fills an address without a country with the bank's country. Its receiver country
  therefore equals the bank's country in 19.09% of payments; 18.28 points of that are addresses without a
  country.
- Version 10 was fitted on that field. It draws 19.06% of payments as receivers who live in their bank's
  country and gives them accounts of their own. In the file those payments go to the same accounts as the
  others: 35,457 of the 35,700 accounts with 20 or more payments before July show more than one country in
  that field, against none of 53,001 in version 10.

| Before July | File | Version 10 | Version 11 |
|---|---|---|---|
| Share of a bank's payments that goes to its busiest receiver | 17.09% | 10.28% | 10.82% |
| The same, among payments with a country other than the bank's | 17.28% | 12.61% | 13.29% |
| The same, among payments with the bank's country | 16.94% | 11.93% | 11.97% |
| Share of all payments that goes to receivers with 1,000 or more payments | 16.4% | 8.0% | 8.4% |
| Share that goes to receivers with 10 to 99 payments | 20.8% | 36.0% | 35.4% |

The split into two kinds of account explains part of the miss (10.28% against about 12.6% within one kind).
The rest, 12.61% against 17.28%, is not explained yet. A repair needs addresses without a country in the
generator and the same reading of the receiver's country on both files. It is not built.

## What changes in the rules

| Rule | Change |
|---|---|
| R013 (time) | Each country's week is the United States week moved by a whole number of hours, the same in May, June and July. The hours match each country's January time zone; daylight saving time is not applied. After the shift, Saturday and Sunday are the two quietest days in every country. |
| R018, R021 (currency) | A payment in another currency is nearly always in the currency of a country on its route: 80.8% against 34.7% by chance. 57.7% take the currency of the last bank's country. |
| R014 (anomalies) | Account replacement scams always go to an account the sender never paid, and fall on senders in proportion to their ordinary payments (P4: the whole distribution matches for both customer types). Most romance scam payments come from accounts with no ordinary payment. |
| R003 (Covered or Indirect) | For a new bank pair, only the start bank's own Covered share tells anything. A direct link between the two banks raises the chance (R003 had counted it for July; T2a adds June and the shuffle test). |
| R006 (amounts) | No amount level for a pair of sender and receiver; the unexplained part is drawn again for every payment. |
| R015 (duration) | No batches at slow pairs. Half of the payments on a known pair are within 4 seconds of its earlier median time, as R015 describes. |
| R012 (account profiles) | Adds two numbers to R012: 0.44% of repeated receiver accounts keep one text; 18.3% of receiver addresses and 18.5% of sender addresses show no country. The calibration database fills those with the bank's country (see T9). |

Two findings differ from reality. Sources checked on 28 November 2026:

- **No daylight saving time.** In the United States, clocks move one hour forward from the second Sunday of
  March to the first Sunday of November (NIST, https://www.nist.gov/pml/div688/dst.cfm). In the file, the
  hour shifts between countries keep their winter values from May to July.
- **The same weekend everywhere.** On each country's own January clock, Saturday and Sunday are the two
  quietest days in all 83 countries whose zones share one whole-hour offset (`t7b_shift_against_time_zones.json`).
  Saudi Arabia moved its official weekend to Friday and Saturday in 2013, for its ministries, its central bank
  and all financial institutions (Crowell & Moring,
  https://www.crowell.com/en/insights/client-alerts/saudi-arabia-changes-weekend-to-friday-saturday-from-29-june-2013).
  In December 2021 the United Arab Emirates became the only Gulf country without a Friday and Saturday weekend
  (Al Jazeera,
  https://www.aljazeera.com/amp/economy/2021/12/7/uae-announces-changes-to-workweek-for-employees-of-govt-sector).
  In the file, Saudi Arabia, Qatar, Bahrain, Kuwait and Oman have their quietest local days on Saturday and
  Sunday. The sources date from 2013 and 2021; none checked here covers 2023 itself.

References:

- Al Jazeera. (2021, December 7). *UAE announces 4.5-day workweek, Saturday-Sunday weekend*.
  https://www.aljazeera.com/amp/economy/2021/12/7/uae-announces-changes-to-workweek-for-employees-of-govt-sector
- Crowell & Moring. (2013, June 24). *Saudi Arabia changes weekend to Friday/Saturday from 29 June 2013*
  [Client alert]. https://www.crowell.com/en/insights/client-alerts/saudi-arabia-changes-weekend-to-friday-saturday-from-29-june-2013
- Internet Assigned Numbers Authority. (2026, October 27). *Time zone database* (Version 2026f) [Data set].
  https://www.iana.org/time-zones
- National Institute of Standards and Technology. (n.d.). *Daylight saving time (DST)*.
  https://www.nist.gov/pml/div688/dst.cfm

## Where the runs differ from the cards

- **T1.** The share of new accounts was measured for each bank in the month before (the card) and, as a
  second reading, in the test month itself. "Not seen before" means no earlier payment received at that bank.
  S1 is 21.26% here and 21.49% in the 19 November follow-up, which counted payees across banks.
- **T2b.** The card's model takes the two tendencies as they are. The logit-scale version was added after the
  first run and is labelled.
- **T4.** The beneficiary text comes from the organisers' CSV; the control is counted by payment.
- **T6.** The table of which bank carries the currency was added after the pass mark was met.
- **S4.** 41.72% in T1 and 41.73% in `generated_checks.py`: receivers with equal counts at a bank are ordered
  differently in the two scripts.
- **T7.** The comparison with time zones, and the quietest days on each country's own clock, were added after
  the result.
- **T8.** May is tested on 16 to 31 May.
- **T9.** The first run compared 64-bit hashes of the account strings and reported 27 receiver accounts with
  two countries. They were hash collisions: with the exact strings there are none, as R012 found. The script
  now compares the exact strings.
- **T9.** No card: it was run after V11 failed, to find the cause. A first reading suggested that an address
  shows the bank's country in 19% of payments. The CSV showed that this came from the database's fill-in for
  addresses without a country, so it is not reported as a rule.
- `t1b_country_links.py`, `generated_checks.py`, `comparison_noise_floor.py` and `receiver_concentration.py`
  have no card: they describe and compare, and set no pass mark.

# Queue tests (run 28 November 2026, 11:39 pm, after the cards were committed in f7da3c8)

## H1. Bank holidays: the file has none (rejected)

Ratio of a test day's payments to the same local weekday one and two weeks before and after
(`h1_bank_holidays.json`). The control is every other country on the same local dates.

| Country and day | Test day | Ratio | Control |
|---|---|---|---|
| Saudi Arabia, Eid al-Adha | Sunday 25 June | 1.632 | 1.564 |
| | Monday 26 June | 1.182 | 1.222 |
| | Tuesday 27 June | 1.195 | 1.206 |
| | Wednesday 28 June | 1.136 | 1.206 |
| | Thursday 29 June | 1.208 | 1.201 |
| United States | Memorial Day, 29 May | 1.151 | 1.151 |
| | Juneteenth, 19 June | 1.569 | 1.573 |
| | Independence Day, 4 July | 0.561 | 0.570 |

The pass mark was a ratio below 0.5 with the control between 0.8 and 1.2. Every test day moves with the control:
country volumes follow the whole file's weekly totals (R022), and no country has a bank holiday. This is a
difference from reality: the Saudi Central Bank closed for Eid al-Adha from 23 June to 1 July 2023, and the
three days are United States federal holidays.

**After the Codex audit (29 November).** The result holds for the eight dates tested only: on them there is no
holiday drop beyond other countries. On 4 July both the United States (0.561) and the other countries (0.570) fall,
and all five Saudi controls lie outside the 0.8 to 1.2 band of the pass mark (1.201 to 1.564), so the card's control
condition is not met on those days either. Slides and dashboards now say "on the eight holiday dates tested" instead
of "the volume ignores bank holidays". The Saudi rule cited for the working week covers banks' remittance centres.

## P1. The more banks on the route, the more payments in another currency (passed)

Payments whose route passes a bank of another currency zone (`p1_currency_choice.json`).

| Share in another currency | June | July |
|---|---|---|
| All | 7.23% of 3,606,606 | 7.25% of 2,581,403 |
| Two banks | 6.01% | 6.02% |
| Three banks | 8.13% | 8.15% |
| Four banks | 9.87% | 9.92% |
| Five banks or more | 11.89% | 11.86% |
| Sender business, individual | 7.26%, 7.15% | 7.28%, 7.15% |
| Receiver business, individual | 7.35%, 7.19% | 7.41%, 7.19% |
| Last bank in another zone than the first, same zone | 7.35%, 5.20% | 7.37%, 5.27% |
| Hours 00 to 06 and 12 to 18 UTC | 8.03%, 6.98% | 8.03%, 7.00% |

Two features pass the card: the number of banks (5.8 points from two banks to five or more, in both months) and
the first bank's country (2.7% for Germany to 9.7% for China in July), which R021 already states as each country's
habit. Customer types, the hour and the last bank's zone differ by 2.1 points or less. A route with more banks may
pass more currency zones; the test does not separate the two. Which payment inside a group gets another currency
is still not known.

## P2. Information known before a new pair's first payment ranks it better, but not at the top (not passed)

New pairs on routes with three banks or more; fitted on June, scored on July (`p2_covered_prior_info.json`).

| July | Start bank's share alone | All inputs known before the first payment |
|---|---|---|
| Area under the ROC curve | 0.780 | 0.830 |
| Covered among the top 1,979 pairs | 415 (20.97%) | 452 (22.84%) |

The area under the curve rises by 0.050 (pass mark 0.02), but the top group gains 1.87 points (pass mark 5), so
the card is not passed. In the fitted model, pairs whose banks had fewer earlier routes, and pairs with an earlier
two-bank route between the same banks, are Covered more often. No exact rule for new pairs; stated limit.

## P4. Account replacement victims are drawn in proportion to their payments (passed); CEO victims are not

Kolmogorov-Smirnov distance between the victims' activity and each draw (`p4_victim_choice.json`).

| Victims | Scam payments | A: in proportion to payments | B: every account equally | C: square root of payments | D: as A, active accounts | 5% critical value |
|---|---|---|---|---|---|---|
| Account replacement, individual | 136 | **0.050** | 0.583 | 0.375 | 0.110 | 0.117 |
| Account replacement, business | 503 | **0.057** | 0.696 | 0.379 | 0.067 | 0.061 |
| CEO scam, business | 916 | 0.259 | 0.500 | 0.147 | 0.277 | 0.045 |

For account replacement scams, draw A is within the critical value for both customer types and closer than every
other draw: the victim is the sender of a randomly chosen ordinary payment. This now tests the whole distribution,
not the median (Codex review, 28 November). For CEO scams no draw passes; the victims lie between B and A, closest
to C. How CEO victims are chosen stays unknown.

**With every labelled payment (after the Codex audit, 29 November; not on the card).** The victim table keeps only
senders with an ordinary payment somewhere in the file: 136 of 141 and 503 of 508 account replacement payments, and
916 of 945 CEO scam payments. Counting the others as zero earlier payments (`p4_victim_choice_all_victims.json`; the
published file reproduces unchanged):

| Victims | Scam payments | A: in proportion to payments | Closest draw | 5% critical value | Result |
|---|---|---|---|---|---|
| Account replacement, individual | 141 | 0.064 | A | 0.115 | passes |
| Account replacement, business | 508 | 0.062 | A | 0.060 | fails narrowly |
| CEO scam, business | 945 | 0.271 | C, 0.127 | 0.044 | fails |

The business result depends on including these ten victims, so it is reported as: among victims with an ordinary
payment in the file, activity resembles a draw in proportion to ordinary payments. The draw weights use ordinary
payments over the whole file, later dates included, so the comparison looks back over the file.

## P5 (also P3). Generator receiver repair: not passed (run 29 November 2026, 12:44 am)

The card was committed in `f7da3c8` before any file was generated. The change (code and patch in
[`scripts/final_round_20261128/p5_receiver_repair/`](../scripts/final_round_20261128/p5_receiver_repair/)), on the
final version 10 model (`model_sha256` beginning `76d23791`):

1. The receiver's country is drawn from the file's addresses that show a country, before July: 5,798,498 unlabelled
   payments, 0.99% of them showing the bank's country.
2. The receiver account is then chosen as in version 10.
3. The address then leaves the country out for 18.28% of payments (the file's share before July). The choice is made
   once for each pair of sender and receiver, because the file keeps it for the pair (T9). The details then hold
   the account and the name, as most of the file's addresses without a country do.

The validator now reads the receiver's country on a generated file as the calibration database reads it on the
payment file (the address's country, else its city's country, else the bank's country), and counts an account as
showing two countries only when two countries are written. On a version 10 file both changes leave all 44
comparisons and the 26 checks exactly as they were (largest change 0.0 points).
Results: [`p5_report.json`](../outputs/final_round_20261128/p5_report.json),
[`generated_checks_p5.json`](../outputs/final_round_20261128/generated_checks_p5.json),
[`receiver_concentration.json`](../outputs/final_round_20261128/receiver_concentration.json).

| July | File | Version 10 (three runs) | Repair (three runs) |
|---|---|---|---|
| S3: to the bank's busiest earlier receiver | 17.00% | 10.13% to 10.16% | 12.36% to 12.37% |
| S4: to the bank's ten busiest earlier receivers | 41.73% | 30.49% to 30.55% | 34.70% to 34.75% |
| S1: to a payee the sender paid before | 21.26% | 20.91% to 20.95% | 22.21% to 22.28% |
| S2: to an account not seen before at that bank | 22.64% | 22.54% to 22.58% | 22.71% to 22.75% |

| Before July, seed 2026 | File | Version 10 | Repair |
|---|---|---|---|
| Payments read as going to a receiver in the bank's country | 19.09% | 19.06% | 19.07% |
| Share of a bank's payments to its busiest receiver | 17.09% | 10.28% | 12.48% |
| Share of payments to receivers with 1,000 or more payments | 16.4% | 8.0% | 11.1% |
| Share of payments to receivers with 10 to 99 payments | 20.8% | 36.0% | 30.2% |

Pass mark:

- Part 1, all 26 structural checks pass: met in the three runs.
- Part 2, no comparison worse than version 10 by more than 0.2 points: not met. Four comparisons change, all on the
  receiver's country; the largest rises are 0.414, 0.398 and 0.454 points
  (whole file, sender country against receiver country). The other 40 are identical. 39 of 44 stay below one point.
- Part 3, S3 rises by at least 1 point on every seed: met, by 2.21 points or more.
- The receiver gap is not closed: S3 stays 4.6 points below the file (closed would be within 3.4).

The change is not adopted and version 10 stays the reference; the generator files in the repository root are
unchanged. What the run shows: addresses without a country explain about a third of the busiest-receiver gap
(S3 moves 2.2 of 6.8 points, S4 4.2 of 11.2). S1 moves from 0.3 points below the file to about 1 point above it (0.95 to 1.02).
The rest of the receiver concentration is not explained, and how the receiver account is drawn stays a stated limit.


## P5b. Generator receiver repair, second version: not passed (run 29 November 2026, 11:15 am)

The card was committed in `74b8d80` before any file was generated. Before the card, two possible causes of P5's
worse receiver-country comparisons were checked. The share of addresses without a country barely depends on the
countries (by receiver-bank country, 17.2% to 18.9% from the 10th to the 90th percentile), so it is not the cause.
The change tested here draws the receiver's country as the home country of the receiving account (its most common
country in the calibration database, as the version 10 roster keys accounts): 6.49%
of unlabelled payments before July go to an account whose home country is its bank's country. For payments to
other accounts, the address of the pair leaves the country out with the probability that gives the file's share
of payments read as going to the bank's country (19.09% overall), for each pair of bank
countries (13.48% overall). Code and patch:
[`scripts/final_round_20261128/p5b_receiver_repair/`](../scripts/final_round_20261128/p5b_receiver_repair/); results:
[`p5b_report.json`](../outputs/final_round_20261128/p5b_report.json), [`generated_checks_p5b.json`](../outputs/final_round_20261128/generated_checks_p5b.json).

| July | File | Version 10 | P5 | P5b |
|---|---|---|---|---|
| S3: to the bank's busiest earlier receiver | 17.00% | 10.13% to 10.16% | 12.36% to 12.37% | 12.22% to 12.27% |
| S4: to the bank's ten busiest earlier receivers | 41.73% | 30.49% to 30.55% | 34.70% to 34.75% | 34.40% to 34.42% |
| S1: to a payee the sender paid before | 21.26% | 20.91% to 20.95% | 22.21% to 22.28% | 22.05% to 22.09% |

Pass mark (as P5): all 26 structural checks pass in the three runs (met); S3 rises by 2.06 points or more
(met); but the same four receiver-country comparisons get worse, by up to 1.029, 0.982 and 1.086 points
(not met; P5 reached 0.45). Not adopted; version 10 stays the reference.

What the two runs show together: choosing the account without regard to its address raises the busiest receiver's
share by about 2 points either way. Reading the country of each payment from its address (as in the file) and the
country of each account (as the roster keys it) give different country shares for the same payments, and neither
repair keeps the receiver-country comparisons within 0.2 points of version 10. Tying the address of each payment to
its account's country is the open part.

## Codex audit of a0171ca (29 November 2026)

Full audit: [`final_round_audit_20261129.md`](final_round_audit_20261129.md). Each point was checked against the files
before it was applied.

| Point | Check | Applied |
|---|---|---|
| P4 leaves out victims with no ordinary payment | Confirmed: inner join; 10 of 649 account replacement payments | All-victims result added (P4 section above); slides, dashboard page 10, R014 and the map say "with an ordinary payment" |
| Holiday sentence goes beyond eight dates | Confirmed (`h1_bank_holidays.json`) | "On the eight holiday dates tested, no country dips more than the others" |
| Saudi working-week source covers remittance centres | Confirmed on the rulebook page (https://www.rulebook.sama.gov.sa/en/node/1835, read 29 November) | Time slide names banks' remittance centres |
| 2.99 and 2.66 gaps read as model error | The simulation draws payments independently | "0.41 and 0.36 above the simulated average"; not a measure of model error |
| Dashboard PDF never names the file as fictitious | Confirmed: no mention in the 11 pages | Page 1 names the file and its dates once |
| Party details 100% drops its scope | Confirmed | "of the 6,084,595 sender texts with one identified country" |
| Impact read as prevention | USD 211.5 million is flagged value; 1,907 of 2,622 flags are not scams | "The flags cover"; workload names the 1,907; step 2 reviews instead of holds |
| False passes as 0 in the Tableau audit; 0.2 gate after rounding | Confirmed | Shared check in `common.py`, unit test `tests/test_structural_check_reading.py`; both repair reports reproduce unchanged |
| Tableau audit shows P5 as scheduled | Confirmed | P5, P5b and the receiver-history test rebuilt from their reports |
| Slide README says 19 slides | Confirmed | Updated |
| Notebook pointers R003, R013, R014, R018 | The queue tests were not in the notebooks | A dated section in each |

