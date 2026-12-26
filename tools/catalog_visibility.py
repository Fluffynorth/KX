"""Temporary public catalog language policy; no database records are deleted."""
PUBLIC_CARD_LANGUAGES = frozenset({"English"})

def card_is_public(language):
    return str(language or "").strip() in PUBLIC_CARD_LANGUAGES
