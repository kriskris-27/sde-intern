# Which audience values each role may see
VISIBLE_AUDIENCES = {
    "teen": {"all"},
    "parent": {"all"},
    "coach": {"all", "internal"},  # assumption: internal = staff only, coaches included
}


def visible_faqs(faqs, role):
    # Entries this role may see, one per question. Newest updated_at wins.
    allowed = VISIBLE_AUDIENCES.get(role, set())  # unknown role sees nothing
    newest = {}
    for faq in faqs:
        if faq["audience"] not in allowed:
            continue
        key = faq["question"].strip().lower()
        current = newest.get(key)
        # ISO dates (YYYY-MM-DD) compare correctly as strings
        if current is None or faq["updated_at"] > current["updated_at"]:
            newest[key] = faq
    return list(newest.values())


def search(faqs, role, query):
    # Visible entries sharing at least one word with the query, best match first
    words = {w for w in query.lower().split() if len(w) > 2}
    hits = []
    for faq in visible_faqs(faqs, role):
        text = (faq["question"] + " " + faq["answer"]).lower()
        score = sum(1 for w in words if w in text)
        if score:
            hits.append((score, faq))
    hits.sort(key=lambda h: -h[0])
    return [faq for _, faq in hits]