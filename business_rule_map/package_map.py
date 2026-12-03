"""Rule map of the submitted package: which rules and tables act when the ZIP runs.

    python business_rule_map/package_map.py [submission/PEARSEN_generator.zip]

Reads the model inside the ZIP, runs 50,000 rows from the unpacked package with a call trace, and marks every entry
of the register below:

    on        every table the entry needs is in the model and every function it names was called
    replaced  another table in the model takes its place
    off       a table is missing or a function was never reached

Writes business_rule_map/package_rules.json and PACKAGE_RULE_MAP.md. Sizes of the tables left out come from
outputs/final_round_20261130/aligned/model_budget.json. The run needs the libraries of the judging image
(Unidecode, Faker, Pycountry).
"""
import hashlib
import json
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUDGET = ROOT / "outputs/final_round_20261130/aligned/model_budget.json"

STEPS = [
    (1, "Route", "The first and last bank, the number of banks and the banks in between"),
    (2, "Customer banks", "The bank named for each customer, which is sometimes not on the route"),
    (3, "Customer types", "Individual or business, for the sender and for the receiver"),
    (4, "Currency", "The currency of the payment"),
    (5, "Day and hour", "The day, the hour and the second"),
    (6, "Accounts", "Which sender and which receiver account"),
    (7, "Amount", "The amount in the payment currency and in USD"),
    (8, "Duration", "Seconds from the first bank to the last"),
    (9, "Hidden route parts", "Places on the route that the file does not show"),
    (10, "Anomalies", "Scam series, duplicates, typing mistakes and recalls"),
    (11, "Receiver's country", "Where the receiver lives"),
    (12, "Route fields", "Payment type, number of conversions, flag and bank count"),
    (13, "Party details", "Bank codes, accounts, names and addresses as the file writes them"),
]

# The pitch shows the 13 steps in six blocks.
BLOCKS = [
    ("Route", (1, 9, 12)),
    ("Parties", (2, 3, 6, 11)),
    ("Currency and time", (4, 5)),
    ("Amount and duration", (7, 8)),
    ("Events", (10,)),
    ("Fields", (13,)),
]

