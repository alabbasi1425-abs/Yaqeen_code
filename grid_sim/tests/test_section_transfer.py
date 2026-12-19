import random
import pytest
from grid_sim.section_transfer import (Section, Feeder, plan_transfer, alt_end_voltage_pu,
                                       spare_capacity_mva, S_LIMIT_MVA, V_BAND)


def feeder(n=8, load=1.0, cons=100, crit=0.0):
    return Feeder([Section(load, cons, crit) for _ in range(n)])


def test_limit_matches_plan_value():
    assert S_LIMIT_MVA == pytest.approx(11.28, abs=0.02)      # 1.732 x 13.8 kV x 472 A = 11.3 MVA


def test_equal_sections_all_restorable_gives_one_section_out():
    """Plan illustration: 8 equal sections, fault in section 6 -> only 1/8 out."""
    f, alt = feeder(), feeder(n=4, load=0.5)
    p = plan_transfer(f, alt, fault_section=5)
    assert p.restored == [6, 7]
    assert p.consumers_out == 100
    assert p.consumers_out / p.consumers_out_baseline == pytest.approx(1 / 8)


def test_fault_in_first_section_still_isolates_it():
    p = plan_transfer(feeder(), feeder(n=4, load=0.5), fault_section=0)
    assert p.consumers_out == 100 and p.restored == list(range(1, 8))


def test_fault_in_last_section_nothing_to_transfer():
    p = plan_transfer(feeder(), feeder(n=4, load=0.5), fault_section=7)
    assert p.restored == [] and p.consumers_out == 100


def test_no_spare_capacity_restores_nothing_but_not_worse_than_trip():
    alt = feeder(n=4, load=S_LIMIT_MVA / 4)                 # alternate feeder already at its limit
    p = plan_transfer(feeder(), alt, fault_section=2, allow_curtailment=False)
    assert p.restored == []
    assert p.consumers_out == 600 <= p.consumers_out_baseline


def test_partial_transfer_limited_by_spare_capacity():
    alt = feeder(n=4, load=(S_LIMIT_MVA - 2.5) / 4)         # spare 2.5 MVA -> only 2 sections of 1 MVA fit
    p = plan_transfer(feeder(), alt, fault_section=1, allow_curtailment=False)
    assert len(p.restored) == 2 and p.restored == [6, 7]
    assert p.transferred_mva <= spare_capacity_mva(alt) + 1e-9


def test_voltage_limit_blocks_transfer_even_if_current_ok():
    alt = Feeder([Section(0.5, 10, r_ohm=12.0, x_ohm=15.0) for _ in range(4)])   # very weak feeder
    p = plan_transfer(feeder(), alt, fault_section=1, allow_curtailment=False)
    assert p.restored == []        # current would be within the rating, the voltage is not
    assert spare_capacity_mva(alt) > 6 * 1.0


def test_curtailment_restores_critical_when_full_block_does_not_fit():
    f = Feeder([Section(2.0, 100, 0.25) for _ in range(8)])
    alt = feeder(n=4, load=(S_LIMIT_MVA - 3.0) / 4)          # spare 3 MVA; block of 3 sections = 6 MVA
    no = plan_transfer(f, alt, fault_section=4, allow_curtailment=False)
    yes = plan_transfer(f, alt, fault_section=4, allow_curtailment=True)
    assert yes.net_restored >= no.net_restored
    assert yes.consumers_out <= yes.consumers_out_baseline


def test_curtailed_consumers_count_as_interrupted():
    f = Feeder([Section(2.0, 100, 0.25) for _ in range(8)])
    alt = feeder(n=4, load=(S_LIMIT_MVA - 1.6) / 4)
    p = plan_transfer(f, alt, fault_section=5, allow_curtailment=True)
    if p.curtailed:
        # faulty section 100 + curtailed non-critical consumers of the block (75 per section)
        assert p.consumers_out == 100 + 75 * len(p.restored)


def test_guarantee_never_worse_than_tripping_whole_feeder_randomised():
    rnd = random.Random(7)
    for _ in range(400):
        n = rnd.randint(3, 10)
        f = Feeder([Section(rnd.uniform(0.2, 2.0), rnd.randint(10, 400), rnd.choice([0, 0.1, 0.5]),
                            rnd.uniform(0.1, 1.0), rnd.uniform(0.1, 1.2)) for _ in range(n)])
        alt = Feeder([Section(rnd.uniform(0.1, 2.5), 1, 0, rnd.uniform(0.1, 1.0), rnd.uniform(0.1, 1.2))
                      for _ in range(rnd.randint(2, 6))])
        for fs in range(n):
            for curt in (False, True):
                p = plan_transfer(f, alt, fs, allow_curtailment=curt)
                assert p.consumers_out <= p.consumers_out_baseline
                assert p.consumers_out >= f.sections[fs].consumers      # the faulty section is always out
                assert p.transferred_mva <= max(0.0, spare_capacity_mva(alt)) + 1e-9
                if p.restored:     # the band applies to the state after a transfer
                    assert V_BAND[0] - 1e-9 <= p.end_voltage_pu <= V_BAND[1] + 1e-9


def test_voltage_decreases_with_added_load():
    alt = feeder(n=4, load=0.5)
    v0 = alt_end_voltage_pu(alt, [])
    v1 = alt_end_voltage_pu(alt, [Section(2.0, 0)])
    assert v1 < v0 <= 1.0


def test_light_neighbour_takes_the_last_zone_heavy_neighbour_takes_none():
    from grid_sim.section_transfer import restorable_zones
    assert restorable_zones(2, 0.7, 0.2) == (3,)
    assert restorable_zones(2, 1.15, 0.6) == ()


def test_heavier_neighbour_never_restores_more():
    from grid_sim.section_transfer import restorable_zones
    for zt in (0, 1, 2):
        for sc in (0.65, 0.95, 1.25):
            n = [len(restorable_zones(zt, sc, a)) for a in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)]
            assert n == sorted(n, reverse=True)


def test_compensation_rule_three_hours_then_fifty_per_hour():
    from grid_sim.ai_controller import compensation_sar
    assert list(compensation_sar([60, 180, 181, 239, 240, 300])) == [0, 0, 50, 50, 100, 150]
