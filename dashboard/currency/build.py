"""Rebuild the Currency dashboard from the aggregate files in data/. No raw payment data is read.

The page uses the shared layout in ../layout.py: three columns, one for each finding (number, rule, confidence, graph), then the limits.
Needs reportlab and pypdfium2."""
from pathlib import Path
import csv, json, sys

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from layout import *

D = P / 'data'

# ---------------------------------------------------------------- numbers, all from data/
N = {k: v['value'] for k, v in json.loads((D / 'currency_numbers.json').read_text()).items()}        # numbers of the two currency notebooks, each with its sentence
R = {k: v['value'] for k, v in json.loads((D / 'rate_of_the_day_numbers.json').read_text()).items() if k != 'what'}     # numbers of the notebook on the exchange rate of the day
L = {r['metric']: r for r in csv.DictReader((D / 'results_ledger_currency.csv').open())}              # the two rows of the results table of the final notebook
conv = L['Conversion-count accuracy']; first = L['First-bank currency accuracy']
conv_right, conv_all, conv_guess = int(float(conv['numerator'])), int(conv['denominator']), 100 * float(conv['baseline'])
conv_wrong = int(float(conv['errors'])); assert conv_wrong == conv_all - conv_right
conv_share = 100 * conv_right / conv_all; assert 99.9995 <= conv_share < 99.99955, 'the headline 99.9995% no longer fits'
july_home = 100 * float(first['value'])
assert round(july_home, 1) == N['july_home_currency_percent'], 'the notebook and the results table disagree on the July share'
countries, currencies = N['countries_and_home_currencies']
explanations = N['simpler_explanations_right_percent']; shares = N['currency_of_payment_percent']
assert abs(sum(v for _, v in shares) - 100) < 0.11 and explanations[-1][1] == max(v for _, v in explanations)
missing = N['sender_bank_missing']; low_c, high_c, n_c = N['other_currency_by_country_percent']
habit_countries, habit_corr = N['july_country_habit']
right_all, n_all = N['right_with_home_currencies']
half = R['half_test_round_percent']; rates = R['rates_worked_out']; size = R['size_of_the_rate']
same = R['half_test_on_the_same_payments']                 # the two rates tried on the same payments
assert round(100 * same['same_day_round_payments'] / same['payments_tested'], 1) == same['same_day_rate'] == half['same_day_rate'], 'the same-day share on the same payments does not fit'
assert round(100 * same['day_before_round_payments'] / same['payments_tested'], 1) == same['rate_of_the_day_before'] == half['rate_of_the_day_before'], 'the day-before share on the same payments does not fit'
assert size['fixed'] + size['digits_only'] == size['tested']


# ---------------------------------------------------------------- the three graphs
def explanations_chart(p, x0, y0, w, h):
    """Payments with three banks or more: share for which each explanation gives the recorded number of conversions."""
    x, y = heading(p, x0, y0, w, '01  Only currency borders give the recorded conversions',
                   f"Share of the {N['payments_three_banks_or_more']:,} payments with three banks or more for which an explanation gives the recorded number. Whole file.")
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (OTHER, 'Simpler explanations')])
    names = ['Only the two ends of the route matter', 'Each extra bank adds one conversion', 'Each country border adds one conversion', 'Each change of home currency adds one conversion']
    assert len(names) == len(explanations) and explanations[-1][0] == 'Each change of currency zone adds one conversion'
    rows = [(name, v, f'{v:.4f}%' if v > 99.9 else f'{v:.1f}%', RULES if i == len(names) - 1 else OTHER) for i, (name, (_, v)) in enumerate(zip(names, explanations))]
    bars(p, x, y + 36, w - 40, rows, 100, pitch=58, bar=18)
    caption(p, x0, y0, w, h, f'Over all payments the rule gives the recorded number for {right_all:,} of {n_all:,}. The {countries} countries have {currencies} home currencies.', 2)


