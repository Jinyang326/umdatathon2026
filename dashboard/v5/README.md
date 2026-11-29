# Dashboards, version 5 (final round, draft of 28 November 2026)

`out/UMDAC_2026_PEARSEN_dashboards_v5.pdf`, 11 pages. Version 4 in `dashboard/v4/` is the preliminary-round submission and
stays unchanged. Version 5 starts from the same code and data and changes only what the final-round tests made out of
date ([reviews/final_round_results_20261128.md](../../reviews/final_round_results_20261128.md)).

| Page | Change |
|---|---|
| 3 Routing | "Banking practice": cover payments are typically used when the two banks cannot settle directly (Basel Committee, 2009); in the file new pairs with an earlier two-bank route between the same banks are Covered more often (2.46% against 1.72%). "Limits": the start bank's earlier Covered share ranks new pairs (0.77% to 16.79%). |
| 5 Currency | "Limits": the other currency is only partly explained; 80.8% of those payments pass a bank of a country with that currency, against 34.7% by chance. |
| 8 Time | "Limits": the shifts match January time zones for 100 of 102 countries (IANA, 2026), so there is no summer time. The footer definitions are shorter to make room for the reference. |
| 10 Scams | "Economic interpretation" cites the FDIC Office of Inspector General for mule accounts. "Limits": account replacement victims are about as active as the sender of a random payment. |

`final_round_numbers.py` reads the new numbers from `outputs/final_round_20261128/` and checks each of them. Only the merged
PDF is kept in Git; the build writes the page and chart files beside it.

```bash
cd dashboard/v5
python build_dashboards.py
```

## Changes on 29 November 2026 (Codex review and queue results)

- Header: "10 MILLION FICTITIOUS PAYMENTS, APRIL TO JULY 2023", with a check that it ends before the filter boxes.
- Page 3: earlier two-bank route; a standing arrangement saves choosing a method for each payment; P2 in "Limits".
- Page 5: the share in another currency rises with the number of banks (test P1: 6.0% with two, 11.9% with five or more).
- Page 6: the World Bank sentence is replaced by the Federal Reserve cheque comparison.
- Page 7: the card study (70% of manual credit card repayments below the full balance are round; Sakaguchi et al., 2020) replaces the red-flag sentence.
- Page 8: the Saudi Eid al-Adha bank holiday (test H1) replaces the Fedwire note.
- Page 10: account replacement victims drawn in proportion to their payments (test P4, Kolmogorov-Smirnov distance 0.057 against 0.061).

The [recovery follow-up](../../reviews/recovery_followup_20261129.md) also updates pages 1, 3 and 5.
Pages 1 and 3 give the Good–Toulmin count estimates at the observed July volume. Page 3 states the Covered
ranking gain when the first route is supplied. Page 5 gives the conditional currency-switch comparison.
