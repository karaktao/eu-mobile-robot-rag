"""English vocabulary for ranking only. Never use these hints to infer legal applicability."""
import re

ALIASES = {
    "2014/30/EU": r"emc|electromagnetic compatibility",
    "2014/35/EU": r"lvd|low voltage",
    "2006/42/EC": r"machinery directive|old(?:er)? (?:eu |european )?machinery (?:law|rules)",
    "2023/1230": r"machinery regulation|new (?:eu |european )?machinery (?:law|rules)",
    "ISO 3691-4": r"agvs?|amrs?|(?:warehouse|driverless|industrial|automated) (?:forklifts?|trucks?|vehicles?)|truck standard",
    "ISO 10218-2": r"robot (?:cells?|integration|applications?)|integration (?:standard|paragraph)",
    "ISO 10218-1": r"robot (?:level|design|manufacturer)",
    "IEC 62619": r"(?:lithium|industrial) batter(?:y|ies)|battery standard",
}
EXPANSIONS = {
    r"resell\w*|resellers?": "distributors obligations",
    r"from abroad|bring\w* into the eu": "importers obligations",
    r"unfinished": "partly completed",
    r"upkeep": "maintenance",
    r"go away|abolish\w*": "repeals repealed",
    r"kick in|take effect": "entry into force application",
    r"certification bodies": "notified bodies coordination",
    r"traceab\w*": "identification economic operators supplied",
    r"hot surfaces?|heat": "high temperatures",
    r"chemical exposure": "hazardous substances",
    r"climbing aboard|boarding": "access rider means access",
    r"load[- ]carrying": "load handling",
    r"writing|labels? on": "marking legible",
    r"seats?": "seats rider seated",
    r"halt|deceleration": "braking system",
    r"working together|coordinat\w*": "coordination cooperation",
    r"declaration.*partly completed": "incorporation",
    r"illustration|diagram": "figure",
    r"priority": "prioritisation",
    r"five by five": "5 x 5",
    r"getting out|evacuation": "exit",
    r"manual": "instructions",
    r"corners?": "angles edges",
    r"changes to|alterations?": "modification",
    r"placing|placement": "affixing",
    r"technical file": "technical documentation",
    r"coupling hook": "drawbar vertical load",
    r"still poses a risk": "compliant products presenting risk",
}


def preferred_sources(query):
    names = {name for name, pattern in ALIASES.items() if re.search(rf"\b(?:{pattern})\b", query)}
    if "machinery" in query and (
        ("directive" in query and "regulation" in query)
        or re.search(r"\b(?:two|both|older and newer) (?:eu )?machinery (?:acts|texts|frameworks)", query)
    ):
        names.update(("2006/42/EC", "2023/1230"))
    return names


def expand_terms(query):
    return " ".join(words for pattern, words in EXPANSIONS.items() if re.search(rf"\b(?:{pattern})\b", query))


STOP = set("which where what does with that into from under part section provision clause paragraph address document standard requirements find about driverless industrial truck trucks machinery".split())


def terms(text):
    return {word.removesuffix("s") for word in re.findall("[a-z]{4,}", text.lower()) if word not in STOP}


def heading_terms(clause):
    heading = clause.title
    if clause.pdf_page:
        # Many PDF chunks use the document name as title and carry the heading inline.
        heading = re.sub(r"^(?:ISO|IEC).*?\(en\)\s*", "", clause.text[:160]).split("\n", 1)[0][:90]
    return terms(heading)


def structural_label(query):
    """Anchor structural references that are not legal clause IDs."""
    match = re.search(r"\b(?:annex [a-z]|(?:figure|table|ccsc|zcr) (?:[a-z]\.)?\d+(?:\.\d+)*)\b", query)
    return match[0] if match else None