# kind: rule = numbered rule of the first round; table = first-round refinement without a rule number;
# final = added in the final round. fit: where the numbers come from.
E = dict
REGISTER = [
    E(step=1, kind="table", name="Routes seen before July: the first and the last bank",
      short="Routes seen before July", tables=["endpoint_p", "endpoint_a", "endpoint_b", "endpoint_pc"], fit="before July",
      reduced="128,000 weighted draws of the route catalogue stand for the whole catalogue", replaced_by=["bank_network"],
      replaced_note="every bank pair with two or more payments in the whole file, with its number of payments"),
    E(step=1, kind="final", name="Every pair of first and last bank with two or more payments in the file is stored with its number of payments, packed by first bank",
      short="Stored bank pairs", tables=["bank_network"], calls=["bank_network.py:unpack"], fit="whole file"),
    E(step=1, kind="final", name="A pair with one payment in the file is drawn by rule: the first bank by what it sends on such pairs, the country of the last bank by the first bank's country, the last bank by its weight in that country, never a stored partner",
      short="Pairs with one payment by rule", tables=["bank_network.rule"], calls=["bank_network.py:unlisted_pairs"], fit="whole file"),
    E(step=1, kind="final", name="The stored pairs are drawn by binomial counts of their payments, as in a sample of the file, and a pair outside the list is used only once",
      short="Bank pairs by binomial counts", tables=["bank_network.binomial_pair_draw", "bank_network.dedup_unlisted"],
      calls=["bank_network.py:draw_route_indices"], fit="the stored pair counts, by a teammate"),
    E(step=1, kind="table", name="Banks in between, drawn bank by bank from the next-bank steps",
      short="Banks in between, step by step", tables=["middle_v4"], fit="before July",
      reduced="at most 9 next banks kept for each bank", replaced_by=["middle_weights"],
      replaced_note="each middle bank is drawn by how busy it is as a middle bank"),
    E(step=1, kind="final", name="The number of banks is two plus further banks, each added with probability 0.368, whatever the end banks",
      short="Bank count by one probability", tables=["route_rule"], fit="whole file"),
    E(step=1, kind="final", name="Each middle bank is drawn on its own by how busy the bank is as a middle bank",
      short="Middle banks by how busy they are", tables=["middle_weights"], fit="whole file"),
    E(step=1, kind="final", name="New bank pairs: part of the payments draw an unused pair in the same country corridor, ending at banks by how much they receive; pairs used once are drawn apart from pairs that recur",
      short="New bank pairs in July", tables=["endpoint_novelty", "endpoint_novelty.by_popularity"],
      calls=["endpoint_novelty.py:replace"], fit="before July", replaced_by=["bank_network.rule"],
      replaced_note="a pair's payments fall on days independently of the pair, so the stored pairs and the rule for pairs with one payment give the new pairs of July without a step of their own"),
    E(step=1, kind="final", name="Pairs with one payment are rewired inside the same pair of countries until banks that share partners close triangles as often as in the file; every bank keeps its number of partners and of payments back",
      short="One-payment pairs close triangles", tables=["bank_clustering_swap_s16", "bank_network.rule"],
      calls=["bank_network.py:_prepare_clustered_unlisted"], fit="whole file: average clustering 0.457 of the network of first and last banks"),
    E(step=1, kind="table", name="Three-bank routes drawn as whole routes",
      short="Three-bank routes as whole routes", tables=["three_bank_tables"], fit="before July"),

    E(step=2, kind="rule", rule="R017", name="The customer's own bank is missing from the route about 1 time in 20, at each end",
      short="Customer's bank missing from the route", tables=["omissions"], fit="before July"),
    E(step=2, kind="final", name="The bank named instead is drawn by how busy each bank of that country is on that side",
      short="Named bank drawn by how busy it is", tables=["bank_popularity"], fit="before July",
      replaced_by=["missing_customer_bank_weights"],
      replaced_note="the missing customer's bank is drawn on its own, by how often each bank is named so in the file"),
    E(step=2, kind="final", name="A customer's bank that is missing from the route is drawn on its own, by how often each bank is named so in the file; 1 in 20 shares the first bank's country. The currency and the hour stay with the first bank, the amount and the account go with the customer's bank",
      short="Missing customer bank drawn on its own", tables=["missing_customer_bank_weights"], fit="whole file"),
    E(step=2, kind="table", name="The bank named instead, from the fitted table of replacements",
      short="Fitted table of replacement banks", tables=["omission_sender", "omission_receiver"], fit="before July"),

    E(step=3, kind="rule", rule="R012", name="How often the customer is a business, at each customer bank",
      short="Business share at each bank", tables=["roles", "role_probability_by_bank"], fit="before July"),

    E(step=4, kind="rule", rule="R018", name="The currency is the home currency of the first bank's country; part of the payments get another currency",
      short="Currency follows the first bank", tables=["currency", "currency_home_v4"], fit="before July"),
    E(step=4, kind="table", name="Currency along the route", short="Currency along the route",
      tables=["currency_v4"], calls=["route_refinements.py:draw_route_currency"], fit="before July"),
    E(step=4, kind="table", name="Currency of two-bank payments from the bank pair",
      short="Currency of two-bank payments", tables=["two_bank_currency_tables"], fit="before July"),
    E(step=4, kind="table", name="Second currency refinement by route", short="Currency refinement by route",
      tables=["v7_currency"], calls=["payment_fidelity.py:route_currency"], fit="before July"),

    E(step=5, kind="final", name="Daily volumes of the whole file, 93 days",
      short="Daily volumes of the file", tables=["day_counts"], fit="whole file"),
    E(step=5, kind="rule", rule="R022", name="Each weekly total lies near a round target",
      short="Weekly totals near round targets", tables=["v8_weeks"], replaced_by=["day_counts"], fit="before July",
      replaced_note="the daily volumes of the file carry its 13 weekly totals"),
    E(step=5, kind="rule", rule="R013", name="Weekdays are busier than weekends; each sender-bank country has its own busy hours",
      short="Weekday and hour profiles", tables=["hour", "weekday_hours"], calls=["additive_fidelity.py:clock_hours"],
      fit="before July"),

    E(step=6, kind="rule", rule="R012", name="An account keeps its customer type and its country",
      short="Accounts keep type and country", tables=["slots"], fit="exact"),
    E(step=6, kind="final", name="Regular receivers: 68% of a bank's payments go to a few receivers chosen by rank, the rest spread over the bank's accounts",
      short="Regular receivers", tables=["receiver_popularity"], calls=["synthetic_generator.py:popular_slots"],
      fit="six numbers fitted on the seven account checks by scripts/fit_account_reuse.py (first set from a teammate's package)",
      replaced_by=["receiver_structure"], replaced_note="receivers drawn by bank and customer type replace the six shared numbers"),
    E(step=6, kind="final", name="Regular senders: most of a bank's payments come from a few senders chosen by rank, the rest spread over the bank's accounts; in a package fitted with the ranked shares the share of regulars falls with the size of the bank",
      short="Regular senders", tables=["sender_popularity"], calls=["synthetic_generator.py:popular_slots"],
      fit="six numbers fitted on the seven account checks by scripts/fit_account_reuse.py (first set from a teammate's package)",
      replaced_by=["sender_structure"], replaced_note="senders drawn by bank and customer type replace the six shared numbers"),
    E(step=6, kind="final", name="Receivers by bank and customer type: the busiest receiver takes its own share of the bank's payments, the others follow a long tail, and a sender often goes back to a receiver it paid before",
      short="Receivers by bank: busiest and long tail", tables=["receiver_structure"], calls=["synthetic_generator.py:receiver_structure_slots"],
      fit="before July, three numbers per bank and customer type, by a teammate (fit record in the model)"),
    E(step=6, kind="final", name="A bank's receiver accounts include its sender accounts, coupled by rank: its busiest senders are its busiest receivers",
      short="Busiest senders also receive",
      tables=["rank_coupled_accounts", "sender_structure", "receiver_structure", "role_probability_by_bank"],
      calls=["synthetic_generator.py:chunk"],
      fit="before July, by a teammate (fit record pkg10_s13_fit in the model)", off_when_zero=True),
    E(step=6, kind="final", name="Receivers are swapped between payments of the same sending bank, receiving bank and receiver country, so that the account network has the file's payments back, triangles and groups of two and three accounts; every account keeps its number of payments",
      short="Receivers swapped for payments back", tables=["account_swap_s16"],
      calls=["account_swap.py:plan_account_swaps"],
      fit="Swift sample of one million payments: payments back 0.83% of account pairs, triangles, groups of two and three accounts, rank correlation (s21 build)"),
    E(step=6, kind="final", name="Senders by bank and customer type: each bank has a fitted number of senders, and the busy ones send most of its payments",
      short="Senders by bank: fitted count", tables=["sender_structure"], calls=["synthetic_generator.py:sender_structure_slots"],
      fit="before July, two numbers per bank and customer type, by a teammate (fit record in the model)"),
    E(step=6, kind="final", name="A share of senders appear once only, apart from the fitted senders of their bank",
      short="One-time senders", tables=["sender_structure.q_tail"], calls=["synthetic_generator.py:sender_structure_slots"],
      fit="before July, by a teammate (fit record in the model)"),
    E(step=6, kind="final", name="A sender goes back to one of the busiest receivers and to the tail at different rates, with a tail exponent and a scale",
      short="Receiver repeats: busiest and tail", tables=["receiver_structure.repeat_prob_whale", "receiver_structure.repeat_prob_tail"],
      calls=["synthetic_generator.py:receiver_structure_slots"], fit="before July, by a teammate (fit record in the model)"),
    E(step=6, kind="table", name="Senders from the fitted roster of sender accounts and their activity",
      short="Fitted roster of senders", tables=["global_sender", "sender_activity"], fit="before July"),
    E(step=6, kind="table", name="Receivers from the fitted roster, with the payees a sender returns to",
      short="Fitted roster of receivers", tables=["global_receiver", "receiver_activity"], fit="before July"),

    E(step=7, kind="rule", rule="R005", name="Each sender country has its typical amount; a business sender or receiver multiplies it",
      short="Country level and business factor", tables=["levels", "amount"], fit="before July"),
    E(step=7, kind="rule", rule="R001", name="Payments between two businesses are the largest, between two individuals the smallest",
      short="Customer types order the amounts", tables=["levels", "amount"], fit="follows from R005"),
    E(step=7, kind="rule", rule="R006", name="A sender-bank effect, and one bell curve on a logarithmic scale around the expected amount",
      short="Bank effect and bell curve", tables=["bank_mu", "amount"], fit="before July"),
    E(step=7, kind="rule", rule="R008", name="Many amounts have no cents or are round in the payment currency",
      short="Whole and round amounts", tables=["amount"], calls=["notebook_support.py:generate_amounts"], fit="before July"),
    E(step=7, kind="rule", rule="R007", name="Amounts are converted with one rate per currency and day",
      short="One rate per currency and day", tables=["v7_rates", "v7_amount_offset"],
      calls=["payment_fidelity.py:reprice_ordinary"], fit="every day of the file: rates are reference data, read from round amounts; May and June as fitted before July, July from July payments (s19_fit)",
      off_note="amounts are converted with one fixed rate per currency"),
    E(step=7, kind="table", name="Amount offset by sender country and customer types; share of one-cent amounts",
      short="Amount offsets and one-cent amounts", tables=["v7_amount_offset", "v7_cent"],
      calls=["payment_fidelity.py:reprice_ordinary"], fit="before July"),
    E(step=7, kind="final", name="Each payment's exchange rate varies by up to 0.2% around the day's rate",
      short="Exchange-rate spread", tables=["fx_row_jitter"], calls=["payment_fidelity.py:reprice_ordinary"],
      fit="before July, by a teammate (fit record in the model)", off_when_zero=True,
      off_note="tested, left out: one rate per currency and day, as in the file"),
    E(step=7, kind="final", name="Round amounts: a leading figure under 3.25 rounds to 1, under 7.55 to 5, otherwise to 10",
      short="Cut points of round amounts", tables=["amount.cut_15"], calls=["notebook_support.py:generate_amounts"],
      fit="before July, by a teammate (fit record in the model)"),

    E(step=7, kind="final", name="Whole USD amounts are rounded to tens and hundreds at rates that depend on the size of the amount",
      short="USD tens and hundreds by size", tables=["amount.usd_round_10_by_mag", "amount.usd_round_100_by_mag"],
      calls=["notebook_support.py:generate_amounts"], fit="before July, by a teammate (fit record pkg11_s16_fit in the model)"),
    E(step=8, kind="rule", rule="R015", name="Each bank on the route adds its own time; some bank pairs add a fixed delay",
      short="Duration from bank times", tables=["bank_time", "pair_delay_keys", "pair_delay_values", "noise", "correction"],
      calls=["synthetic_generator.py:duration"], fit="before July",
      reduced="fixed delays kept only for the bank pairs left in the route catalogue"),
    E(step=8, kind="final", name="Durations of 1 to 60 seconds without an anomaly label are spread as in the file, by number of banks",
      short="Short durations by number of banks", tables=["short_duration_curves"],
      calls=["payment_fidelity.py:redistribute_short_durations"], fit="before July"),
    E(step=8, kind="rule", rule="R002", name="With more banks on the route, the typical duration is longer",
      short="More banks, longer duration", tables=["bank_time"], calls=["synthetic_generator.py:duration"],
      fit="follows from R015"),
    E(step=8, kind="table", name="Calibration of durations by number of banks",
      short="Duration calibration", tables=["v7_duration"], calls=["payment_fidelity.py:calibrate_duration"],
      fit="before July"),
    E(step=8, kind="final", name="Duration curves fitted again for the 5 MB model and applied to labelled payments too",
      short="Duration curves fitted for 5 MB", tables=["duration_calibration_fit", "calibrate_labelled_durations"],
      calls=["payment_fidelity.py:calibrate_duration"], fit="before July"),
    E(step=8, kind="table", name="Timing of each bank and its next bank, from all route lengths",
      short="Bank-and-next-bank timing", tables=["additive_timing"], fit="before July"),
    E(step=8, kind="table", name="Timing on routes seen before July", short="Timing on known routes",
      tables=["supported_routes"], fit="before July"),

    E(step=9, kind="rule", rule="R011", name="A hidden part appears at each place with a 5% chance; the flag is N exactly when a route has one",
      short="Hidden route parts and the flag", tables=["gap_prob"], fit="before July"),
    E(step=9, kind="final", name="A hidden place hides a further bank again with the same 5% chance, written as ;...;...;",
      short="Hidden parts repeat", tables=["hidden_repeat_share"], fit="whole file"),

    E(step=10, kind="rule", rule="R016", name="Duplicates and romance scams come in groups, with fitted group sizes and time gaps",
      short="Duplicate groups and romance series", tables=["duplicate_sizes", "romance_sizes", "label_rates", "v7_event_gaps"],
      calls=["payment_fidelity.py:event_times"], fit="before July"),
    E(step=10, kind="table", name="A romance series opens with its own small amount, then grows about 1.5 times per payment",
      short="Romance first payment", tables=["v10_fit"], calls=["romance_first_payment.py:first_amount"], fit="before July"),
    E(step=10, kind="final", name="A romance-scam victim banks where the victims live: the country of the first bank is drawn from the file's 500 series (India 96, China 86), then a bank of that country, and the currency and the hour of that country",
      short="Romance victims by country, whole file", tables=["romance_victim_countries"], calls=["synthetic_generator.py:romance_victim_bank"], fit="whole file"),
    E(step=10, kind="final", name="A romance-scam victim banks where the victims live: the country of the first bank is drawn from the 341 series before July, then a bank of that country, and the home currency in 95% of series",
      short="Romance victims by country, before July", tables=["romance_sender_country"], calls=["synthetic_generator.py:chunk"],
      fit="before July, 80 countries, by a teammate"),
    E(step=10, kind="final", name="A romance-scam victim banks at one of the 215 banks of the 341 romance series before July, drawn by its number of series, and pays in the home currency in 94.7% of series",
      short="Romance victims at their banks, home currency", tables=["romance_victim_banks", "romance_home_currency_prob"],
      calls=["synthetic_generator.py:romance_victim_bank"], fit="before July, by a teammate (fit record in the model)"),
    E(step=10, kind="final", name="A CEO-scam amount is the expected amount for its banks and customer types plus a deviation drawn from the file's CEO scams",
      short="CEO-scam amounts", tables=["ceo_amount_res_q"], calls=["synthetic_generator.py:chunk"], fit="before July, by a teammate (fit record pkg11_s16_fit in the model)"),
    E(step=5, kind="final", name="The hour follows the country of the first bank on the route, not the country of ORDERING_BIC8",
      short="Hour by the first bank's country", tables=["hour_fit"], fit="before July"),
    E(step=5, kind="final", name="The day of a payment follows the weekday profile of the first bank's country, matched to the file's daily volumes",
      short="Weekday by the first bank's country", tables=["country_weekday_calendar", "weekday_hours"], calls=["synthetic_generator.py:chunk"],
      fit="before July, by a teammate"),
    E(step=10, kind="rule", rule="R014", name="Romance scams are sent by individuals, CEO scams by businesses",
      short="Sender types of scams", tables=["label_rates"], fit="before July"),
    E(step=10, kind="rule", rule="R019", name="The three scam types pay into one shared pool of receiver accounts",
      short="One pool of scam receivers", tables=["scam_activity"], calls=["synthetic_generator.py:assign_scam_receiver"],
      fit="before July"),
    E(step=10, kind="rule", rule="R020", name="A typing mistake moves the decimal point of an ordinary amount",
      short="Typing mistakes move the decimal point", tables=["typo_k", "typo_p"], fit="before July"),
    E(step=10, kind="table", name="Scam senders chosen among the senders seen before", short="Choice of scam senders",
      tables=["v9_fit", "global_sender"], fit="before July"),
    E(step=10, kind="table", name="Scam routes by event type", short="Scam routes by event type",
      tables=["event_routing"], fit="before July"),

    E(step=11, kind="table", name="The receiver's country, given the country of the receiving bank",
      short="Receiver's country by bank country", tables=["residence"], fit="before July",
      replaced_by=["residence_by_type"], replaced_note="the receiver's customer type is added to the bank's country"),
    E(step=11, kind="final", name="The receiver's country is drawn by the country of the receiving bank and the receiver's customer type",
      short="Receiver's country by bank country and customer type", tables=["residence_by_type"],
      calls=["synthetic_generator.py:chunk"], fit="before July, 452 keys, by a teammate (fit record in the model)"),
    E(step=11, kind="final", name="The 12 busiest receivers of each bank and customer type keep the country seen at their rank in the file",
      short="Country of the busiest receivers", tables=["receiver_rank_residence"], calls=["synthetic_generator.py:chunk"],
      fit="before July, 1,163 banks and customer types, by a teammate (fit record pkg11_s16_fit in the model)"),
    E(step=11, kind="table", name="The receiver's country, given the countries of both banks",
      short="Receiver's country by both banks", tables=["joint_residence"], fit="before July"),
    E(step=11, kind="table", name="Receivers who also use a second bank", short="Receivers with a second bank",
      tables=["affiliation_fit", "receiver_multibank_v4"], fit="before July"),

    E(step=12, kind="rule", rule="R003", name="With three or more banks, the first and the last bank together decide Covered or Indirect",
      short="Payment type from the end-bank pair", tables=["bank_network", "pcovered"], calls=["bank_network.py:unpack"], fit="whole file",
      reduced="the type is stored with every stored bank pair that has a payment on three or more banks; other pairs draw from their first bank's Covered share"),
    E(step=12, kind="final", name="A bank pair without a stored type is Covered with its first bank's share of Covered pairs",
      short="Covered share of the first bank", tables=["covered_pair_share"], fit="whole file"),
    E(step=12, kind="rule", rule="R004", name="The number of conversions is the number of currency-zone changes along the route",
      short="Conversions count zone changes", tables=["zones"], fit="exact"),
    E(step=12, kind="rule", rule="R011", name="The bank count and the flag follow from the hidden parts",
      short="Bank count and flag", tables=["gap_prob"], fit="exact"),

    E(step=13, kind="final", name="Bank codes of the Swift file: four digits, the country and two characters",
      short="Swift bank codes", tables=["bank_codes"], fit="before July"),
    E(step=13, kind="rule", rule="R009", name="Accounts follow the masked account formats of the file",
      short="Account formats", tables=["account_formats", "format_catalog"],
      calls=["generation_refinements.py:account_representations"], fit="before July"),
    E(step=13, kind="final", name="Every bank writes all its accounts in one format: IBAN, or one masked format, the same for senders and receivers",
      short="One account format per bank", tables=["bank_format", "bank_second_format", "bank_second_format_share"],
      calls=["generation_refinements.py:account_representations"], fit="whole file"),
    E(step=13, kind="final", name="A bank's second account format is never its first account",
      short="Second account format after the first", tables=["second_format_tail_only"],
      calls=["generation_refinements.py:account_representations"], fit="before July, 465 banks, by a teammate"),
    E(step=13, kind="final", name="An IBAN is the country, two check digits, the bank's four digits, eight zeros and six digits",
      short="IBAN body with the bank's digits", tables=["iban_bank_body"], fit="whole file"),
    E(step=13, kind="final", name="The digits of an account are one six-digit number, padded with zeros on the left; IBAN check digits run from 00 to 96",
      short="Account digits zero-padded", tables=["account_serial_digits"], fit="whole file"),
    E(step=13, kind="final", name="The first digit of a receiver's six-digit number follows the file",
      short="First digit of receiver numbers", tables=["recv_iban_d0_cdf"], calls=["generation_refinements.py:account_representations"],
      fit="before July, by a teammate (fit record pkg11_s16_fit in the model)"),
    E(step=13, kind="final", name="The six-digit account number lies within the range seen for the bank's country",
      short="Account numbers in the country's range", tables=["country_serial_lo", "country_serial_hi"],
      calls=["generation_refinements.py:serial_pattern"], fit="before July, 228 of 229 countries, by a teammate"),
    E(step=13, kind="final", name="Every account starts with _FAKE_", short="_FAKE_ account prefix",
      tables=["swift_account_prefix"], fit="whole file"),
    E(step=13, kind="final", name="A short account format is written as it stands, so accounts in that format can share their text, as in the file",
      short="Short account formats as written", tables=["account_mask_as_written"], fit="whole file"),
    E(step=13, kind="rule", rule="R010", name="Numbered name and address lines break after 33 characters; running text is cut every 35; the spaces at the cut are dropped and TOKENS marks a cut only inside a piece",
      short="Lines of 33 and 35 characters", tables=["party_text", "party_text.cut_between_pieces"], calls=["party_text.py:render"], fit="whole file"),
    E(step=13, kind="final", name="A sender's business name is drawn to one of 128 lengths of business names in the file; the first name is kept when the new one would change the lines or the cuts",
      short="Sender business name lengths", tables=["party_text"], calls=["party_text.py:render"],
      fit="table in the code, by a teammate; scripts/business_name_lengths.py rebuilds 109 of its 128 values",
      replaced_by=["party_text.piece_lengths"],
      replaced_note="business names on both sides take the file's lengths for their side and customer type"),
    E(step=13, kind="final", name="Business names, company keywords and free words take the file's lengths for their side and customer type (128 lengths each)",
      short="Piece lengths from the file", tables=["party_text.piece_lengths"], calls=["party_text.py:render"], fit="whole file"),
    E(step=13, kind="final", name="A text that is one short code is the bank code of the party's own bank",
      short="Party written as its bank code", tables=["party_text.bank_code_share"], calls=["party_text.py:render"], fit="whole file"),
    E(step=13, kind="final", name="Party text in the layouts of the file: uppercase, 2,500 layouts per side and customer type and 1,000 for a third detail line, Faker names and places of the party's country",
      short="Party text in the Swift layout", tables=["party_text"], calls=["party_text.py:render", "party_text.py:build_pool"],
      fit="before July, 3,000,000 payments, by a teammate"),
    E(step=13, kind="final", name="Post codes, words next to the street and free words follow the masks and lengths of the party's country",
      short="Party text by country", tables=["party_text.country_post_code_masks", "party_text.adj_street_masks_by_country",
                                               "party_text.other_body_masks_by_country", "party_text.country_piece_lengths"],
      calls=["party_text.py:render"], fit="before July, 1,500,000 payments, by a teammate"),
    E(step=13, kind="final", name="Senders of banks in Arab countries carry Arabic-script names, and company names come from the full pool",
      short="Arabic-script sender names", tables=["party_text.swift_v5_locales", "party_text.full_company_pool"],
      calls=["party_text.py:render"], fit="before July, by a teammate"),
    E(step=13, kind="final", name="Words between two pieces of party text take the length and kind of the pieces beside them",
      short="Words placed by their neighbours", tables=["party_text.other_words_ctx_lengths"], calls=["party_text.py:render"],
      fit="before July, 18 groups, by a teammate (fit record in the model)"),
    E(step=13, kind="final", name="TOKENS mark a line break wherever a cut splits two characters that are not spaces; sender layouts follow the customer type and whether the account is an IBAN; countries are written with Swift's own names",
      short="Line breaks, IBAN layouts, Swift country names", tables=["party_text.exact_line_breaks", "party_text.swift_v5_text"],
      calls=["party_text.py:render"], fit="before July, by a teammate (fit record in the model)"),
    E(step=13, kind="final", name="The 20 busiest senders of each bank write every piece of their name and address with the layout, length and character shape seen at their rank in the file, for every customer type and account format",
      short="Sender text by account rank", tables=["party_text.sender_rank_layouts_all"],
      calls=["party_text.py:render"], fit="before July, about 1,800 banks, by a teammate (fit records pkg10_s13_fit, pkg10_s14_fit and pkg11_s16_fit in the model)"),
    E(step=13, kind="final", name="Swiss, Luxembourg and Belgian parties take German and French names; company names are cut only between whole words",
      short="Names by language and whole words", tables=["party_text.swift_v7_pools", "party_text.safe_prefix_pool"],
      calls=["party_text.py:build_pool"], fit="before July, by a teammate (fit record pkg11_s16_fit in the model)", off_when_zero=True),
    E(step=13, kind="final", name="A fitted piece length that no name or word of the pool has is written exactly, with a longer single word cut to that length",
      short="Fitted lengths written exactly", tables=["party_text.exact_cut_lengths"], calls=["party_text.py:by_length"],
      fit="rule (s19_fit)", off_when_zero=True),
    E(step=13, kind="final", name="A company keyword longer than any word of the pool is two surnames joined by a hyphen, at its fitted length",
      short="Long company keywords", tables=["party_text.exact_join_lengths"], calls=["party_text.py:by_length"],
      fit="rule (s20_fit)", off_when_zero=True),
    E(step=13, kind="final", name="A sender's reference line of characters or numbers is on every payment or on none and changes its characters per payment; free words come on some payments only",
      short="Sender's extra line by kind", tables=["party_text.sender_t3_split"], calls=["party_text.py:render"],
      fit="Swift file, sender side, a tenth of the payments", off_when_zero=True,
      off_note="tested on three seeds and left out: the per-account pattern matched the file, but sender digits and token letters moved away from it"),
    E(step=13, kind="final", name="Business names keep their punctuation; numbered pieces, fixed characters and the third detail line as in the file",
      short="Text punctuation and numbers", tables=["party_text.preserve_business_punct", "party_text.exact_t3_index", "party_text.fix_numbered_ow1"],
      calls=["party_text.py:render"], fit="before July, by a teammate (fit record pkg10_s14_fit in the model)", off_when_zero=True),
    E(step=13, kind="table", name="Text layouts of the first round", short="First-round text layouts",
      tables=["v7_text"], replaced_by=["party_text"], fit="before July",
      replaced_note="the layouts counted in the file replace them", off_note="dropped from the model in s19: the layouts counted in the file replaced them"),
    E(step=13, kind="table", name="Long city layouts", short="Long city layouts", tables=["city_layout_fit", "long_city_counts"], fit="before July"),
    E(step=13, kind="final", name="The two check digits of an IBAN are its last six digits modulo 97, and each account of a bank has its own serial inside the country's range",
      short="IBAN check digits from the serial", tables=["iban_mod97_s21"], calls=["generation_refinements.py:account_representations"],
      fit="exact rule: in all 10,847,666 IBAN places of the file the check digits are the last six digits modulo 97 (s21)", off_when_zero=True),
    E(step=5, kind="final", name="The file ends at its last timestamp, and the last day has its own hours",
      short="Last day of the file", tables=["source_end", "last_day_hour_p"], calls=["synthetic_generator.py:chunk"],
      fit="whole file: its last timestamp, 31 July 2023; hours of the last day by the s21 build"),
    E(step=8, kind="final", name="Durations of Covered payments are set by number of banks, 3 to 6",
      short="Covered durations by number of banks", tables=["v7_duration_covered"], calls=["synthetic_generator.py:copy_core"],
      fit="before July, by the s21 build (not re-derived in this repository)"),
    E(step=10, kind="final", name="Scam payments keep the routes and the durations of their kind",
      short="Scam routes and durations", tables=["event_routing_s16", "scam_duration_quantiles"], calls=["synthetic_generator.py:copy_core"],
      fit="before July, by the s21 build (not re-derived in this repository)"),
    E(step=7, kind="final", name="Some non-USD amounts are written with two significant digits or as whole units",
      short="Non-USD amounts rounded", tables=["amount.p_sig2_nonusd", "amount.p_whole_nonusd"], calls=["notebook_support.py:generate_amounts"],
      fit="before July, by the s21 build (not re-derived in this repository)", off_when_zero=True),
    E(step=13, kind="final", name="Numbered lines of the party text by country",
      short="Numbered lines by country", tables=["party_text.country_numbered_prob"], calls=["party_text.py:render"],
      fit="before July, by the s21 build (not re-derived in this repository)"),
]

