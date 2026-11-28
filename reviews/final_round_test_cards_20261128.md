# Final-round test cards (written 28 November 2026, before any test was run)

Each card states the rule tested, what it predicts and the pass mark. The cards were committed before the
tests ran; the results are in `final_round_results_20261128.md`.

**Shared definitions**

- Periods (UTC): *May* is every payment before 1 June 2023; *June*; *July*. A June test uses only history before
  1 June. A July test uses only history before 1 July. July is reported last. June and July were both seen
  during the preliminary round, so these are checks that a rule written down first holds on later payments,
  not blind tests.
- Unlabelled payments are payments without an anomaly label.
- Scripts: `scripts/final_round_20261128/`. Aggregate results only: `outputs/final_round_20261128/`.
- Every gap ends as a new rule, a rejected hypothesis or a stated limit.

## T1 (gap 1). The receiver is drawn at the beneficiary's bank, by popularity

- **Payments:** unlabelled payments of the test month from senders with earlier unlabelled payments.
- **Mechanisms.** Each gives every earlier receiver at the payment's beneficiary bank a probability, from the
  unlabelled payments before the test month. A: every earlier receiver at the bank is equally likely.
  B: in proportion to the payments it received before. D: with a fitted probability the sender pays one of its
  own earlier payees at that bank (in proportion to its own earlier payments), otherwise B. In all three, a
  share of payments goes to accounts never seen before; that share is measured for each bank in the month
  before the test month.
- **Compared with the file,** for June and for July: (S1) the share of payments to a payee the sender paid
  before; (S2) the share to accounts never seen before; (S3) the share to the bank's most frequent earlier
  receiver; (S4) the share to the bank's ten most frequent earlier receivers; (S5) the total variation distance
  between the expected and the observed shares of sender country against receiver country.
- **Pass mark:** a mechanism passes if S1, S3 and S4 are each within one percentage point of the file and S5
  is below one percentage point, in June and in July.
- **Also reported:** for receivers with 20 or more payments before June, whether their share of their bank's
  payments in June equals their earlier share (a fixed popularity predicts a slope of one).

## T2a (gap 2). A direct link between the two end banks

