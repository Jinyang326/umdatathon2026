"""Party text for the final package: DETAILS and TOKENS written the way the Swift file writes them.

What the file shows, and this module follows:
  * every letter is uppercase and transliterated to plain ASCII;
  * the first line is "/" and the account number without its _FAKE_ prefix (some rows have "//", some no account line);
  * the rest follows a layout: either numbered lines (1/ name, 2/ street, 3/ country and city) or one running text,
    cut every 35 characters (33 after a numbered prefix), with <line_break:35> in TOKENS when it was cut;
  * TOKENS names each piece and its length, country or mask; consumers carry first and last names, businesses a
    business name and often a company keyword.
The layouts, the masks of short codes and three word lists are counted from the file (scripts/fit_party_text.py).
Names, streets, cities and postcodes come from Faker in the language of the party's country.
"""
from bisect import bisect_right

import numpy as np
import pycountry
try:  # Unidecode is in the organisers' library list of 1 December 2026; the five libraries named in the case study have AnyAscii
    from unidecode import unidecode
except ImportError:
    unidecode = None
try:
    from anyascii import anyascii
except ImportError:
    anyascii = None
if unidecode is None and anyascii is None:
    raise ImportError("party_text requires either unidecode or anyascii")
from faker import Faker
from faker.config import AVAILABLE_LOCALES

WRAP, NUMBERED_WRAP = 35, 33
POOL = 1200
MASK64 = (1 << 64) - 1
DIGITS, LETTERS = "0123456789", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SHORT_COMPANY_KEYWORDS = (
    "CO", "SA", "AG", "NV", "BV", "AB", "AS", "OY", "SE", "LP", "PC",
    "INC", "LTD", "LLC", "PLC", "LLP", "SRL", "SPA", "SAS",
    "CORP", "SONS", "S.A.", "S.L.", "C.V.", "GMBH", "SARL",
    "GROUP", "TRUST", "HOUSE", "CORP.", "FIGLI",
    "GLOBAL", "STUDIO", "AGENCY", "S.A.S.", "S.R.L.", "D.O.O.",
    "LIMITED", "HOLDING", "COMPANY", "PARTNER", "SYSTEMS", "VENTURE", "TRADING", "CAPITAL",
    "HOLDINGS", "PARTNERS", "SERVICES", "ADVISORY", "S.A.R.L.",
    "LOGISTICS", "SOLUTIONS", "FINANCIAL", "MARKETING", "RESOURCES",
    "ENTERPRISE", "ASSOCIATES", "INDUSTRIES", "CONSULTING", "PROPERTIES", "INVESTMENT",
    "CORPORATION", "DEVELOPMENT", "INVESTMENTS", "ENTERPRISES", "ENGINEERING",
    "INCORPORATED", "TECHNOLOGIES", "CONSTRUCTION", "DISTRIBUTION",
    "INTERNATIONAL", "MANUFACTURING", "ENTERTAINMENT", "COMMUNICATION",
    "TRANSPORTATION", "COMMUNICATIONS", "INFRASTRUCTURE", "PHARMACEUTICAL",
    "PHARMACEUTICALS",
    "HOLDINGS LIMITED", "SERVICES LIMITED", "SOLUTIONS LIMITED",
    "ENTERPRISES LIMITED", "INVESTMENTS LIMITED", "TECHNOLOGIES LIMITED",
    "INTERNATIONAL LIMITED", "COMMUNICATIONS LIMITED", "INFRASTRUCTURE HOLDINGS",
)
TWO_CHAR_TOKENS = ("CA", "NY", "TX", "FL", "WA", "ON", "QC", "NW", "SW", "NE", "SE", "ST", "RD", "AV")
BUSINESS_LOCALE_OVERRIDE = {
    "UA": ("ru_RU", "ru_RU", "uk_UA"),
    "IL": ("en_US",),
    "IN": ("en_US",),
}
# Countries without a Faker locale of their own; the rest fall back to British English.
NEAREST = {"HK": "zh_CN", "MO": "zh_CN", "SG": "id_ID", "MY": "id_ID", "EC": "es_CO", "PE": "es_CO", "BO": "es_CO", "PY": "es_AR",
           "UY": "es_AR", "ET": "sw", "TZ": "sw", "KE": "en_KE", "UG": "en_GB", "MW": "en_GB", "IM": "en_GB", "JE": "en_GB",
           "GG": "en_GB", "ZA": "en_GB", "KW": "ar_SA", "QA": "ar_SA", "OM": "ar_SA", "IQ": "ar_AA", "LB": "ar_AA", "MA": "fr_DZ",
           "TN": "fr_DZ", "KZ": "ru_RU", "BY": "ru_RU", "MD": "ro_RO", "RS": "sr_BA", "ME": "sr_BA", "MC": "fr_FR", "LI": "de_CH",
           "MQ": "fr_FR", "GP": "fr_FR", "RE": "fr_FR", "GF": "fr_FR", "PF": "fr_FR", "PM": "fr_FR", "YT": "fr_FR", "BQ": "nl_NL"}
PREFERRED = {"IN": ("hi_IN", "ta_IN", "en_IN"), "CH": ("de_CH", "fr_CH", "it_CH"), "BE": ("nl_BE", "fr_BE"), "CA": ("en_CA", "fr_CA"), "DK": ("da_DK",),
             "LU": ("de_DE", "fr_FR"), "IE": ("en_IE",), "NG": ("en_NG",), "PH": ("en_PH",), "TH": ("th_TH",), "BD": ("bn_BD",), "DZ": ("ar_DZ", "fr_DZ"),
             "BA": ("bs_BA",)}
SWIFT_V5_LOCALES = {
    "AE": ("ar_DZ",), "BH": ("ar_DZ",), "EG": ("ar_DZ",), "JO": ("ar_DZ",),
    "LY": ("ar_DZ",), "SY": ("ar_DZ",), "YE": ("ar_DZ",), "SA": ("ar_DZ",),
    "QA": ("ar_DZ",), "OM": ("ar_DZ",), "KW": ("ar_DZ",), "IQ": ("ar_DZ",),
    "PS": ("ar_DZ",), "SD": ("ar_DZ", "en_GB"), "SS": ("ar_DZ", "en_GB"),
    "DZ": ("ar_DZ", "fr_DZ"),
    "CH": ("de_CH", "fr_CH", "it_IT"),
    "LU": ("de_DE", "fr_FR"),
    "LI": ("de_CH", "de_AT"),
    "ZA": ("en_GB",),
    "ET": ("sw",),
    "KP": ("ko_KR",),
    "CY": ("el_GR",), "AL": ("el_GR",),
    "MT": ("it_IT",), "SM": ("it_IT",),
    "BA": ("hr_HR",), "ME": ("hr_HR",), "RS": ("hu_HU",),
    "PA": ("es_CO",), "GT": ("es_CO",), "DO": ("es_CO",), "HN": ("es_CO",),
    "CU": ("es_CO",), "CR": ("es_CO",), "VE": ("es_CO",), "NI": ("es_CO",),
    "LB": ("fr_FR",), "KH": ("fr_FR",), "BF": ("fr_FR",), "BI": ("fr_FR",),
    "BJ": ("fr_FR",), "HT": ("fr_FR",), "CM": ("fr_FR",), "MG": ("fr_FR",),
    "SN": ("fr_FR",), "LA": ("fr_FR",), "RW": ("fr_FR",), "CI": ("fr_FR",),
    "GN": ("fr_FR",), "NC": ("fr_FR",), "WF": ("fr_FR",), "MC": ("fr_FR",),
    "MQ": ("fr_FR",), "GP": ("fr_FR",), "RE": ("fr_FR",), "GF": ("fr_FR",),
    "PF": ("fr_FR",), "PM": ("fr_FR",), "YT": ("fr_FR",),
    "MZ": ("pt_PT",), "AO": ("pt_PT",), "CV": ("pt_PT",), "GW": ("pt_PT",),
    "KG": ("ru_RU",), "MN": ("ru_RU",), "TM": ("ru_RU",),
    "UZ": ("uk_UA",), "TJ": ("ru_RU", "fa_IR"), "AF": ("fa_IR",),
    "SX": ("nl_NL",), "BQ": ("nl_NL",),
    "IN": ("hi_IN", "ta_IN", "en_IN"),
}
SWIFT_V7_LOCALES = {
    **SWIFT_V5_LOCALES,
    "CH": ("de_CH", "fr_CH"),
    "LU": ("de_DE", "fr_FR"),
    "BE": ("fr_FR", "fr_FR", "nl_BE"),
}
SWIFT_COUNTRY_NAMES = {
    "GB": "UNITED GREAT BRITAIN AND NORTHERN IRELAND",
    "AR": "ARGENTINE REPUBLIC",
    "KP": "DEMOCRATIC REPUBLIC OF KOREA",
    "CD": "DEMOCRATIC REPUBLIC OF CONGO",
    "BS": "THE BAHAMAS",
    "BO": "BOLIVIA",
    "KR": "REPUBLIC OF KOREA",
    "ET": "DEMOCRATIC ETHIOPIA",
    "CG": "REPUBLIC OF THE CONGO",
    "CI": "COTE D IVOIRE",
    "GF": "GUYANA",
    "RU": "RUSSIA",
    "TR": "TURKEY",
    "VN": "VIETNAM",
    "TW": "TAIWAN",
    "PT": "PORTUGUESE REPUBLIC",
    "SK": "SLOVAK REPUBLIC",
    "MO": "MACAU",
    "VG": "BRITISH VIRGIN ISLANDS",
    "LA": "LAO REPUBLIC",
    "MM": "BURMA",
    "VE": "VENEZUELA",
    "VA": "VATICAN CITY",
    "UY": "ORIENTAL URUGUAY",
    "MD": "MOLDOVA",
    "TZ": "TANZANIA",
    "PS": "PALESTINE",
    "IR": "IRAN",
    "SY": "SYRIA",
    "VI": "UNITED STATES VIRGIN ISLANDS",
}
# One odd multiplier per kind of piece: the high bits of account_hash * multiplier pick the piece, so an account keeps
# its name and address, and the kinds do not move together.
UNORDERED_CITIES = {"it_IT"}
RANK_PIECE_ORDER = ("business", "business_core", "city", "company_keyword", "first_name", "last_name", "street", "other_words")