TRACE = r"""
import collections, json, os, pickle, sys
from pathlib import Path
here = os.getcwd() + os.sep
sys.path.insert(0, here)
calls = collections.defaultdict(set)
def profile(frame, event, arg):
    if event == "call" and frame.f_code.co_filename.startswith(here):
        calls[os.path.basename(frame.f_code.co_filename)].add(frame.f_code.co_name)
import main
model = pickle.load(open("model.pkl", "rb"))
sys.setprofile(profile)
main.write_csv(model, Path(here) / "trace.csv", rows=50000, seed=2026)
sys.setprofile(None)
tables = sorted(model)
nested = sorted(f"{k}.{inner}" for k, v in model.items() if isinstance(v, dict) for inner in v if isinstance(inner, str))
scalar = lambda v: isinstance(v, (bool, int, float)) and not v
zero = sorted([k for k, v in model.items() if scalar(v)]
              + [f"{k}.{inner}" for k, v in model.items() if isinstance(v, dict) for inner, w in v.items() if isinstance(inner, str) and scalar(w)])
print(json.dumps({"tables": tables, "nested": nested, "zero": zero, "calls": {k: sorted(v) for k, v in calls.items()}}))
"""


def inspect(package):
    with tempfile.TemporaryDirectory() as folder:
        with ZipFile(package) as archive:
            archive.extractall(folder)
            files = [item for item in archive.infolist() if not item.is_dir()]
        done = subprocess.run([sys.executable, "-c", TRACE], cwd=folder, capture_output=True, text=True, check=True)
    seen = json.loads(done.stdout.strip().splitlines()[-1])
    return seen, {"sha256": hashlib.sha256(Path(package).read_bytes()).hexdigest(),
                  "uncompressed_bytes": sum(item.file_size for item in files), "files": len(files)}


