# Business-rule map

How version 10 of the generator builds a payment from the 21 recovered rules, what the final-round tests changed, and where each rule is shown in the final-round dashboards, the 20-slide deck and the 15-slide deck.

Snapshot: [449074c](https://github.com/Jinyang326/umdatathon2026/commit/449074c0981084766e9d9c79ac52a5260d708728), 29 November 2026. Built from the rule notebooks, aggregate outputs, the final-round test outputs, the generator code, the dashboard PDF and the slide decks at that commit. The map as submitted on 19 November 2026 is at [cbaeda1](https://github.com/Jinyang326/umdatathon2026/blob/cbaeda1b68e57d1a2221f0d27b0e51e3d15d72c1/BUSINESS_RULE_MAP.md); [FINAL_ROUND_CHANGES.md](business_rule_map/FINAL_ROUND_CHANGES.md) sets each changed statement beside the submitted one (fingerprints in [`source_manifest.json`](business_rule_map/source_manifest.json)). No payment data is read.

[Interactive map](business_rule_map/index.html) · [Picture (PNG)](business_rule_map/business_rule_map.png) · [SVG](business_rule_map/business_rule_map.svg) · [PDF](business_rule_map/output/pdf/business_rule_map.pdf) · [Rule register (JSON)](business_rule_map/rules.json)

## How a payment is built

Every payment passes the 13 steps below in this order, as written in `PaymentGenerator.chunk` of [`synthetic_generator.py`](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/synthetic_generator.py) and the modules it calls. **Fitted** parts are estimated from the 7,100,721 payments before July; **random** parts are NumPy draws for each payment; **exact** parts follow from earlier steps; **Faker** supplies placeholder names and addresses, nothing fitted from the file.

```mermaid
flowchart TB
  subgraph A["Steps 1 to 3: route and customers"]
    direction LR
    S1["1 · Route<br/>Routing<br/>earlier routes"]
    S2["2 · Customer banks<br/>Institutions<br/>R017"]
    S3["3 · Customer types<br/>Parties<br/>R012"]
    S1 --> S2 --> S3
  end
  subgraph B["Steps 4 to 8: the payment"]
    direction LR
    S4["4 · Currency<br/>Currency<br/>R018"]
    S5["5 · Day and hour<br/>Time<br/>R013, R022"]
    S6["6 · Accounts<br/>Parties<br/>R012"]
    S7["7 · Amount<br/>Amounts<br/>R001, R005, R006, R007, R008"]
    S8["8 · Duration<br/>Duration<br/>R002, R015"]
    S4 --> S5 --> S6 --> S7 --> S8
  end
  subgraph C["Steps 9 to 13: anomalies, receivers and text"]
    direction LR
    S9["9 · Hidden route parts<br/>Routing<br/>R011"]
    S10["10 · Anomalies<br/>Scams · Payment errors<br/>R014, R016, R019, R020"]
    S11["11 · Receivers<br/>Parties<br/>not recovered"]
    S12["12 · Route fields<br/>Routing · Currency<br/>R003, R004, R011"]
    S13["13 · Party details<br/>Party details<br/>R009, R010"]
    S9 --> S10 --> S11 --> S12 --> S13
    F(["Faker: names, companies,<br/>addresses, cities"]) -.-> S13
  end
  A --> B
  B --> C
  classDef open stroke-dasharray: 5 5
  class S11 open
```

| Step | Feature group | Rules | Fitted from payments before July | Random for each payment | Uses |
| --- | --- | --- | --- | --- | --- |
| 1. Route | Routing | – | first and last bank pairs with their route length; next-bank steps; three-bank routes | which pair, and the banks in the middle | – |
| 2. Customer banks | Institutions | [R017](#rule-r017) | the customer's bank is left off the route about 1 time in 20, at each end | which payments, and the bank used instead | 1: the first and last bank of the route |
| 3. Customer types | Parties | [R012](#rule-r012) | how often the customer is a business, at each customer bank | individual or business, for each side | 2: the customer banks |
| 4. Currency | Currency | [R018](#rule-r018) | home currency of the first bank's country; currency along the route and on two-bank routes | another currency for about 6.6% of payments | 1: the first bank's country and the rest of the route |
| 5. Day and hour | Time | [R013](#rule-r013), [R022](#rule-r022) | 13 weekly totals near multiples of 50,000; busy hours of each sender-bank country, by weekday | the day, the hour and the second | 2: the sender bank's country |
| 6. Accounts | Parties | [R012](#rule-r012) | how often accounts repeat and how many are new | which account; it keeps one type and one country | 2: the customer banks; 3: the customer types |
| 7. Amount | Amounts | [R001](#rule-r001), [R005](#rule-r005), [R006](#rule-r006), [R007](#rule-r007), [R008](#rule-r008) | sender-country level, × 7.4 per business side, a sender-bank effect, a rate per currency and day, shares of round amounts | a bell curve on a log scale; July rates from earlier seven-day blocks | 2: the sender bank and its country; 3: the customer types; 4: the currency; 5: the day, which picks that day's rate |
| 8. Duration | Duration | [R002](#rule-r002), [R015](#rule-r015) | each bank's own time; fixed delays of some bank pairs | small noise | 1: the banks on the route |
| 9. Hidden route parts | Routing | [R011](#rule-r011) | a 5% chance of a hidden part at each place | which places | 1: the route length |
| 10. Anomalies | Scams, Payment errors | [R014](#rule-r014), [R016](#rule-r016), [R019](#rule-r019), [R020](#rule-r020) | label rates; group sizes and gaps; romance first amount and 1.5 times growth; decimal shifts; one pool of scam receivers; senders who paid before | which payments are hit | 1: duplicates copy the route; 3: romance senders are individuals, CEO scam senders businesses; 5: the time of the first payment of a group; 6: the accounts; 7: the amount; 8: the duration |
| 11. Receivers | Parties | not recovered | the receiver's country, given the two bank countries; how often a sender pays an earlier payee | the payee: who pays whom is not recovered | 2: the receiver bank's country; 6: the sender's earlier payees |
| 12. Route fields | Routing, Currency | [R003](#rule-r003), [R004](#rule-r004), [R011](#rule-r011) | Exact: payment type from the first and last bank; conversions = currency-zone changes; flag and bank count from the hidden parts | Covered or Indirect for bank pairs not seen before July | 1: the route: its banks and their currency zones; 9: the hidden parts |
| 13. Party details | Party details | [R009](#rule-r009), [R010](#rule-r010) | 626 masked account formats; structured layouts break after 33 characters; city layouts | Faker: names, companies, street addresses and cities: four seeded lists of 4,096 | 2: the bank country; 3: a person or a company name; 6: the account; 11: the receiver's country |

For payments without a label, steps 4, 7 and 8 are refined again after step 10 (versions 6 and 7), so the payments of a duplicate or romance group keep the fields they copied.

Slide 15 of the 20-slide deck (slide 11 of the 15-slide deck) lists the same rules from Parties to Anomalies: each account's type and country are fixed once for all its payments, so the deck starts with Parties, while the code draws the route first and the account afterwards.

Faker: a seeded `Faker('en_US')` (version 40.54.0) fills four lists of 4,096 names, companies, street addresses and cities. Account numbers come from the 626 masked formats fitted on the file (R009), not from Faker.

## The 21 rules

| Rule | In plain words | Feature group | Dashboard page | Slide (20-slide deck) | Generator step | How version 10 uses it |
| --- | --- | --- | --- | --- | --- | --- |
| [R001](#rule-r001) | Payments between two businesses are the largest, payments between two individuals the smallest. | Amounts | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=6) | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=10) | 7 | Fitted: the business factor of R005 produces this order. |
| [R002](#rule-r002) | With more banks on the route, the typical duration is usually longer (a direction, with exceptions). | Duration | [9](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=9) | [12](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=12) | 8 | Follows from step 8: a longer route adds more bank times. |
| [R003](#rule-r003) | With three or more banks, the first and the last bank together decide whether a payment is Covered or Indirect. | Routing | [3](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=3) | [7](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=7) | 12 | Exact lookup of the bank pairs seen before July; a share for new pairs. |
| [R004](#rule-r004) | The number of conversions is the number of times the route crosses from one currency zone into another. | Currency | [5](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=5) | [9](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=9) | 12 | Exact: counted from the generated route. |
| [R005](#rule-r005) | Each sender country has its own typical amount; a business sender or receiver multiplies it by about 7.4. | Amounts | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=6) | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=10) | 7 | Fitted before July: country levels and the business factor. |
| [R006](#rule-r006) | Around the expected amount, the real amounts are scattered in one bell curve on a logarithmic scale. | Amounts | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=6) | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=10) | 7 | Fitted: sender-bank effect and the width of the bell curve; the draw is random. |
| [R007](#rule-r007) | Amounts are chosen in the currency of the payment and converted with one rate per currency and day. | Amounts | [7](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=7) | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=10) | 5, 7 | Fitted: the rate of each currency and day before July; July rates are drawn from earlier seven-day blocks. |
| [R008](#rule-r008) | In the currency of the payment, many amounts have no cents or are round amounts. | Amounts | [7](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=7) | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=10) | 7 | Fitted: the shares of whole and round amounts. |
| [R009](#rule-r009) | The token fields state the account pattern, the IBAN length and the city length; sender details name the sending bank's country. | Party details | [2](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=2) | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=6) | 13 | Fitted: 626 masked account formats; the sender's country is the sending bank's country. |
| [R010](#rule-r010) | Structured names and addresses fit one cut after 33 characters; a limit of 35 characters per line does not hold. | Party details | [2](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=2) | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=6) | 13 | Structured layouts break after 33 characters; other layouts after 35, a placeholder choice. |
| [R011](#rule-r011) | The mark ... in a route is not a bank; the continuity flag is N exactly when a route has a mark. | Routing | [3](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=3) | [7](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=7) | 9, 12 | Fitted: a 5% chance of a hidden part at each place; the bank count and the flag follow exactly. |
| [R012](#rule-r012) | An account keeps its customer type and its country when it appears again in the same role. | Parties | [1](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=1) | [5](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=5) | 3, 6 | Exact by construction: the account key carries its type and country. |
| [R013](#rule-r013) | Weekdays are busier than weekends, and each sender country has its own busy hours. | Time | [8](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=8) | [11](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=11) | 5 | Fitted: busy hours of each sender-bank country, by weekday. |
| [R014](#rule-r014) | Romance scams are sent by individuals and CEO scams by businesses; typing mistakes have the largest amounts. | Scams, Payment errors | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=10), [11](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=11) | [13](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=13), [14](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=14) | 10 | Exact: romance senders are individuals, CEO scam senders are businesses. |
| [R015](#rule-r015) | A fitted time for each bank on the route explains the duration (and the trend of R002). | Duration | [9](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=9) | [12](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=12) | 8 | Fitted: each bank's own time and the fixed delays of some bank pairs. |
| [R016](#rule-r016) | Duplicate payments and romance scams are groups of payments that can be found without the label once a group is complete. | Scams, Payment errors | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=10), [11](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=11) | [13](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=13), [14](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=14) | 10 | Fitted: group sizes and gaps; duplicates copy the payment within two hours; romance amounts grow about 1.5 times per payment. |
| [R017](#rule-r017) | In about 5% of payments the customer's own bank is missing from the route, at each end and by chance. | Institutions | [4](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=4) | [8](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=8) | 2 | Fitted: the share at each end; which payments, and the bank used instead, are random. |
| [R018](#rule-r018) | The currency is the home currency of the country of the first bank on the route (93.4% of payments). | Currency | [5](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=5) | [9](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=9) | 4 | Fitted: home currency of the first bank's country; another currency for about 6.6%. |
| [R019](#rule-r019) | The three scam types send their money to one shared pool of receiver accounts. | Scams | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=10) | [13](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=13) | 10 | Fitted: one shared pool of scam receivers and how often a new receiver appears. |
| [R020](#rule-r020) | A typing mistake moves the decimal point of an ordinary amount. | Payment errors | [11](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=11) | [14](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=14) | 10 | Fitted: the mix of decimal shifts (10 to the power -2, 1, 2, 3 or 4). |
| [R022](#rule-r022) | Each of the 13 weekly counts lies close to a round target, a multiple of 50,000; the 13 targets add up to exactly 10,000,000. | Time | [8](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=8) | [11](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=11) | 5 | Fitted: the weekly targets; the days inside each week are random. |

R021 is not a rule: it is the check of currency along the route and of account formats used to fit generator versions 4 to 6 (follow-up F08 below).

## What the final-round tests changed

Tests of 28 and 29 November 2026, each with a card written before it ran ([cards](reviews/final_round_test_cards_20261128.md), [results](reviews/final_round_results_20261128.md)). The generator stays at version 10: the two receiver repairs did not pass their cards.

| Rule | Group | After the final-round tests | Change | Test |
| --- | --- | --- | --- | --- |
| R013 | Time | Each country's week is the United States week moved by a whole number of hours, the same in May, June and July (102 of 102 countries). The shifts equal January time zones (IANA time zone database, version 2026f) for 100 of 102 countries, so the file has no daylight saving time. On the eight holiday dates tested there is no holiday drop beyond other countries: on the Saudi working days of the 2023 Eid al-Adha holiday, Saudi payments ran at 1.14 to 1.63 times nearby weeks, as every other country's did (H1). On each country's own clock, Saturday and Sunday are the two quietest days (83 of 83 countries with one whole-hour offset). | Stronger | T7, H1 |
| R018, with R021 | Currency | Adds: another currency is nearly always that of a country on the route, 80.8% of other-currency July payments against 34.7% with routes swapped at random. 57.7% take the currency of the last bank's country. The share rises with the number of banks: 6.0% with two, 11.9% with five or more (P1). | Stronger | T6, P1 |
| R014 | Scams | Adds: account replacement scams go to an account the sender never paid (0 of 649). Among victims with an ordinary payment in the file (136 and 503 payments), activity looks like a draw in proportion to ordinary payments (victims' median 20 and 134 earlier payments; the sender of a random payment 23 and 180; P4: Kolmogorov-Smirnov distance 0.0502 and 0.0568, below the 5% limits 0.1166 and 0.0606). With all 508 business payments the distance is 0.0617 against 0.0603, so the business result is sensitive to the victims left out. The draw weights use the ordinary payments of the whole file, so the test looks back over the file. How CEO victims are chosen stays unknown. 1,685 of 2,476 romance scam payments come from accounts with no ordinary payment. | New finding | T4, P4 |
| R012 | Parties | Unchanged, and confirmed on the whole file with the exact account strings (0 of 479,239 receiver accounts with two countries). 18.28% of receiver addresses show no country; the text after the account line repeats exactly for 0.44% of repeated receiver accounts. | Confirmed | T4, T9 |
| R003 | Routing | Adds: for a new bank pair, only the start bank's earlier Covered share tells anything (July: 0.77% Covered below 2%, 16.79% at 15% or more). A direct link between the two banks raises the chance (2.46% against 1.72% in July). Inputs known before a pair's first payment rank new pairs better (area under the curve 0.83 against 0.78), with no exact rule (P2). | Narrower limit | T2a, T2b, P2 |
| R006 | Amounts | Adds: a pair of sender and receiver has no amount level of its own (correlation 0.003 in June and -0.001 in July). | Narrower limit | T5 |
| R015 | Duration | Adds: no batches at slow bank pairs (whole-minute durations 0.97 times chance in July); half of the payments on a known pair are within 4 seconds of its earlier median time. | Narrower limit | T8 |
| Step 11, receivers | Parties | Still not recovered. Measured: a bank's busiest earlier receiver gets 17.0% of its July payments; busy receivers keep their share (0.97 times the earlier share); senders return to an earlier payee 21.3% of the time; the sender's country matters beyond the bank (14.1 points against 2.0 by chance). Leaving the country out of 18.28% of addresses after the receiver is chosen gives 12.36% to 12.37% for the busiest receiver in a rebuild, but four receiver-country comparisons get worse by up to 0.45 points (P5, not adopted). | Clearer limit | T1, T9, P5 |

## Feature groups

| Group | Rules | July result | Baseline | Dashboard headline | Page | Slide (20-slide deck) | Slide (15-slide deck) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Parties | R012 | 100% correct | from the bank: 68.2% | Customer type and country stayed fixed across 828,456 repeated account profiles | [1](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=1) | [5](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=5) | [B2](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_backup.pdf#page=2) |
| Party details | R009, R010 | 100% correct | receiver's details: 0.98% | Every identifiable sender address names the sending bank's country | [2](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=2) | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=6) | [B3](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_backup.pdf#page=3) |
| Routing | R003, R011 | 100% correct | always Indirect: 87.7% | Every repeated pair of endpoint banks kept the same payment type | [3](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=3) | [7](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=7) | [4](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf#page=4) |
| Institutions | R017 | 4.97% and 4.96% | before July: 4.96% and 4.97% | Each customer bank was absent from about one route in twenty | [4](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=4) | [8](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=8) | [B4](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_backup.pdf#page=4) |
| Currency | R004, R018 | 99.9995% correct | number of banks alone: 77.8% | Currency-zone changes predict 99.9995% of July conversion counts | [5](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=5) | [9](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=9) | [5](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf#page=5) |
| Amounts | R001, R005, R006, R007, R008 | 38.3% explained | customer types alone: 21.8% | Typical payment size rises about 7.4-fold for each business party | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=6), [7](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=7) | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=10) | [6](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf#page=6) |
| Time | R013, R022 | 99.9% explained | without the shift: 77.0% | Local time shifts explain 99.9% of variation in July hourly counts when country totals are known | [8](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=8) | [11](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=11) | [7](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf#page=7) |
| Duration | R002, R015 | 98.2% explained | number of banks alone: 2.2% | Bank-specific times explain 98.2% of variation in July payment duration | [9](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=9) | [12](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=12) | [8](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf#page=8) |
| Scams | R014, R016, R019 | 57.2% found | precision 27.3%, baseline 0.043% | Earlier scam recipients received 57.2% of July scam payments | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=10) | [13](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=13) | [9](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf#page=9) |
| Payment errors | R014, R016, R020 | 198 of 198 found | precision 98.0%, baseline 0.63% | Repeated payment details found all 198 July duplicates in completed groups | [11](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/v5/out/UMDAC_2026_PEARSEN_dashboards_v5.pdf#page=11) | [14](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5.pdf#page=14) | [10](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/slides/v5/out/UMDAC_2026_PEARSEN_slides_v5_15.pdf#page=10) |

Slides numbered B2 to B4 are backup slides of the 15-slide deck. Results and baselines as in the table of slide 1. Two rules serve both Scams and Payment errors (R014 and R016), so the groups list 23 entries for 21 rules.

## Links between feature groups

What one group's step passes to a later step of another group.

| From | To | What passes | Steps |
| --- | --- | --- | --- |
| Routing | Institutions | the first and last bank of the route | 1 → 2 |
| Institutions | Parties | the customer banks | 2 → 3 |
| Routing | Currency | the first bank's country and the rest of the route | 1 → 4 |
| Institutions | Time | the sender bank's country | 2 → 5 |
| Institutions | Amounts | the sender bank and its country | 2 → 7 |
| Parties | Amounts | the customer types | 3 → 7 |
| Currency | Amounts | the currency | 4 → 7 |
| Time | Amounts | the day, which picks that day's rate | 5 → 7 |
| Routing | Duration | the banks on the route | 1 → 8 |
| Routing | Payment errors | duplicates copy the route | 1 → 10 |
| Parties | Scams | romance senders are individuals, CEO scam senders businesses | 3 → 10 |
| Time | Scams | the time of the first payment of a group | 5 → 10 |
| Time | Payment errors | the time of the first payment of a group | 5 → 10 |
| Parties | Scams | the accounts | 6 → 10 |
| Parties | Payment errors | the accounts | 6 → 10 |
| Amounts | Scams | the amount | 7 → 10 |
| Amounts | Payment errors | the amount | 7 → 10 |
| Duration | Scams | the duration | 8 → 10 |
| Duration | Payment errors | the duration | 8 → 10 |
| Institutions | Parties | the receiver bank's country | 2 → 11 |
| Routing | Currency | the route: its banks and their currency zones | 1 → 12 |
| Institutions | Party details | the bank country | 2 → 13 |
| Parties | Party details | a person or a company name | 3 → 13 |
| Parties | Party details | the account | 6 → 13 |
| Parties | Party details | the receiver's country | 11 → 13 |

## How close the rebuild is

- Three files of 10,000,000 payments (seeds 2026, 7 and 42) all pass 26 of 26 structural checks, such as one profile per account.
- 39 of 44 distribution comparisons stay below one percentage point in every file; the median of the worst-seed gaps is 0.19 points.
- The largest gaps are July sender country against receiver country (2.99 points) and against receiver-bank country (2.66 points): who pays whom.
- Romance scams in July: first payment median USD 37 to 53 against 40.87 in the file; each payment 1.46 to 1.55 times the one before, against 1.49.
- Final round: two files drawn from the same rules differ by 2.58 and 2.30 points on the two largest comparisons, so each gap is about 0.4 points above the simulated average (the simulation draws payments independently; real payments reuse accounts and routes); 15 of the 44 comparisons are within the simulated range.
- The largest miss: a bank's busiest earlier receiver gets 17.00% of its July payments in the file and 10.13% to 10.16% in version 10. Version 11 reached 10.69% to 10.72%, the receiver repair (P5) 12.36% to 12.37%, its second version (P5b) 12.22% to 12.27% and the receiver-history test 14.90% to 15.01%; none passed, so version 10 stays.

Sources: [`outputs/generation_v10/`](https://github.com/Jinyang326/umdatathon2026/tree/449074c0981084766e9d9c79ac52a5260d708728/outputs/generation_v10), [`outputs/final_round_20261128/`](https://github.com/Jinyang326/umdatathon2026/tree/449074c0981084766e9d9c79ac52a5260d708728/outputs/final_round_20261128), slide 15 of the 20-slide deck, [GENERATION.md](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/GENERATION.md).

## Not recovered

- **Who pays whom (step 11).** Of 2,847,043 unlabelled July payments from senders seen before July, 21.49% went to a payee already in that sender's history. The most frequent earlier payee is correct 2.65% of the time, the most recent 0.85%, the sending bank's most frequent payee 2.94%. The rebuild's two largest gaps are here. Final round: Measured: a bank's busiest earlier receiver gets 17.0% of its July payments; busy receivers keep their share (0.97 times the earlier share); senders return to an earlier payee 21.3% of the time; the sender's country matters beyond the bank (14.1 points against 2.0 by chance). Leaving the country out of 18.28% of addresses after the receiver is chosen gives 12.36% to 12.37% for the busiest receiver in a rebuild, but four receiver-country comparisons get worse by up to 0.45 points (P5, not adopted). A second repair (P5b) gave 12.22% to 12.27%, and reading each receiver's country from its earlier addresses (receiver-history test) 14.90% to 15.01%; the same four comparisons get worse by up to 1.09 and 2.04 points. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/generation_v10/payee_history.json).
- **Covered routes on new bank pairs (step 12).** Of 95,890 new July pairs, 1,979 were Covered. Copying the reverse route flagged 182 and got 2 right; the generator uses the earlier Covered share for new pairs. Final round: for a new bank pair, only the start bank's earlier Covered share tells anything (July: 0.77% Covered below 2%, 16.79% at 15% or more). A direct link between the two banks raises the chance (2.46% against 1.72% in July). Inputs known before a pair's first payment rank new pairs better (area under the curve 0.83 against 0.78), with no exact rule (P2). [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R003_covered_or_indirect.ipynb).
- **Weekly order and scam victims (steps 5 and 10).** Weekly totals sit near round targets, but which target a week gets follows no order we found. Account replacement victims with an ordinary payment look drawn in proportion to their ordinary payments, but with all victims the business result fails narrowly (final round, P4); how CEO scam victims are chosen, and which payments become recall requests, is not known: the generator draws them at the fitted rates. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R022_weekly_volume.ipynb).
- **Details the file never recorded.** Only total duration is observed: there are no per-bank timestamps, recall reasons or recall outcomes. Faker supplies placeholder names and addresses; the original word lists are unknown. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/ORGANISER_CLARIFICATIONS.md).

## Checks and follow-ups

**F01: Duration: sum against largest bank time.** Among 213,253 July routes with at least two fitted slow banks, the sum explains 98.446% of the variation, the largest bank time alone 44.922%. This follow-up cohort has 2,884,033 records against 2,884,030 in the final ledger; keep the two apart. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json).

**F02: Typing mistakes: decimal shifts against smooth factors.** On 588 July typing-mistake labels, the largest bin gap is 3.263 points for decimal shifts and about 11.2 points for either smooth factor. This does not reveal each intended amount or prove the original mix. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json).

**F03: Search across all column pairs.** 506 single checks and 4,620 pairs of columns considered (4,001 tested on a sample, 49 on the full file): 17 exact identities by construction and no new exact rule. Identities that follow from how a column is written are not separate rules; the search does not cover every possible mechanism. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json).

**F04: Scam routes and bank pairs.** The receiver's bank is on the route in all 4,070 scam-labelled payments. All 368 multi-bank scam payments on bank pairs used by unlabelled payments keep that pair's type. New-pair assignment remains open; route patterns are not a general scam detector. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json).

**F05: Recall requests.** 317 labelled records, 89 in July. Of 15 properties tested, only the gap flag has a tail share below 5% in random draws (2.62%). One result among 15 comparisons is not a selection rule. No reason, separate request time or refund outcome is recorded; the generator uses the label rate only. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json).

**F06: Receivers' country in the details.** Within the one-country-tag scope, the rank correlation between bank and tag is 0.664 overall, 0.981 for accounts with 51 or more records and 0.080 for accounts seen once. An association that grows with activity does not give the exact allocation or a customer's real residence. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r009_r010/receiver_country_followup.json).

**F07: Mixed-party amount scale.** The R001 review finds a median ratio of 1.01 between the two mixed groups across 120 currencies, 63 above one and 57 below. Ratios run from 0.52 to 2.01: a shared middle tier, not exact equality. [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/reviews/R001_payment_amounts.ipynb).

**F08: R021: currency along the route and account formats.** Of payments in another currency than the first bank's home currency, 80.72% before July and 80.79% in July pass a bank of that currency's country. Account bodies: 0 wrong countries in 1,466,863 shaped accounts. A check used to fit generator versions 4 to 6, not a separate rule. The final round compared it with routes swapped at random (see R018). [Source](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R021_route_currency_and_account_checks.ipynb).

## Reading notes

- The final ledger combines Scams and Payment errors in one Anomalies group (nine groups); the dashboards and slides keep them apart (ten groups).
- Routing: known bank pairs cover 89.9% of July payments with three banks or more, and 96.3% of all July payments when Direct routes are counted. The denominators differ.
- Currency: the zone map learned before July leaves 14 exceptions in July; a map learned on the whole file leaves none. Keep each figure with its map.
- Institutions: a customer bank is missing when it appears nowhere on the route.
- Party details: the account-format cohorts differ between the dedicated and the combined checks; do not add their counts together.

## Rule cards

<a id="rule-r001"></a>

### R001: Customer types order the amounts

**Statistical relationship.** Within eligible currencies, B2B amount medians exceed both mixed-type groups, which exceed C2C.

- Feature group: Amounts. Generator step: 7. Fitted: the business factor of R005 produces this order.
- Inputs: ORDERING_TYPE, BENEFICIARY_TYPE, CURRENCY_CODE, USD_AMOUNT.
- Output: Group amount distribution.
- Scope: Group comparisons in the completed full-file study, with currency and bank controls.
- Evidence: 120/120 eligible currencies, covering 9,975,098 payments; 2,629/2,629 matched-bank median ratios exceed one.
- Limits: This is distributional ordering, not an exact multiplier or an individual-payment guarantee.
- Sources: [R001_payment_amounts.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R001_payment_amounts.ipynb), [outputs/r001/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r001/research_summary.json), [reviews/R001_payment_amounts.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/reviews/R001_payment_amounts.ipynb)

<a id="rule-r002"></a>

### R002: More banks, longer typical duration

**Statistical relationship.** Higher participant counts usually accompany higher group duration medians under the stated controls.

- Feature group: Duration. Generator step: 8. Follows from step 8: a longer route adds more bank times.
- Inputs: PARTICIPANT_COUNT, TOTAL_DURATION, TRANSACTION_TYPE_CODE, CURRENCY_CONVERSION_COUNT, CONTINUITY_QFLAG, CURRENCY_CODE.
- Output: Conditional duration medians.
- Scope: Adjacent-count groups with sufficient support and specified controls.
- Evidence: 394/417 comparisons rise, covering 3,404,716 records (34.05%).
- Limits: A group-comparison rate is not per-payment accuracy or a causal increment. R015 provides a stronger bank-composition explanation.
- Sources: [R002_payment_duration.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R002_payment_duration.ipynb), [outputs/r002/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r002/research_summary.json)

<a id="rule-r003"></a>

### R003: Payment type from the end-bank pair

**Conditional dependency.** Two counted banks imply Direct. For routes with three or more banks, observed start/end pairs retain Covered or Indirect type.

- Feature group: Routing. Generator step: 12. Exact lookup of the bank pairs seen before July; a share for new pairs.
- Inputs: BIC8_PATH, PARTICIPANT_COUNT.
- Output: TRANSACTION_TYPE_CODE.
- Scope: Recorded route supplied; historical pair lookup supports already-seen endpoint pairs.
- Evidence: Canonical all-July reconstruction: 0 errors / 2,791,305 eligible payments, 96.276% coverage including Direct routes. The Routing page and slide 4 use the multi-bank cohort: 957,725/1,065,699 have known endpoint pairs (89.9% coverage), with no errors among those known pairs.
- Limits: The lookup does not identify the assignment algorithm for new pairs (1,979 of 95,890 new July pairs are Covered; copying the reverse route flags 182 and gets 2 right) or verify actual settlement semantics.
- Final round: Narrower limit (T2a, T2b, P2): Adds: for a new bank pair, only the start bank's earlier Covered share tells anything (July: 0.77% Covered below 2%, 16.79% at 15% or more). A direct link between the two banks raises the chance (2.46% against 1.72% in July). Inputs known before a pair's first payment rank new pairs better (area under the curve 0.83 against 0.78), with no exact rule (P2).
- Sources: [R003_covered_or_indirect.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R003_covered_or_indirect.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json)

<a id="rule-r004"></a>

### R004: Conversions count currency-zone changes

**Derived count with learned zones.** Count changes between learned currency zones of consecutive visible route banks.

- Feature group: Currency. Generator step: 12. Exact: counted from the generated route.
- Inputs: BIC8_PATH, Learned bank-country currency zones.
- Output: CURRENCY_CONVERSION_COUNT.
- Scope: Distinguish the full-file zone map from the map estimated before July.
- Evidence: Canonical pre-July-zone check: 14 errors / 2,899,279 July records. The full-file map reports 10,000,000/10,000,000.
- Limits: Different zone-learning scopes give different exception counts. The count field does not independently prove executed FX trades.
- Sources: [R004_currency_conversions.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R004_currency_conversions.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json), [dashboard/currency/data/currency_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/currency/data/currency_numbers.json)

<a id="rule-r005"></a>

### R005: Sender-country level and business factor

**Fitted mechanism.** Typical amounts vary by sender-bank country; each business party contributes an approximate multiplicative factor.

- Feature group: Amounts. Generator step: 7. Fitted before July: country levels and the business factor.
- Inputs: ORDERING_BIC8 country code, ORDERING_TYPE, BENEFICIARY_TYPE.
- Output: Expected amount level.
- Scope: Estimated country/type group levels, not external economic or population values.
- Evidence: Pre-July business factors are about 7.41 each; July estimates are 7.45 and 7.38. C2C country medians range from USD 3 to 3,075.
- Limits: Approximate scaling does not identify an exact universal factor or the economic cause of synthetic country levels.
- Sources: [R005_sender_country_level.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R005_sender_country_level.ipynb), [dashboard/amounts/data/amount_rule_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/amounts/data/amount_rule_numbers.json)

<a id="rule-r006"></a>

### R006: Sender-bank effect and log-scale scatter

**Fitted mechanism.** Around a country/type level with a sender-bank effect, amounts have a broad, approximately bell-shaped log residual.

- Feature group: Amounts. Generator step: 7. Fitted: sender-bank effect and the width of the bell curve; the draw is random.
- Inputs: Expected amount level, ORDERING_BIC8, USD_AMOUNT.
- Output: Conditional amount distribution.
- Scope: Unlabelled records, eligible fitted levels and explicit reconstruction conditions.
- Evidence: Canonical July log-amount R-squared is 0.383302 versus 0.217668 for the baseline; 68.3% fall within 8 times their expected level.
- Limits: Residual shape is an approximation. Unlabelled does not mean confirmed normal, and tails remain imperfect.
- Final round: Narrower limit (T5): Adds: a pair of sender and receiver has no amount level of its own (correlation 0.003 in June and -0.001 in July).
- Sources: [R006_random_remainder.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R006_random_remainder.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json), [dashboard/amounts/data/amount_rule_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/amounts/data/amount_rule_numbers.json)

<a id="rule-r007"></a>

### R007: One rate per currency and day

**Inferred transformation.** Daily currency-specific factors expose repeated round local-currency amounts in USD_AMOUNT.

- Feature group: Amounts. Generator step: 5, 7. Fitted: the rate of each currency and day before July; July rates are drawn from earlier seven-day blocks.
- Inputs: CURRENCY_CODE, EPOCH_SECONDS UTC date, USD_AMOUNT.
- Output: Inferred currency/day FX mantissa, Local-unit amount diagnostics.
- Scope: Rates inferred from amounts; separate account-half rate checks from full model refits.
- Evidence: 6,278 currency/day rate mantissas across 86 currencies; reported coverage 97.3% including USD. Same-day rates expose more rounding than previous-day rates.
- Limits: Many absolute scales remain ambiguous by powers of ten. Contemporaneous July rates are conditioning estimates, not future-rate forecasts.
- Sources: [R007_rate_of_the_day.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R007_rate_of_the_day.ipynb), [RECONSTRUCTION.md](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/RECONSTRUCTION.md)

<a id="rule-r008"></a>

### R008: Whole and round amounts

**Fitted mechanism.** In supported currency-unit comparisons, amounts show excess whole values and single-leading-digit round values.

- Feature group: Amounts. Generator step: 7. Fitted: the shares of whole and round amounts.
- Inputs: USD_AMOUNT, CURRENCY_CODE, Inferred daily FX scale.
- Output: Whole-unit and round-value mass.
- Scope: Use each figure with its currency, amount threshold and rate-identifiability conditions.
- Evidence: July round shares: 13.2% for USD and about 13.0% for other supported currencies, against about 0.2% without a rounding mechanism.
- Limits: The canonical combined reconstruction applies whole-unit rounding only to USD; full non-USD absolute scales and one-cent mass remain unresolved.
- Sources: [R008_round_numbers.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R008_round_numbers.ipynb), [archive/dashboard_drafts_20261117/amounts/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/archive/dashboard_drafts_20261117/amounts/info.txt), [RECONSTRUCTION.md](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/RECONSTRUCTION.md)

<a id="rule-r009"></a>

### R009: Account formats and country tokens

**Representation constraint.** Eligible supplied token patterns describe raw account character shapes, IBAN-style lengths and observable country tags.

- Feature group: Party details. Generator step: 13. Fitted: 626 masked account formats; the sender's country is the sending bank's country.
- Inputs: ORDERING_DETAILS, BENEFICIARY_DETAILS, ORDERING_TOKENS, BENEFICIARY_TOKENS.
- Output: Supported pattern/length consistency checks.
- Scope: Explicit token/template grammars; the two party roles remain separate.
- Evidence: Sender country tags match sender-bank country in 6,084,595 eligible texts. Receiver tags match receiver-bank country in only 59,826/6,107,358.
- Limits: TOKENS are engineered summaries, not independent language-model tokens or proof of valid IBAN checksums. Receiver tag allocation has a separate exploratory follow-up.
- Sources: [R009_R010_party_text_patterns.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R009_R010_party_text_patterns.ipynb), [dashboard/party_details/data/party_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/party_details/data/party_numbers.json), [outputs/r009_r010/receiver_country_followup.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r009_r010/receiver_country_followup.json)

<a id="rule-r010"></a>

### R010: Structured lines break after 33 characters

**Representation constraint.** Explicit structured name and address templates are compatible with one cut at payload position 33 and edge trimming.

- Feature group: Party details. Generator step: 13. Structured layouts break after 33 characters; other layouts after 35, a placeholder choice.
- Inputs: Supported raw detail blocks, Corresponding TOKENS lengths.
- Output: Structured-cut compatibility.
- Scope: 851,993 name blocks and 1,885,225 address blocks; scopes overlap and are not unique-party coverage.
- Evidence: All eligible blocks fit 33-cut compatibility; nearby widths fail cases. The full file contains 10,371 displayed lines longer than 35 characters.
- Limits: Compatibility does not recover stripped whitespace, unknown dictionaries, all token semantics or the complete free-text renderer.
- Sources: [R009_R010_format_followup.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R009_R010_format_followup.ipynb), [outputs/r009_r010/format_followup/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r009_r010/format_followup/research_summary.json), [dashboard/party_details/data/party_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/party_details/data/party_numbers.json)

<a id="rule-r011"></a>

### R011: Bank count and route gaps

**Representation plus stochastic model.** PARTICIPANT_COUNT counts visible bank entries, excluding ellipses. QFLAG is N exactly when a gap marker occurs.

- Feature group: Routing. Generator step: 9, 12. Fitted: a 5% chance of a hidden part at each place; the bank count and the flag follow exactly.
- Inputs: BIC8_PATH.
- Output: PARTICIPANT_COUNT, CONTINUITY_QFLAG, Marker-count distribution.
- Scope: Exact representation identities are separate from the approximate repeated-insertion model.
- Evidence: 10,000,000/10,000,000 representation checks agree. Pre-July slot insertion estimate 4.9887%; July marker-count TV gap 0.0203 pp.
- Limits: A marker does not establish failed settlement, fraud or the number of unseen banks. Repeated insertion is a fitted candidate.
- Sources: [R011_route_gaps.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R011_route_gaps.ipynb), [outputs/r011/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r011/research_summary.json)

<a id="rule-r012"></a>

### R012: Accounts keep their type and country

**Conditional dependency.** Repeated exact account identifiers retain party type and observable detail-country values within each role.

- Feature group: Parties. Generator step: 3, 6. Exact by construction: the account key carries its type and country.
- Inputs: ORDERING_ACCOUNT or BENEFICIARY_ACCOUNT, Party role, Earlier observable profile.
- Output: Party type, Observed country tags.
- Scope: Known role/account keys with observable target attributes; missing evidence is not a conflict.
- Evidence: Canonical July type checks: 4,923,405/4,923,405 eligible role observations, 84.907% coverage. Country checks: 3,986,206/3,986,206, 68.745% coverage.
- Limits: Do not merge sender and receiver strings into one global profile. Receiver bank affiliation and rendered text can vary.
- Final round: Confirmed (T4, T9): Unchanged, and confirmed on the whole file with the exact account strings (0 of 479,239 receiver accounts with two countries). 18.28% of receiver addresses show no country; the text after the account line repeats exactly for 0.44% of repeated receiver accounts.
- Sources: [R012_account_profiles.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R012_account_profiles.ipynb), [outputs/r012/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r012/research_summary.json), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json)

<a id="rule-r013"></a>

### R013: Weekday and hour profiles

**Statistical relationship.** Equal-exposure weekday concentration and sender-bank-country UTC-hour patterns recur across complete weeks.

- Feature group: Time. Generator step: 5. Fitted: busy hours of each sender-bank country, by weekday.
- Inputs: EPOCH_SECONDS, ORDERING_BIC8 country code.
- Output: Arrival-frequency profiles.
- Scope: Complete UTC weeks and reported eligible sender-country cohorts.
- Evidence: Weekday/weekend daily mean ratio: 3.171 earlier and 3.212 in July. Global earlier weekly-profile TV gap is 0.459 pp versus 22.421 pp for uniform.
- Limits: These are record frequencies. The combined notebook also has conditional reconstructions supplying July totals; neither verifies local time zones or future total volume.
- Final round: Stronger (T7, H1): Each country's week is the United States week moved by a whole number of hours, the same in May, June and July (102 of 102 countries). The shifts equal January time zones (IANA time zone database, version 2026f) for 100 of 102 countries, so the file has no daylight saving time. On the eight holiday dates tested there is no holiday drop beyond other countries: on the Saudi working days of the 2023 Eid al-Adha holiday, Saudi payments ran at 1.14 to 1.63 times nearby weeks, as every other country's did (H1). On each country's own clock, Saturday and Sunday are the two quietest days (83 of 83 countries with one whole-hour offset).
- Sources: [R013_arrival_timing.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R013_arrival_timing.ipynb), [outputs/r013/research_summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r013/research_summary.json), [RECONSTRUCTION.md](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/RECONSTRUCTION.md)

<a id="rule-r014"></a>

### R014: Sender types of scams

**Observed label constraint.** ROMANCE_SCAM senders are consumers and CEO_SCAM senders are businesses in the checked labelled records.

- Feature group: Scams, Payment errors. Generator step: 10. Exact: romance senders are individuals, CEO scam senders are businesses.
- Inputs: ANOMALY_TYPE, ORDERING_TYPE.
- Output: Label-conditioned sender-type constraint.
- Scope: Labelled records only; amount comparisons use their stated type/currency controls.
- Evidence: Full-file checks report 2,476 consumer-sender romance payments and 945 business-sender CEO payments without role exceptions.
- Limits: Type alone does not identify a scam. CUSTOMER_RECALL has a separate customer-request meaning.
- Final round: New finding (T4, P4): Adds: account replacement scams go to an account the sender never paid (0 of 649). Among victims with an ordinary payment in the file (136 and 503 payments), activity looks like a draw in proportion to ordinary payments (victims' median 20 and 134 earlier payments; the sender of a random payment 23 and 180; P4: Kolmogorov-Smirnov distance 0.0502 and 0.0568, below the 5% limits 0.1166 and 0.0606). With all 508 business payments the distance is 0.0617 against 0.0603, so the business result is sensitive to the victims left out. The draw weights use the ordinary payments of the whole file, so the test looks back over the file. How CEO victims are chosen stays unknown. 1,685 of 2,476 romance scam payments come from accounts with no ordinary payment.
- Sources: [R014_anomaly_rules.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R014_anomaly_rules.ipynb), [dashboard/scams/data/scam_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/scams/data/scam_numbers.json), [ORGANISER_CLARIFICATIONS.md](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/ORGANISER_CLARIFICATIONS.md)

<a id="rule-r015"></a>

### R015: Duration from bank times

**Fitted mechanism.** Total duration is well reconstructed using fitted bank contributions, a length correction and specified pair-delay refinements.

- Feature group: Duration. Generator step: 8. Fitted: each bank's own time and the fixed delays of some bank pairs.
- Inputs: BIC8_PATH, Fitted bank contributions, Supported pair/length effects.
- Output: TOTAL_DURATION prediction.
- Scope: Canonical July unlabelled cohort with a fitted contribution for every recorded route bank.
- Evidence: R-squared 0.981625 on 2,884,030 records, 99.547% coverage; participant-count baseline 0.021903. Follow-up on 213,253 two-or-more-slow-bank routes: sum R-squared 98.446%, largest-only 44.922%.
- Limits: Contributions are estimates, not observed bank service times. Follow-up cohort construction differs from the canonical ledger; do not pool their denominators.
- Final round: Narrower limit (T8): Adds: no batches at slow bank pairs (whole-minute durations 0.97 times chance in July); half of the payments on a known pair are within 4 seconds of its earlier median time.
- Sources: [R015_duration_bank_times.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R015_duration_bank_times.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json), [outputs/rival_tests_and_column_sweep/summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json)

<a id="rule-r016"></a>

### R016: Duplicate groups and romance sequences

**Retrospective signature.** Duplicates repeat the specified account/amount/currency/route/duration fields within two hours. Romance groups share specified context, use consumer senders and rising amounts.

- Feature group: Scams, Payment errors. Generator step: 10. Fitted: group sizes and gaps; duplicates copy the payment within two hours; romance amounts grow about 1.5 times per payment.
- Inputs: Party accounts, USD_AMOUNT, CURRENCY_CODE, BIC8_PATH, TOTAL_DURATION, EPOCH_SECONDS, ORDERING_TYPE.
- Output: Completed-group signatures, Prefix checks, Romance growth estimate.
- Scope: Keep duplicate and romance conditions distinct; compare completed groups with explicit prefix variants.
- Evidence: Canonical batch July recall: romance 785/785, duplicates 198/198. Prefix membership without duration: 624/785 and 147/198; recorded route and tie conventions remain supplied.
- Limits: The about-1.5 growth rule is separate from the perfect-recall detector. Prefix counts do not establish pre-release detection or prevention; unlabelled extra flags have unknown status.
- Sources: [R016_duplicate_and_romance_series.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R016_duplicate_and_romance_series.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json), [archive/dashboard_drafts_20261117/scams/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/archive/dashboard_drafts_20261117/scams/info.txt), [archive/dashboard_drafts_20261117/payment_errors/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/archive/dashboard_drafts_20261117/payment_errors/info.txt)

<a id="rule-r017"></a>

### R017: Customer bank missing from the route

**Fitted omission pattern.** In unlabelled records, each customer bank is absent from the recorded route in about 5% of payments; labelled scam subsets have specific exceptions.

- Feature group: Institutions. Generator step: 2. Fitted: the share at each end; which payments, and the bank used instead, are random.
- Inputs: ORDERING_BIC8, BENEFICIARY_BIC8, BIC8_PATH, ANOMALY_TYPE.
- Output: Customer-bank presence pattern.
- Scope: Observed route presence and tested subgroup/period comparisons; distinguish banks from route endpoints.
- Evidence: Canonical July sender/receiver omission: 4.974817% / 4.958663%. Latest full-file follow-up finds receiver bank present in all 4,070 scam-labelled records.
- Limits: Near-independent frequencies within tested scopes do not prove universal random selection. Which substitute bank is chosen remains open.
- Sources: [R017_missing_customer_bank.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R017_missing_customer_bank.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json), [dashboard/institutions/data/institution_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/institutions/data/institution_numbers.json), [outputs/rival_tests_and_column_sweep/summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json)

<a id="rule-r018"></a>

### R018: Payment currency follows the first visible bank

**Statistical relationship.** Payment currency usually matches the inferred home currency of the first route-bank country, including when the customer bank is absent.

- Feature group: Currency. Generator step: 4. Fitted: home currency of the first bank's country; another currency for about 6.6%.
- Inputs: First visible BIC8_PATH bank country, Learned majority currency.
- Output: CURRENCY_CODE distribution.
- Scope: Pre-July majority currencies checked on July unlabelled records.
- Evidence: 2,705,987/2,897,152 July matches (93.4016%). In the full-file missing-sender-bank subset, first-bank agreement is 93.5%, customer-bank agreement 13.8%.
- Limits: The remaining currency choice is empirical. A bank-country code is not independently verified customer residence.
- Final round: Stronger (T6, P1): Adds: another currency is nearly always that of a country on the route, 80.8% of other-currency July payments against 34.7% with routes swapped at random. 57.7% take the currency of the last bank's country. The share rises with the number of banks: 6.0% with two, 11.9% with five or more (P1).
- Sources: [R018_currency_of_first_bank.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R018_currency_of_first_bank.ipynb), [outputs/final/results_ledger.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/final/results_ledger.json), [dashboard/currency/data/currency_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/currency/data/currency_numbers.json)

<a id="rule-r019"></a>

### R019: One shared pool of scam receivers

**Retrospective network relationship.** The three scam labels reuse receiver accounts across scam types, and an earlier receiver list covers part of later scam-labelled traffic.

- Feature group: Scams. Generator step: 10. Fitted: one shared pool of scam receivers and how often a new receiver appears.
- Inputs: BENEFICIARY_ACCOUNT, ANOMALY_TYPE, EPOCH_SECONDS.
- Output: Shared receiver-pool evidence, Historical-list flags.
- Scope: Separate full-file pool description from the pre-July list evaluated on July.
- Evidence: 1,068 full-file receivers, 352 used by multiple scam types. The earlier list covers 715/1,251 July scam payments (57.154%); 715/2,622 list flags carry a scam label.
- Limits: List membership is not proof of fraud. New receiver dynamics, victim selection and causal reasons remain unresolved.
- Sources: [R019_scam_receiver_pool.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R019_scam_receiver_pool.ipynb), [dashboard/scams/data/scam_numbers.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/dashboard/scams/data/scam_numbers.json)

<a id="rule-r020"></a>

### R020: Typing mistakes move the decimal point

**Fitted mechanism.** Labelled typing-mistake amounts are compatible with base amounts multiplied by 10^k for k in {-2,1,2,3,4}.

- Feature group: Payment errors. Generator step: 10. Fitted: the mix of decimal shifts (10 to the power -2, 1, 2, 3 or 4).
- Inputs: USD_AMOUNT, Country/type expected amount, CURRENCY_CODE, ANOMALY_TYPE.
- Output: Decimal-shift mixture, Amount-size diagnostics.
- Scope: Fit before July and compare labelled July size distributions; intended amounts remain latent.
- Evidence: Latest rival test: maximum July bin gap 3.263 pp for decimal shifts, versus 11.233 pp for a bell-shaped continuous factor and 11.186 pp for an even factor; n=588 eligible July labels.
- Limits: Mixture weights are estimates, not observed corrections. Follow-up and dashboard integrations have distinct numeric variants; amount-only alert thresholds retain a burden trade-off.
- Sources: [R020_typing_mistakes_power_of_ten.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R020_typing_mistakes_power_of_ten.ipynb), [outputs/rival_tests_and_column_sweep/summary.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/rival_tests_and_column_sweep/summary.json), [archive/dashboard_drafts_20261117/payment_errors/info.txt](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/archive/dashboard_drafts_20261117/payment_errors/info.txt)

<a id="rule-r022"></a>

### R022: Weekly totals near round targets

**Fitted mechanism.** Weeks from Sunday 23:00 UTC have totals close to round targets on a 50,000 grid; the 13 targets add up to the file size.

- Feature group: Time. Generator step: 5. Fitted: the weekly targets; the days inside each week are random.
- Inputs: EPOCH_SECONDS, Week boundary chosen before July.
- Output: Weekly payment totals.
- Scope: All 13 weeks; the boundary is chosen on the weeks before July and checked on July.
- Evidence: Targets from 500,000 to 1,200,000, summing to 10,000,000. Largest gap to the target: 0.39% before July and 0.19% in July; mean gap 816 payments in July against about 12,500 if totals were not round. The 8 largest sender countries (51.1% of payments) follow the same weekly level.
- Limits: Which target a week gets follows no order we found. The targets describe this synthetic file, not real payment volumes.
- Sources: [R022_weekly_volume.ipynb](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/R022_weekly_volume.ipynb), [outputs/r022/weekly_volume.json](https://github.com/Jinyang326/umdatathon2026/blob/449074c0981084766e9d9c79ac52a5260d708728/outputs/r022/weekly_volume.json)

## Rebuilding

`python business_rule_map/build.py --pdf` rebuilds every file of the map from the current commit (`--commit` to choose another). It reads tracked files with `git show`, records their SHA-256 values and stops if a number it quotes is missing from the dashboard PDF or the 20-slide deck. See [business_rule_map/README.md](business_rule_map/README.md).
