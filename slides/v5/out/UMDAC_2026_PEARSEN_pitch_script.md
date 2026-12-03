# Team PEARSEN, Grand Finale pitch: the script

Ten minutes of talk, five minutes of questions. The script has 1,268 words and ends at 9:25 at a speaking pace of 135 words a minute, which leaves half a minute for the two handovers. Numbers that are not in the script are on the slide; point at them, do not read them out.

| Speaker | Slides | Time | Part |
|---|---|---|---|
| **Wee Ming** | 1 to 3 | 0:00 to 2:05 | The story: three findings, what building the generator changed in our rules, the file against real banking |
| **Jinyang** | 4 to 11 | 2:05 to 6:45 | How it is built: the test method, the six steps, the six business rules |
| **Wei Min** | 12 to 16 | 6:45 to 9:25 | Engineering and results: the size limit, scores, what each change did, what remains |

Handover line: the speaker who finishes names the next speaker and the next part in one sentence.

## Wee Ming: slides 1 to 3

### Slide 1. Reconstructing a cross-border payment generator (0:00 to 0:35)

We are Team PEARSEN. We rebuilt Swift's payment generator from three findings. One: the columns have fixed layouts: BIC, IBAN, and the MT103 layout for names and addresses. Two: the route decides, so we build it first; currency, payment type and duration follow from it. Three: customers repeat; a bank's busiest receiver takes about 18% of its payments. Built in that order, the generator is more than 12 times closer to the file than our preliminary generator cut to 5 megabytes.

If asked:

- Exact figures: 12.6 times closer; about 65% of the accounts that send also receive.

### Slide 2. Building the generator changed two rules and answered three open questions (0:35 to 1:20)

The preliminary round gave us 21 rules. Building the generator tested them again: a generator that follows a wrong rule shows it at once. Two rules changed. We had rejected a 35-character limit; in fact 84% of texts are cut every 35 characters, and only numbered lines use 33. And round weekly totals do not say which day a payment falls on, so the generator uses the file's daily volumes. Three open questions got answers: new bank pairs are not a July event; most accounts that send also receive; and romance victims follow bank volume and pay in their home currency.

If asked:

- Hypotheses: 35 written before we opened the file; 11 supported, 10 revised, 5 rejected, 9 not tested.
- Day and pair: 5.11% observed against 5.08% expected.

### Slide 3. The file copies real message layouts and simplifies routes, rates and timing (1:20 to 2:05)

Compared with real banking, the layouts match the MT103 standard. Two things match in part: the ECB also publishes one reference rate per currency each working day, but for information, not for transactions; and a real bank chooses the payment type for each payment, where the file fixes it by bank pair. Others differ: 63% of the file's payments have no intermediary bank; real payments pass through just over one. Our reading: the file comes from a generator built from rules. It copies real layouts and simplifies routes, rates and timing. So we rebuilt it the same way, rule by rule.

If asked:

- Duration: real delays sit mostly at the beneficiary bank; in the file the first bank explains most of the duration.
- Romance scams: real ones average 9.7 payments; the file's series have 2 to 8.
- Payment type: 89% of the file's long routes are Indirect, and most real payments also settle serially.

## Jinyang: slides 4 to 11

### Slide 4. Each change to the generator was a test written down before it ran (2:05 to 2:50)

We found the rules from 35 hypotheses, written before opening the file. Each had to beat a simpler explanation, and was fitted on payments before July and checked on July; 21 rules came out. We built the generator the same way: every change starts from a rule or from a gap our checks showed. We write the change and its keep rule before the run, so the result cannot change the rule afterwards. Each run is scored on 70 checks, against a floor: the distance between two samples of Swift's own file. About 50 additions passed; about 10 more were tested and left out.

If asked:

- Exact counts: 47 additions act in the package; 9 were tested and left out.
- A guard that came from failure: five early uploads crashed until we found that the scoring sandbox allows no file except output.csv.
- Keep rule: the total improves on three seeds, and no check gets worse by more than two Swift samples differ.
- Fitting: rules were fitted on payments before July and checked on July; layouts and reference data, such as the bank network and the daily exchange rates, are read from the whole file.