def status(entry, tables, calls, zero=()):
    missing = [t for t in entry["tables"] if t not in tables]
    unreached = [c for c in entry.get("calls", []) if c.split(":")[1] not in calls.get(c.split(":")[0], [])]
    # A switch or a size in the model that is zero or false turns its entry off, though the table is present.
    switched_off = [t for t in entry["tables"] if entry.get("off_when_zero") and t in zero]
    if entry.get("replaced_by") and all(t in tables for t in entry["replaced_by"]):
        return "replaced", {"replaced_by": entry["replaced_by"]}
    if missing or unreached or switched_off:
        evidence = {"tables_not_in_the_model": missing, "functions_not_reached": unreached}
        if switched_off:
            evidence["zero_in_the_model"] = switched_off
        return "off", evidence
    return "on", {}


def megabytes(tables, left_out):
    sizes = [left_out[t] for t in tables if t in left_out]
    return round(sum(sizes) / 1e6, 1) if sizes else None


def build(package):
    seen, facts = inspect(package)
    tables = set(seen["tables"]) | set(seen["nested"])
    left_out = json.loads(BUDGET.read_text()).get("full_model_tables_left_out", {})
    entries = []
    for raw in REGISTER:
        entry = dict(raw)
        entry.setdefault("rule", "")
        entry.setdefault("calls", [])
        state, evidence = status(entry, tables, seen["calls"], set(seen.get("zero", [])))
        entry["status"] = state
        entry["evidence"] = evidence
        if state == "off":
            entry["left_out_megabytes"] = megabytes(entry["tables"], left_out)
        entries.append(entry)
    rules = sorted({e["rule"] for e in entries if e["rule"]})
    by_rule = {r: sorted({e["status"] for e in entries if e["rule"] == r}) for r in rules}
    summary = {
        "numbered_rules": len(rules),
        "numbered_rules_on": sum(states == ["on"] for states in by_rule.values()),
        "numbered_rules_replaced": sorted(r for r, states in by_rule.items() if "replaced" in states),
        "numbered_rules_off": sorted(r for r, states in by_rule.items() if "off" in states),
        "first_round_tables_on": sum(e["kind"] == "table" and e["status"] == "on" for e in entries),
        "first_round_tables_off": sum(e["kind"] == "table" and e["status"] == "off" for e in entries),
        "first_round_tables_replaced": sum(e["kind"] == "table" and e["status"] == "replaced" for e in entries),
        "final_round_additions_on": sum(e["kind"] == "final" and e["status"] == "on" for e in entries),
        "final_round_additions": sum(e["kind"] == "final" for e in entries),
        "reduced": sum(bool(e.get("reduced")) and e["status"] == "on" for e in entries),
        "unreached": sum(e["status"] == "off" and not e["evidence"]["tables_not_in_the_model"]
                         and bool(e["evidence"]["functions_not_reached"]) for e in entries),
        "zero_in_the_model": sum(e["status"] == "off" and bool(e["evidence"].get("zero_in_the_model")) for e in entries),
    }
    return {"package": facts, "traced_rows": 50000, "summary": summary,
            "steps": [{"step": n, "name": name, "sets": sets} for n, name, sets in STEPS],
            "blocks": [{"name": name, "steps": list(steps)} for name, steps in BLOCKS], "entries": entries}