def _unpack_rank_entry(entry, compact_mode=1):
    """Unpack compact rank entry to standard runtime tuple (mode 1=len, 2=len+shape, 3=len+spaces, 4=len+shape4)."""
    layout_idx = entry[0]
    raw_lens = entry[1]
    shapes = {}
    shapes4 = {}
    spaces = {}
    if isinstance(raw_lens, (bytes, bytearray)):
        if compact_mode == 2:
            fitted_lengths = {}
            for i in range(0, len(raw_lens), 3):
                pname = RANK_PIECE_ORDER[raw_lens[i]]
                fitted_lengths[pname] = raw_lens[i + 1]
                sbyte = raw_lens[i + 2]
                if sbyte != 255:
                    shapes[pname] = (sbyte >> 4, sbyte & 0x0F)
        elif compact_mode == 4:
            fitted_lengths = {}
            for i in range(0, len(raw_lens), 3):
                pname = RANK_PIECE_ORDER[raw_lens[i]]
                fitted_lengths[pname] = raw_lens[i + 1]
                sbyte = raw_lens[i + 2]
                if sbyte != 255:
                    shapes4[pname] = ((sbyte >> 5) & 7, (sbyte >> 3) & 3, (sbyte >> 1) & 3, sbyte & 1)
        elif compact_mode == 3:
            fitted_lengths = {}
            for i in range(0, len(raw_lens), 2):
                b0 = raw_lens[i]
                pname = RANK_PIECE_ORDER[b0 >> 4]
                fitted_lengths[pname] = raw_lens[i + 1]
                ns = b0 & 0x0F
                if ns < 15:
                    spaces[pname] = ns
        else:
            fitted_lengths = {RANK_PIECE_ORDER[raw_lens[i]]: raw_lens[i + 1] for i in range(0, len(raw_lens), 2)}
    else:
        fitted_lengths = dict(raw_lens)
    ow_len = fitted_lengths.pop("other_words", None)
    shapes.pop("other_words", None)
    shapes4.pop("other_words", None)
    spaces.pop("other_words", None)
    t3_spec = entry[2] if len(entry) >= 3 else None
    extra = {}
    if ow_len is not None:
        extra["ow"] = ow_len
    if shapes:
        extra["shapes"] = shapes
    if shapes4:
        extra["shapes4"] = shapes4
    if spaces:
        extra["spaces"] = spaces
    if len(entry) >= 4 and entry[3] is not None:
        if isinstance(entry[3], dict):
            extra.update(entry[3])
        else:
            extra["chr"] = entry[3]
    if extra:
        return (layout_idx, fitted_lengths, t3_spec, extra)
    if t3_spec is not None:
        return (layout_idx, fitted_lengths, t3_spec)
    return (layout_idx, fitted_lengths)
STABLE = {"first_name": 0x9E3779B97F4A7C15, "last_name": 0xC2B2AE3D27D4EB4F, "business": 0x165667B19E3779F9,
          "business_core": 0x165667B19E3779F9, "company_keyword": 0x27D4EB2F165667C5, "street": 0x85EBCA77C2B2AE63,
          "city": 0xFF51AFD7ED558CCD, "post_code": 0xC4CEB9FE1A85EC53, "name": 0x2545F4914F6CDD1D}
OTHER_WORDS = 0xD6E8FEB86659FD93


BUSINESS_LENGTH_QUANTILES = (2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 9, 9, 9, 9, 9, 9, 10, 10, 10, 10, 10, 10, 11, 11, 11, 11, 11, 12, 12, 12, 12, 12, 13, 13, 13, 13, 13, 14, 14, 14, 15, 15, 15, 15, 16, 16, 17, 17, 18, 18, 19, 19, 20, 21, 22, 23, 23, 24, 25, 25, 26, 27, 28, 29, 31, 33, 34, 36, 38, 42, 46)

def plain_upper(text):
    """Uppercase ASCII spelled with Unidecode, as in the file (IAROSLAV, NATAL'IA, SUN  WEI ).

    Without Unidecode the text is spelled with AnyAscii, keeping a space after each Chinese syllable."""
    out = []
    for char in text:
        if char in "\r\n\t":
            out.append(" ")
        elif unidecode is not None:
            out.append(unidecode(char))
        elif "\u3400" <= char <= "\u9fff":
            out.append(anyascii(char) + " ")
        else:
            out.append(anyascii(char))
    return "".join(out).upper()


def locales_for(country):
    if country in PREFERRED:
        return PREFERRED[country]
    own = tuple(sorted(name for name in AVAILABLE_LOCALES if name.endswith("_" + country)))
    return own or (NEAREST.get(country, "en_GB"),)


def build_pool(locale, seed, full_company_pool=False, preserve_business_punct=False, swift_v7_pools=False):
    fake = Faker(locale)
    fake.seed_instance(seed)

    def many(method, count=POOL):
        values = []
        for _ in range(count):
            value = plain_upper(method())
            value = value if value.endswith(" ") and len(value) > 1 else value.strip()
            if value:
                values.append(value)
        return values or ["X"]

    keywords = many(fake.company_suffix, 80)
    companies = many(fake.company)
    endings = sorted(set(keywords), key=lambda ending: (-len(ending), ending))  # fixed order: sets vary from run to run
    cores, whole = [], []
    for company in companies:
        for ending in endings:
            if company.endswith(" " + ending) and len(company) > len(ending) + 1:
                cores.append(company[:-len(ending) - 1])
                break
        else:
            whole.append(company)
    business_pool = whole
    if full_company_pool and companies:
        if preserve_business_punct:
            business_pool = list(companies)
        else:
            business_pool = [
                (val.replace(", ", " ").replace(",", "") if (idx % 2 == 0 and "," in val) else val)
                for idx, val in enumerate(companies)
            ]

    def company_lengths(values):
        by_length = {}
        if swift_v7_pools:
            for value in sorted(set(values)):
                if value:
                    by_length.setdefault(len(value), []).append(value)
            fallback = {}
            for value in values:
                head = value.split()[0].rstrip(",")
                if head:
                    fallback.setdefault(len(head), set()).add(head)
            for n, cands in fallback.items():
                if len(by_length.get(n, ())) < 3:
                    by_length[n] = sorted(set(by_length.get(n, ())) | cands)
        else:
            variants = sorted(set(values) | {value.split()[0] for value in values})
            for value in variants:
                by_length.setdefault(len(value), []).append(value)
        return [by_length[min(by_length, key=lambda n: (abs(n - target), n))]
                for target in range(max(BUSINESS_LENGTH_QUANTILES) + 1)]

    first, last = many(fake.first_name), many(fake.last_name)
    city = fake.city
    if locale in UNORDERED_CITIES:
        # Faker keeps these city names in a set, whose order changes from one Python process to the next.
        names = sorted({name for provider in fake.providers for name in getattr(provider, "cities", ()) if isinstance(name, str)})
        picks = iter(np.random.default_rng(seed).integers(0, len(names), POOL).tolist())
        city = lambda: names[next(picks)]
    out_pool = {"business_by_length": company_lengths(business_pool or cores or companies),
                "core_by_length": company_lengths(cores or whole or companies), "first_name": first, "last_name": last, "business": business_pool or cores or companies, "business_core": cores or whole or companies,
                "company_keyword": keywords, "street": many(fake.street_name), "city": many(city), "post_code": many(fake.postcode),
                "name": [a + " " + b for a, b in zip(first, last)]}
    if swift_v7_pools:
        out_pool["business_comma_words"] = sorted({v.split()[0] for v in (business_pool or companies or ()) if v and v.split()[0].endswith(",")})
    return out_pool


def compile_layout(blob, codes):
    """Bytes -> (prefix, lines); a line is (numbered prefix, steps); a step is a literal or a (token, parameter) pair."""
    prefix, lines, steps, literal = chr(blob[0]), [], [], ""
    for byte in blob[1:]:
        if byte >= 0x80:
            if literal:
                steps.append(literal); literal = ""
            name, _, param = codes[byte - 0x80].partition(":")
            steps.append((name, param, name))
        elif byte == 10:
            if literal:
                steps.append(literal); literal = ""
            lines.append(steps); steps = []
        else:
            literal += chr(byte)
    if literal:
        steps.append(literal)
    if steps or len(blob) > 1:
        lines.append(steps)
    compiled = []
    for steps in lines:
        numbered = ""
        if steps and isinstance(steps[0], str) and len(steps[0]) >= 2 and steps[0][0].isdigit() and steps[0][1] == "/":
            numbered, rest = steps[0][:2], steps[0][2:]
            steps = ([rest] if rest else []) + steps[1:]
        tokens = [index for index, step in enumerate(steps) if not isinstance(step, str)]
        for here, after in zip(tokens, tokens[1:]):
            # "RAMIREZ PLC": the keyword is tagged apart, so the business name before it is the name without its ending
            if steps[here][0] == "business" and steps[after][0] == "company_keyword":
                steps[here] = ("business_core", "", "business")
        compiled.append((numbered, steps))
    return prefix, compiled


def _adj_street_mask(steps):
    """Bitmask of step indices whose <chr> token sits immediately next to <street>."""
    tokens = [idx for idx, step in enumerate(steps) if not isinstance(step, str)]
    mask = 0
    for pos, idx in enumerate(tokens):
        if steps[idx][0] == "chr":
            prev_street = pos > 0 and steps[tokens[pos - 1]][0] == "street"
            next_street = pos + 1 < len(tokens) and steps[tokens[pos + 1]][0] == "street"
            if prev_street or next_street:
                mask |= 1 << idx
    return mask


