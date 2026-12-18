import re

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
    # Split on anything that is not a letter or digit, so "refund?" becomes "refund"
    words = set()
    for word in re.findall(r"[a-z0-9]+", query.lower()):
        if len(word) > 2:
            words.add(word)

    hits = []
    for faq in visible_faqs(faqs, role):
        text = (faq["question"] + " " + faq["answer"]).lower()
        score = 0
        for word in words:
            if word in text:
                score += 1
        if score > 0:
            hits.append((score, faq))

    hits.sort(key=lambda h: -h[0])
    results = []
    for _, faq in hits:
        results.append(faq)
    return results