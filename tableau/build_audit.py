"""audit.csv for the Tableau audit page: aggregate results only (no payment rows, no bank codes, no account numbers).

Sections: results by feature group, structural checks of version 10, distribution comparisons against chance,
final-round tests, and the outside sources checked. Usage: python build_audit.py REPO OUTPUT_DIR
"""
import contextlib, csv, io, json, sys
from pathlib import Path

REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(REPO / 'dashboard/v5'))
with contextlib.redirect_stdout(io.StringIO()):
    import pages as P
import final_round_numbers as FR
R = REPO / 'outputs/final_round_20261128'
rows = []
def add(section, order, item, detail='', value='', comparison='', unit='', outcome='', link='', number=None):
    rows.append(dict(Section=section, Order=order, Item=item, Detail=detail, Value=value, Comparison=comparison, Unit=unit,
                     Outcome=outcome, Link=link, Number=('' if number is None else round(float(number), 4))))

CONF = {'exact': 'exact in the file', 'holds': 'holds in July', 'reading': 'our reading'}
for k, (group, rule, result, baseline, levels) in enumerate(P.STEPS, 1):
    add('1 Results by feature group', k, group, rule, result, baseline, '', ', '.join(CONF[x] for x in levels))

runs = {s: json.loads((REPO / f'outputs/generation_v10/final-{s}.json').read_text()) for s in (2026, 7, 42)}
for k, name in enumerate(runs[2026]['structural_checks'], 1):
    vals = [runs[s]['structural_checks'][name] for s in runs]
    # yes-or-no checks must be True; every other check is a count of errors that must be 0 (as the validator decides)
    ok = all((v is True) if name in ('expected_row_count', 'same_21_column_schema') else (not isinstance(v, bool) and v == 0) for v in vals)
    add('2 Structural checks of the rebuild', k, name.replace('_', ' ').capitalize(), 'three rebuilds, seeds 2026, 7 and 42',
        ' / '.join(str(v) for v in vals), 'True or 0 errors', '', 'passed in all three' if ok else 'failed')

noise = json.loads((R / 'comparison_noise_floor.json').read_text())
for k, r in enumerate(noise['rows'], 1):
    curve = r['comparison'].endswith('_cdf')
    if curve:
        detail = 'Largest difference between cumulative shares. Chance comes from the analytical two-sample Kolmogorov–Smirnov distribution.'
        unit = 'percentage points (maximum cumulative gap)'
    else:
        detail = 'Total variation across category shares. Chance comes from 20 pairs of random samples the same size as the file being compared.'
        unit = 'percentage points (total variation)'
    reference = '95th percentile' if curve else 'largest of 20'
    add('3 Distribution comparisons against chance', k, f"{r['period']}: {r['comparison'].replace('_', ' ')}",
        detail, f"{r['version_10_largest_of_three_runs']:.3f}",
        f"Typical {r['chance_typical']:.3f} pp, {reference} {r['chance_largest_of_20']:.3f} pp", unit,
        'above chance' if r['above_chance'] else 'within chance', '', r['version_10_largest_of_three_runs'])

