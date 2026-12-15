import re
from calendar import month_abbr, month_name
from datetime import date
from decimal import Decimal, InvalidOperation

from .references import explicit_references, matches_act, normalize_reference, requested_acts
from .schemas import Claim, Draft, Evidence

MACHINERY = "2006/42/EC"
MACHINERY_REGULATION = "2023/1230"
LVD = "2014/35/EU"
CHANGEOVER = date(2027, 1, 20)
MACHINERY_REGULATION_LINK = "https://eur-lex.europa.eu/eli/reg/2023/1230/en"
TRANSITION_LINK = "https://eur-lex.europa.eu/eli/reg/2023/1230/2026-07-27/eng/pdf#page=50"
MONTHS = {label.lower(): number for labels in (month_name, month_abbr)
          for number, label in enumerate(labels) if number}
MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
DATES = re.compile(
    rf"\b(?:(?P<iso>20\d\d[-./]\d\d?[-./]\d\d?)|(?P<local>\d\d?[-./]\d\d?[-./]20\d\d)"
    rf"|(?:(?P<day>\d{{1,2}})\s+)?(?P<month>{MONTH})\s+(?P<year>20\d\d)"
    rf"|(?P<us_month>{MONTH})\s+(?P<us_day>\d{{1,2}}),?\s+(?P<us_year>20\d\d))\b",
    re.I,
)
YEAR = re.compile(r"(?<![\d/.-])(20[2-9]\d)(?![\d/.-])")
PLACING = re.compile(
    r"\b(?:market|sold|sell|put into service|putting into service|appl(?:y|ies|icable|icability)|"
    r"governing|governs|rely|in force|conformity|compliant)\b",
    re.I,
)
MACHINERY_TOPIC = re.compile(r"\b(?:machinery|amr|agv|robot)\b", re.I)
TODAY = re.compile(r"\b(?:today|currently|now|current|next month|next year)\b", re.I)
NUMBER = r"(?:\d{1,3}(?:[ ,\u00a0]\d{3})+|\d+)(?:[.,]\d+)?"
VOLTAGE = re.compile(
    rf"(?<![\d.,])(?P<value>{NUMBER})\s*(?P<unit>k?v(?:olts?)?)\s*"
    rf"(?P<kind>ac|dc|alternating current|direct current)\b|"
    rf"\b(?P<prefix>ac|dc)\s+(?P<prefix_value>{NUMBER})\s*(?P<prefix_unit>k?v)\b",
    re.I,
)
VOLTAGE_RANGE = re.compile(rf"{NUMBER}\s*(?:k?v\s*(?:ac|dc)?)?\s*(?:to|through|\.{2,}|[–—~/…-])\s*{NUMBER}\s*k?v", re.I)
VOLTAGE_SCOPE = re.compile(
    r"\b(?:cover\w*|scope|appl(?:y|ies|icable)|outside|fall(?:s)? under|subject to)\b", re.I
)
VOLTAGE_LIMITS = re.compile(
    r"between\s+(\d+)\s+and\s+(\d[\d\s]*)\s+V for alternating current\s+and\s+"
    r"between\s+(\d+)\s+and\s+(\d[\d\s]*)\s+V for direct current",
    re.I,
)
PRODUCT = re.compile(r"\b(?:charger|battery|adapter|power supply|this equipment|this device)\b", re.I)
UNKNOWN = re.compile(r"\b(?:unknown|unspecified|not (?:yet )?(?:known|given|provided|specified|available))\b", re.I)
RATING_ROLE = re.compile(
    r"\b(?P<role>input|output)\b(?:\s+(?:voltage|rating|of|is|rated))*\s*[:=]?\s*$", re.I
)
RATING_ROLE_AFTER = re.compile(r"\s+(?P<role>input|output)\b", re.I)
EXPLOSIVE_USE = re.compile(
    r"\b(?:for use in|designed for|intended for)\s+(?:an?\s+)?explosive atmospheres?\b", re.I
)
UNCERTAIN_USE = re.compile(r"\b(?:not|never|might|may|possibly|whether|uncertain|unknown|unspecified|if)\b", re.I)
EXPLOSIVE_EXCLUSION = "Electrical equipment for use in an explosive atmosphere"
VOLTAGE_ONLY = re.compile(r"\b(?:in|within|outside)\s+(?:the\s+)?(?:Article 1\s+)?voltage (?:scope|ranges?|limits?)\b", re.I)
LEGAL_APPLICABILITY = re.compile(r"\b(?:cover\w*|appl(?:y|ies|icable)|fall(?:s)? under|subject to)\b", re.I)


def gap(message: str, *, product: bool = False) -> Draft:
    return Draft(status="needs_product_info" if product else "insufficient_evidence",
                 claims=[], missing_information=[message])


