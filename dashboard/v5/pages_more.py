"""Version 4 of the seven further dashboard pages: Parties, Party details, Time, Institutions, Amounts II, Scams, Payment errors.
The numbers come from numbers_more.py (the aggregate data of each group, with the checks of version 3); the rival test summary from
outputs/rival_tests_and_column_sweep/summary.json. Same layout as pages.py (layout_v4.page)."""
import math
from pages import *
import numbers_more as NM
import final_round_numbers as FR

_july_romance = json.loads((Path(__file__).resolve().parents[2] / 'outputs/generation_v10/final-2026.json').read_text())['metrics']['july']['source']
_payee = json.loads((Path(__file__).resolve().parents[2] / 'outputs/generation_v10/payee_history.json').read_text())['july']
PAYEE_RETURN = 100 * _payee['known_edge'] / _payee['known']
PAYEE_TOP = 100 * _payee['top1'] / _payee['known']


def pct(v): return '100%' if v == 100 else ('0%' if v == 0 else (f'{v:.2f}%' if v < 1 else f'{v:.1f}%'))
def vbars(p, left, right, top, bottom, cats, series, ceiling, ticks, fmt=lambda t: f'{t}%', bar=22, label=lambda v: f'{v:.1f}', label_series=None):
    """Vertical grouped bars. cats: names; series: [(colour, [value per category])]."""
    Y = lambda v: bottom - (bottom - top) * v / ceiling
    axis_y(p, left, right, Y, ticks, fmt)
    slot = (right - left) / len(cats); k = len(series)
    for i, name in enumerate(cats):
        cx = left + slot * (i + 0.5)
        for s, (col, vals) in enumerate(series):
            bx = cx - k * (bar + 2) / 2 + s * (bar + 2)
            p.box(bx, Y(vals[i]), bar, bottom - Y(vals[i]), col, 2)
            if label_series is None or s in label_series: text(p, bx + bar / 2, Y(vals[i]) - 5, label(vals[i]), 10.5, NAVY, True, 'middle')
        text(p, cx, bottom + 17, name, 11, GREY_T, anchor='middle')
    return Y

# ================================================================ PARTIES (R012)
PA = NM.parties(SRC2)
SND, RCV = PA.SENDER, PA.RECEIVER
def stays(role, attr):
    r = PA.same[role, attr]; return 100.0 if r['conflicting_keys'] == 0 else r['stable_key_percent']

def pa_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '01  Customer type and country never change; the bank and the text can',
                   'Share of accounts seen at least twice with no change. Whole file.', 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule: sender'), (LIGHT_O, 'receiver'), (BLUE, 'The file: sender'), (LIGHT_B, 'receiver')], 11.5)
    gs = [(name, [stays(SND, a), stays(RCV, a)], 'the rule' if a in ('type', 'country') else None, (ORANGE, LIGHT_O) if a in ('type', 'country') else None)
          for name, a in (('Customer type', 'type'), ('Country named in the details', 'country'), ('Bank of the customer', 'bank'), ('Exact text of the details', 'details'))]
    pair_bars(p, x, y + 28, w - 36, gs, (BLUE, LIGHT_B), pitch=62, bar=13, fmt=pct)
    caption(p, x0, y0, w, h, f'{PA.n_sender:,} sender and {PA.n_receiver:,} receiver accounts seen at least twice. Unlike type and country, the exact **text** of the details changes.', 2)

def pa_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, "02  In July, the account, not its bank, gives the country",
                   f"{PA.r_account['eligible']:,} July receiver records of accounts seen before July: share given the correct country.")
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Baselines (simpler rules)')])
    hbars(p, x, y + 34, w - 36, [("The account's earlier payments", 100, '100%', ORANGE),
                                 ('The most common country at its bank', PA.r_bank['match_percent'], f"{PA.r_bank['match_percent']:.1f}%", SOFT),
                                 ("The most common country in its bank's country", PA.r_bank_country['match_percent'], f"{PA.r_bank_country['match_percent']:.1f}%", SOFT)],
          pitch=70, bar=26)
    caption(p, x0, y0, w, h, "For a sender, all three ways are correct, because a sender's details name the country of its bank (Party details, page 2).", 2)

def pa_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  Only receiver numbers that are not IBANs appear at more than one bank',
                   'Accounts seen twice or more that appear at several banks.', 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule: never at more than one bank'), (BLUE, 'Non-IBAN receiver numbers')])
    rows = []
    for name, role, kind in (('Receiver, other account number', RCV, PA.OTHER_FORM), ('Receiver, IBAN', RCV, PA.IBAN),
                             ('Sender, other account number', SND, PA.OTHER_FORM), ('Sender, IBAN', SND, PA.IBAN)):
        r = PA.form[role, kind]; v = 100 * r['bank_conflicting_keys'] / r['repeated_keys']
        rows.append((name, v, pct(v), BLUE if (role, kind) == (RCV, PA.OTHER_FORM) else ORANGE, f"{r['bank_conflicting_keys']:,} of {r['repeated_keys']:,}"))
    hbars(p, x, y + 30, w - 36, rows, 30, pitch=58, bar=18)
    bj = PA.bank_july
    caption(p, x0, y0, w, h, f"In July the account's earlier bank is correct for {100 * bj['matches'] / bj['eligible_predictions']:.1f}% of receiver records "
                             f"({bj['matches']:,} of {bj['eligible_predictions']:,}) and for every sender record.", 2)