MARK = {"on": "In the package", "replaced": "Replaced", "off": "Off"}


def cell(entry):
    if entry["status"] == "on":
        return "In the package" + (f"; {entry['reduced']}" if entry.get("reduced") else "")
    if entry["status"] == "replaced":
        return "Replaced: " + entry.get("replaced_note", "another table takes its place")
    size = entry.get("left_out_megabytes")
    why = []
    if entry["kind"] == "final" and entry["evidence"]["tables_not_in_the_model"]:
        why.append("not in this package")
    elif entry["evidence"]["tables_not_in_the_model"]:
        why.append("table left out of the 5 MB model" + (f" ({size} MB in the first-round model)" if size and size >= 0.1 else ""))
    elif entry["evidence"]["functions_not_reached"]:
        why.append("its table is in the model but the code does not reach it")
    elif entry["evidence"].get("zero_in_the_model"):
        why.append("set to zero in the model")
    if entry.get("off_note"):
        why.append(entry["off_note"])
    return "Off: " + "; ".join(why)


def evidence(entry):
    parts = ["`" + "`, `".join(entry["tables"]) + "`"]
    if entry["calls"]:
        parts.append("calls " + ", ".join(f"`{c.split(':')[1]}`" for c in entry["calls"]))
    return "; ".join(parts)