- **Pairs:** new ordered pairs of first and last bank on routes with three or more banks, as in the
  19 November follow-up (the type of the pair's first payment in the test month).
- **Rule tested:** cover payments are for end banks that cannot settle directly, so pairs that were the two
  banks of a two-bank route before the test month should be Covered less often.
- **Measure:** the Covered share with and without an earlier two-bank route between the two banks (same
  direction; either direction).
- **Pass mark:** in June and in July, the difference has the same sign and lies outside the middle 95% of 999
  shuffles of the Covered labels inside each country pair.

## T2b (gap 2). One Covered tendency for each bank

- **Tendency:** for a bank as first bank, the share of its earlier pairs that are Covered, smoothed with ten
  pseudo-pairs at the overall share; the same for a bank as last bank.
- **Model:** the chance that a new pair is Covered is a logistic function of the two tendencies (three fitted
  numbers). Fitted on pairs new in 16 to 31 May with tendencies from before 16 May, then applied to pairs new in
  June with tendencies from before June. Fitted again on pairs new in June, then applied to July.
- **Pass mark:** in June and in July, the expected number of Covered pairs is within 10% of the observed
  number, and in at least nine of ten groups of pairs ordered by predicted chance the observed number lies
  inside the 95% range around the expected number.
- **Also reported:** Covered pairs among the 1% of pairs with the highest predicted chance (the 19 November
  rankings found 205 and 270 of 959 in July).

## T4 (gap 4). Who becomes a victim

- **First:** whether the beneficiary text after the account line is the same every time an account receives.
- **Name key:** the first twelve letters or digits of the beneficiary text after the account line, line breaks
  and a leading `1/` removed.
- **Rule tested:** an account replacement scam copies a payee the sender already paid. The name key of the
  scam payment equals the name key of an earlier payee of the same sender that has a different account.
- **Control:** unlabelled payments of the same senders to a receiver account they had not paid before.
- **Pass mark:** the match holds for at least 90% of the labelled payments in June and in July, and for at most
  1% of the control.
- **Victim activity:** for each scam type, the median number of earlier payments of the victims, compared with
  two reference draws from the senders of the same customer type: every account equally likely, and every
  payment equally likely. The closer median on a logarithmic scale is reported.

## T5 (gap 5). An own amount level for each pair of sender and receiver

- **Base:** the expected log amount from the sender country and the two customer types, plus the level of the
  sender's bank, both learned before the test month (as in R006).
- **Added:** the pair's level, the average distance of its earlier payments from the base, as it is and shrunk
  towards zero with two pseudo-payments.
- **Payments:** unlabelled payments of the test month to a payee the sender paid before.
- **Pass mark:** on these payments, the share of variation explained rises by at least five percentage points
  in June and in July. Otherwise the gap is a stated limit.

## T6 (gap 6). Other-currency payments and the banks on their route, against chance

- **Share tested (R021):** among unlabelled payments in a currency other than the home currency of the first
  bank's country, the share whose route passes a bank in a country with that currency as home currency.
- **Chance:** the same share when each such payment takes the route of a random unlabelled payment with the
  same first-bank country and the same number of banks.
- **Pass mark:** the share is at least ten percentage points above chance in June and in July. Only then:
  whether passing such a bank tells which payments get another currency.

## T7 (gap 7). Hour shift and quietest days, country by country

- **Countries:** sender-bank countries with 5,000 or more payments before July and 1,000 or more in July.
- **Shift:** the whole number of hours, over the 168 hours of a week, that best moves the country's weekly
  profile onto the profile of the largest country.
- **Reported:** each country's shift; its two quietest days after the shift; the number of countries where
  12:00 to 18:00 is not busier than 00:00 to 06:00 before and after the shift.
- **Pass mark:** for at least 90% of the countries, the shift from May is within one hour of the shifts from
  June and from July, and the two quietest days are the same in the three months. Real time zones stay a
  stated limit.

## T8 (gap 8). Durations at slow banks

- **Routes:** unlabelled two-bank payments on bank pairs with five or more earlier payments. A pair is slow
  when its earlier median duration is 100 seconds or more.
- **Rule tested:** slow banks process in batches, so durations or completion times bunch.
  M1: the share of durations that are whole minutes (chance: 1 in 60). M2: the share of completion times
  (start plus duration) in the first minute after a five-minute clock mark (chance: 1 in 5).
- **Pass mark:** M1 or M2 is at least twice its chance value for slow pairs in May, June and July, and below
  1.5 times for fast pairs.
- **Also reported:** the typical error of the pair's earlier median duration, for short and long durations.

## V11. The receiver's country is drawn for the beneficiary's bank itself

Added on 28 November 2026 after T1 to T8 had run and before any version 11 file was generated.

- **Why.** T1 measured that a bank's busiest earlier receiver gets 17.0% of the bank's July payments and its
  ten busiest 41.7%. Version 10 gives 10.2% and 30.5% in its three runs. Version 10 draws the receiver's
  country from the sender's country and the country of the beneficiary's bank, and then an account of that
  bank, customer type and country. A bank's own mix of receiver countries is lost in the first of these two
  draws.
- **Change.** For a sender country and a bank with 20 or more payments before July, the receiver's country is
  drawn from the earlier payments of that sender country to that bank with probability n / (n + 10), where n
  is their number; otherwise it is drawn as in version 10. Nothing else changes. The parent is the version 10
  model and the fit uses payments before July only.
- **Pass mark,** on three files of 10,000,000 payments (seeds 2026, 7 and 42):
  1. the 26 structural checks pass;
  2. in July, S3 and S4 lie at most half as far from the file as in version 10 (S3 within 3.4 points of 17.0%,
     S4 within 5.6 points of 41.7%), and S1 and S2 stay within one point of the file;
  3. none of the 44 comparisons is worse than in version 10 by more than 0.2 percentage points.
- **If any part fails,** version 10 stays the reference and the change is reported as rejected.
- **Withdrawn target.** The earlier target, both country comparisons below one point, cannot be met by any
  generator: two files drawn from the same rules differ by 2.58 and 2.30 points on those comparisons
  (`outputs/final_round_20261128/comparison_noise_floor.json`).