page(OUT, 'parties_v4', 'PARTIES',
     'Account histories across repeated payments',
     f'Customer type and country stayed fixed across {PA.n_type:,} repeated account profiles',
     'For previously seen receivers, the earlier country matched every July record. Only non-IBAN receiver numbers appeared at multiple banks.',
     [('WHEN', 'an account number was **seen before**, as a sender or as a receiver'),
      ('THEN', 'it keeps its **customer type** and **country**, and its **bank**, except receiver numbers that are not IBANs'),
      ('JULY TEST', f"**{PA.r_account['matches']:,} of {PA.r_account['eligible']:,}** receiver countries correct; no change of type"),
      ('BASELINE', f"the most common country at the receiver's bank: {PA.r_bank['match_percent']:.1f}% correct")],
     (['exact', 'holds'], f'{PA.n_type:,} accounts seen twice or more'),
     [('parties_v4_chart_01', pa_chart1), ('parties_v4_chart_02', pa_chart2), ('parties_v4_chart_03', pa_chart3)],
     [('ECONOMIC INTERPRETATION', "A bank can reuse an account's customer record across payments. A generator that gives each account one fixed profile would do the same."),
      ('BANKING PRACTICE', 'An IBAN carries the bank identifier at a fixed place (ISO, 2007), so it cannot move bank, and in the file none does. '
                                              f'Yet {PA.changed:,} receiver numbers in other formats appear at more than one bank.'),
      ('LIMITS', f"Earlier records give the type of {PA.cover(RCV, 'type'):.1f}% of July receiver records. Among known senders, {PAYEE_RETURN:.2f}% of July payments went to a pre-July payee. The sender's most frequent payee was right {PAYEE_TOP:.2f}% of the time.")],
     '**Account** = an account number as written, counted apart as a sender and as a receiver. **IBAN** = the international format of an account number. '
     '**Real-world source:** International Organization for Standardization. (2007). ISO 13616-2:2007 Financial services: International bank '
     'account number (IBAN), Part 2 [Preview]. https://webstore.ansi.org/preview-pages/ISO/preview_ISO+13616-2-2007.pdf')

# ================================================================ PARTY DETAILS (R009, R010)
PD = NM.party_details(SRC2)
def pd_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, "01  The sender's details name its bank's country; the receiver's do not",
                   'Details that name one country, by the country named.', 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule'), (BLUE, 'Actual'), (SOFT, 'Baseline: countries paired by chance')])
    r_own = 100 * PD.r_match / PD.r_scope; r_snd = 100 * PD.r_sender_bank / PD.r_scope
    yy = hbars(p, x, y + 30, w - 36, [("Sender details: the country of the sender's bank", 100, '100%', ORANGE)], pitch=62, bar=14)
    pair_bars(p, x, yy, w - 36, [("Receiver details: the country of the receiver's bank", [r_own, PD.chance]),
                                 ("Receiver details: the country of the sender's bank", [r_snd, PD.chance_sender])],
              (BLUE, SOFT), pitch=70, bar=14, fmt=pct)
    caption(p, x0, y0, w, h, f"{PD.s_match:,} of {PD.s_scope:,} sender details; {PD.r_match:,} of {PD.r_scope:,} receiver details. "
                             f"Each of the {PD.accounts['groups']:,} receiver accounts names **one country** every time.", 3)

def pd_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '02  Bank countries from Z to A meet receiver countries from A to Z',
                   "The 16 largest bank countries and their receivers' most common country.", 1)
    c2, c3 = x + 196, x0 + w - 18; hy = y + 14
    text(p, x, hy, "RECEIVER'S BANK IS IN", 10, GREY_T, True); text(p, c2, hy, 'RECEIVERS MOST OFTEN IN', 10, GREY_T, True); text(p, c3, hy, 'SHARE', 10, GREY_T, True, 'end')
    p.line(x, hy + 7, c3, hy + 7, RULE, 1)
    for i, row in enumerate(PD.ladder):
        yy = hy + 23 + 16 * i; code, tag_ = row['bank_country'], row['most_common_tag']
        end = text(p, x, yy, code, 11.5, BLUE, True); text(p, end + 6, yy, PD.COUNTRY[code], 11.5, NAVY, fit=c2 - end - 14)
        end = text(p, c2, yy, tag_, 11.5, ORANGE, True); text(p, end + 6, yy, PD.COUNTRY[tag_], 11.5, NAVY)
        text(p, c3, yy, f"{PD.partner[code]['share_percent']:.0f}%", 11.5, GREY_T, anchor='end')
    caption(p, x0, y0, w, h, f'**Correlation** of the two places: **{PD.link:.2f}**; after shuffling the countries: {abs(PD.link_shuffled):.2f}.', 1)

def pd_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  Only a cut after 33 characters fits every block',
                   'Checked blocks that do not fit, by the place where a long line is cut.', 1)
    legend(p, x, y + 12, [(ORANGE, 'Cut after 33 (the rule)'), (SOFT, 'Other places')])
    left, right, top, bottom = x + 46, x0 + w - 18, y + 40, y0 + h - 96
    cuts = (32, 33, 34, 35); top_v = 60000
    Y = lambda v: bottom - (bottom - top) * v / top_v
    axis_y(p, left, right, Y, (0, 20000, 40000, 60000), lambda t: f'{t // 1000}k' if t else '0')
    slot = (right - left) / 2; bar = 34
    for i, (name, b) in enumerate((('Business names', PD.names), ('Addresses', PD.addresses))):
        cx = left + slot * (i + 0.5)
        for k, c in enumerate(cuts):
            miss = b['checked'] - b[f'fit_cut_{c}']; bx = cx - 2 * (bar + 4) + k * (bar + 4)
            p.box(bx, Y(miss), bar, max(bottom - Y(miss), 1.5), ORANGE if c == 33 else SOFT, 2)
            text(p, bx + bar / 2, Y(miss) - 5, f'{miss / 1000:.1f}k' if miss else '0', 10.5, NAVY, True, 'middle')
            text(p, bx + bar / 2, bottom + 15, str(c), 10.5, ORANGE if c == 33 else GREY_T, c == 33, 'middle')
        text(p, cx, bottom + 32, f"{name} ({b['checked']:,})", 11.5, NAVY, True, 'middle')
    caption(p, x0, y0, w, h, 'Example: a 40-character line whose 33rd character is a space is cut there; the space is dropped and 39 characters remain.', 2)