### Slide 5. Six steps build a payment, and the route comes first (2:50 to 3:20)

The generator builds a payment in six steps. The route comes first, because parties, currency, time, amount and duration all read the route and the countries of its banks. Events such as scams come next, and the text fields are written last. Most of what the final round added is in the route and in the fields. 20 of our 21 preliminary rules act in the package.

If asked:

- The one rule replaced: weekly totals near round targets; the package uses the file's daily volumes.

### Slide 6. Bank codes and accounts follow BIC and IBAN layouts, a main format per bank (3:20 to 3:50)

The first rule is fixed layouts. The raw values show it: every bank code has the BIC layout, and every IBAN carries its bank's four digits, eight zeros and a six-digit number. Each bank writes almost all its accounts in one main format. Our preliminary generator wrote bank codes that are not in the file; the package writes only codes that are.

If asked:

- Check digits: unlike real IBANs, the file's pass only as often as random digits would.
- Formats: 8,221 of 8,686 banks use a single account format; the rest add a second one for some receivers.
- The six digits: ours are spread evenly; in the file some number ranges hold far more accounts than others, most of all for accounts used many times. We have not rebuilt that.

### Slide 7. Names and addresses follow the layout of a Swift payment message (3:50 to 4:25)

The second rule: names and addresses follow the Swift payment message. Every text is uppercase: one string cut every 35 characters, or numbered lines of 33, exactly the MT103 customer fields. So we store layouts, not text: the layout comes from the file, and Faker writes the names and places. The longest line has exactly 35 characters in 53% of records, against 53% in the file. The busiest senders of each bank also keep the shape of their text.

If asked:

- Tokens: the token column is the recipe for the text, and a text that is one short code is always the party's own bank code.
- Sender texts of five lines: 4.7% in the package, 4.7% in the file. Names are spelled with Unidecode, as in the file.

### Slide 8. A route adds banks by one probability, and its bank pair fixes the payment type (4:25 to 5:00)

The third rule is the route. A route has two banks, and each further bank joins with one probability, 0.37, whatever the sending bank. That single number gives the file's share of each route length to within a tenth of a percentage point. On routes of three or more banks, the pair of end banks fixes Covered or Indirect: checked on July, the rule was right for all 957,725 payments on a known pair. We read this as a standing arrangement between correspondent banks.

If asked:

- Middle banks are drawn by how busy they are. Before these rules the sending bank said too much about the bank count, and a few busy banks took almost every middle place.
- A pair with no stored type takes its first bank's Covered share.
- The customer's bank: 1 payment in 20 names a bank that is not on the route, and 95% of those banks are abroad; the currency and the hour follow the first bank, the amount and the account follow the customer's bank.

### Slide 9. A separate opening amount corrected the start of scam series (5:00 to 5:25)

The fourth rule: romance scams start small. Our ordinary amount rule opened a series at about USD 300; the file opens at about USD 40. So the first payment has its own fitted amount, and later payments grow about one and a half times. Our reading: a small first transfer builds trust.

If asked:

- The test kept the accounts, dates and growth of each series the same and changed only the opening amount.

### Slide 10. Each bank has a busiest receiver, and its busiest senders receive the most (5:25 to 6:05)

The fifth rule: customers repeat. Cut to 5 megabytes, our preliminary generator gave almost every payment a new receiver: a bank's busiest receiver got 8% of its payments, against 18% in a Swift sample. A busiest receiver per bank, with a long tail behind it, brings the share to 18%. The leaderboard then pointed to a second rule: accounts that send also receive. Coupling the two roles by rank raised our graph score from 87.7 to 88.2. Our reading: payroll, suppliers and family support pay the same accounts again and again.

If asked:

