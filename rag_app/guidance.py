import re

EN_ABOUT = (
    "I help you find EU regulatory provisions relevant to warehouse AGVs and AMRs. "
    "For example, ask how long a technical file must be available, or enter a specific clause number."
)
REPLIES = (
    (frozenset({"hello", "hi", "hey", "hello there", "hi there", "good morning", "good afternoon", "good evening"}),
     "Hello! What would you like to look up in the EU regulations?"),
    (frozenset({"introduce yourself", "who are you", "what are you", "what can you do", "what can you help me with",
                "help", "help me", "how do i use this", "how does this work", "what can i ask",
                "what can i ask you", "what is this tool"}),
     EN_ABOUT),
    (frozenset({"thanks", "thank you", "thanks a lot", "thank you very much", "many thanks"}),
     "You're welcome. Let me know if there's another provision you'd like to look up."),

)


def basic_guidance(question: str) -> str | None:
    """Reply only when the whole input is a supported social or help request."""
    normalized = " ".join(question.casefold().split()).strip(" .!?,")
    request = re.sub(r"^(?:hello|hi|hey)[,.! ]+", "", normalized)
    request = re.sub(r"^(?:please\s+)", "", request)
    request = request.removesuffix(" please").rstrip(".!?")
    for phrases, response in REPLIES:
        if normalized in phrases or request in phrases:
            return response
    return None