page(OUT, 'party_details_v4', 'PARTY DETAILS',
     'Countries in names and addresses',
     'Every identifiable sender address names the sending bank\'s country',
     'Receiver countries followed an alphabetical pattern across banks. The token fields reproduced the text, and a 33-character break matched the checkable long lines.',
     [('WHEN', 'the details name **one country**, or a line in a fixed layout is too long'),
      ('THEN', "a sender's country is **its bank's country**; a receiver's is fixed per account; long lines are **cut after 33**"),
      ('JULY TEST', f"the cut fits **{PD.names['checked_july']:,} of {PD.names['checked_july']:,}** July name blocks; ladder correlation {PD.link_july:.2f}"),
      ('BASELINE', f"receivers name their bank's country in {pct(100 * PD.r_match / PD.r_scope)}; chance gives {PD.chance:.2f}%")],
     (['exact', 'reading'], 'why the alphabet order exists is our reading'),
     [('party_details_v4_chart_01', pd_chart1), ('party_details_v4_chart_02', pd_chart2), ('party_details_v4_chart_03', pd_chart3)],
     [('ECONOMIC INTERPRETATION', "A sending bank knows its own customer; the beneficiary's bank verifies the beneficiary's identity if it has not been verified before (FATF, n.d.). Copying the bank's country into the sender address would also fit the records."),
      ('BANKING PRACTICE', 'The cut after 33 matches the numbered Swift MT line: a line number, a slash and up to 33 characters (PMPG, 2019). '
                                              'The alphabetical pattern suggests an ordering choice in the generator.'),
      ('LIMITS', f"Checkable name blocks account for {100 * PD.names['checked'] / PD.N['party_texts']:.1f}% of all party texts. The ladder is strong for accounts with "
                 f"51 payments or more (correlation {PD.activity['51 or more']:.2f}) and weak for accounts with one payment ({PD.activity['1']:.2f}).")],
     '**Details** = the name and address text of a sender or receiver. **Ladder correlation** = correlation between the places of two countries in the alphabet (0 none, 1 perfect). '
     '**Real-world sources:** Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382 ; '
     'Payments Market Practice Group. (2019). Structured ordering and beneficiary customer data in payments. https://www.swift.com/sites/default/files/documents/pmpg_structured_customer_data_mpg.pdf')

# ================================================================ TIME (R013, R022)
TI = NM.time(SRC2)
import json as _json
WV = _json.loads((REPO / 'outputs' / 'r022' / 'weekly_volume.json').read_text())          # R022: weekly round totals
WV_OTHER = [v for k, v in WV['other_weekday_mean_abs'].items() if not k.startswith('The rule')]
def ti_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, f"01  Every weekday is about {TI.W['july']:.1f} times a weekend day",
                   'Payments per day; 1 = an average weekend day.', 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule: before July (8 weeks)'), (BLUE, 'July (4 weeks)'), (SOFT, 'Weekend day = 1')], 11.5)
    left, right, top, bottom = x + 22, x0 + w - 18, y + 40, y0 + h - 60
    Y = vbars(p, left, right, top, bottom, [d[:3] for d in TI.DAYS], [(ORANGE, TI.before), (BLUE, TI.july)], 4, (0, 1, 2, 3, 4), str, bar=20,
              label=lambda v: f'{v:.2f}', label_series=(1,))
    p.line(left, Y(1), right, Y(1), SOFT, 2, [5, 4])
    jw = TI.july_weeks
    caption(p, x0, y0, w, h, f"Full weeks only. Before July {TI.W['before_july']:.2f}; each July week {min(jw):.2f} to {max(jw):.2f}.", 1)

def ti_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, "02  Each week's count lies close to a round total",
                   'Thousands of payments per week; week boundary chosen before July.', 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule: round target'), (BLUE, 'The file'), (LIGHT, 'July weeks')], 11.5)
    left, right, top, bottom = x + 30, x0 + w - 16, y + 46, y0 + h - 82
    slot = (right - left) / 13
    p.box(left + slot * 9, top - 6, slot * 4, bottom - top + 6, LIGHT)
    Y = vbars(p, left, right, top, bottom, [str(i + 1) for i in range(13)], [(ORANGE, [v / 1000 for v in WV['targets']]), (BLUE, [v / 1000 for v in WV['weeks']])],
              1300, (0, 400, 800, 1200), str, bar=11, label=lambda v: f'{v:,.0f}', label_series=(0,))
    text(p, (left + right) / 2, bottom + 32, 'Week (10 to 13 in July)', 11, GREY_T, anchor='middle')
    caption(p, x0, y0, w, h, f"Within {WV['max_pct_before_july']:.2f}% before July, {WV['max_pct_july']:.2f}% in July; targets add up to {WV['targets_sum']:,}. "
                             f"Other start days: {min(WV_OTHER):,.0f} to {max(WV_OTHER):,.0f} payments off a round total (chance: 12,500).", 2)