def currency_chart(p, x0, y0, w, h):
    """Which currency a payment is in, against the home currency of the country of the first bank on its route."""
    x, y = heading(p, x0, y0, w, "02  The first bank's home currency, then euro and US dollars",
                   'Share of payments without a label by the currency they are in. Whole file.', 1)
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (OTHER, 'Another currency')])
    rows = [(name, v, f'{v:.1f}%', RULES if i == 0 else OTHER) for i, (name, v) in enumerate(shares)]
    bars(p, x, y + 36, w - 40, rows, 100, pitch=52, bar=18)
    caption(p, x0, y0, w, h, f'By country, the share of other currencies runs from {low_c}% to {high_c}% ({n_c} countries). A country keeps its share: before July and in July the shares '
                             f'of {habit_countries} countries have a correlation of {habit_corr} (1 = a perfect match).', 3)


def rate_chart(p, x0, y0, w, h):
    """Share of round amounts when payments are converted back into their own currency: with the rate of the same day, of the day before, and with no conversion."""
    x, y = heading(p, x0, y0, w, '03  Only the rate of the same day makes the amounts round',
                   f"Share of round amounts among payments in other currencies, converted back into their own currency. Both rates are tried on the same {same['payments_tested']:,} payments.")
    legend(p, x, y + 10, [(RULES, 'Recovered rule'), (FILE, 'Actual'), (OTHER, 'Other rates')])
    rows = [('With the rate of the same day', half['same_day_rate'], f"{half['same_day_rate']:.1f}%", RULES),
            ('US dollar payments, which need no rate', half['us_dollar_payments'], f"{half['us_dollar_payments']:.1f}%", FILE),
            ('With the rate of the day before', half['rate_of_the_day_before'], f"{half['rate_of_the_day_before']:.1f}%", OTHER),
            ('With no conversion', half['no_conversion'], f"{half['no_conversion']:.1f}%", OTHER)]
    bars(p, x, y + 36, w - 40, rows, 15, pitch=58, bar=18)
    caption(p, x0, y0, w, h, f"Rates were worked out for {rates['pairs_of_currency_and_day']:,} pairs of a currency and a day, in {rates['currencies']} currencies: "
                             f"{rates['percent']}% of payments have a known rate. The rate also changes on Saturdays and Sundays.", 3)


# ---------------------------------------------------------------- the page
dashboard(P, 'currency_dashboard', 'CURRENCY',
          'The route explains both the conversions and the currency of a payment',
          'One conversion is counted each time the route enters a country with another home currency, and the amounts fit one exchange rate per day for each currency.',
          [dict(head='1   CONVERSIONS',
                number=f'{conv_share:.4f}%',
                rule='of July payments get the recorded number of **conversions** from one rule: one conversion each time the route enters a country with another '
                     f'**home currency**. The **number of banks** alone gives {conv_guess:.1f}%.',
                tag=('holds', 'HOLDS IN JULY', f'home currencies from before July; {conv_wrong} of {conv_all:,} wrong'),
                graph=('graph_01_explanations_for_conversions', explanations_chart)),
           dict(head='2   CURRENCY OF THE PAYMENT',
                number=f'{shares[0][1]}%',
                rule="of payments are in the **home currency** of the country of the **first bank** on the route. When the route leaves out the sender's bank, the first bank "
                     f"still gives {missing['first_bank_percent']}%, and the **sender's bank** only {missing['sender_bank_percent']}%.",
                tag=('holds', 'HOLDS IN JULY', f'July: {july_home:.1f}%, with home currencies from before July'),
                graph=('graph_02_currency_of_a_payment', currency_chart)),
           dict(head='3   THE EXCHANGE RATE',
                number=f"{half['same_day_rate']:.1f}%",
                rule='of payments in other currencies are **round amounts** when converted back with the rate of the **same day**. With the rate of the **day before**, '
                     f"{half['rate_of_the_day_before']}% are. This fits **one exchange rate per day** for each currency.",
                tag=('holds', 'HOLDS ON UNUSED PAYMENTS', 'rates from one half, tested on the other'),
                graph=('graph_03_rate_of_the_day', rate_chart))],
          f"**Home currencies** and **exchange rates** are worked out from the payments; they are not given in the file. The rule does not say which payments are the "
          f"{100 - shares[0][1]:.1f}% in another currency, only that each country has its own share. For {size['digits_only']} of {size['tested']} currencies only the digits of the "
          f"rate are known, not its size, and currencies with few payments a day ({R['payments_without_a_rate_percent']}% of payments) have no rate.",
          "**Home currency** of a country = the most frequent currency of payments whose route starts there. **Round amount** = one digit followed only by zeros, such as 300 or 5,000. "
          + SOURCE)
