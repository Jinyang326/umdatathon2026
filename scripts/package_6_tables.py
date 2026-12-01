"""Build the model of package 6 from the teammate's model and the model of package 5.

    python scripts/package_6_tables.py TEAMMATE_MODEL.pkl PACKAGE_5_MODEL.pkl OUTPUT.pkl [--hour-tables] [--romance-victims]

The teammate's model comes from `PEARSEN_generator_pkg4_s3.zip` (SHA-256
e364ec81465f693393f9b93bd3189c2aa04cb6a15b0acdf3a4aa5b3dcf3d4893), which he built on package 4. Against package 4 it
adds `receiver_structure`, `sender_structure`, `country_serial_lo`, `country_serial_hi`, `country_serial_fit` and
`party_text_v2_fit`, and replaces `party_text`, `slots` and `iban_presentation_fallback`. His fitting scripts are not
in this repository; the fit records inside the model give the cut-off (payments before July) and the counts.

With --hour-tables the script takes from package 5 the hour tables fitted by the country of the first bank on the
route (`hour`, `weekday_hours`, `hour_fit`), and with --romance-victims the romance victims by country
(`romance_victim_countries`, `romance_victim_fit`). Package 5's 6,000 text layouts are never taken: they would replace
the teammate's party-text tables. Package 6 uses neither option (results in
`reviews/final_generator_package_6_20261201.md`), so its model is the teammate's model as he built it.

The model stays on the team's computer and goes into the ZIP; it is not committed.
"""
import argparse
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

HOUR = ('hour', 'weekday_hours', 'hour_fit')
ROMANCE = ('romance_victim_countries', 'romance_victim_fit')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('teammate_model')
    parser.add_argument('package_5_model')
    parser.add_argument('output')
    parser.add_argument('--hour-tables', action='store_true')
    parser.add_argument('--romance-victims', action='store_true')
    args = parser.parse_args()
    model = pickle.load(open(args.teammate_model, 'rb'))
    package_5 = pickle.load(open(args.package_5_model, 'rb'))
    for key in (HOUR if args.hour_tables else ()) + (ROMANCE if args.romance_victims else ()):
        model[key] = package_5[key]
    with open(args.output, 'wb') as stream:
        pickle.dump(model, stream, protocol=5)
    print(Path(args.output).stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