def ti_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  One shared pattern, shifted by whole hours, fits almost as well as each country\'s own',
                   f"Share of July payments a pattern from before July places in another hour of the week. Lower is better. {TI.G['groups']} sender countries.", 2)
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Baselines and rivals')], 11.5)
    C = TI.C
    yy = hbars(p, x, y + 30, w - 36, [('One worldwide pattern', C['Global earlier profile'], f"{C['Global earlier profile']:.1f}%", SOFT),
                                      ('Shared pattern, shifted inside the day', C['Shared template / within-day shift'], f"{C['Shared template / within-day shift']:.1f}%", SOFT),
                                      ('Shared pattern, shifted along the week', C['Shared template / whole-week shift'], f"{C['Shared template / whole-week shift']:.1f}%", ORANGE),
                                      ("Rival: each country's own pattern", C['Own earlier 168-slot profile'], f"{C['Own earlier 168-slot profile']:.1f}%", SOFT)],
               ceiling=25, pitch=44, bar=14)
    text(p, x, yy + 6, 'SHIFT AGAINST THE UNITED STATES', 10.5, GREY_T, True)
    for k, hrs in enumerate(sorted(TI.earlier)):
        end = text(p, x, yy + 26 + 17 * k, f'{hrs} hours earlier', 11.5, NAVY, True)
        text(p, end + 8, yy + 26 + 17 * k, ', '.join(TI.earlier[hrs]), 11, GREY_T, fit=x0 + w - 18 - end - 8)

page(OUT, 'time_v4', 'TIME',
     'Hourly payment counts and complete weeks',
     f'Local time shifts explain {TI.explained:.1f}% of variation in July hourly counts when country totals are known',
     f'One common clock explained {TI.explained_one:.1f}%. A separate count of complete weeks placed payment totals close to multiples of 50,000.',
     [('WHEN', 'a payment is sent from a **sender country**'),
      ('THEN', "its hour follows **one shared weekly pattern**, shifted by **whole hours** for each country; each week's total is close to a **round number**"),
      ('JULY TEST', f"**{TI.explained:.1f}%** of hourly differences explained ({TI.countries_of_day_check} countries); each July week within {WV['max_pct_july']:.2f}% of its round total"),
      ('BASELINE', f'the same pattern without the shift: {TI.explained_one:.1f}%')],
     (['holds'], 'patterns, shifts and weeks learned before July'),
     [('time_v4_chart_01', ti_chart1), ('time_v4_chart_02', ti_chart2), ('time_v4_chart_03', ti_chart3)],
     [('ECONOMIC INTERPRETATION', 'Payments cluster during local working hours. The hourly shifts fit that behaviour. The round weekly totals suggest the generator sets a volume target for each week.'),
      ('BANKING PRACTICE', 'Fedwire runs no business day on a Saturday or Sunday; it opens at 9 p.m. ET on Sunday for Monday (Federal Reserve Financial Services, n.d.). '
                                              f"The file still has about one payment on a weekend day for every {TI.W['july']:.1f} on a weekday."),
      ('LIMITS', f"The shifts match each country's January time zone for {FR.TZ_JANUARY} of {FR.TZ_COUNTRIES} countries (IANA, 2026), so the file has no summer time. "
                 f"For {TI.G['noon_window_does_not_lead']} of {TI.G['groups']} countries, 12:00 to 18:00 Coordinated Universal Time (UTC) is not busier than 00:00 to 06:00 UTC. Which round total a week gets follows no order we found.")],
     "**Full weeks** (chart 01) = 1 May to 25 June and 3 to 30 July 2023. **Week** (chart 02) = Sunday 23:00 to Sunday 23:00 UTC. The hour check uses each country's July total. "
     '**Real-world sources:** Federal Reserve Financial Services. (n.d.). Fedwire Funds Service and National Settlement Service operating hours. '
     f'https://frbservices.org/resources/financial-services/wires/operating-hours.html ; {FR.IANA}')

# ================================================================ INSTITUTIONS (R017)
IN = NM.institutions(SRC2)
def in_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '01  Missing-bank rates cluster around 5% across groups',
                   'Payments without a label missing that bank. Axis from 4% to 6%.', 1)
    legend(p, x, y + 12, [(BLUE, "Sender's bank missing"), (LIGHT_B, "Receiver's bank missing"), (ORANGE, 'Rule: 1 in 20')], 11.5)
    rows = IN.N['groups']; name_w = 178; left = x + name_w; right = x0 + w - 112; lo, hi = 4, 6
    X = lambda v: left + (right - left) * (v - lo) / (hi - lo)
    top = y + 32; pitch = 30; bottom = top + pitch * len(rows)
    for tk in (4, 4.5, 5, 5.5, 6):
        p.line(X(tk), top - 4, X(tk), bottom, RULE, 1); text(p, X(tk), bottom + 15, f'{tk:g}%', 11, GREY_T, anchor='middle')
    p.line(X(IN.miss_s), top - 4, X(IN.miss_s), bottom, ORANGE, 1.5, [4, 3])
    for i, (name, n, a_, b_) in enumerate(rows):
        yy = top + pitch * i + pitch / 2
        if i == 4: p.line(x, yy - pitch / 2, x0 + w - 18, yy - pitch / 2, RULE, 1)
        text(p, x, yy + 4, name, 11.5, NAVY, True, fit=name_w - 8)
        p.dot(X(a_), yy - 5, 5, BLUE); p.dot(X(b_), yy + 5, 5, LIGHT_B)
        text(p, right + 12, yy + 4, f'{a_:.2f}% and {b_:.2f}%', 11, NAVY, True)
    caption(p, x0, y0, w, h, f"Among the {IN.spread['banks']:,} sender banks with 400 payments or more, the shares spread {IN.spread['actual_percent']:.2f} percentage points; "
                             f"one equal share for all banks gives {IN.spread['by_chance_percent']:.2f}.", 2)

def in_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '02  Both banks are missing about as often as chance gives',
                   'Share of payments without a label. The two groups use different scales.', 1)
    legend(p, x, y + 12, [(BLUE, 'Actual'), (ORANGE, 'Earlier rates and the independence benchmark')])
    yy = pair_bars(p, x, y + 32, w - 36, [('Both banks missing: actual, and if the ends were independent', [IN.both, IN.independent])],
                   (BLUE, ORANGE), pitch=74, bar=16, fmt=lambda v: f'{v:.3f}%', ceiling=0.3)
    pair_bars(p, x, yy + 6, w - 36, [("Sender's bank missing: July, and before July", [IN.july_s, IN.before_s]),
                                     ("Receiver's bank missing: July, and before July", [IN.july_r, IN.before_r])],
              (BLUE, ORANGE), pitch=74, bar=16, fmt=lambda v: f'{v:.2f}%', ceiling=6)
    caption(p, x0, y0, w, h, f"When the sender's bank is missing, the route starts at a bank in another country in {IN.N['route_starts_in_another_country_percent']}% of payments.", 2)