TESTS = [
    ('T1', 'The receiver is drawn at the beneficiary bank, by popularity', 'none of three mechanisms meets S1, S3 and S4 within one point', 'not passed'),
    ('T2a', 'Pairs with an earlier two-bank route are Covered less often', f'more often: {FR.NEW_DIRECT}% against {FR.NEW_NO_DIRECT}% in July', 'rejected'),
    ('T2b', 'One Covered tendency for each bank', f'the start bank ranks new pairs: {FR.NEW_LOW}% to {FR.NEW_HIGH}% Covered', 'not passed'),
    ('T4', 'Account replacement scams copy the name of an earlier payee', '0 of 649 go to an account the sender paid before; names do not match', 'rejected'),
    ('T5', 'Each sender and receiver pair has its own amount level', 'no level beyond the rule', 'rejected'),
    ('T6', 'Another currency is the currency of a country on the route', f'{FR.CUR_SHARE}% against {FR.CUR_CHANCE}% by chance in July', 'passed'),
    ('T7', 'One whole-hour shift per country, the same quiet days', f'shifts match January time zones in {FR.TZ_JANUARY} of {FR.TZ_COUNTRIES} countries', 'passed'),
    ('T8', 'Durations at slow bank pairs come in batches', 'no batches', 'rejected'),
    ('T9', 'Why the rebuild spreads payments over too many receivers', '18.28% of receiver addresses show no country', 'explained in part'),
    ('V11', 'Generator: the receiver country drawn for the bank itself', 'busiest receiver 10.69% to 10.72% against 13.6% needed', 'rejected'),
    ('H1', 'Payments fall on 2023 bank holidays', f'on the {FR.H1_DATES} dates tested, no drop beyond other countries; Saudi Eid al-Adha working days {min(FR.SA_EID):.2f} to {max(FR.SA_EID):.2f} times nearby weeks', 'rejected'),
    ('P1', 'A feature tells which payments get another currency', f'number of banks: {FR.CUR_TWO_BANKS:.1f}% with two, {FR.CUR_FIVE_BANKS:.1f}% with five or more', 'passed'),
    ('P2', 'Information known before the first payment ranks new Covered pairs', f'area under the curve {FR.AUC_ALL:.3f} against {FR.AUC_START:.3f}; top group {FR.TOP_ALL}% against {FR.TOP_START}%', 'not passed'),
    ('P4', 'Account replacement victims with an ordinary payment are drawn in proportion to their payments', f'Kolmogorov-Smirnov distance {FR.KS_AR_B} against {FR.CRIT_AR_B} (businesses), {FR.KS_AR_I} against {FR.CRIT_AR_I} (individuals)', 'passed'),
    ('P4', 'The same draw with every labelled payment', f'businesses {FR.KS_AR_B_ALL} against {FR.CRIT_AR_B_ALL} ({FR.N_AR_B_ALL} payments); individuals still pass', 'not passed: the result is sensitive'),
    ('P4', 'CEO scam victims follow one of four draws', 'closest: square root of payments, 0.147 against 0.045', 'not passed'),
    ('P5', 'Generator: receivers chosen before their address shows a country', f'busiest receiver {min(FR.TOP1_P5):.2f}% to {max(FR.TOP1_P5):.2f}% against 17.00%; country gaps grow by up to {FR.P5_WORSE:.3f} points', 'not adopted'),
    ('P5b', "Generator: P5 with each receiver's home country and blank-address rate", f'busiest receiver {min(FR.TOP1_P5B):.2f}% to {max(FR.TOP1_P5B):.2f}%; country gaps grow by up to {FR.P5B_WORSE:.3f} points', 'not adopted'),
    ('RH', "Generator: the receiver's country read from its earlier addresses (card committed with its results)", f'busiest receiver {min(FR.TOP1_RH):.2f}% to {max(FR.TOP1_RH):.2f}%; country gaps grow by up to {FR.RH_WORSE:.2f} points', 'not adopted'),
]
currency, receiver = FR.CURRENCY_SWITCH, FR.RECEIVER_RANKING
covered, route_score = FR.COVERED_FOLLOWUP, FR.COVERED_AFTER
pairs, receiver_links = FR.PAIR_FORECAST, FR.RECEIVER_LINK_FORECAST
TESTS += [
    ('Follow-up', 'Route composition improves the currency-switch estimate',
     f"July log loss {currency['country and route composition']:.4f} versus {currency['country and bank count']:.4f} from country and bank count",
     'conditional improvement'),
    ('Follow-up', "Sender country improves the bank's most frequent receiver as a prediction",
     f"July top pick: {receiver['context_top1'] / receiver['payments']:.2%} with country versus {receiver['bank_top1'] / receiver['payments']:.2%} without it",
     'rejected overall'),
    ('Follow-up', 'New Covered pairs ranked using their first observed route',
     f"July AUC {route_score['auc_july']:.3f}; {route_score['top_group_precision']:.1%} Covered in the top {covered['july_covered']:,} pairs",
     'conditional improvement'),
    ('Follow-up', 'Earlier frequencies estimate the count of new bank pairs at a supplied volume',
     f"July estimate {pairs['estimated_new_pairs']:,} against {pairs['actual_new_pairs']:,} in the file",
     'aggregate estimate'),
    ('Follow-up', 'Earlier frequencies estimate the count of new bank–receiver links',
     f"July estimate {receiver_links['estimated_new_pairs']:,} against {receiver_links['actual_new_pairs']:,} in the file",
     'aggregate estimate'),
]
for k, (tid, what, result, outcome) in enumerate(TESTS, 1):
    add('4 Final-round tests', k, f'{tid}  {what}', '', result, '', '', outcome)

