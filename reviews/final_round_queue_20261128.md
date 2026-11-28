# Final-round queue: weak explanations and partly explained findings (28 November 2026)

Queued, not started. Each data item gets a test card in `final_round_test_cards_20261128.md` before it runs, and ends as
a new rule, a rejected hypothesis or a stated limit. Results so far: [final_round_results_20261128.md](final_round_results_20261128.md).

## Weak explanations and sources

| # | Where | What is weak | Next step |
|---|---|---|---|
| W1 | Routing (slide 7, dashboard page 3) | Cover payments are typically used when the two banks cannot settle directly (Basel Committee, 2009), but in the file new pairs with an earlier two-bank route between the same banks are Covered more often (2.46% against 1.72% in July). Version 5 states it under "Differs from reality". | Look for a source that links cover payments to busy relationships; otherwise keep it as a difference from reality. |
| W2 | Time (slide 11, dashboard page 8, R013) | The weekend sources date from 2013 (Arab News; Crowell & Moring) and 2021 (Al Jazeera); NIST gives the daylight-saving rule, not the 2023 dates. | Find sources that cover 2023: Gulf central-bank working days; the 2023 clock changes. |
| W3 | Time | The IANA time zone database reads the hour shifts. The handbook allows reference statistics to calibrate and justify (3.3) but forbids external primary datasets (3.2). | Ask at Workshop 2 whether a time-zone table counts as reference statistics. |
| W4 | Amounts, Institutions | Amounts: the Federal Reserve figures (2.9 and about 5.7 times) are United States domestic payments; the file's factor is 7.4. Round amounts: 13.2% in the file against 70% of manual card payments in the card study. Institutions: MT103 has a field for a customer bank that is off the message chain, but the file drops the bank at random. | Decide the wording of each "Our reading" and "Differs from reality" box. |

## Partly explained findings

| # | Group | What is known | What is open | Next test card |
|---|---|---|---|---|
| P1 | Currency | A route through another currency's country raises the chance of another currency about six times (7.25% against 1.24% in July); 57.7% take the currency of the last bank's country. | Which of those payments get another currency. | Payment features that separate them: customer types, amount, route length, the country of the last bank. |
| P2 | Routing | The start bank's earlier Covered share ranks new pairs (0.77% to 16.79% in July); a logistic model puts 9 of 10 July groups in range but only 5 of 10 in June. Covered pairs are the busier pairs. | An exact rule for new pairs. | Only information known before the pair's first payment: both banks' earlier Covered shares and activity, and the time since each bank first appears. How busy the pair later becomes is left out: it is not known when the pair first appears (Codex review, 28 November). |
| P3 | Receivers | Busy receivers keep their share of their bank's payments (0.97 times); senders return to their own payees more than popularity gives, more with longer history (0.156, 0.179, 0.205). After the address finding (T9), the busiest receiver gets 17.28% within one kind of payment in the file and 12.61% in version 10. | How the receiver account is drawn; how new accounts appear. | A fixed hidden popularity for each receiver account and a new-account rate for each bank, simulated on June and checked on July. |
| P4 | Scams | Account replacement victims are about as active as the sender of a random payment. CEO scam victims (median 35 earlier payments) lie between a random account (2) and a random payment's sender (167). 1,685 of 2,476 romance scam payments come from accounts with no ordinary payment. | How CEO and romance victims are chosen. | Victim drawn by activity within its bank, or by the age of the account in the file. |
| P5 | Generator | 18.28% of receiver addresses show no country; version 10 gives those payments accounts of their own. | The repair, and two further misses: new bank pairs in July (about 41,000 against 95,890) and CEO victim activity. | Draw the address layout without a country after the receiver is chosen; read the receiver country the same way on both files. |
| P6 | Time, Amounts, Duration | Stated limits so far. | Which round total a week gets; 61.7% of the amount variation and which payment is round; 16.1% of July durations more than 30 seconds off and why a bank is slow. | Only if time allows. |