def in_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, "03  A scam payment always reaches the receiver's bank",
                   "Payments missing the receiver's bank, by label.", 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule: never missing for a scam'), (SOFT, 'Other labels and no label')])
    order = ['No anomaly label', 'Typing mistake', 'Duplicate payment', 'Customer recall', 'Romance scam', 'CEO scam', 'Account replacement scam']
    lab = {r[0]: r for r in IN.labels}
    rows = [(nm, 100 * lab[nm][3] / lab[nm][1], pct(100 * lab[nm][3] / lab[nm][1]), ORANGE if 'scam' in nm else SOFT, f"{lab[nm][3]:,} of {lab[nm][1]:,}") for nm in order]
    hbars(p, x, y + 28, w - 36, rows, 8, pitch=38.5, bar=11, name_size=11.5)
    caption(p, x0, y0, w, h, f"At the usual share, about {IN.expected_scam} of {IN.n_scam:,} scam payments would miss it.", 1)

page(OUT, 'institutions_v4', 'INSTITUTIONS',
     'Ordering and beneficiary banks at the route endpoints',
     'Each customer bank was absent from about one route in twenty',
     'Both endpoints were absent in 0.245% of unlabelled payments, close to the 0.247% expected under independence. Every labelled scam kept the beneficiary bank.',
     [('WHEN', 'any payment, at each end of the route'),
      ('THEN', f"the customer's bank is **left out** with a chance of about **1 in 20** ({IN.miss_s}% sender, {IN.miss_r}% receiver), but never a scam receiver's bank"),
      ('JULY TEST', f"**{IN.july_s:.2f}%** and **{IN.july_r:.2f}%**; both ends {IN.N['july_both_missing_percent']}%"),
      ('BASELINE', f"before July {IN.before_s:.2f}% and {IN.before_r:.2f}%; independent ends {IN.independent}%")],
     (['holds', 'exact'], f'scam exception: 0 of {IN.n_scam:,}, whole file'),
     [('institutions_v4_chart_01', in_chart1), ('institutions_v4_chart_02', in_chart2), ('institutions_v4_chart_03', in_chart3)],
     [('ECONOMIC INTERPRETATION', 'A record that begins after handoff to a correspondent could omit the ordering bank. The similar omission rates at each end also fit a generator that occasionally drops an endpoint.'),
      ('BANKING PRACTICE', 'The ordering institution starts the transfer and the beneficiary institution receives it (FATF, n.d.), so a real route begins '
                                              "and ends at the customers' banks. The file leaves one of them out of about 1 route in 20."),
      ('LIMITS', f"The rule tells **how often** a bank is left out, not for which payment, and the reason is not in the file. Only the {IN.TESTED['tested']:,} larger "
                 'sender banks were compared.')],
     "**Missing** = the bank's code appears nowhere on the route. **Scam payment** = labelled romance, CEO or account replacement scam. "
     '**Real-world source:** Financial Action Task Force. (n.d.). Recommendation 16: Wire transfers. '
     'https://www.cfatf-gafic.org/index.php/documents/fatf-40r/382')

# ================================================================ AMOUNTS II (R007, R008)
AN = NM.amounts(SRC2)
RATE = j(SRC / 'currency/data/rate_of_the_day_numbers.json')
pair_t = RATE['half_test_on_the_same_payments']; n_pair = pair_t['payments_tested']
same_pct, before_pct = 100 * pair_t['same_day_round_payments'] / n_pair, 100 * pair_t['day_before_round_payments'] / n_pair
assert round(same_pct, 1) == pair_t['same_day_rate'] and round(before_pct, 1) == pair_t['rate_of_the_day_before']
rw = RATE['rates_worked_out']; wk = RATE['weekend']; assert round(100 * wk['currency_days_changed'] / wk['days'], 1) == wk['percent_with_a_new_rate']
r_usd, r_oth, r_whole = (AN.shape[k] for k in ('One significant digit, USD >= 100', 'One significant digit, non-USD >= 100', 'Whole USD amounts'))
accident = AN.accident

def a2_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, f"01  Round by choice: {100 * float(r_usd['real']):.1f}% against {accident}% by chance",
                   'Share of July payments of USD 100 or more that are a round amount in their own currency, such as 1,000 or 5,000.', 2)
    legend(p, x, y + 12, [(BLUE, 'Actual'), (ORANGE, 'Rebuilt from the rules'), (SOFT, 'Baseline: amounts not chosen round')], 11.5)
    pair_bars(p, x, y + 32, w - 36, [('US dollar payments', [100 * float(r_usd['real']), 100 * float(r_usd['generated']), accident], f"{int(r_usd['real_n']):,} payments"),
                                     ('Other currencies, converted back at the rate of the day', [100 * float(r_oth['real']), 100 * float(r_oth['generated']), accident], f"{int(r_oth['real_n']):,}")],
              (BLUE, ORANGE, SOFT), pitch=98, bar=18, fmt=lambda v: f'{v:.1f}%', ceiling=16)
    caption(p, x0, y0, w, h, f"**Round amount** = one digit followed only by zeros. US dollar payments with no cents: {100 * float(r_whole['real']):.1f}%.", 2)

