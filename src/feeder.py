"""
YAQEEN isolation/switching logic (Section 4.2 "Decision Layer" in the proposal).

Models a distribution feeder as a chain of segments between nodes.
Some nodes have an automated remote-controlled switch; others don't
(reflecting the 24.5% national automation rate — low-automation regions
get fewer automated switches on their feeder, by construction below).

Given a fault on a segment, find_isolation() returns the smallest
switchable zone containing the fault — exactly what an FDIR (Fault
Detection, Isolation, Restoration) system does in real distribution
networks: isolate between the nearest automated switches upstream and
downstream of the fault, rather than de-energizing the whole feeder.
"""
import random


def build_feeder(region_is_low_automation: bool, n_nodes: int = 9, seed=None):
    """Builds a simple linear feeder: nodes 0..n_nodes-1, node 0 is the substation.
    Each segment (i, i+1) serves a random number of consumers.
    Automated switches are placed at a subset of nodes — fewer of them
    in low-automation regions, reflecting the real disparity documented
    in the proposal (Section 1.2)."""
    rng = random.Random(seed)
    consumers_per_segment = [rng.randint(150, 500) for _ in range(n_nodes - 1)]

    # low-automation regions: ~1-2 automated switches on a 9-node feeder
    # higher-automation regions: ~3-4 automated switches
    n_switches = rng.randint(1, 2) if region_is_low_automation else rng.randint(3, 4)
    candidate_nodes = list(range(1, n_nodes - 1))  # substation (0) and end node excluded
    switch_nodes = set(rng.sample(candidate_nodes, min(n_switches, len(candidate_nodes))))
    switch_nodes.add(0)  # the substation breaker always counts as a switch point

    return {
        "n_nodes": n_nodes,
        "consumers_per_segment": consumers_per_segment,
        "switch_nodes": sorted(switch_nodes),
        "total_consumers": sum(consumers_per_segment),
    }


def find_isolation(feeder: dict, fault_segment: int):
    """fault_segment: index i means the fault is on the segment between node i and i+1.
    Returns the isolation plan: which switches to open, how many consumers
    end up de-energized between them, and how many are saved compared to
    a full feeder trip (the no-automation baseline)."""
    switch_nodes = feeder["switch_nodes"]
    consumers = feeder["consumers_per_segment"]
    n_nodes = feeder["n_nodes"]

    # nearest switch at or before the fault's upstream node
    upstream = max([s for s in switch_nodes if s <= fault_segment], default=0)
    # nearest switch at or after the fault's downstream node
    downstream_candidates = [s for s in switch_nodes if s >= fault_segment + 1]
    downstream = min(downstream_candidates) if downstream_candidates else n_nodes - 1

    affected_with_isolation = sum(consumers[upstream:downstream])
    affected_without_automation = sum(consumers)  # whole feeder trips at the substation

    saved = affected_without_automation - affected_with_isolation
    saved_pct = round(100 * saved / affected_without_automation, 1) if affected_without_automation else 0.0

    fault_location = f"Feeder segment {fault_segment} — between node {fault_segment} and node {fault_segment + 1}"
    isolation_zone = f"Isolation zone: node {upstream} to node {downstream} ({downstream - upstream} segment(s), {sum(consumers[upstream:downstream])} consumers)"

    return {
        "fault_segment": fault_segment,
        "fault_location": fault_location,
        "isolation_zone_description": isolation_zone,
        "open_switch_upstream": upstream,
        "open_switch_downstream": downstream,
        "affected_with_yaqeen": affected_with_isolation,
        "affected_without_automation": affected_without_automation,
        "consumers_saved": saved,
        "consumers_saved_pct": saved_pct,
    }
