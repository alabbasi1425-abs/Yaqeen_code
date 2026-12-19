"""Section isolation and partial load transfer (Contribution 3 (a) and (c) of the plan).

A radial feeder of n sections in series, head breaker at section 1, a normally open tie
at the far end of section n to an alternate feeder. After a permanent fault in section f:
  * sections 1..f-1 stay supplied from the head (the head breaker recloses after isolation);
  * section f stays out for the repair time;
  * sections f+1..n may be restored through the tie, as a block that starts at the tie end
    (sections j..n, f < j <= n+1), because the section breakers make the chain radial.
The block is limited by (1) the spare capacity of the alternate feeder (thermal limit minus
its own load), (2) the voltage at the end of the alternate feeder (Distribution Code band),
(3) priority: if the whole block does not fit, non-critical load can be curtailed so that
critical load is restored (curtailed consumers count as interrupted).

Electrical inputs with no published value (r, x, power factor, loads, consumers per section)
are ASSUMPTIONS passed in as parameters; nothing here is a measured Saudi value.
The voltage model is a first-order radial drop: dV% = 100 * sum_k (r_k P_k + x_k Q_k) / V^2,
with P_k, Q_k the power carried by section k. It is not a load flow.
"""
from dataclasses import dataclass, field
from itertools import product
import math

V_LL_KV = 13.8
V_BAND = (0.95, 1.05)          # +-5 % steady-state limit, Distribution Code
I_LIMIT_A = 472.0              # Merlin, 75 C (catalogue)
S_LIMIT_MVA = math.sqrt(3) * V_LL_KV * I_LIMIT_A / 1000.0   # 11.3 MVA


@dataclass
class Section:
    load_mva: float            # constant-impedance load of the section
    consumers: int
    critical_share: float = 0.0   # share of the section's load/consumers that is critical (0..1)
    r_ohm: float = 0.15        # ASSUMPTION (series resistance of the section, ~0.7 km of Merlin)
    x_ohm: float = 0.30        # ASSUMPTION (series reactance of the section)


@dataclass
class Feeder:
    sections: list
    pf: float = 0.9            # ASSUMPTION


def alt_end_voltage_pu(alt, extra_blocks):
    """Per-unit voltage at the far end of the alternate feeder when `extra_blocks`
    (a list of Section) are fed through the tie at its far end. The tie injects at the
    END of the alternate feeder, so the extra load adds to the current carried by the
    alternate feeder's sections from the head up to the tie."""
    v2 = (V_LL_KV ** 2)
    tan = math.tan(math.acos(alt.pf))
    extra = sum(s.load_mva for s in extra_blocks) * 1.0
    drop = 0.0
    n = len(alt.sections)
    for k, s in enumerate(alt.sections):
        downstream = sum(t.load_mva for t in alt.sections[k:]) + extra
        p = downstream * alt.pf
        q = downstream * alt.pf * tan
        drop += (s.r_ohm * p + s.x_ohm * q) / v2
    return 1.0 - drop


def spare_capacity_mva(alt, limit_mva=S_LIMIT_MVA):
    return limit_mva - sum(s.load_mva for s in alt.sections)


@dataclass
class Plan:
    fault_section: int
    restored: list = field(default_factory=list)       # section indices restored (0-based)
    curtailed: list = field(default_factory=list)      # (section index, share curtailed)
    consumers_out: int = 0
    consumers_out_baseline: int = 0
    net_restored: int = 0
    transferred_mva: float = 0.0
    end_voltage_pu: float = 1.0


def _consumers(s, share_curtailed=0.0):
    return s.consumers * (1 - s.critical_share) * share_curtailed


def plan_transfer(feeder, alt, fault_section, allow_curtailment=True,
                  limit_mva=S_LIMIT_MVA, band=V_BAND):
    """Choose the block of sections to restore through the tie that maximises the NET number
    of consumers restored (restored minus curtailed), subject to the capacity and voltage limits.
    Returns a Plan. fault_section is 0-based."""
    n = len(feeder.sections)
    f = fault_section
    total = sum(s.consumers for s in feeder.sections)
    spare = spare_capacity_mva(alt, limit_mva)
    best = None
    # candidate blocks: sections j..n-1 for j in f+1..n  (j == n means restore nothing)
    for j in range(f + 1, n + 1):
        block = feeder.sections[j:]
        options = [None]
        if allow_curtailment:
            options = [0.0, 1.0]    # keep all non-critical load of the block, or curtail all of it
        for curt in options:
            # curtail non-critical load of every section in the block when curt == 1.0
            load = 0.0
            for s in block:
                load += s.load_mva * (s.critical_share if curt == 1.0 else 1.0)
            if load > spare + 1e-9:
                continue
            extra = [Section(s.load_mva * (s.critical_share if curt == 1.0 else 1.0), 0,
                             r_ohm=s.r_ohm, x_ohm=s.x_ohm) for s in block]
            v = alt_end_voltage_pu(alt, extra)
            if not (band[0] <= v <= band[1]):
                continue
            restored_consumers = sum(s.consumers * (s.critical_share if curt == 1.0 else 1.0) for s in block)
            curtailed_consumers = sum(s.consumers * (1 - s.critical_share) for s in block) if curt == 1.0 else 0
            net = restored_consumers  # curtailed consumers are not restored
            if best is None or net > best[0] + 1e-9:
                best = (net, j, curt, load, v, curtailed_consumers)
    if best is None:
        best = (0, n, 0.0, 0.0, alt_end_voltage_pu(alt, []), 0)
    net, j, curt, load, v, curtailed_consumers = best
    block_idx = list(range(j, n))
    out = sum(s.consumers for s in feeder.sections[f:f + 1])            # faulty section
    out += sum(s.consumers for s in feeder.sections[f + 1:j])           # downstream, not transferred
    out += curtailed_consumers                                          # curtailed in the block
    # restored block consumers that are critical remain supplied
    plan = Plan(fault_section=f, restored=block_idx,
                curtailed=[(i, 1.0) for i in block_idx] if curt == 1.0 and curtailed_consumers else [],
                consumers_out=int(round(out)), consumers_out_baseline=total,
                net_restored=int(round(net)), transferred_mva=load, end_voltage_pu=v)
    return plan


# ---------------------------------------------------------------------------------------------
# Zones the tie feeder can take after a permanent fault, for use inside the reliability simulation.
from functools import lru_cache


@lru_cache(maxsize=4096)
def restorable_zones(fault_zone, scale_q, alt_share, n_zones=4, rated_a=I_LIMIT_A, crit=0.01, consumers=2500,
                     r_ohm=0.30, x_ohm=0.60):
    """Zones (0-based) below `fault_zone` that the tie feeder can take, from the same check the control panel uses.
    scale_q: own load as a multiple of the rated load (quantised for caching); alt_share: load of the neighbouring
    feeder as a share of its thermal limit (ASSUMPTION, no published value). No curtailment."""
    zone_mva = math.sqrt(3) * V_LL_KV * rated_a / 1000.0 * scale_q / n_zones
    feeder = Feeder([Section(zone_mva, consumers, crit, r_ohm=r_ohm, x_ohm=x_ohm) for _ in range(n_zones)])
    alt = Feeder([Section(S_LIMIT_MVA * alt_share / n_zones, consumers, crit, r_ohm=r_ohm, x_ohm=x_ohm) for _ in range(n_zones)])
    pl = plan_transfer(feeder, alt, fault_zone, allow_curtailment=False)
    return tuple(pl.restored)
