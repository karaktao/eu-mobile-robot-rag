"""Deterministic checks over retained text and the actual versioned evidence."""
import re


def normal(text):
    return " ".join(text.casefold().split())


def references_match(text, sources):
    """An explicit reference must occur in a cited locator or its text."""
    corpus = normal(" ".join(f"{s['act']} {s['provision']} {s['text']}" for s in sources))
    for ref in re.findall(r"\b(?:article\s+\d+[a-z]?|annex\s+[ivxlcdm]+|\d{4}/\d+/(?:eu|ec))\b",
                          normal(text)):
        if not re.search(r"\b" + re.escape(ref) + r"\b", corpus):
            return False
    return True


def scope_matches(text, sources):
    """Reject known broadenings even when a second model pass would accept them."""
    text = normal(text)
    if any(s["act"] == "2014/35/EU" and s["provision"] == "Annex II" for s in sources):
        if re.search(r"\b(lifts?|elevators?)\b", text) and not re.search(
                r"electrical (?:parts|components) (?:of|for|in) .{0,40}(?:lift|elevator)", text):
            return False
        if re.search(r"\b(?:ships?|aircraft|railways?)\b", text) and not all(
                x in text for x in ("speciali", "international", "member states", "safety")):
            return False
        if re.search(r"\bkits?\b", text) and not all(re.search(p, text) for p in (
                "custom", "professional", r"solely|only|exclusively",
                r"research and development|r&d", r"facilit")):
            return False
    if re.search(r"(each|every|all).{0,35}(tied to|refers to|has).{0,25}(annex|article)", text):
        return False
    return True


def coverage_gap(question, points, evidence):
    """Require material limits in the points that actually cite the relevant provision."""
    question = normal(question)
    for ref, source in evidence.items():
        text = normal(" ".join(p.text for p in points if ref in p.sources))
        key = (source["act"], source["provision"])
        if key == ("2006/42/EC", "Annex I 1.6.3") and "unplug" in question:
            if not (re.search(r"every|all|any", text) and re.search(r"check|verif|confirm", text)):
                return True
            if "remaining energy" in question and not (
                    "dissipat" in text and "circuit" in text and re.search(r"saf|protect", text)):
                return True
        if key == ("2006/42/EC", "Annex I General Principles") and "risk assessment" in question:
            if not all(word in text for word in ("design", "construct", "misuse", "intended")):
                return True
        if key == ("2006/42/EC", "Annex I 1.5.1") and "electrical hazard" in question:
            if not re.search(r"prevent|avoid|eliminat", text):
                return True
        if key == ("2014/35/EU", "Article 1") and "voltage" in question and "range" in question:
            compact = re.sub(r"(?<=\d)[ ,](?=\d{3}\b)", "", text)
            if not all(re.search(r"\b" + n + r"\b", compact) for n in ("50", "1000", "75", "1500")):
                return True
            if not any("annex ii" in normal(p.text) and any(
                    evidence[k]["act"] == key[0] and evidence[k]["provision"] in ("Annex II","Article 1")
                    for k in p.sources) for p in points):
                return True
        if key == ("2006/42/EC", "Annex VII A") and re.search(r"how long|retention|how many years", question):
            if not all(re.search(p, text) for p in (r"at least|minimum|no less than", r"\b10\b",
                                                    r"manufactur|produc", r"series|serial", r"last|final")):
                return True
    return False
