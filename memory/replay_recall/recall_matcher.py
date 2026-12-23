import math


class RecallMatcher:

    @staticmethod
    def similarity(query, semantic) -> float:
        # A content-addressed record must never match on decision state
        # alone. Legacy region-only records keep their original contract.
        if "cues" in semantic.tags:
            keys = set(semantic.tags["cues"])
            cues = getattr(query, "active_cues", frozenset())
            return len(keys & cues) / math.sqrt(max(1, len(keys) * len(cues)))

        region_overlap = len(query.active_regions.intersection(
            set(semantic.tags.get("regions", []))
        ))

        decision_match = (
            1 if semantic.tags.get("decision_present") == query.decision_present else 0
        )

        return float(region_overlap + decision_match)
