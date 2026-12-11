"""Deterministic taxonomy-v3 hybrid aggregation with audited support counts."""

from collections import defaultdict
import unicodedata

from rapidfuzz.fuzz import token_set_ratio
from rapidfuzz.utils import default_process

from p2c.schemas import ExtractedThreat, ThreatCard
from p2c.taxonomy import Taxonomy, load_taxonomy


def aggregate_runs(paper_id: str, runs: list[list[ExtractedThreat]], *,
                   taxonomy: Taxonomy | None = None) -> list[dict]:
    """Use motif recurrence for retention and statement recurrence for splitting.

    Keep each repeated, evidenced cluster. If no cluster repeats, keep just the
    best evidenced cluster of a recurrent motif. Other clusters remain auditable
    in lowconf, even when their motif-level agreement is high.
    """
    if not runs:
        raise ValueError("At least one extraction run is required")
    taxonomy = taxonomy or load_taxonomy()
    groups = defaultdict(list)
    for run_index, threats in enumerate(runs):
        for index, threat in enumerate(threats):
            groups[threat.motif_id.value].append((run_index, index, threat))
    results = []

    def evidence_rank(item):
        return (sum(e.verified for e in item[2].evidence), -item[0], -item[1])

    for motif, entries in sorted(groups.items()):
        motif_runs = sorted({entry[0] for entry in entries})
        clusters = []
        for entry in entries:
            candidates = []
            for index, cluster in enumerate(clusters):
                minimum = min(token_set_ratio(
                    unicodedata.normalize("NFKC", entry[2].threat_statement),
                    unicodedata.normalize("NFKC", item[2].threat_statement),
                    processor=default_process,
                ) for item in cluster)
                if minimum >= 70:
                    candidates.append((minimum, -index, index))
            if candidates:
                clusters[max(candidates)[2]].append(entry)
            else:
                clusters.append([entry])
        chosen = [max(cluster, key=evidence_rank) for cluster in clusters]
        supports = [sorted({item[0] for item in cluster}) for cluster in clusters]
        recurrent = {i for i, support in enumerate(supports) if len(support) >= 2}
        fallback = None
        if not recurrent:
            evidenced = [i for i, item in enumerate(chosen) if any(e.verified for e in item[2].evidence)]
            if evidenced:
                fallback = max(evidenced, key=lambda i: evidence_rank(chosen[i]))
        for index, item in enumerate(chosen):
            has_evidence = any(e.verified for e in item[2].evidence)
            retained = len(motif_runs) >= 2 and has_evidence and (index in recurrent or index == fallback)
            reason = (
                "motif_single_run" if len(motif_runs) < 2 else
                "no_verified_evidence" if not has_evidence else
                "repeated_statement_cluster" if index in recurrent else
                "best_evidenced_singleton_fallback" if index == fallback else
                "singleton_beside_repeated_cluster"
            )
            card = ThreatCard(
                **item[2].model_dump(mode="json"), paper_id=paper_id,
                card_id=f"T:{paper_id}:{motif}:{index+1}",
                agreement=len(motif_runs)/len(runs), layer=taxonomy.layer_of(motif),
            )
            results.append({
                "card": card, "selected_run": item[0],
                "statement_support_runs": supports[index],
                "motif_support_runs": motif_runs, "motif_agreement": card.agreement,
                "retained": retained, "selection_reason": reason,
            })
    return results


def assign_card_ids(entries: list[dict]) -> list[dict]:
    """Avoid collisions between an original and its separate comment extraction."""
    groups = defaultdict(list)
    for entry in entries:
        card = entry["card"]
        groups[(card.paper_id, card.motif_id.value)].append(entry)
    assigned = []
    for (paper_id, motif), group in sorted(groups.items()):
        group.sort(key=lambda e: (e["source_paper_id"], e["card"].raised_by,
                                  e["card"].threat_statement, e["selected_run"]))
        for index, entry in enumerate(group, 1):
            suffix = f":{index}" if len(group) > 1 else ""
            card = entry["card"].model_copy(update={"card_id": f"T:{paper_id}:{motif}{suffix}"})
            assigned.append(entry | {"card": card})
    return assigned