def _other_words_bucket(prev_tok, next_tok, has_street_before=True):
    """Semantic placement bucket for an <other_words> token from its neighbor tags."""
    if next_tok in ("country_code", "country_name") and prev_tok in ("street", "chr", "post_code", "other_words"):
        return "before_cc"
    if next_tok is None and prev_tok in ("business", "business_core", "last_name", "street", "city", "post_code", "chr"):
        return "tail_end"
    if next_tok == "city" and prev_tok == "chr" and not has_street_before:
        return "chr_to_city_nost"
    if next_tok == "city" and prev_tok in ("street", "chr", "other_words"):
        return "before_city"
    if next_tok == "post_code" and prev_tok == "street":
        return "street_to_pc"
    if next_tok == "post_code" and prev_tok == "chr":
        return "chr_to_pc"
    if next_tok == "street" and prev_tok in ("business", "business_core", "first_name"):
        return "name_to_street"
    if next_tok == "chr" and prev_tok in ("business", "business_core", "first_name"):
        return "name_to_chr"
    if next_tok == "street" and prev_tok in ("company_keyword", "last_name"):
        return "kw_to_street"
    return "other"


def _sample_mask(mask_pair, seed_val):
    """Sample a string from a (masks, cdf) pair using a 64-bit LCG seed."""
    m_list, m_cdf = mask_pair
    if not m_list:
        return ""
    d = seed_val & MASK64
    hmask = m_list[min(bisect_right(m_cdf, ((d >> 20) % 1000003) / 1000003.0), len(m_list) - 1)]
    out = []
    for ch in hmask:
        d = (d * 2862933555777941757 + 3037000493) & MASK64
        out.append(DIGITS[(d >> 30) % 10] if ch == "9" else LETTERS[(d >> 30) % 26] if ch == "A" else ch)
    return "".join(out)


def _load_mask_map(raw):
    out = {}
    for key, entry in raw.items():
        w = np.asarray(entry["weights"], dtype=np.float64)
        tot = float(w.sum())
        if entry["masks"] and tot > 0.0:
            out[key] = (list(entry["masks"]), np.cumsum(w / tot).tolist())
    return out


def _is_numbered_layout(prefix, lines):
    if any(num == "1/" for num, _ in lines):
        return True
    if (lines and not lines[0][0] and len(lines[0][1]) == 1
        and not isinstance(lines[0][1][0], str) and lines[0][1][0][0] == "other_words"
        and any(num in ("2/", "3/") for num, _ in lines[1:])):
        return True
    if (prefix == "N" and lines and not lines[0][0] and len(lines[0][1]) >= 2
        and not isinstance(lines[0][1][0], str) and lines[0][1][0][0] == "other_words"):
        st1 = lines[0][1][1]
        if isinstance(st1, str) and st1.startswith("1/"):
            return True
        if not isinstance(st1, str) and st1[0] == "other_words" and any(num in ("2/", "3/") for num, _ in lines[1:]):
            return True
    return False


