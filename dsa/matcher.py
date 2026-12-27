"""F4 – Potential Item Matching Engine.

Uses our custom MultiValueHashTable (separate chaining) to index Found items
by category. When evaluating a Lost item, only Found items in that same
category bucket are retrieved and scored against transparent matching rules:
  1. Category match (up to 35 pts)
  2. Item name similarity (up to 35 pts)
  3. Location match / same building prefix (up to 20 pts)
  4. Date proximity (up to 10 pts)

IMPORTANT: A suggested match NEVER proves ownership automatically. A human
reviewer must verify claim details before approving and marking Returned.
"""

from datetime import datetime

from dsa.search_and_hash import MultiValueHashTable, normalize_text
from dsa.sorting import insertion_sort

DISCLAIMER_TEXT = (
    "A suggested match does not prove ownership. Please submit a claim request "
    "with identifying details for manual verification by a responsible reviewer."
)

# Common filler words ignored when comparing item names
STOP_WORDS = ("the", "a", "an", "of", "in", "on", "with", "for", "and", "to", "by")


def _extract_tokens(text):
    """Split text into unique lowercase alphanumeric word tokens manually."""
    norm = normalize_text(text)
    tokens = []
    current = []
    for ch in norm:
        if ch.isalnum():
            current.append(ch)
        else:
            if current:
                word = "".join(current)
                if word not in STOP_WORDS and len(word) >= 2 and word not in tokens:
                    tokens.append(word)
                current = []
    if current:
        word = "".join(current)
        if word not in STOP_WORDS and len(word) >= 2 and word not in tokens:
            tokens.append(word)
    return tokens


def _name_similarity_score(name_a, name_b):
    """Compare two item names manually and return (score_0_to_35, explanation)."""
    norm_a = normalize_text(name_a)
    norm_b = normalize_text(name_b)

    if not norm_a or not norm_b:
        return 0, None

    if norm_a == norm_b:
        return 35, "Exact item name match"

    if norm_a in norm_b or norm_b in norm_a:
        return 28, "Item name contains matching phrase"

    tokens_a = _extract_tokens(norm_a)
    tokens_b = _extract_tokens(norm_b)
    if not tokens_a or not tokens_b:
        return 0, None

    shared = 0
    shared_words = []
    for tok in tokens_a:
        if tok in tokens_b:
            shared += 1
            shared_words.append(tok)

    if shared == 0:
        return 0, None

    union_count = len(tokens_a) + len(tokens_b) - shared
    jaccard = shared / union_count
    score = int(round(jaccard * 32))
    if score < 8:
        score = 8
    return score, f"Similar name words: {', '.join(shared_words)}"


def _location_score(loc_a, loc_b):
    """Compare two campus locations manually and return (score_0_to_20, explanation)."""
    norm_a = normalize_text(loc_a)
    norm_b = normalize_text(loc_b)
    if not norm_a or not norm_b:
        return 0, None

    if norm_a == norm_b:
        return 20, f"Same location ({loc_b})"

    # Compare building/zone prefix before '–' or '-'
    zone_a = norm_a.split("–")[0].split("-")[0].strip()
    zone_b = norm_b.split("–")[0].split("-")[0].strip()
    if zone_a and zone_a == zone_b:
        return 12, f"Same campus building/area ({loc_b.split('–')[0].strip()})"

    return 0, None


def _date_score(lost_date_str, found_date_str):
    """Score date closeness between lost date and found date (0 to 10 pts)."""
    try:
        lost_dt = datetime.strptime(str(lost_date_str), "%Y-%m-%d")
        found_dt = datetime.strptime(str(found_date_str), "%Y-%m-%d")
    except ValueError:
        return 0, None

    diff_days = (found_dt - lost_dt).days
    if 0 <= diff_days <= 3:
        label = "same day" if diff_days == 0 else f"{diff_days} day(s) later"
        return 10, f"Found closely after loss ({label})"
    if 4 <= diff_days <= 7:
        return 6, f"Found {diff_days} day(s) after loss"
    if 8 <= diff_days <= 14:
        return 3, f"Found within 2 weeks ({diff_days} day(s) later)"
    if -2 <= diff_days < 0:
        return 4, f"Close report dates ({abs(diff_days)} day(s) apart)"
    return 0, None


class PotentialMatcher:
    """Category-indexed Hash Table engine for suggesting Lost <-> Found matches."""

    def __init__(self, capacity=23):
        self.found_by_category = MultiValueHashTable(capacity=capacity)

    def clear(self):
        self.found_by_category.clear()

    def index_found_item(self, item):
        """Add or update an eligible Found item inside its category hash bucket."""
        if item.get("report_type") != "Found":
            return
        if item.get("is_deleted") or item.get("status") in ("Returned", "Deleted"):
            self.remove_found_item(item)
            return
        self.found_by_category.insert(item.get("category", ""), item["item_id"], item)

    def remove_found_item(self, item):
        """Remove a Found item from its category bucket."""
        self.found_by_category.delete(item.get("category", ""), item["item_id"])

    def suggest_for_lost_item(self, lost_item, min_score=45, max_results=5):
        """Return ranked potential Found item matches for a given Lost item."""
        if not lost_item or lost_item.get("report_type") != "Lost":
            return []

        category = lost_item.get("category", "")
        candidates, _comparisons = self.found_by_category.search_all(category)

        suggestions = []
        for found in candidates:
            if found.get("status") in ("Returned", "Deleted"):
                continue

            total_score = 35  # Category bucket matched
            reasons = [f"Same category ({category})"]

            n_score, n_reason = _name_similarity_score(lost_item.get("name", ""), found.get("name", ""))
            total_score += n_score
            if n_reason:
                reasons.append(n_reason)

            l_score, l_reason = _location_score(lost_item.get("location", ""), found.get("location", ""))
            total_score += l_score
            if l_reason:
                reasons.append(l_reason)

            d_score, d_reason = _date_score(lost_item.get("date", ""), found.get("date", ""))
            total_score += d_score
            if d_reason:
                reasons.append(d_reason)

            # Avoid recommending unrelated items that only share a category with zero other signals
            has_supporting_signal = (n_score > 0) or (l_score > 0 and d_score > 0)
            if total_score >= min_score and has_supporting_signal:
                suggestions.append(
                    {
                        "found_item": found,
                        "score": total_score,
                        "confidence_label": (
                            "Strong Candidate"
                            if total_score >= 85
                            else "Moderate Candidate"
                            if total_score >= 65
                            else "Possible Candidate"
                        ),
                        "reasons": reasons,
                        "disclaimer": DISCLAIMER_TEXT,
                    }
                )

        # Sort candidates from highest score to lowest using manual Insertion Sort
        sorted_result = insertion_sort(suggestions, sort_by="score", reverse=True)["items"]
        return sorted_result[:max_results]

    def build_all_suggestions(self, lost_items, min_score=45):
        """Evaluate every open Lost item and return groups of match suggestions."""
        groups = []
        for lost in lost_items:
            if lost.get("report_type") != "Lost" or lost.get("status") in ("Returned", "Deleted"):
                continue
            matches = self.suggest_for_lost_item(lost, min_score=min_score)
            groups.append(
                {
                    "lost_item": lost,
                    "matches": matches,
                    "match_count": len(matches),
                }
            )
        return groups