def a2_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, "02  More amounts are round at the same day's rate",
                   f"{n_pair:,} payments in other currencies, on accounts not used to work out the rates: share round after converting back.", 2)
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Rival')])
    hbars(p, x, y + 34, w - 36, [('Rate of the same day', same_pct, f'{same_pct:.1f}%', ORANGE, f"{pair_t['same_day_round_payments']:,} payments"),
                                 ('Rate of the day before', before_pct, f'{before_pct:.1f}%', SOFT, f"{pair_t['day_before_round_payments']:,} payments")],
          ceiling=16, pitch=86, bar=30)
    caption(p, x0, y0, w, h, f"Rates were worked out from half of the sender accounts and tested on the other half, July included.", 2)

def a2_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  Amounts rebuilt from the rules give the July shares',
                   'July payments of USD 100 or more: the file against amounts built only from the amount rules (one random draw).', 2)
    legend(p, x, y + 12, [(BLUE, 'Actual'), (ORANGE, 'Rebuilt from the rules')])
    pair_bars(p, x, y + 32, w - 36, [('Round, US dollar payments', [100 * float(r_usd['real']), 100 * float(r_usd['generated'])]),
                                     ('Round, other currencies', [100 * float(r_oth['real']), 100 * float(r_oth['generated'])]),
                                     ('US dollar payments with no cents', [100 * float(r_whole['real']), 100 * float(r_whole['generated'])])],
              (BLUE, ORANGE), pitch=82, bar=18, fmt=lambda v: f'{v:.1f}%', ceiling=50)
    caption(p, x0, y0, w, h, f"Amount rebuild test, {int(r_usd['real_n']) + int(r_oth['real_n']):,} July payments.", 1)

page(OUT, 'amounts2_v4', 'AMOUNTS II',
     'Round amounts and same-day exchange rates',
     'About one in eight tested payments was round in its original currency',
     f'Using the same day\'s rate recovered a round amount in {same_pct:.1f}% of tested payments. The previous day\'s rate recovered {before_pct:.1f}%, close to the {accident}% chance baseline.',
     [('WHEN', 'a payment of **USD 100 or more**'),
      ('THEN', 'about **1 in 8** is a round amount in its own currency, converted at **one rate per currency and day**'),
      ('ACCOUNT TEST', f"**{same_pct:.1f}%** round on held-out accounts with the same day's rate"),
      ('BASELINE', f'rate of the day before: {before_pct:.1f}%; amounts not chosen round: {accident}%')],
     (['accounts'], 'rates tested on other accounts, July included'),
     [('amounts2_v4_chart_01', a2_chart1), ('amounts2_v4_chart_02', a2_chart2), ('amounts2_v4_chart_03', a2_chart3)],
     [('ECONOMIC INTERPRETATION', 'A customer can instruct a round sum in local currency. Conversion into dollars can hide that choice. Round amounts are listed as a red flag, but a red flag alone is not evidence of crime (FFIEC, n.d.).'),
      ('BANKING PRACTICE', f"The inferred rate changed by over 0.01% in {wk['currency_days_changed']:,} of {wk['days']:,} weekend currency-day observations with a previous-day rate. "
                                              'The ECB publishes reference rates on working days (ECB, n.d.).'),
      ('LIMITS', f"The rates are worked out from the payments, not taken from a market, for {rw['currencies']} currencies. {100 - rw['percent']:.1f}% of unlabelled payments have no rate. "
                 'We found nothing that tells which payment is chosen round.')],
     '**Round amount** = one digit, then only zeros. '
     '**Real-world sources:** Federal Financial Institutions Examination Council. (n.d.). Appendix F: Money laundering and terrorist financing "red flags". https://bsaaml.ffiec.gov/manual/Appendices/07 ; '
     'European Central Bank. (n.d.). Euro foreign exchange reference rates. https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html')

# ================================================================ SCAMS (R014, R016, R019)
SC = NM.scams(SRC2)
def sc_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '01  Scam money goes back to accounts that received scam money before',
                   f'July payments paid to the {SC.N["pool_accounts_before_july"]} accounts listed before July.', 1)
    legend(p, x, y + 12, [(ORANGE, 'The rule flags them: scam labels'), (SOFT, 'Other labels and no label')])
    pool = {r[0]: r for r in SC.pool}
    errs = ('Typing mistake', 'Duplicate payment', 'Customer recall')
    pool['Typing mistakes, duplicates and recalls'] = ['', sum(pool[k][1] for k in errs), sum(pool[k][2] for k in errs)]
    order = ['Romance scam', 'CEO scam', 'Account replacement scam', 'Typing mistakes, duplicates and recalls', 'No anomaly label']
    rows = [(nm, 100 * pool[nm][2] / pool[nm][1], pct(100 * pool[nm][2] / pool[nm][1]), ORANGE if nm in SC.SCAMS else SOFT, f"{pool[nm][2]:,} of {pool[nm][1]:,}") for nm in order]
    hbars(p, x, y + 30, w - 36, rows, 80, pitch=46, bar=13)
    caption(p, x0, y0, w, h, f"{SC.accounts_shared} of the {SC.accounts_all:,} accounts that ever received scam money were paid by **two or three scam types**.", 2)