def possible_dates(question: str) -> list[date]:
    dates = []
    positions = []
    for match in DATES.finditer(question):
        positions.append(match.span())
        try:
            if match["iso"]:
                dates.append(date(*(int(part) for part in re.split(r"[-./]", match["iso"]))))
                continue
            if match["local"]:
                day, month, year = map(int, re.split(r"[-./]", match["local"]))
                if month > 12:
                    day, month = month, day
                dates.append(date(year, month, day))
                if day <= 12 and month <= 12:
                    dates.append(date(year, day, month))
                continue
            month = MONTHS[(match["month"] or match["us_month"]).lower()]
            year = int(match["year"] or match["us_year"])
            day = match["day"] or match["us_day"]
            if day is None:
                # January 2027 without a day spans the changeover.
                dates.extend((date(year, month, 1), date(year, month, 28)))
            else:
                dates.append(date(year, month, int(day)))
        except ValueError:
            continue
    for match in YEAR.finditer(question):
        if not any(start <= match.start() < end for start, end in positions):
            year = int(match[1])
            dates.extend((date(year, 1, 1), date(year, 12, 31)))
    return dates


def temporal_gap(question: str, acts: set[str], today: date) -> Draft | None:
    if not PLACING.search(question) or (MACHINERY not in acts and not MACHINERY_TOPIC.search(question)):
        return None
    if acts and MACHINERY not in acts:
        return None
    for match in DATES.finditer(question):
        if match["local"]:
            first, second, _ = map(int, re.split(r"[-./]", match["local"]))
            if first != second and max(first, second) <= 12:
                return gap("Ambiguous numeric date. Specify the placement date as YYYY-MM-DD.")
        if not possible_dates(match[0]):
            return gap("Invalid date. Specify a valid placement date as YYYY-MM-DD.")
    dates = possible_dates(question)
    if TODAY.search(question):
        dates.append(today)
        if re.search(r"\bnext year\b", question, re.I):
            dates.append(date(today.year + 1, 12, 31))
        if re.search(r"\bnext month\b", question, re.I):
            dates.append(date(today.year + (today.month == 12), today.month % 12 + 1, 28))
    if not dates and today >= CHANGEOVER and re.search(
        r"\b(?:can|may|which law|which regulation|what law|what legislation)\b", question, re.I
    ):
        dates.append(today)
    if dates and max(dates) >= CHANGEOVER:
        return gap(
            "The requested machinery applicability date reaches the 20 January 2027 changeover. "
            "The indexed Machinery Directive cannot establish the applicable regime for that scenario. "
            "Check the placement date and the transition conditions in "
            f"[Regulation (EU) 2023/1230, Articles 51–54]({TRANSITION_LINK})."
        )
    return None


def reference_gap(question: str, clauses, today: date, *, retrieved: bool = False) -> Draft | None:
    acts = requested_acts(question)
    known = {clause.act_id for clause in clauses}
    missing = {act for act in acts if not any(matches_act(item, act) for item in known)}
    if missing:
        if retrieved:
            return gap(f"No evidence for {', '.join(sorted(missing))} survived retrieval.")
        message = f"Requested legislation or standard outside the selected corpus: {', '.join(sorted(missing))}."
        if MACHINERY_REGULATION in missing:
            message += f" Consult [Regulation (EU) 2023/1230 on EUR-Lex]({MACHINERY_REGULATION_LINK})."
        if any(act.partition(":")[0] == "ISO 13849-1" for act in missing):
            message += " The available training slides do not supply the standard's text. See the [ISO catalogue](https://www.iso.org/standard/73481.html)."
        return gap(message)
    if date_gap := temporal_gap(question, acts, today):
        return date_gap
    for reference in explicit_references(normalize_reference(question)):
        if reference.act and any(
            matches_act(clause.act_id, reference.act)
            and clause.retrieval_role == "reference" for clause in clauses
        ):
            continue
        prefix = reference.label.split("(")[0]
        paragraph = re.search(r"\((\d+)\)$", reference.label)
        matched = set()
        for clause in clauses:
            if reference.act and not matches_act(clause.act_id, reference.act):
                continue
            label = normalize_reference(clause.clause_id)
            direct = label == reference.label or label.startswith(reference.label + ",")
            family = label.startswith(reference.label + ".")
            contains_paragraph = paragraph and label == prefix and re.search(
                rf"(?m)^\s*{paragraph[1]}\.\s", clause.text
            )
            if direct or family or contains_paragraph:
                matched.add(clause.act_id)
        if not matched:
            where = f" in {reference.act}" if reference.act else ""
            if retrieved:
                return gap(f"The retrieved passages do not cover {reference.label}{where}.")
            return gap(f"No indexed provision matches {reference.label}{where}. Check the reference or corpus.")
        if len(matched) > 1:
            return gap(f"Specify the act for {reference.label}. It matches {', '.join(sorted(matched))}.")
    return None


def voltage_value(match: re.Match) -> tuple[Decimal, str]:
    raw = re.sub(r"\s", "", match["value"] or match["prefix_value"])
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", raw):
        raw = raw.replace(",", "")
    value = Decimal(raw.replace(",", "."))
    unit = match["unit"] or match["prefix_unit"]
    if unit.lower().startswith("k"):
        value *= 1000
    return value, (match["kind"] or match["prefix"]).lower()