SOURCES = [
    ('ISO 13616-2 (2007)', 'the bank identifier has a fixed length and position in the IBAN', 'https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf'),
    ('FATF Recommendation 16', 'the originator and beneficiary details that travel with a wire transfer', 'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382'),
    ('PMPG (2019)', 'name and address lines of 33 usable characters after the line number', 'https://www.swift.com/sites/default/files/documents/pmpg_structured_customer_data_mpg.pdf'),
    ('PMPG (2026)', 'most commercial payments are settled with the serial method', 'https://swift.com/swift_resource/252248'),
    ('Basel Committee (2009)', 'cover is used when the two banks cannot settle directly', 'https://comptrollerofthecurrency.gov/news-issuances/bulletins/2009/bulletin-2009-36b.pdf'),
    ('Sankar (2009)', 'cover sends the customer message straight to the beneficiary bank to speed up the payment', 'https://www.theglobaltreasurer.com/2009/05/26/swift-message-mt202-cov-what-are-the-background-and-impact-points-for-banks/'),
    ('ECB, Our money', 'the euro is legal tender in 21 of the 27 EU member states', 'https://ecb.europa.eu/euro/intro/html/index.en.html'),
    ('ECB, reference rates', 'reference rates are published on working days, except TARGET closing days', 'https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html'),
    ('Federal Reserve Payments Study (2021 data)', 'business cheques average 2.9 times consumer cheques', 'https://www.federalreserve.gov/paymentsystems/frps-dfips-cy-2021.htm'),
    ('Sakaguchi, Gathergood and Stewart (2020)', '70% of manual credit card repayments below the full balance are round', 'https://nottingham.ac.uk/cedex/documents/papers/cedex-discussion-paper-2020-20.pdf'),
    ('NIST/SEMATECH, lognormal', 'many small effects that multiply give a lognormal distribution', 'https://itl.nist.gov/div898/handbook/apr/section1/apr164.htm'),
    ('Saudi Central Bank rulebook', 'remittance centres work Sunday to Thursday', 'https://www.rulebook.sama.gov.sa/en/node/1835'),
    ('Saudi Expatriates (2023)', 'Saudi Central Bank Eid al-Adha holiday, 23 June to 1 July 2023', 'https://saudi-expatriates.com/2023/03/central-bank-announces-ramadan-working-hours-eid-al-fitr-holidays.html'),
    ('US Office of Personnel Management', '2023 federal holidays: 29 May, 19 June, 4 July', 'https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/'),
    ('National Weather Service', '2023 United States clock changes on 12 March and 5 November', 'https://www.weather.gov/fwd/astrodata'),
    ('IANA time zone database 2026f', 'used only to read the hour shifts', 'https://www.iana.org/time-zones'),
    ('Nilsson et al. (2022)', 'long processing times come mainly from time at the beneficiary bank', 'https://www.bis.org/cpmi/publ/swift_gpi.pdf'),
    ('FDIC Office of Inspector General', 'criminals use money mule accounts to hide their identity', 'https://www.fdicoig.gov/public-service-alert-money-mules'),
    ('UK Finance (2026)', '9.7 payments per romance scam case; trust built over a period', 'https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf'),
    ('Swift Payment Controls (2025)', 'repeats of the same amount and currency checked within 1 or 24 hours', 'https://www.swift.com/swift-resource/222941/download'),
    ('The Irish Times (2025)', 'USD 280 credited as USD 81 trillion after 15 pre-filled zeros', 'https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss'),
]
for k, (name, claim, url) in enumerate(SOURCES, 1):
    add('5 Outside sources (opened 28 and 29 November 2026)', k, name, claim, '', '', '', 'the source states the claim', url)
add('5 Outside sources (opened 28 and 29 November 2026)', len(SOURCES) + 1, 'Good & Toulmin (1956)',
    'Estimates the number of unseen categories at a specified sample size. Applied here to earlier payment frequencies.',
    outcome='statistical method', link='https://doi.org/10.1093/biomet/43.1-2.45')

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / 'audit.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(len(rows), 'audit rows')