def sc_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '02  The sender is fixed for two scam types; the third looks like any payment',
                   'All payments of each label, split by who sends and who is paid. Whole file.', 1)
    parts = [('Individual to individual', BLUE, WHITE), ('Individual to business', LIGHT_B, NAVY), ('Business to individual', NAVY, WHITE), ('Business to business', '#6F8FBF', WHITE)]
    legend(p, x, y + 12, [(c, n) for n, c, _ in parts[:2]], 11.5); legend(p, x, y + 30, [(c, n) for n, c, _ in parts[2:]], 11.5)
    yy = y + 46; track = w - 36
    for name in SC.SCAMS + ('No anomaly label',):
        n, *counts = SC.types[name]
        end = text(p, x, yy + 12, name, 12, NAVY, True); end = text(p, end + 8, yy + 12, f'{n:,} payments', 11, GREY_T)
        rule = {'Romance scam': 'the rule: the sender is always an individual', 'CEO scam': 'the rule: the sender is always a business'}.get(name)
        if rule: text(p, end + 8, yy + 12, rule, 11, ORANGE, True, fit=x + track - end - 8)
        at = x
        for (_, col, ink), k in zip(parts, counts):
            if k == 0: continue
            ln = track * k / n; p.box(at, yy + 19, ln, 22, col)
            shown = f'{100 * k / n:.0f}%'
            if width(shown, 11, True) + 8 <= ln: text(p, at + ln / 2, yy + 34.5, shown, 11, ink, True, 'middle')
            at += ln
        yy += 57
    caption(p, x0, y0, w, h, 'An account replacement scam has nearly the same mix as payments with **no anomaly label**.', 2)

def sc_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  Romance-scam payments rise about 50% at each step',
                   'Typical amount of each payment in a series. 1 = an ordinary payment with the same sender country and customer types.', 2)
    legend(p, x, y + 12, [(BLUE, 'Actual'), (ORANGE, 'Rule: 1.5 times the one before'), (SOFT, 'Ordinary')], 11.5)
    left, right, top, bottom = x + 30, x0 + w - 30, y + 36, y0 + h - 88
    lo, hi = math.log2(0.25), math.log2(16)
    X = lambda k: left + (right - left) * (k - 1) / 7; Y = lambda v: bottom - (bottom - top) * (math.log2(v) - lo) / (hi - lo)
    for v, nm in ((0.25, '1/4'), (0.5, '1/2'), (1, '1'), (2, '2'), (4, '4'), (8, '8'), (16, '16')):
        p.line(left, Y(v), right, Y(v), RULE, 1); text(p, left - 8, Y(v) + 4, nm, 11, GREY_T, anchor='end')
    p.line(left, Y(1), right, Y(1), SOFT, 2, [5, 4])
    a = SC.against
    p.poly([(X(k), Y(a[1] * 1.5 ** (k - 1))) for k in range(1, 9)], ORANGE, 2.5)
    for k in range(1, 9): p.dot(X(k), Y(a[k]), 5, BLUE); text(p, X(k), bottom + 17, str(k), 11, GREY_T, anchor='middle')
    text(p, X(1) + 9, Y(a[1]) + 16, f'{a[1]:.2f}', 12, NAVY, True); text(p, X(8) - 10, Y(a[8]) - 8, f'{a[8]:.1f} times', 12, NAVY, True, 'end')
    text(p, (left + right) / 2, bottom + 33, 'Payment number in the series', 11, GREY_T, anchor='middle')
    caption(p, x0, y0, w, h, f"Same individual and payee, varying amounts, up to two-hour gaps: {SC.simple_marked:,} flagged, {pct(100 * SC.simple_found / SC.simple_marked)} labelled. "
                             f"The full rule marks {SC.full_marked}; {pct(100 * SC.full_found / SC.full_marked)} are.", 2)

page(OUT, 'scams_v4', 'SCAMS',
     'Labelled scams and the accounts that receive them',
     f'Earlier scam recipients received {SC.pool_share}% of July scam payments',
     f'Of July payments to those recipients, {SC.pool_precision}% carried a scam label, compared with {SC.scam_rate}% overall. Romance scams also formed short series of escalating payments.',
     [('WHEN', 'the payee is on the scam list, or an individual pays a new payee several times, each within two hours of the last'),
      ('THEN', 'the payment is flagged. A romance series keeps the **account pair, currency, route and duration** fixed while amounts vary.'),
      ('JULY TEST', f'precision **{SC.pool_precision}%**, recall {SC.pool_share}%; romance series **{SC.series_found} of {SC.series_labelled}** found in completed groups'),
      ('BASELINE', f'all July payments: {SC.scam_rate}% scams; simpler series rule: precision {pct(100 * SC.simple_found / SC.simple_marked)}')],
     (['holds', 'exact'], 'list and series rule from before July; senders exact'),
     [('scams_v4_chart_01', sc_chart1), ('scams_v4_chart_02', sc_chart2), ('scams_v4_chart_03', sc_chart3)],
     [('ECONOMIC INTERPRETATION', 'Criminals direct victims\' money to mule accounts to hide who they are, across romance, cryptocurrency and impersonation scams (FDIC OIG, n.d.). '
                                  'That would explain the repeated receivers. Rising romance-scam payments fit a pattern of building trust (UK Finance, 2026).'),
      ('BANKING PRACTICE', 'UK Finance reports 9.7 payments per romance scam case on average, built up over a longer period (UK Finance, 2026). '
                                              f"The file's {_july_romance['series']} July series opened at a median USD {_july_romance['median_usd']:.2f}, with payments only minutes apart."),
      ('LIMITS', f'The list misses {100 - SC.pool_share:.1f}% of July scam payments; {100 - SC.pool_precision:.1f}% of its flags have no scam label. '
                 f"Account replacement victims look like the sender of a random payment (businesses: median {FR.AR_BUSINESS['victims_median_earlier_payments']:g} earlier payments, "
                 f"against {FR.AR_BUSINESS['reference_every_payment_equally_likely']:g}; a random account has {FR.AR_BUSINESS['reference_every_account_equally_likely']:g}). "
                 "Which sender is hit is not known.")],
     f'**Scam payment** = labelled romance, CEO or account replacement scam ({SC.n_scam:,} in the file, {SC.pool_scams:,} in July). **Listed account** = a receiver that received a scam '
     f'payment before 1 July 2023. **Real-world sources:** {FR.FDIC} ; UK Finance. (2026). Annual fraud report 2026. '
     'https://www.ukfinance.org.uk/system/files/2026-06/UK%20Finance%20Fraud%20Report%202026.pdf')