def markdown(result):
    s, p = result["summary"], result["package"]
    kinds = {"rule": "First-round rule", "table": "First-round table", "final": "Final round"}
    lines = [
        "# Business-rule map of the submitted package", "",
        f"What acts when [`submission/PEARSEN_generator.zip`](submission/README.md) writes a payment "
        f"(SHA-256 beginning `{p['sha256'][:8]}`, {p['uncompressed_bytes']:,} bytes, {p['files']} files). "
        "Built by [`business_rule_map/package_map.py`](business_rule_map/package_map.py) from the model inside the ZIP "
        f"and a traced run of {result['traced_rows']:,} rows; the register is "
        "[`business_rule_map/package_rules.json`](business_rule_map/package_rules.json). "
        "[BUSINESS_RULE_MAP.md](BUSINESS_RULE_MAP.md) describes the 761 MB generator of the first round, with the "
        "evidence behind each rule.", "",
        "## Summary", "",
        f"- **{s['numbered_rules_on']} of the {s['numbered_rules']} numbered rules act in the package.**"
        + (f" Replaced: {', '.join(s['numbered_rules_replaced'])}." if s["numbered_rules_replaced"] else "")
        + (f" Off: {', '.join(s['numbered_rules_off'])}." if s["numbered_rules_off"] else ""),
        f"- **{s['final_round_additions_on']} final-round additions** write the columns as the file writes them and "
        "add new bank pairs and regular receivers.",
        f"- **{s['first_round_tables_off']} first-round tables are off**"
        + (": they did not fit in 5 MB." if not s["unreached"] else f"; {s['unreached']} of them are in the model but the code does not reach them.")
        + f" In the package: {s['first_round_tables_on']}. Replaced: {s['first_round_tables_replaced']}.",
        f"- **{s['reduced']} entries run on smaller tables** than in the first round.", "",
        "## How a payment is built", "",
        "```mermaid", "flowchart TB",
    ]
    groups = [("Route and customers", (1, 2, 3)), ("The payment", (4, 5, 6, 7, 8)), ("Events, receivers and fields", (9, 10, 11, 12, 13))]
    for g, (title, numbers) in enumerate(groups):
        lines.append(f'  subgraph G{g}["{title}"]')
        lines.append("    direction LR")
        for n in numbers:
            name = next(x["name"] for x in result["steps"] if x["step"] == n)
            here = [e for e in result["entries"] if e["step"] == n]
            on = sum(e["status"] == "on" for e in here)
            off = sum(e["status"] == "off" for e in here)
            lines.append(f'    S{n}["{n} · {name}<br/>{on} in the package' + (f", {off} off" if off else "") + '"]')
        lines.append("    " + " --> ".join(f"S{n}" for n in numbers))
        lines.append("  end")
    lines += ["  G0 --> G1", "  G1 --> G2", "```", ""]
    for step in result["steps"]:
        lines += [f"### Step {step['step']}: {step['name']}", "", f"Sets: {step['sets'].lower()}.", "",
                  "| Rule | In plain words | Kind | Numbers from | In the package | Tables and code |", "|---|---|---|---|---|---|"]
        for e in (x for x in result["entries"] if x["step"] == step["step"]):
            lines.append(f"| {e['rule'] or ''} | {e['name']} | {kinds[e['kind']]} | {e['fit']} | {cell(e)} | {evidence(e)} |")
        lines.append("")
    lines += ["## First-round tables that are not in the 5 MB model", "",
              "| Step | Left out | Megabytes in the first-round model |", "|---|---|---:|"]
    for e in (x for x in result["entries"] if x["status"] == "off" and x["kind"] != "final" and x["evidence"]["tables_not_in_the_model"]):
        size = e.get("left_out_megabytes")
        lines.append(f"| {e['step']} | {e['name']} | {'under 0.1' if size is not None and size < 0.1 else size if size is not None else ''} |")
    lines += ["", "## How the marks are decided", "",
              "An entry is **in the package** when every table it needs is in `model.pkl` and every function it names was "
              "called in the traced run. It is **replaced** when a table in the model takes its place, and **off** when a "
              "table is missing, a switch or size it names is zero in the model, or the code is never reached. Which tables and functions belong to an entry is our reading "
              "of `synthetic_generator.py`; the tables and the calls are read from the package itself.", "",
              "Rebuild after any change of the package:", "", "```bash", "python business_rule_map/package_map.py", "```", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    package = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "submission/PEARSEN_generator.zip"
    result = build(package)
    (ROOT / "business_rule_map/package_rules.json").write_text(json.dumps(result, indent=2) + "\n")
    (ROOT / "PACKAGE_RULE_MAP.md").write_text(markdown(result))
    print(json.dumps(result["summary"], indent=2))
    for entry in result["entries"]:
        print(f"{entry['step']:>2} {entry['status']:8s} {entry['rule'] or '-':5s} {entry['short']}")