def stated_ratings(question: str) -> list[tuple[str, Decimal, str]]:
    ratings = []
    for match in VOLTAGE.finditer(question):
        role = RATING_ROLE.search(question[:match.start()]) or RATING_ROLE_AFTER.match(question[match.end():])
        value, kind = voltage_value(match)
        current = "AC" if kind in {"ac", "alternating current"} else "DC"
        ratings.append((role["role"].lower() if role else "", value, current))
    return list(dict.fromkeys(ratings))


def voltage_decision(question: str, evidence: list[Evidence]) -> Draft | None:
    if not VOLTAGE_SCOPE.search(question) and not VOLTAGE_ONLY.search(question):
        return None
    scope = next((item for item in evidence if item.clause.act_id == LVD and item.clause.clause_id == "Article 1"), None)
    if scope is None:
        return None
    acts = requested_acts(question)
    if (acts and acts != {LVD}) or (not acts and not re.search(r"low[ -]voltage", question, re.I)):
        return None
    try:
        ratings = stated_ratings(question)
    except InvalidOperation:
        return gap("Clarify the rated voltage and its unit.", product=True)
    excluded = next((item for item in evidence if item.clause.act_id == LVD
                     and item.clause.clause_id == "Annex II"
                     and EXPLOSIVE_EXCLUSION in item.clause.text.splitlines()), None)
    # A conditional, negated or uncertain intended use is not an established product fact.
    explosive_use = excluded is not None and EXPLOSIVE_USE.search(question) and not UNCERTAIN_USE.search(question)
    if not PRODUCT.search(question) and not ratings and not explosive_use:
        return None

    if ratings and re.search(
        r"\b(?:separate|another|other|different|unrelated|second)\s+(?:\w+[- ]){0,3}"
        r"(?:supply|charger|adapter|controller|device|equipment|motor|battery|unit)\b", question, re.I
    ):
        return gap("Identify the target product and its own rated input and output. "
                   "Ratings of separate devices cannot be combined.", product=True)
    roles = {role for role, _, _ in ratings}
    comparable = not VOLTAGE_RANGE.search(question) and (
        len(ratings) == 1 or (len(ratings) == 2 and roles == {"input", "output"})
    )
    if not comparable and not explosive_use:
        return gap("Specify the relevant rated voltage and AC/DC type, and whether an Annex II exclusion applies.",
                   product=True)

    limits = VOLTAGE_LIMITS.search(scope.clause.text)
    if limits is None:
        return gap("The selected Article 1 text could not be verified for the voltage bounds.")
    ac_low, ac_high, dc_low, dc_high = (int(re.sub(r"\s", "", value)) for value in limits.groups())
    bounds = {"AC": (ac_low, ac_high), "DC": (dc_low, dc_high)}
    claims = []
    inside = set()
    for role, value, kind in ratings if comparable else ():
        low, high = bounds[kind]
        within = low <= value <= high
        if within:
            inside.add(role)
        qualifier = f"{role} rating of " if role else ""
        position = "within" if within else "outside"
        claims.append(Claim(
            text=f"The stated {qualifier}{value:f} V {kind} is {position} the Article 1 "
                 f"voltage range of {low}–{high:,} V {kind}.",
            evidence_ids=[scope.id],
        ))

    if (excluded and re.search(r"\belectricity meters?\b", question, re.I)
            and "Electricity meters" in excluded.clause.text.splitlines()
            and not UNCERTAIN_USE.search(question)):
        claims.append(Claim(text="Annex II lists electricity meters among the exclusions.",
                            evidence_ids=[excluded.id]))
        return Draft(status="answered", claims=claims, missing_information=[])
    if explosive_use:
        claims.append(Claim(
            text="Annex II excludes electrical equipment for use in an explosive atmosphere. "
                 "That exclusion applies to the equipment as described.",
            evidence_ids=[excluded.id],
        ))
        return Draft(status="answered", claims=claims, missing_information=[])

    if roles == {"input", "output"} and inside == {"input"}:
        claims.append(Claim(
            text="The output rating alone does not establish that the equipment is outside the Directive.",
            evidence_ids=[scope.id],
        ))
    voltage_only = VOLTAGE_ONLY.search(question) and not LEGAL_APPLICABILITY.search(question)
    missing = []
    if roles == {"output"} and not voltage_only:
        missing.append("Provide the rated input voltage and AC/DC type, and confirm any Annex II exclusion.")
    elif UNKNOWN.search(question):
        missing.append("Confirm any remaining relevant ratings and whether an Annex II exclusion applies.")
    elif inside and not voltage_only:
        missing.append("Check whether the equipment falls under an Annex II exclusion.")
    return Draft(status="needs_product_info" if missing else "answered", claims=claims, missing_information=missing)