class PartyText:
    def __init__(self, table, seed):
        self.seed = int(seed)
        codes = table["codes"]
        self.groups, self._group_lines, self.t3_prob, self._group_split = {}, {}, {}, {}
        for key, group in table["groups"].items():
            layouts = [compile_layout(blob, codes) for blob in group["layouts"].split(b"\x00")]
            weights = np.asarray(group["weights"], dtype=np.float64)
            cdf = np.cumsum(weights / weights.sum())
            self.groups[key] = (layouts, cdf)
            self._group_lines[key] = [
                (prefix, [(num, st, _adj_street_mask(st)) for num, st in lines])
                for prefix, lines in layouts
            ]
            is_num = np.array([_is_numbered_layout(pfx, lines) for pfx, lines in layouts], dtype=bool)
            num_idx = np.flatnonzero(is_num)
            pln_idx = np.flatnonzero(~is_num)
            num_cdf = np.cumsum(weights[num_idx] / weights[num_idx].sum()).tolist() if len(num_idx) and weights[num_idx].sum() > 0 else None
            pln_cdf = np.cumsum(weights[pln_idx] / weights[pln_idx].sum()).tolist() if len(pln_idx) and weights[pln_idx].sum() > 0 else None
            self._group_split[key] = (num_idx.tolist(), num_cdf, pln_idx.tolist(), pln_cdf)
            if "t3_prob" in group:
                raw_prob = np.asarray(group["t3_prob"], dtype=np.float64)
                if np.issubdtype(np.asarray(group["t3_prob"]).dtype, np.integer):
                    raw_prob = raw_prob / 65535.0
                self.t3_prob[key] = raw_prob
            else:
                self.t3_prob[key] = None
        cnp = table.get("country_numbered_prob")
        if cnp is not None:
            self.cnp_index = {c: i for i, c in enumerate(cnp["countries"])}
            self.cnp_probs = np.asarray(cnp["probs"], dtype=np.uint16)
            self.cnp_recv_use_rc = bool(cnp.get("recv_use_rc", True))
        else:
            self.cnp_index = None
            self.cnp_probs = None
            self.cnp_recv_use_rc = True
        self.t3_groups = {}
        for key, group in table.get("t3_groups", {}).items():
            layouts = [
                [(num, st) for num, st in compile_layout(blob, codes)[1]]
                for blob in group["layouts"].split(b"\x00")
            ]
            weights = np.asarray(group["weights"], dtype=np.float64)
            self.t3_groups[key] = (layouts, np.cumsum(weights / weights.sum()).tolist())
        self.sender_t3_mix = table.get("sender_t3_mix")
        # Final round: a sender's reference line (characters or numbers) is on every payment or on none; free words
        # are added to some payments only. Each kind of extra line keeps its own layouts and weights.
        self.sender_t3_split = table.get("sender_t3_split")
        self.t3_kinds = {}
        if self.sender_t3_split:
            for key, (layouts, cdf) in self.t3_groups.items():
                weights = np.diff(np.r_[0.0, np.asarray(cdf, dtype=np.float64)])
                reference = np.array([any(not isinstance(step, str) and step[0] in ("chr", "numerical")
                                          for _, steps in lines for step in steps) for lines in layouts])
                kinds = {}
                for name, mask in (("reference", reference), ("words", ~reference)):
                    index = np.flatnonzero(mask)
                    w = weights[index]
                    kinds[name] = ([layouts[i] for i in index], np.cumsum(w / w.sum()).tolist()) if w.sum() > 0 else None
                kinds["reference_share"] = float(weights[reference].sum())
                self.t3_kinds[key] = kinds
        self.sender_rank_layouts = table.get("sender_rank_layouts", {})
        raw_rank_all = table.get("sender_rank_layouts_all", {})
        compact_mode = table.get("compact_rank_layouts")
        if compact_mode and raw_rank_all:
            mode_int = int(compact_mode)
            self.sender_rank_layouts_all = {
                gk: {
                    bank: tuple(None if e is None else _unpack_rank_entry(e, compact_mode=mode_int) for e in entries)
                    for bank, entries in bmap.items()
                }
                for gk, bmap in raw_rank_all.items()
            }
        else:
            self.sender_rank_layouts_all = raw_rank_all
        self.exact_t3_index = bool(table.get("exact_t3_index"))
        self.sender_bank_layouts = {}
        for gk, bmap in table.get("sender_bank_layouts", {}).items():
            out_b = {}
            for bank, (idxs, bweights) in bmap.items():
                bw = np.asarray(bweights, dtype=np.float64)
                btot = float(bw.sum())
                if len(idxs) and btot > 0.0:
                    out_b[bank] = (np.asarray(idxs, dtype=np.int64), np.cumsum(bw / btot).tolist())
            if out_b:
                self.sender_bank_layouts[gk] = out_b
        self.masks = list(table["masks"])
        mask_weights = np.asarray(table["mask_weights"], dtype=np.float64)
        self.mask_cdf = np.cumsum(mask_weights / mask_weights.sum()).tolist()
        self.masks_by_context = _load_mask_map(table.get("masks_by_context", {}))
        self.masks_by_role_biz_ctx = _load_mask_map(table.get("masks_by_role_biz_ctx", {}))
        self.adj_street_by_country = _load_mask_map(table.get("adj_street_masks_by_country", {}))
        self.adj_street_by_rb_cc = _load_mask_map(table.get("adj_street_masks_by_rb_cc", {}))
        self.other_body_by_country = _load_mask_map(table.get("other_body_masks_by_country", {}))
        self.other_body_by_rb_cc = _load_mask_map(table.get("other_body_masks_by_rb_cc", {}))
        self.post_code_masks = _load_mask_map(table.get("country_post_code_masks", {}))
        self.post_code_masks_by_role = _load_mask_map(table.get("post_code_masks_by_role", {}))
        self.words = {kind: list(table[kind]) or ["X"] for kind in ("finance_word", "stop_word", "other_word")}
        self.pools, self.country_locales, self.country_names = {}, {}, {}
        # Final round: how the file cuts a long line, and the share of one-code texts that are the party's bank code.
        self.cut_as_file = bool(table.get("cut_between_pieces"))
        self.bank_code_share = table.get("bank_code_share")
        self.global_plain_wrap = bool(table.get("global_plain_wrap"))
        self.enrich_pools = bool(table.get("enrich_pools"))
        self.country_prefix_pool = bool(table.get("country_prefix_pool"))
        self.swift_v4_text = bool(table.get("swift_v4_text"))
        self.full_company_pool = bool(table.get("full_company_pool"))
        self.preserve_business_punct = bool(table.get("preserve_business_punct"))
        self.ow_bank_code_share = float(table.get("ow_bank_code_share", 0.0))
        self.swift_v5_locales = bool(table.get("swift_v5_locales"))
        self.swift_v5_text = bool(table.get("swift_v5_text"))
        self.safe_prefix_pool = bool(table.get("safe_prefix_pool"))
        self.exact_cut_lengths = bool(table.get("exact_cut_lengths"))
        self.exact_join_lengths = int(table.get("exact_join_lengths") or 0)
        self.exact_join_all = bool(table.get("exact_join_all"))
        self.exact_line_breaks = bool(table.get("exact_line_breaks"))
        self.fix_numbered_ow1 = bool(table.get("fix_numbered_ow1"))
        self.swift_v6_ow_numbered = bool(table.get("swift_v6_ow_numbered"))
        self.swift_v7_pools = bool(table.get("swift_v7_pools"))
        # Final round: the length of each piece is drawn from the file's lengths for its side, customer type and
        # kind (128 quantiles), and the piece is the pool value of the nearest length.
        self.piece_lengths = {key: np.frombuffer(value, dtype=np.uint8) for key, value in table.get("piece_lengths", {}).items()}
        self.country_piece_lengths = {key: np.frombuffer(value, dtype=np.uint8) for key, value in table.get("country_piece_lengths", {}).items()}
        self.other_words_ctx_lengths = {
            key: np.frombuffer(value, dtype=np.uint8)
            for key, value in table.get("other_words_ctx_lengths", {}).items()
        }

    def by_length(self, pool, name, values):
        """Pool values indexed by length: entry n holds the values whose length is nearest to n."""
        cache = pool.setdefault("_by_length", {})
        found = cache.get(name)
        if found is None:
            groups = {}
            if self.enrich_pools and name == "company_keyword":
                for value in sorted(set(values)):
                    groups.setdefault(len(value), []).append(value)
                fallback_groups = {}
                for kw in SHORT_COMPANY_KEYWORDS:
                    fallback_groups.setdefault(len(kw), []).append(kw)
                for n, kws in fallback_groups.items():
                    if n not in groups:
                        groups[n] = sorted(set(kws))
            else:
                if self.safe_prefix_pool and self.country_prefix_pool and name in ("business", "business_core"):
                    for value in sorted(set(values)):
                        if value:
                            groups.setdefault(len(value), []).append(value)
                    first_words = {}
                    fallback = {}
                    for value in values:
                        parts = value.split()
                        if len(parts) >= 2:
                            c1 = parts[0]
                            if c1 and c1.count("<<") == c1.count(">>"):
                                first_words.setdefault(len(c1), set()).add(c1)
                        for k in range(1, min(len(parts), 7)):
                            cand = " ".join(parts[:k])
                            if cand and not cand.endswith(",") and cand.count("<<") == cand.count(">>"):
                                fallback.setdefault(len(cand), set()).add(cand)
                    for n, cands in first_words.items():
                        groups[n] = sorted(set(groups.get(n, ())) | cands)
                    for n, cands in fallback.items():
                        if len(groups.get(n, ())) < 4:
                            existing = set(groups.get(n, ()))
                            groups[n] = sorted(existing | cands)
                else:
                    expanded = list(values)
                    if self.country_prefix_pool and name in ("business", "business_core"):
                        for value in values:
                            parts = value.split()
                            for k in range(1, min(len(parts), 7)):
                                expanded.append(" ".join(parts[:k]))
                    elif self.country_prefix_pool and name.startswith("other_words:"):
                        for value in values:
                            parts = value.split()
                            for k in (1, 2, 3):
                                if len(parts) > k:
                                    expanded.append(" ".join(parts[:k]))
                        expanded.extend(TWO_CHAR_TOKENS)
                    for value in sorted(set(expanded)):
                        if value:
                            groups.setdefault(len(value), []).append(value)
            if self.exact_cut_lengths and groups:
                # A length with no value of its own takes longer values cut to that length, so a fitted length is
                # written exactly instead of the nearest length in the pool.
                ordered = sorted({value for vals in groups.values() for value in vals}, key=lambda v: (len(v), v))
                for target in range(1, min(max(groups), 255) + 1):
                    if target in groups:
                        continue
                    cut = []
                    for value in ordered:
                        if len(value) > target:
                            piece = value[:target]
                            if piece[-1] not in " ,-'&./" and " " not in piece and piece.count("<<") == piece.count(">>"):
                                cut.append(piece)
                                if len(cut) >= 64:
                                    break
                    if cut:
                        groups[target] = sorted(set(cut))
            if self.exact_join_lengths and groups and (name == "company_keyword" or self.exact_join_all):
                # A length longer than any value, or with no cut of its own, takes two values joined: two surnames
                # with a hyphen for a company keyword, two words with a space for other pieces.
                if name == "company_keyword":
                    source, joiner = pool.get("last_name") or [], "-"
                else:
                    source, joiner = [v for vals in groups.values() for v in vals], " "
                words = {}
                for value in sorted(set(source)):
                    if value and " " not in value and value[-1] not in ",-'&./" and value.count("<<") == value.count(">>"):
                        words.setdefault(len(value), []).append(value)
                for target in range(1, self.exact_join_lengths + 1):
                    if target in groups:
                        continue
                    if name == "company_keyword" and target in words:
                        groups[target] = words[target][:64]
                        continue
                    joined = []
                    for la in sorted(words):
                        lb = target - 1 - la
                        if lb < la:
                            break
                        for x in words[la][:8]:
                            for y in words.get(lb, ())[:8]:
                                if x != y:
                                    joined.append(x + joiner + y)
                        if len(joined) >= 64:
                            break
                    if joined:
                        groups[target] = sorted(set(joined))[:64]
            lengths = sorted(groups)
            found = cache[name] = [groups[min(lengths, key=lambda n: (abs(n - target), n))] for target in range(256)]
        return found

    def by_length_shaped(self, pool, name, values, target, tgt_spaces, tgt_punct):
        """Return pool candidates at `target` length matching `(n_spaces, n_punct)` (or nearest shape)."""
        shape_cache = pool.setdefault("_by_len_shape", {})
        key = (name, target)
        by_sp = shape_cache.get(key)
        if by_sp is None:
            options = self.by_length(pool, name, values)[target]
            by_sp = {}
            for cand in options:
                sp = (cand.count(" "), sum(not (ch.isalnum() or ch == " ") for ch in cand))
                by_sp.setdefault(sp, []).append(cand)
            shape_cache[key] = by_sp
        exact = by_sp.get((tgt_spaces, tgt_punct))
        if exact is not None:
            return exact
        best_sp = min(
            by_sp,
            key=lambda sp: (
                abs(sp[0] - tgt_spaces) * 3 + abs(sp[1] - tgt_punct) * 3 + abs((sp[0] + sp[1]) - (tgt_spaces + tgt_punct)),
                sp[0],
                sp[1],
            ),
        )
        return by_sp[best_sp]

    def by_length_shaped4(self, pool, name, values, target, tgt_spaces, tgt_hyphens, tgt_commas, tgt_other):
        """Return pool candidates at `target` length matching `(n_spaces, n_hyphens, n_commas, has_other_punct)`."""
        shape_cache = pool.setdefault("_by_len_shape4", {})
        key = (name, target)
        by_sp = shape_cache.get(key)
        if by_sp is None:
            options = list(self.by_length(pool, name, values)[target])
            if self.swift_v7_pools and name in ("business", "business_core"):
                cwords = [w for w in pool.get("business_comma_words", ()) if len(w) == target]
                if cwords:
                    options = sorted(set(options) | set(cwords))
            by_sp = {}
            for cand in options:
                ns = cand.count(" ")
                nh = cand.count("-")
                nc = cand.count(",")
                ho = 1 if any(not (ch.isalnum() or ch in " -,") for ch in cand) else 0
                by_sp.setdefault((min(ns, 6), min(nh, 3), min(nc, 3), ho), []).append(cand)
            shape_cache[key] = by_sp
        tgt = (min(tgt_spaces, 6), min(tgt_hyphens, 3), min(tgt_commas, 3), 1 if tgt_other else 0)
        exact = by_sp.get(tgt)
        if exact is not None:
            return exact
        best_sp = min(
            by_sp,
            key=lambda sp: (
                abs(sp[0] - tgt[0]) * 4
                + abs(sp[1] - tgt[1]) * 4
                + abs(sp[2] - tgt[2]) * 5
                + abs(sp[3] - tgt[3]) * 3
                + abs((sp[1] + sp[2] + sp[3]) - (tgt[1] + tgt[2] + tgt[3])) * 2,
                sp[0],
                sp[1],
                sp[2],
                sp[3],
            ),
        )
        return by_sp[best_sp]

    def by_length_spaced(self, pool, name, values, target, tgt_spaces):
        """Return pool candidates at `target` length matching `n_spaces` (or nearest space count)."""
        space_cache = pool.setdefault("_by_len_space", {})
        key = (name, target)
        by_s = space_cache.get(key)
        if by_s is None:
            options = self.by_length(pool, name, values)[target]
            by_s = {}
            for cand in options:
                by_s.setdefault(cand.count(" "), []).append(cand)
            space_cache[key] = by_s
        exact = by_s.get(tgt_spaces)
        if exact is not None:
            return exact
        best_s = min(by_s, key=lambda s: (abs(s - tgt_spaces), s))
        return by_s[best_s]

    def sized(self, role, business, tag, pool, name, values, bits, country=None):
        """A value of the length drawn for this piece, or None when the table has no lengths for it."""
        lengths = None
        if country is not None and self.country_piece_lengths:
            lengths = self.country_piece_lengths.get((role, country, tag))
            if lengths is None:
                lengths = self.country_piece_lengths.get((country, tag))
        if lengths is None:
            lengths = self.piece_lengths.get((role, business, tag))
        if lengths is None:
            return None
        options = self.by_length(pool, name, values)[int(lengths[bits & (len(lengths) - 1)])]
        return options[(bits >> 7) % len(options)]

    def _locale_pool(self, locale):
        pool = self.pools.get(locale)
        if pool is None:
            pool = self.pools[locale] = build_pool(
                locale,
                self.seed * 1009 + sum(map(ord, locale)),
                full_company_pool=self.full_company_pool,
                preserve_business_punct=self.preserve_business_punct,
                swift_v7_pools=self.swift_v7_pools,
            )
        return pool

    def pool(self, country, key):
        locales = self.country_locales.get(country)
        if locales is None:
            loc_map = SWIFT_V7_LOCALES if self.swift_v7_pools else SWIFT_V5_LOCALES
            locales = self.country_locales[country] = (
                (loc_map.get(country) or locales_for(country)) if self.swift_v5_locales else locales_for(country)
            )
        return self._locale_pool(locales[key % len(locales)])

    def biz_pool(self, country, key, default_pool):
        override = BUSINESS_LOCALE_OVERRIDE.get(country) if self.swift_v5_locales else None
        if override is None:
            return default_pool
        return self._locale_pool(override[key % len(override)])

    def country_name(self, country):
        name = self.country_names.get(country)
        if name is None:
            if self.swift_v5_text and country in SWIFT_COUNTRY_NAMES:
                name = SWIFT_COUNTRY_NAMES[country]
            else:
                found = pycountry.countries.get(alpha_2=country)
                name = plain_upper(found.name if found else country)
            self.country_names[country] = name
        return name

    def render(self, role, business, countries, accounts, account_tokens, account_hash, record_hash, banks=None,
               sender_slots=None):
        """Return DETAILS and TOKENS for one side of a batch.

        account_hash fixes what belongs to the account (names, address); record_hash varies the receiver's layout
        from one payment to the next, as in the file. A sender keeps one layout.
        """
        count = len(accounts)
        layout_hash = account_hash if role == 0 else record_hash
        uniform = (np.asarray(layout_hash, dtype=np.uint64) >> np.uint64(11)).astype(np.float64) / float(1 << 53)
        choice = np.zeros(count, dtype=np.int64)
        business = np.asarray(business, dtype=bool)
        use_iban_groups = (role, False, False) in self.groups and (role, False, True) in self.groups
        if use_iban_groups:
            is_iban = np.fromiter(("<iban:" in tok for tok in account_tokens), dtype=bool, count=count)
            for flag in (False, True):
                for ib in (False, True):
                    layouts, cdf = self.groups[(role, flag, ib)]
                    rows = np.flatnonzero((business == flag) & (is_iban == ib))
                    choice[rows] = np.minimum(np.searchsorted(cdf, uniform[rows], side="right"), len(layouts) - 1)
        else:
            is_iban = None
            for flag in (False, True):
                layouts, cdf = self.groups[(role, flag)]
                rows = np.flatnonzero(business == flag)
                choice[rows] = np.minimum(np.searchsorted(cdf, uniform[rows], side="right"), len(layouts) - 1)
        stable = np.asarray(account_hash, dtype=np.uint64).tolist()
        varying = np.asarray(layout_hash, dtype=np.uint64).tolist()
        rec_list = np.asarray(record_hash, dtype=np.uint64).tolist() if self.t3_groups else None
        details, tokens = [None] * count, [None] * count
        masks, mask_cdf, words = self.masks, self.mask_cdf, self.words
        masks_by_ctx = self.masks_by_context
        masks_by_rb_ctx = self.masks_by_role_biz_ctx
        adj_by_cc = self.adj_street_by_country
        adj_by_rb_cc = self.adj_street_by_rb_cc
        oth_by_cc = self.other_body_by_country
        oth_by_rb_cc = self.other_body_by_rb_cc
        pc_by_cc = self.post_code_masks
        pc_by_role = self.post_code_masks_by_role
        if use_iban_groups:
            group_lines = {(flag, ib): self._group_lines[(role, flag, ib)] for flag in (False, True) for ib in (False, True)}
            t3_probs = {(flag, ib): self.t3_prob.get((role, flag, ib)) for flag in (False, True) for ib in (False, True)}
            group_splits = {(flag, ib): self._group_split[(role, flag, ib)] for flag in (False, True) for ib in (False, True)}
            is_iban_all = is_iban
        else:
            group_lines = {flag: self._group_lines[(role, flag)] for flag in (False, True)}
            t3_probs = {flag: self.t3_prob.get((role, flag)) for flag in (False, True)}
            group_splits = {flag: self._group_split[(role, flag)] for flag in (False, True)}
            is_iban_all = np.fromiter(("<iban:" in tok for tok in account_tokens), dtype=bool, count=count) if self.cnp_index is not None else None
        cnp_index = self.cnp_index
        cnp_probs = self.cnp_probs
        cnp_recv_use_rc = self.cnp_recv_use_rc
        t3_groups = {flag: self.t3_groups.get((role, flag)) for flag in (False, True)}
        sender_mix = self.sender_t3_mix
        global_plain_wrap = self.global_plain_wrap
        has_piece_lengths = bool(self.piece_lengths or self.country_piece_lengths)
        bank_code_share = self.bank_code_share
        cut_as_file = self.cut_as_file
        swift_v4_text = self.swift_v4_text
        ow_bank_code_share = self.ow_bank_code_share

        rank_layouts_all = self.sender_rank_layouts_all if (role == 0 and use_iban_groups and banks is not None and sender_slots is not None and self.sender_rank_layouts_all) else None
        rank_layouts = self.sender_rank_layouts if (role == 0 and use_iban_groups and banks is not None and sender_slots is not None and rank_layouts_all is None) else {}
        bank_layouts = self.sender_bank_layouts if (role == 0 and use_iban_groups and banks is not None and self.sender_bank_layouts) else None
        slots = sender_slots.tolist() if (rank_layouts_all or rank_layouts) else None
        for row in range(count):
            biz = bool(business[row])
            gkey = (biz, bool(is_iban[row])) if use_iban_groups else biz
            row_choice = choice[row]
            fitted_lengths = {}
            t3_override = None
            slot_extra = None
            matched_whale = False
            if rank_layouts_all is not None:
                group_map = rank_layouts_all.get(gkey)
                if group_map:
                    fitted = group_map.get(banks[row])
                    slot = slots[row]
                    if fitted is not None and 0 <= slot < len(fitted) and fitted[slot] is not None:
                        entry = fitted[slot]
                        row_choice, fitted_lengths = entry[0], entry[1]
                        if len(entry) >= 3:
                            t3_override = entry[2]
                        if len(entry) >= 4:
                            slot_extra = entry[3]
                        matched_whale = True
            elif rank_layouts and gkey == (True, False):
                fitted = rank_layouts.get(banks[row])
                slot = slots[row]
                if fitted is not None and 0 <= slot < len(fitted) and fitted[slot] is not None:
                    entry = fitted[slot]
                    row_choice, fitted_lengths = entry[0], entry[1]
                    if len(entry) >= 3:
                        t3_override = entry[2]
                    matched_whale = True
            if not matched_whale and bank_layouts is not None:
                bank_map = bank_layouts.get(gkey)
                if bank_map is not None:
                    bank_dist = bank_map.get(banks[row])
                    if bank_dist is not None:
                        b_idxs, b_cdf = bank_dist
                        row_choice = int(b_idxs[min(bisect_right(b_cdf, float(uniform[row])), len(b_idxs) - 1)])
            elif role == 0 and not matched_whale and cnp_index is not None:
                cnp_cc = countries[row]
                ci = cnp_index.get(cnp_cc)
                if ci is not None:
                    num_idxs, num_cdf, pln_idxs, pln_cdf = group_splits[gkey]
                    if num_cdf is not None and pln_cdf is not None:
                        p_num = float(cnp_probs[role, int(biz), int(is_iban_all[row]), ci]) / 65535.0
                        vh = varying[row]
                        u_num = (((vh * 0xD1B54A32D192ED03) & MASK64) >> 11) / float(1 << 53)
                        u_sub = float(uniform[row])
                        if u_num < p_num:
                            row_choice = num_idxs[min(bisect_right(num_cdf, u_sub), len(num_idxs) - 1)]
                        else:
                            row_choice = pln_idxs[min(bisect_right(pln_cdf, u_sub), len(pln_idxs) - 1)]
            prefix, base_lines = group_lines[gkey][row_choice]
            country, key, state = countries[row], stable[row], varying[row] | 1
            pool = self.pool(country, key >> 40)
            bpool = self.biz_pool(country, key >> 40, pool)
            text_lines, token_lines = [], []
            if prefix != "N":
                body, token = accounts[row][6:], account_tokens[row]
                if prefix == "S":
                    text_lines.append("//" + body); token_lines.append("/<separator:/>" + token[1:])
                else:
                    text_lines.append("/" + body); token_lines.append(token)

            line_entries = [(num, st, adj_mask, False) for num, st, adj_mask in base_lines]
            t3_state = 1
            t3_prob_arr = t3_probs[gkey]
            t3_group = t3_groups[biz]
            exact_t3_lines = None
            t3_kind = None
            if t3_group is not None and (t3_override is not None or t3_prob_arr is not None):
                if t3_override is not None and role == 0 and self.sender_t3_split and self.exact_t3_index and self.t3_kinds.get((role, biz)):
                    # The busiest senders keep their fitted line. A reference line keeps its layout and changes its
                    # characters from one payment to the next; a line that comes and goes is free words.
                    rkey = rec_list[row]
                    always_words, capable, fixed_layout = self.sender_t3_split[:3]
                    reference_when_always = self.sender_t3_split[3] if len(self.sender_t3_split) > 3 else 0.91
                    if t3_override >= 0:
                        has_t3, t3_hash = True, rkey
                        if t3_override < len(t3_group[0]):
                            exact_t3_lines = t3_group[0][t3_override]
                    elif t3_override == -1:
                        has_t3, t3_hash = False, key
                    elif t3_override == -2:
                        u_kind = ((key * 0xBF58476D1CE4E5B9) & MASK64) / float(1 << 64)
                        u_keep = ((rkey * 0xD6E8FEB86659FD93) & MASK64) / float(1 << 64)
                        has_t3, t3_hash = True, rkey
                        t3_kind = "reference" if u_kind < reference_when_always else "words"
                        t3_pick = key if u_keep < fixed_layout else rkey
                    else:
                        p_mix = min(1.0, (-(t3_override) - 2) / 100.0)
                        u_rec = ((rkey * 0x94D049BB133111EB) & MASK64) / float(1 << 64)
                        has_t3, t3_hash = u_rec < p_mix, rkey
                        t3_kind, t3_pick = "words", rkey
                elif t3_override is not None:
                    if self.exact_t3_index:
                        if t3_override >= 0:
                            has_t3 = True
                            t3_hash = key
                            if t3_override < len(t3_group[0]):
                                exact_t3_lines = t3_group[0][t3_override]
                        elif t3_override == -1:
                            has_t3 = False
                            t3_hash = key
                        elif t3_override == -2:
                            has_t3 = True
                            t3_hash = rec_list[row]
                        else:
                            p_mix = min(1.0, (-(t3_override) - 2) / 100.0)
                            rkey = rec_list[row]
                            u_rec = ((rkey * 0x94D049BB133111EB) & MASK64) / float(1 << 64)
                            has_t3 = u_rec < p_mix
                            t3_hash = rkey
                    else:
                        has_t3 = bool(t3_override)
                        t3_hash = key
                else:
                    p = float(t3_prob_arr[row_choice])
                    if p > 0.0:
                        rkey = rec_list[row]
                        if role == 1:
                            u_rec = ((rkey * 0x9E3779B97F4A7C15) & MASK64) / float(1 << 64)
                            has_t3 = u_rec < p
                            t3_hash = rkey
                        elif self.sender_t3_split and self.t3_kinds.get((role, biz)):
                            kinds = self.t3_kinds[(role, biz)]
                            always_words, capable, fixed_layout = self.sender_t3_split[:3]
                            p_ref = p * kinds["reference_share"]
                            p_words = p * (1.0 - kinds["reference_share"]) / max(1e-9, 1.0 - p_ref)
                            u_acct = ((key * 0xBF58476D1CE4E5B9) & MASK64) / float(1 << 64)
                            u_rec = ((rkey * 0x94D049BB133111EB) & MASK64) / float(1 << 64)
                            if u_acct < p_ref:
                                has_t3, t3_kind = True, "reference"
                                u_keep = ((rkey * 0xD6E8FEB86659FD93) & MASK64) / float(1 << 64)
                                t3_pick = key if u_keep < fixed_layout else rkey
                            else:
                                u_two = ((key * 0xD6E8FEB86659FD93) & MASK64) / float(1 << 64)
                                rate = min(1.0, max(0.0, (p_words - always_words) / capable)) if capable > 0 else 0.0
                                has_t3 = u_two < always_words or (u_two < always_words + capable and u_rec < rate)
                                t3_kind, t3_pick = "words", rkey
                            t3_hash = rkey
                        else:
                            alpha_always, q_mixed, always_same = sender_mix[biz] if sender_mix else (0.62, 0.20, 0.15)
                            a = min(p, alpha_always * p)
                            rem = p - a
                            m = min(1.0 - a, rem / q_mixed) if (rem > 0.0 and q_mixed > 0.0) else 0.0
                            q = (rem / m) if m > 0.0 else 0.0
                            u_acct = ((key * 0xBF58476D1CE4E5B9) & MASK64) / float(1 << 64)
                            u_rec = ((rkey * 0x94D049BB133111EB) & MASK64) / float(1 << 64)
                            if u_acct < a:
                                has_t3 = True
                                u_fix = ((key * 0xD6E8FEB86659FD93) & MASK64) / float(1 << 64)
                                t3_hash = key if u_fix < always_same else rkey
                            elif u_acct < a + m:
                                has_t3 = u_rec < q
                                t3_hash = rkey
                            else:
                                has_t3 = False
                    else:
                        has_t3 = False
                if has_t3:
                        t3_layouts, t3_cdf = t3_group
                        if exact_t3_lines is not None:
                            t3_lines = exact_t3_lines
                        elif t3_kind is not None and self.t3_kinds[(role, biz)].get(t3_kind):
                            t3_layouts, t3_cdf = self.t3_kinds[(role, biz)][t3_kind]
                            u_pick = (((t3_pick * 0x517CC1B727220A95) & MASK64) >> 11) / float(1 << 53)
                            t3_lines = t3_layouts[min(bisect_right(t3_cdf, u_pick), len(t3_layouts) - 1)]
                        else:
                            u_pick = (((t3_hash * 0x517CC1B727220A95) & MASK64) >> 11) / float(1 << 53)
                            t3_lines = t3_layouts[min(bisect_right(t3_cdf, u_pick), len(t3_layouts) - 1)]
                        t3_state = ((t3_hash * 0x94D049BB133111EB) & MASK64) | 1
                        line_entries.extend((num, st, 0, True) for num, st in t3_lines)

            handled = False
            merged_ow_prefix = ""
            if swift_v4_text:
                if (
                    prefix == "N"
                    and line_entries
                    and not line_entries[0][0]
                    and len(line_entries[0][1]) >= 2
                    and not isinstance(line_entries[0][1][0], str)
                    and line_entries[0][1][0][0] == "other_words"
                    and isinstance(line_entries[0][1][1], str)
                    and line_entries[0][1][1].startswith("1/")
                ):
                    body = accounts[row][6:]
                    text_lines.append("/" + body)
                    st0 = line_entries[0][1]
                    rest = st0[1][2:]
                    new_st0 = ([rest] if rest else []) + list(st0[2:])
                    line_entries[0] = ("1/", new_st0, _adj_street_mask(new_st0), line_entries[0][3])
                    merged_ow_prefix = f"<other_words:{len(body) + 2}>"
                elif (
                    prefix == "N"
                    and line_entries
                    and not line_entries[0][0]
                    and len(line_entries[0][1]) == 2
                    and not isinstance(line_entries[0][1][0], str)
                    and line_entries[0][1][0][0] == "other_words"
                    and not isinstance(line_entries[0][1][1], str)
                    and line_entries[0][1][1][0] == "other_words"
                    and any(e[0] in ("2/", "3/") for e in line_entries[1:])
                ):
                    body = accounts[row][6:]
                    text_lines.append("/" + body)
                    new_st0 = [line_entries[0][1][1]]
                    line_entries[0] = ("", new_st0, 0, line_entries[0][3])
                    merged_ow_prefix = f"<other_words:{len(body) + 2}>"
                elif (
                    prefix == "N"
                    and banks is not None
                    and len(line_entries) == 2
                    and not line_entries[0][0]
                    and not line_entries[1][0]
                    and len(line_entries[0][1]) == 1
                    and not isinstance(line_entries[0][1][0], str)
                    and line_entries[0][1][0][0] == "other_words"
                    and len(line_entries[1][1]) == 1
                    and not isinstance(line_entries[1][1][0], str)
                    and line_entries[1][1][0][0] in ("chr", "other_words")
                ):
                    body = accounts[row][6:]
                    bic = str(banks[row])
                    text_lines.extend(["/" + body, bic])
                    kind2 = line_entries[1][1][0][0]
                    tok2 = "<chr:" + "".join("9" if c.isdigit() else "A" if c.isalpha() else c for c in bic) + ">" if kind2 == "chr" else f"<other_words:{len(bic)}>"
                    token_lines.extend([f"<other_words:{len(body) + 1}>", tok2])
                    handled = True
                elif (
                    len(line_entries) == 1
                    and not line_entries[0][0]
                    and len(line_entries[0][1]) == 1
                    and not isinstance(line_entries[0][1][0], str)
                    and line_entries[0][1][0][0] == "other_words"
                    and banks is not None
                    and ow_bank_code_share > 0.0
                ):
                    u_ow = (((state * 0x9E3779B97F4A7C15) & MASK64) >> 11) / float(1 << 53)
                    if u_ow < ow_bank_code_share:
                        bic = str(banks[row])
                        text_lines.append(bic)
                        token_lines.append(f"<other_words:{len(bic)}>")
                        handled = True

            is_standalone = (
                not handled
                and len(line_entries) == 1
                and not line_entries[0][0]
                and len(line_entries[0][1]) == 1
                and not isinstance(line_entries[0][1][0], str)
                and line_entries[0][1][0][0] == "chr"
            )
            code_only = is_standalone and bank_code_share is not None and banks is not None
            is_plain_multi = (not handled) and global_plain_wrap and len(line_entries) >= 2 and not any(entry[0] for entry in line_entries)
            rendered_lines = [] if is_plain_multi else None

            pc_override = slot_extra.get("pc") if slot_extra else None
            chr_overrides = slot_extra.get("chr") if slot_extra else None
            ow_override = slot_extra.get("ow") if slot_extra else None
            shape4_overrides = slot_extra.get("shapes4") if slot_extra else None
            shape_overrides = slot_extra.get("shapes") if slot_extra else None
            space_overrides = slot_extra.get("spaces") if slot_extra else None
            base_chr_idx = 0
            if not handled:
                for entry_idx, (numbered, steps, adj_mask, is_t3) in enumerate(line_entries):
                    text, tags, first, spans = "", "", True, []
                    replacements = []
                    cur_state = t3_state if is_t3 else state
                    line_tok_prefix = merged_ow_prefix if (entry_idx == 0 and merged_ow_prefix) else ""
                    for step_idx, step in enumerate(steps):
                        if isinstance(step, str):
                            text += (step.replace(" > ", " ").replace(">", "") if (swift_v4_text and ">" in step) else step)
                            tags += step
                            continue
                        kind, param, tag = step
                        begin = len(text)
                        if kind in STABLE:
                            if kind == "business" and not biz:
                                kind = "name"
                            pc_pair = (
                                pc_by_role.get((role, country)) or (pc_by_cc.get(country) if pc_by_cc else None)
                            )
                            row_pc_override = pc_override if not is_t3 else None
                            if kind == "post_code" and (row_pc_override is not None or pc_pair is not None):
                                d = (key * STABLE["post_code"]) & MASK64
                                if row_pc_override is not None:
                                    pmask = row_pc_override
                                else:
                                    pc_masks_list, pc_cdf = pc_pair
                                    pmask = pc_masks_list[min(bisect_right(pc_cdf, ((d >> 20) % 1000003) / 1000003.0), len(pc_masks_list) - 1)]
                                piece = ""
                                for ch in pmask:
                                    d = (d * 2862933555777941757 + 3037000493) & MASK64
                                    piece += DIGITS[(d >> 30) % 10] if ch == "9" else LETTERS[(d >> 30) % 26] if ch == "A" else ch
                                tags += f"<post_code:{country}:{len(piece)}>"
                            else:
                                cur_pool = bpool if kind in ("business", "business_core", "company_keyword") else pool
                                values = cur_pool[kind]
                                piece = values[(((key * STABLE[kind]) & MASK64) >> 40) % len(values)]
                                size_tag = "business_core" if (swift_v4_text and kind == "business_core") else tag
                                bits = ((key * STABLE[kind]) & MASK64) >> 17
                                target = fitted_lengths.get(tag) if not is_t3 else None
                                if target is not None:
                                    sp4 = shape4_overrides.get(tag) if shape4_overrides else None
                                    sp = shape_overrides.get(tag) if shape_overrides else None
                                    if sp4 is not None:
                                        options = self.by_length_shaped4(cur_pool, kind, values, target, *sp4)
                                    elif sp is not None:
                                        options = self.by_length_shaped(cur_pool, kind, values, target, sp[0], sp[1])
                                    elif space_overrides and tag in space_overrides:
                                        options = self.by_length_spaced(cur_pool, kind, values, target, space_overrides[tag])
                                    else:
                                        options = self.by_length(cur_pool, kind, values)[target]
                                    sized = options[(bits >> 7) % len(options)]
                                else:
                                    sized = self.sized(role, biz, size_tag, cur_pool, kind, values, bits,
                                                       country=country) if has_piece_lengths else None
                                if sized is None and size_tag != tag:
                                    sized = self.sized(role, biz, tag, cur_pool, kind, values,
                                                       ((key * STABLE[kind]) & MASK64) >> 17, country=country)
                                if sized is not None:
                                    piece = sized
                                elif role == 0 and kind in ("business", "business_core"):
                                    target = BUSINESS_LENGTH_QUANTILES[(key >> 30) & 127]
                                    options = cur_pool["core_by_length" if kind == "business_core" else "business_by_length"][target]
                                    replacement = options[(key >> 16) % len(options)]
                                    if replacement != piece:
                                        replacements.append((len(spans), begin, len(tags), piece, replacement,
                                                             f"<{tag}:{len(piece)}>", f"<{tag}:{len(replacement)}>"))
                                        piece = replacement
                                tags += f"<{tag}:{country}:{len(piece)}>" if kind in ("city", "post_code") else f"<{tag}:{len(piece)}>"
                        elif kind == "country_code":
                            piece = country; tags += f"<country_code:{country}>"
                        elif kind == "country_name":
                            piece = self.country_name(country); tags += f"<country_name:{country}:en-gb>"
                        elif kind == "other_words":
                            if swift_v4_text:
                                prev_tok = next((steps[k][0] for k in range(step_idx - 1, -1, -1) if not isinstance(steps[k], str)), None)
                                next_tok = next((steps[k][0] for k in range(step_idx + 1, len(steps)) if not isinstance(steps[k], str)), None)
                                has_street_before = any(not isinstance(steps[k], str) and steps[k][0] == "street" for k in range(step_idx))
                                ow_seed = ((key * OTHER_WORDS) & MASK64)
                                ow_bits = ow_seed >> 17
                                ctx_lengths = self.other_words_ctx_lengths
                                ctx_bucket = _other_words_bucket(prev_tok, next_tok, has_street_before) if ctx_lengths else None
                                ctx_arr = ctx_lengths.get((role, ctx_bucket)) if ctx_lengths else None
                                ctx_len = int(ctx_arr[ow_bits & (len(ctx_arr) - 1)]) if ctx_arr is not None else None

                                def _sized_field(field_name):
                                    vals = pool[field_name]
                                    s_val = self.sized(role, biz, field_name, pool, field_name, vals, ow_bits, country=country)
                                    return s_val if s_val is not None else vals[(ow_seed >> 40) % len(vals)]

                                def _default_sized_ref():
                                    default_src = ("name" if not biz else "business") if first else "street"
                                    src_pool = bpool if default_src == "business" else pool
                                    values = src_pool[default_src]
                                    if ow_override is not None and not is_t3:
                                        cached = "other_words:" + default_src in src_pool.get("_by_length", {})
                                        words_too = values if cached else values + [word for value in values for word in value.split()]
                                        opts = self.by_length(src_pool, "other_words:" + default_src, words_too)[ow_override]
                                        return opts[(ow_bits >> 7) % len(opts)]
                                    ref = values[(ow_seed >> 40) % len(values)]
                                    if has_piece_lengths:
                                        cached = "other_words:" + default_src in src_pool.get("_by_length", {})
                                        words_too = values if cached else values + [word for value in values for word in value.split()]
                                        sized_cand = self.sized(role, biz, "other_words", src_pool, "other_words:" + default_src, words_too,
                                                                ow_bits, country=country)
                                        if sized_cand is not None:
                                            return sized_cand
                                    return ref

                                if (
                                    self.fix_numbered_ow1
                                    and entry_idx == 0
                                    and not numbered
                                    and len(steps) == 1
                                    and any(e[0] in ("2/", "3/") for e in line_entries[1:])
                                ):
                                    target_total = min(ow_override, 35) if (ow_override is not None and not is_t3) else min(len(_default_sized_ref()), 35)
                                    if target_total >= 4:
                                        name_src = "business" if biz else "name"
                                        src_pool = bpool if name_src == "business" else pool
                                        vals = src_pool[name_src]
                                        opts = self.by_length(src_pool, "other_words:" + name_src, vals)[target_total - 2]
                                        piece = "1/" + opts[(ow_seed >> 7) % len(opts)]
                                        tags += f"<other_words:{len(piece)}>"
                                    else:
                                        piece = _default_sized_ref()
                                        tags += f"<other_words:{len(piece)}>"
                                elif (
                                    self.swift_v6_ow_numbered
                                    and not is_t3
                                    and not numbered
                                    and len(steps) == 1
                                    and any(e[0] in ("1/", "2/") for e in line_entries[:entry_idx])
                                ):
                                    target_total = min(ow_override, 35) if ow_override is not None else min(len(_default_sized_ref()), 35)
                                    if target_total >= 6:
                                        city_vals = pool["city"]
                                        opts = self.by_length(pool, "city", city_vals)[max(1, target_total - 5)]
                                        piece = f"3/{country}/{opts[(ow_seed >> 7) % len(opts)]}"[:35]
                                        tags += f"<other_words:{len(piece)}>"
                                    else:
                                        piece = _default_sized_ref()
                                        tags += f"<other_words:{len(piece)}>"
                                elif ctx_bucket == "chr_to_city_nost":
                                    first_tok_idx = next((k for k in range(len(steps)) if not isinstance(steps[k], str)), -1)
                                    prev_idx = next((k for k in range(step_idx - 1, -1, -1) if not isinstance(steps[k], str)), -1)
                                    piece = _sized_field("last_name") if prev_idx == first_tok_idx else _sized_field("street")
                                    tags += f"<other_words:{ctx_len if ctx_len is not None else len(piece)}>"
                                elif ctx_bucket == "before_city":
                                    pc_src = pc_by_role.get((role, country)) or (pc_by_cc.get(country) if pc_by_cc else None)
                                    if pc_src is not None:
                                        piece = _sample_mask(pc_src, ow_seed)
                                    else:
                                        pc_vals = pool["post_code"]
                                        piece = pc_vals[(ow_seed >> 40) % len(pc_vals)]
                                    tags += f"<other_words:{ctx_len if ctx_len is not None else len(piece)}>"
                                elif ctx_bucket == "street_to_pc":
                                    piece = _sample_mask(adj_by_cc.get(country) or masks_by_ctx.get("adj_street", (masks, mask_cdf)), ow_seed)
                                    tags += f"<other_words:{ctx_len if ctx_len is not None else len(piece)}>"
                                elif ctx_bucket in ("chr_to_pc", "name_to_chr"):
                                    piece = _sized_field("street")
                                    tags += f"<other_words:{ctx_len if ctx_len is not None else len(piece)}>"
                                elif ctx_bucket == "before_cc":
                                    piece = _sized_field("city")
                                    tags += f"<other_words:{ctx_len if ctx_len is not None else len(piece)}>"
                                elif ctx_bucket == "tail_end":
                                    if ctx_len == 2:
                                        piece = country
                                        tags += "<other_words:2>"
                                    else:
                                        piece = _sized_field("city")
                                        tags += f"<other_words:{ctx_len if ctx_len is not None else len(piece)}>"
                                elif next_tok == "street":
                                    ow_len = ctx_len if ctx_len is not None else len(_default_sized_ref())
                                    if prev_tok in ("first_name", "chr"):
                                        ln_vals = pool["last_name"]
                                        piece = ln_vals[(ow_seed >> 40) % len(ln_vals)]
                                    else:
                                        piece = _sample_mask(adj_by_cc.get(country) or masks_by_ctx.get("adj_street", (masks, mask_cdf)), ow_seed)
                                    tags += f"<other_words:{ow_len}>"
                                elif next_tok == "last_name" and prev_tok is None:
                                    ow_len = len(_default_sized_ref())
                                    fn_vals = pool["first_name"]
                                    piece = fn_vals[(ow_seed >> 40) % len(fn_vals)]
                                    tags += f"<other_words:{ow_len}>"
                                else:
                                    piece = _default_sized_ref()
                                    tags += f"<other_words:{len(piece)}>"
                            else:
                                source = ("name" if not biz else "business") if first else "street"
                                values = pool[source]
                                piece = values[(((key * OTHER_WORDS) & MASK64) >> 40) % len(values)]
                                if has_piece_lengths:
                                    cached = "other_words:" + source in pool.get("_by_length", {})
                                    words_too = values if cached else values + [word for value in values for word in value.split()]
                                    sized = self.sized(role, biz, "other_words", pool, "other_words:" + source, words_too,
                                                       ((key * OTHER_WORDS) & MASK64) >> 17, country=country)
                                    piece = sized if sized is not None else piece
                                tags += f"<other_words:{len(piece)}>"
                        elif kind == "separator":
                            piece = param; tags += f"<separator:{param}>"
                        else:
                            cur_state = (cur_state * 6364136223846793005 + 1442695040888963407) & MASK64
                            draw = cur_state >> 20
                            if kind == "chr":
                                row_chr_override = None
                                if not is_t3:
                                    if chr_overrides is not None and base_chr_idx < len(chr_overrides):
                                        row_chr_override = chr_overrides[base_chr_idx]
                                    base_chr_idx += 1
                            if kind == "chr" and code_only and ((draw >> 7) % 1000003) / 1000003.0 < bank_code_share[role][int(prefix == "N")]:
                                # In the file a text that is one bank code is the code of the party's own bank.
                                piece = str(banks[row])
                                tags += "<chr:" + "".join("9" if char.isdigit() else "A" if char.isalpha() else char for char in piece) + ">"
                            elif kind == "chr":
                                if row_chr_override is not None:
                                    mask = row_chr_override
                                else:
                                    if is_standalone:
                                        m_list, m_cdf = masks_by_rb_ctx.get((role, biz, "standalone")) or masks_by_ctx.get("standalone", (masks, mask_cdf))
                                    elif is_t3:
                                        m_list, m_cdf = masks_by_rb_ctx.get((role, biz, "t3_extra")) or masks_by_ctx.get("t3_extra", (masks, mask_cdf))
                                    elif (adj_mask >> step_idx) & 1:
                                        if role == 1 and not is_t3:
                                            draw = (((key * 0x85EBCA77C2B2AE63 + step_idx * 0x9E3779B97F4A7C15) & MASK64) >> 20)
                                        m_list, m_cdf = (
                                            adj_by_rb_cc.get((role, biz, country))
                                            or adj_by_rb_cc.get((role, country))
                                            or adj_by_cc.get(country)
                                            or masks_by_rb_ctx.get((role, biz, "adj_street"))
                                            or masks_by_ctx.get("adj_street", (masks, mask_cdf))
                                        )
                                    else:
                                        m_list, m_cdf = (
                                            oth_by_rb_cc.get((role, biz, country))
                                            or oth_by_rb_cc.get((role, country))
                                            or oth_by_cc.get(country)
                                            or masks_by_rb_ctx.get((role, biz, "other_body"))
                                            or masks_by_ctx.get("other_body", (masks, mask_cdf))
                                        )
                                    mask = m_list[min(bisect_right(m_cdf, (draw % 1000003) / 1000003.0), len(m_list) - 1)]
                                piece = ""
                                for char in mask:
                                    draw = (draw * 2862933555777941757 + 3037000493) & MASK64
                                    piece += DIGITS[(draw >> 30) % 10] if char == "9" else LETTERS[(draw >> 30) % 26] if char == "A" else char
                                tags += f"<chr:{mask}>"
                            elif kind == "numerical":
                                piece = ""
                                for _ in range(int(param or 0)):
                                    draw = (draw * 2862933555777941757 + 3037000493) & MASK64
                                    piece += DIGITS[(draw >> 30) % 10]
                                tags += f"<numerical:{len(piece)}>"
                            elif kind in ("finance_word", "stop_word"):
                                word = words[kind][draw % len(words[kind])]
                                piece = word.upper(); tags += f"<{kind}:{word}>"
                            elif kind == "other_word":
                                piece = words[kind][draw % len(words[kind])]
                                if has_piece_lengths:
                                    sized = self.sized(role, biz, "other_word", pool, "other_word", words[kind], draw >> 3)
                                    piece = sized if sized is not None else piece
                                tags += f"<other_word:{len(piece)}>"
                            else:  # an account written inside the text
                                piece = country + "".join(DIGITS[(draw >> shift) % 10] for shift in range(0, 40, 2)); tags += f"<iban:{len(piece)}>"
                        text += piece
                        spans.append((begin, len(text)))
                        first = False
                    if is_t3:
                        t3_state = cur_state
                    else:
                        state = cur_state
                    width = NUMBERED_WRAP if numbered else WRAP
                    if replacements:
                        original, original_tags = text, tags
                        original_spans = spans.copy()
                        for index, start, tag_start, old, new, old_tag, new_tag in reversed(replacements):
                            original = original[:start] + old + original[start + len(new):]
                            original_tags = original_tags[:tag_start] + old_tag + original_tags[tag_start + len(new_tag):]
                            delta = len(old) - len(new)
                            original_spans[index] = (start, start + len(old))
                            original_spans[index + 1:] = [(a + delta, b + delta) for a, b in original_spans[index + 1:]]

                        def line_shape(value, pieces):
                            if len(value) <= width:
                                return int(bool(value or numbered)), ()
                            if not cut_as_file:
                                cuts = tuple(range(width, len(value), width))
                                return 1 + len(cuts), cuts
                            rows = sum(bool(value[i:i + width].strip()) for i in range(0, len(value), width))
                            marks = tuple(cut for cut in range(width, len(value), width)
                                          if any(a < cut < b for a, b in pieces))
                            return rows, marks

                        if line_shape(text, spans) != line_shape(original, original_spans):
                            text, tags, spans = original, original_tags, original_spans
                    if rendered_lines is not None:
                        rendered_lines.append((text, tags, spans))
                        continue
                    if len(text) > width and cut_as_file:
                        # The file cuts every `width` characters, drops the spaces at the cut, and writes a line break
                        # in TOKENS only when the cut falls inside a piece (or non-space boundary when exact_line_breaks).
                        if self.exact_line_breaks:
                            marks = "".join(
                                f"<line_break:{cut}>"
                                for cut in range(width, len(text), width)
                                if text[cut - 1] != " " and text[cut] != " "
                            )
                        else:
                            marks = "".join(f"<line_break:{cut}>" for cut in range(width, len(text), width)
                                            if any(start < cut < end for start, end in spans))
                        token_lines.append(line_tok_prefix + marks + numbered + tags)
                        for start in range(0, len(text), width):
                            part = text[start:start + width].strip()
                            if part:
                                text_lines.append(numbered + part)
                    elif len(text) > width:
                        cuts = (len(text) - 1) // width
                        marks = "".join(f"<line_break:{width * (index + 1)}>" for index in range(cuts))
                        token_lines.append(line_tok_prefix + marks + numbered + tags)
                        text_lines.extend(numbered + text[start:start + width] for start in range(0, len(text), width))
                    else:
                        token_lines.append(line_tok_prefix + numbered + tags)
                        if text or numbered:
                            text_lines.append(numbered + text)

            if rendered_lines is not None:
                body_parts, offsets, pos = [], [], 0
                for text, _, spans in rendered_lines:
                    if text:
                        if body_parts:
                            pos += 1
                        offsets.append((pos, pos + len(text), [(a + pos, b + pos) for a, b in spans]))
                        body_parts.append(text)
                        pos += len(text)
                    else:
                        offsets.append(None)
                body = "\n".join(body_parts)
                for j, (_, tags, _) in enumerate(rendered_lines):
                    if j == 0 and offsets[0] is not None and len(body) > WRAP:
                        if self.exact_line_breaks:
                            marks = "".join(
                                f"<line_break:{cut}>"
                                for cut in range(WRAP, min(len(body), 140), WRAP)
                                if body[cut - 1] not in (" ", "\n") and body[cut] not in (" ", "\n")
                            )
                        else:
                            lo, hi, shifted = offsets[0]
                            marks = "".join(
                                f"<line_break:{cut}>"
                                for cut in range(WRAP, len(body), WRAP)
                                if lo < cut < hi and any(a < cut < b for a, b in shifted)
                            )
                        token_lines.append(marks + tags)
                    else:
                        token_lines.append(tags)
                if len(body) > WRAP:
                    for start in range(0, len(body), WRAP):
                        chunk = body[start:start + WRAP]
                        parts = chunk.split("\n")
                        last_idx = len(parts) - 1
                        for idx, part in enumerate(parts):
                            if start > 0 and idx == 0:
                                part = part.lstrip(" ")
                            if start + WRAP < len(body) and idx == last_idx:
                                part = part.rstrip(" ")
                            if part:
                                text_lines.append(part)
                else:
                    for text, _, _ in rendered_lines:
                        if text:
                            text_lines.append(text)

            details[row] = "\n".join(text_lines)
            tokens[row] = "\n".join(token_lines)
        return details, tokens