# ================================================================ PAYMENT ERRORS (R014, R016, R020)
PE = NM.payment_errors(SRC2)
TYP = json.loads(RIVAL.read_text())['typing_mistakes']
def pe_chart1(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '01  Account pair and timing alone flag too many payments',
                   'Share of the July payments a rule marks that carry the duplicate label, as the parts of the rule are added.', 2)
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Baselines (simpler rules)')])
    names = ['Same account pair, gaps up to two hours', '... and the same amount', '... and the same currency, route and duration']
    hbars(p, x, y + 34, w - 36, [(nm, 100 * f / m, pct(100 * f / m), ORANGE if i == 2 else SOFT, f'{f:,} of {m:,} marked') for i, (nm, (f, m)) in enumerate(zip(names, PE.copy_steps))],
          pitch=72, bar=24)
    caption(p, x0, y0, w, h, f'Every step finds all {PE.copies_found} July duplicates. A copy arrives typically {PE.copy_typical} minutes after the first payment.', 2)

def pe_chart2(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '02  Five moves of the decimal point give the July sizes',
                   f'The {PE.T["n_july"]} eligible July typing mistakes by size, in times the expected amount, against the mix of moves worked out before July.', 2)
    legend(p, x, y + 12, [(BLUE, 'Actual'), (ORANGE, 'Recovered rule')])
    left, right, top, bottom = x + 34, x0 + w - 18, y + 44, y0 + h - 74
    cats = ['below 1/10', '1/10 to 10', '10 to 100', '100 to 1,000', 'above 1,000']
    vbars(p, left, right, top, bottom, cats, [(BLUE, [100 * v for v in PE.T['july']]), (ORANGE, [100 * v for v in PE.T['predicted']])], 40, (0, 10, 20, 30, 40), bar=26)
    caption(p, x0, y0, w, h, '**The moves:** ' + '; '.join(f"{nm.lower()}: {100 * v:.0f}%" for nm, v in PE.moves) + '.', 2)

def pe_chart3(p, x0, y0, w, h):
    x, y = heading(p, x0, y0, w, '03  Moves by whole decimal places beat every rival',
                   'Largest gap between the July size ranges and each explanation, in one simulated draw from before July. Lower is better.', 2)
    legend(p, x, y + 12, [(ORANGE, 'Recovered rule'), (SOFT, 'Rivals')])
    nm = {'Moves by whole decimal places (our rule)': 'Moves by whole decimal places', 'Any factor, bell-shaped spread (rival)': 'Any factor, bell-shaped spread',
          'Any factor, even spread (rival)': 'Any factor, even spread', 'No change (an ordinary amount)': 'No change: an ordinary amount'}
    rows = [(nm[r['explanation']], r['largest gap to the actual July size ranges (points)'], f"{r['largest gap to the actual July size ranges (points)']:.1f} points",
             ORANGE if 'our rule' in r['explanation'] else SOFT) for r in TYP['sizes']]
    hbars(p, x, y + 34, w - 36, rows, 60, pitch=60, bar=20)
    caption(p, x0, y0, w, h, f'US dollar typing mistakes with no cents: {PE.whole_typo}%; ordinary payments {PE.whole_ord}%; the five moves predict {PE.whole_pred}%.', 2)

page(OUT, 'payment_errors_v4', 'PAYMENT ERRORS',
     'Duplicate payments, typing mistakes and customer recalls',
     f'Repeated payment details found all {PE.copies_labelled} July duplicates in completed groups',
     'Duplicates shared both accounts, amount, currency, route and duration, with gaps of up to two hours. Five decimal shifts match the sizes of typing mistakes.',
     [('WHEN', 'a payment is **written again** within two hours, or its amount is far from the expected amount'),
      ('THEN', 'a **duplicate** repeats both accounts, amount, currency, route and duration. A **typing mistake** shifts the decimal point.'),
      ('JULY TEST', f'**{PE.copies_found} of {PE.copies_labelled}** duplicates found, precision {pct(100 * PE.copies_found / (PE.copies_found + PE.copies_others))}; largest size-band gap {PE.gap:.1f} percentage points against the expected mix'),
      ('BASELINE', f'pair and timing alone: precision {pct(100 * PE.copy_steps[0][0] / PE.copy_steps[0][1])}')],
     (['holds'], f'rules from {PE.n_groups} duplicate groups and the mistakes before July'),
     [('payment_errors_v4_chart_01', pe_chart1), ('payment_errors_v4_chart_02', pe_chart2), ('payment_errors_v4_chart_03', pe_chart3)],
     [('ECONOMIC INTERPRETATION', 'Resending an instruction can repeat the receiver, amount and currency. Adding or dropping zeros can change the amount by a power of ten. Swift Payment Controls can alert on or block repeats of the same amount and currency within 1 or 24 hours (Swift, 2025).'),
      ('BANKING PRACTICE', 'Payments totalling USD 280 were credited as USD 81 trillion after 15 pre-filled zeros were left in '
                                              '(The Irish Times, 2025). In the file the largest move is 10,000 times.'),
      ('LIMITS', f'Matching each completed route and duration to earlier records finds {PE.copies_arrive} of {PE.copies_labelled} duplicates. Size alone finds {PE.limit_found}% of typing mistakes. '
                 f'The {PE.N["customer_recall"]} customer recall requests record no reason or outcome.')],
     '**Expected amount** = typical amount for the sender country and customer types. '
     '**Real-world sources:** Swift. (2025, January). Payment Controls fact sheet. https://www.swift.com/swift-resource/222941/download ; '
     'The Irish Times. (2025, February 28). Citigroup erroneously credited client account with $81tn in "near miss". '
     'https://www.irishtimes.com/business/2025/02/28/citigroup-erroneously-credited-client-account-with-81tn-in-near-miss')
