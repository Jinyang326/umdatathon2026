# Slides, version 5 (final round, draft of 28 November 2026)

`out/UMDAC_2026_PEARSEN_slides_v5.pdf` and `out/UMDAC_2026_PEARSEN_slides_v5.pptx`. Version 4 in `slides/v4/` is the
preliminary-round submission and stays unchanged. Version 5 starts from the same code and changes only the sentences
that the final-round tests made out of date ([reviews/final_round_results_20261128.md](../../reviews/final_round_results_20261128.md)).
The final-round format is not announced yet; the 19 slides are kept until it is.

| Slide | Change |
|---|---|
| 7 Routing | "Differs from reality": cover payments are typically used when the two banks cannot settle directly (Basel Committee, 2009), yet new pairs with an earlier two-bank route between the same banks are Covered more often (2.46% against 1.72%). "Limits": the start bank's earlier Covered share ranks new pairs (0.77% to 16.79%). The claim that the sending bank chooses the method for each payment is removed. |
| 9 Currency | "Limits": 80.8% of other-currency payments pass a bank of that currency's country, against 34.7% by chance. |
| 11 Time | "Differs from reality": Saudi Arabia's weekend is Friday and Saturday (Arab News, 2013); in the file every country is quiet on Saturday and Sunday. "Limits": the shifts match January time zones for 100 of 102 countries (IANA, 2026), so there is no summer time. |
| 13 Scams | "Our reading" cites the FDIC Office of Inspector General for mule accounts instead of UK Finance. "Limits": account replacement victims are active senders; how they are chosen is unknown. |
| 15 Rebuild | The two largest July gaps are set beside what chance alone gives (2.58 and 2.30); the clearest miss is the bank's busiest receiver (17.0% in the file, 10.1% in the rebuild). |
| 16 Limits | New pairs and scam victims: what the tests found. |
| 17 Conclusion | Next tests. |
| 18 Tools | The IANA time zone database was used only to read the hour shifts. |
| 19 References | Adds Arab News, the Basel Committee, the FDIC Office of Inspector General and IANA. Removes the references that no slide cites any more: Fedwire, FFIEC, PMPG 2026 and World Bank (the dashboards still cite Fedwire, PMPG 2026 and World Bank). |

## Build

```bash
cd slides/v5
python slides_more.py
soffice --headless --convert-to pdf out/UMDAC_2026_PEARSEN_slides_v5.pptx --outdir out
python ../../dashboard/v5/link_urls.py out/UMDAC_2026_PEARSEN_slides_v5.pdf
```

The new numbers are read from `outputs/final_round_20261128/` by `dashboard/v5/final_round_numbers.py`, which checks each of
them; a changed result stops the build.

## Changes on 29 November 2026 (Codex review and queue results)

- Slide 5: shares of July sender and receiver records. Slide 7: the comparison names an earlier two-bank route; "Our reading" names the saving of a standing arrangement; "Limits" gives the P2 ranking (area under the curve 0.83, start bank alone 0.78).
- Slide 10: "Differs from reality" compares the file's factor of 7.4 with US business and consumer cheques in 2021 (2.9 times; Board of Governors of the Federal Reserve System).
- Slide 11: Saudi banks work Sunday to Thursday (Saudi Central Bank rulebook) and the volume ignores Saudi and US bank holidays (test H1).
- Slides 13 and 16: account replacement victims are drawn in proportion to their payments (test P4); CEO victims are not explained. Slide 17: the next test is the receiver repair.
- Slide 19: Arab News replaced by the Saudi Central Bank; the Federal Reserve Payments Study added.