- Accounts in both roles: 77,292 in the package, 75,397 in a Swift sample; the busiest senders are also the busiest receivers.
- Payments back: 0.70% of account pairs before; swapping receivers of the same bank, customer type, country and account format brings them to 0.82%.
- Repeat payments to an earlier payee: 8.2% against 8.3%.

### Slide 11. New bank pairs: 22% of July payments in a Swift sample, 22% in the package (6:05 to 6:45)

The sixth rule: new bank pairs. In a Swift sample of one million payments, 22% of July payments go to a pair of banks never seen before in that sample. Our first answer, a separate new-pair step, reached only 13.5%. The file gave a simpler answer: a payment's day does not depend on its pair, so new pairs simply come from the many pairs with a single payment. The package stores every pair with two or more payments, draws the others by rule, and reaches 22%.

If asked:

- Why 22% and not 5%: in the whole file the share is 5%, because ten million payments have seen more pairs before July; the package writes one million, so a sample of that size is the comparison.
- Day and pair: 5.11% observed against 5.08% expected.
- The Good and Toulmin estimate predicts the count of new pairs from earlier data.

## Wei Min: slides 12 to 16

### Slide 12. 761 MB cut to 5 MB: routes come first, and 571,656 bank pairs fit in 1.6 MB (6:45 to 7:15)

The size limit forced our main design decision: what to keep from a model of 761 megabytes. We kept the routes first, because currency, payment type and duration read the route. The workaround was to pack, not to cut: sorted by first bank, a pair takes under three bytes, so all 571,656 pairs with two or more payments fit. 13 tables did not fit; their rules still act through smaller tables.

If asked:

- Packed pairs: seven times as many as plain tables held.
- Left out: whole three-bank routes, the rosters of senders and receivers, and the currency of two-bank payments (84 MB).
- The text stays small because the model stores layouts and Faker writes names and places.

### Slide 13. 12.6 times closer on our checks, 95.94 for the second upload (7:15 to 7:50)

Results, on two scorecards. On the leaderboard, our second upload scored 95.94: graph 88.2, features 97.5, text 99.2. On our own 70 checks, the preliminary generator cut to 5 megabytes stood at 0.45; the package is at 0.036; and two samples of Swift's own file differ by 0.029, which is the floor. The two scorecards disagreed once: our checks rated the graph at 99, the leaderboard at 88. The leaderboard measures the joined network of accounts, and ours did not.

If asked:

- The board on 3 December 2026, 6:10 PM: our second upload is fifth, 0.57 behind the first team, which has graph 89.5, features 97.9 and text 99.9.
- Measures: Jensen-Shannon distance for distributions and Theil's U for pairs of columns, the two the leaderboard names.

### Slide 14. Each tested change closed part of the distance to the file (7:50 to 8:05)

We made 15 tested changes. The big steps came first: the file's layouts, then the stored bank network. The later steps are small, but one of them, shared accounts, raised the leaderboard's graph score.

If asked:

- The largest late step stored the shape of the busiest senders' text by rank.

### Slide 15. Each change started from a gap that one of the checks showed (8:05 to 8:50)

Each change started from a gap, and not every attempt survived. New pairs: our separate step reached 13%; the file showed the day ignores the pair, so we replaced the step with a rule. Bank pairs: drawing new pairs among partners of partners closed triangles but changed how many partners each bank has, so we dropped it; a swap that keeps every bank's partners stayed. Exchange rates: one rate per day made exact amounts repeat as in the file; then we found July's rates had drifted, and read them from July's payments. Kept, replaced or dropped: the keep rule decided.

If asked:

- Shared accounts: our graph check said 99 and the leaderboard 88, so we looked at the joined account network and found that senders also receive.
- Sender text: storing the shape of each piece for the busiest senders of each bank closed the largest text gap.
- Payments back: swapping receivers between accounts that look alike leaves our 70 checks unchanged and brings payments back to the rate of the file.
- Company keywords: the file writes them up to 29 characters and ours stopped at 18; two surnames joined by a hyphen now fill the long ones.

### Slide 16. The largest gaps left are sender text, whole routes and the cents of amounts (8:50 to 9:25)

