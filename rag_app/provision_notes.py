"""Short summaries for specific public provisions. Match intent and archived text together."""
from hashlib import sha256
import re


def notes(question, sources):
    refs = {sha256(s["text"].encode()).hexdigest()[:24]: ref for ref, s in sources.items()}
    duty = refs.get("5d741b3358a06a569bee4c61")
    risk = refs.get("8e8358b862e34b7035f4ae90")
    isolate = refs.get("ddd2ae03d7f36cdabc008f3a")
    travel = refs.get("f49688749d8a0c55ee3ebc7d")
    stop = refs.get("dfc820c59d92d69aef4a98d1")
    electrical = refs.get("8bd90a478e31b26fdb811e5e")
    voltage = refs.get("5745b9be74e27dd5f92c4575")
    excluded = refs.get("26246bb11d671bdcdf63c535")
    emc = refs.get("747a1049e10a6983251d634c")
    limits = refs.get("c53b23a7d2ac25ee2a7370bc")

    def asks(pattern):
        return re.search(pattern, question, re.I)

    if duty and asks(r"market|putting into service") and asks(r"article 5\b|manufacturer|who must") and not asks(
            r"partly|incomplete|standards?|\b5\s*\([2-9]"):
        yield "direct", ("Before placing complete machinery within scope on the market or putting it into service, "
                         "the manufacturer or its authorised representative must meet the relevant Annex I requirements, "
                         "make the technical file available and supply necessary information, including instructions."), [duty]
        yield "interpretation", ("Article 5(1) also requires the appropriate conformity assessment, an EC declaration "
                                 "of conformity drawn up and supplied with the machinery, and the CE marking."), [duty]
    if risk and asks(r"risk assessment|assess.*risk") and asks(r"misuse|intended use|general principles"):
        yield "direct", ("The manufacturer or authorised representative must ensure a risk assessment defines "
                         "the machinery's limits, including intended use and reasonably foreseeable misuse."), [risk]
        yield "interpretation", ("Identify hazards, estimate risk from severity and probability, evaluate the need for "
                                 "risk reduction and eliminate hazards or reduce risks in the order in section 1.1.2(b). "
                                 "Repeat as needed and reflect the results in design and construction."), [risk]
    if isolate and asks(r"unplug|plug removal|remov.*plug|isolat.*energy|stored energy"):
        yield "direct", ("For plug-connected machinery, unplugging suffices for electrical isolation only if the operator "
                         "can verify from every accessible point that the plug remains removed."), [isolate]
        yield "interpretation", ("After isolation it must normally be possible to dissipate stored or residual energy "
                                 "without risk to people. Certain circuits may remain connected, for example to hold parts, "
                                 "if special steps protect the operator."), [isolate]
    if travel and stop and asks(r"travel|driving") and asks(r"emergency stop"):
        yield "direct", ("Section 3.3.3 governs slowing, stopping, braking and immobilisation of self-propelled machinery. "
                         "It excludes section 1.2.4 for the travelling function."), [travel]
        yield "interpretation", ("For other functions where section 1.2.4.3 applies, emergency stops back up other "
                                 "safeguards, subject to the listed exceptions. Reset permits restarting but must "
                                 "not restart the machine."), [stop]
    if electrical and asks(r"electrical hazards?|1\.5\.1\b"):
        yield "direct", ("Machinery must be designed, built and equipped to prevent electrical hazards. The referenced "
                         "low-voltage safety objectives apply, but the Machinery Directive alone governs conformity "
                         "assessment, market placement and entry into service for those hazards."), [electrical]
    if excluded and asks(r"domestic|household") and asks(r"plug|socket") and asks(r"exclud|exempt"):
        yield "direct", "Annex II excludes plugs and socket outlets for domestic use.", [excluded]
    elif voltage and excluded and asks(r"voltage|AC and DC|charger|scope test"):
        yield "direct", ("For separately assessed electrical equipment, Directive 2014/35/EU Article 1 specifies "
                         "rated voltages between 50 and 1,000 V AC or between 75 and 1,500 V DC, subject to exclusions."), [voltage]
        yield "interpretation", ("Check Annex II for excluded equipment and phenomena before deciding whether "
                                 "the Directive applies."), [excluded]
    if emc and limits and asks(r"emissions?|immunity|electromagnetic disturbance"):
        yield "direct", ("Article 6 requires compliance with Annex I. Taking account of the state of the art, equipment "
                         "must limit electromagnetic disturbance so other equipment can operate as intended."), [emc, limits]
        yield "interpretation", ("Immunity must allow the equipment to operate without unacceptable degradation "
                                 "under the disturbances expected in its intended use."), [limits]