Sender text is the largest gap we can still close. Whole routes stay apart: almost every route of four or more banks appears only once in the file. And one pattern is found but not yet built: a sender's reference line is on every payment of that sender, or on none. We tested it; the digits of the sender text moved away from the file, so by our keep rule it stayed out. Thank you.

If asked:

- Sender text is where the leading team is ahead on the leaderboard.
- Receiver text: spread over many layouts, because each sender writes the receiver in its own way.
- Cents of the amounts: closer since July's exchange rates are read from July's payments.
- Scams: in a sample of the file a romance victim makes about one payment, in the package about five, because a generated million keeps whole series.

## Backup slides (questions only)

- **Slide 18. What each of the 13 steps applies, and what is not in the package.** Every step in the order the code runs, with what acts in the package and which preliminary-round tables are not in the 5 MB model. Final-round versions tested and left out include romance victims fitted on the whole file and a 0.2% exchange-rate spread; the package uses one rate per currency and day.
- **Slide 19. The package runs in about 200 seconds and writes only output.csv.** Size, run time, repeated records and output of the package we submit. Five early uploads failed because the entry point wrote a temporary file; the scoring sandbox allows only output.csv, so the package now writes it directly. A first pass without text plans the receiver swap; the second pass writes the file. The package loads NumPy, pandas, SciPy, Unidecode, Faker and Pycountry, all in the organisers' list of 1 December.

## Questions about the whole project

| Question | Answer | Who |
|---|---|---|
| Did the generator copy any record of the file? | No. We compared the output with all 10,000,000 Swift records: none shares its time, sender account and receiver account with a generated record. Names and addresses come from Faker; the model holds layouts, rules and reference tables, not payments. | Wei Min |
| Is storing more than half a million bank pairs not memorising the file? | The bank network is reference data, like the list of banks: it says which banks deal with each other. Every payment on a pair is drawn: its time, amount, parties and text. Pairs with a single payment are not stored; a rule draws them, and it reproduces the share of July payments on new pairs. | Wei Min |
| Was July used for fitting? Is this overfitting? | Of the 73 parts that act in the package, 45 were fitted on payments before July and checked on July. 19 are layouts, route rules and reference data read from the whole file, such as account formats, the bank network and the daily exchange rates. The rest are exact rules. The rule map lists the fit of every part. | Jinyang |
| What changed between your second upload and the final one? | Six tested changes: the text shapes of the busiest senders by rank, with rounded amounts and receivers' countries; receivers swapped so that payments back match the file; one-payment bank pairs that close triangles; July exchange rates read from July; text lengths written exactly; and long company keywords. On our own scale the total rose from 93.87 to 93.92. | Wei Min |
| Which change mattered most? | Writing the columns in the file's layouts, with the two route rules: the distance to the file fell from 0.452 to 0.094 in that one step. | Wei Min |
| How long does it run, and what does it need? | About 200 seconds for one million rows on two processor cores, about 1.2 GB of memory, 4.99 MB uncompressed. It imports NumPy, pandas, SciPy, Unidecode, Faker and Pycountry. | Wei Min |
| Is the output the same on every run? | Yes. The seed is fixed, and two runs give the same file, checked by its SHA-256. Each change was scored on three seeds before we kept it. | Jinyang |
| Why rules, and not a model trained on the file? | The file itself reads as the output of rules: real layouts, and simplified routes, rates and timing. Rules fit in 5 MB, they can be explained, and each one can be tested alone. | Wee Ming |
| What would you do with one more week? | The sender's reference line, on every payment of a sender or on none; receiver text; and scam series, which a generated million keeps whole while a sample of the file splits them. | Wei Min |

## Lines that change if the package or its score changes

- Slide 13: the sentence with the leaderboard score, and the scores on the slide.
- Slides 14, 15 and 16: a new bar, a new row or a new next step.
- Slides 1 to 11: nothing in the script. Their numbers are facts of the Swift file or rounded results.
