"""Priority-based load management for a distribution feeder (simulation only).

Two situations where load, not a fault, forces an interruption:
  1. overload      - feeder current above its thermal rating. Baseline: the protection trips the whole
                     feeder (every customer interrupted). Load management: curtail only as much
                     low-priority load as brings the current back to the rating, so the feeder stays in
                     service for everyone else.
  2. generation    - loss of generation drives frequency down and under-frequency load shedding (UFLS,
     shortfall       grid_sim.frequency) sheds a fraction of load. Baseline: that fraction is shed from
                     all customers alike (uniform shedding). Load management: the same amount of load is
                     shed from the lowest-priority customers first, and critical customers are shed last.

The amount of load shed does not change, so the frequency response does not change either; what changes is
WHICH customers lose supply, and therefore how many customers are interrupted (SAIFI) and for how long.
Limit: the saving exists only while low-priority load lasts (industrial + commercial, 40% of the load in the
class table). Shedding deeper than that interrupts MORE customers than uniform shedding (a residential customer
carries less load than an industrial one), although it still protects critical customers until the very end.

ASSUMED (scenario inputs, not measurements): the split of a feeder's load and customers into priority
classes (CLASSES), and the share of events where the control actually works (lm_avail in
ai_controller.ASSUMPTIONS). No Saudi feeder-level load-class data was available to us.
"""
import numpy as np
from . import frequency

# (name, share of feeder load, share of feeder customers); listed in the order they are curtailed.
# ASSUMED. Few large customers carry a large share of the load, so curtailing them first interrupts few customers.
CLASSES = [
    ("industrial / large interruptible", 0.15, 0.03),
    ("commercial",                       0.25, 0.12),
    ("residential",                      0.52, 0.84),
    ("critical (hospital, water, telecom)", 0.08, 0.01),
]
assert abs(sum(c[1] for c in CLASSES) - 1) < 1e-9 and abs(sum(c[2] for c in CLASSES) - 1) < 1e-9


def customers_curtailed(load_frac, classes=None):
    """Share of customers interrupted when `load_frac` of the feeder load is curtailed in priority order."""
    classes = classes or CLASSES
    left, cust = float(np.clip(load_frac, 0.0, 1.0)), 0.0
    for _, load, cu in classes:
        take = min(left, load)
        cust += cu * take / load
        left -= take
        if left <= 1e-12:
            break
    return cust


def critical_curtailed(load_frac, classes=None):
    """Share of the critical class's load that is curtailed (0 until every other class is gone)."""
    classes = classes or CLASSES
    others = sum(c[1] for c in classes[:-1])
    return float(np.clip((load_frac - others) / classes[-1][1], 0.0, 1.0))


def overload_curtail(loading_pu, classes=None):
    """Share of customers interrupted when an overload of `loading_pu` (current / rating) is removed by
    curtailing low-priority load, instead of tripping the feeder (which interrupts 100%)."""
    need = 1.0 - 1.0 / max(float(loading_pu), 1.0)
    return customers_curtailed(need, classes)


_SHED_CACHE = {}


def _shed_table():
    if "t" not in _SHED_CACHE:
        loss = np.linspace(0.05, 0.25, 21)
        shed = np.array([frequency.simulate(float(g), t_end=30.0, dt=0.01)["shed_pu"] for g in loss])
        _SHED_CACHE["t"] = (loss, shed)
    return _SHED_CACHE["t"]


def ufls_shed(loss_pu):
    """Load shed (fraction of feeder load) by the assumed UFLS stages after a loss of `loss_pu` generation.
    An event counted as a generation shortfall always sheds at least the first stage."""
    loss, shed = _shed_table()
    s = float(np.interp(loss_pu, loss, shed))
    return max(s, frequency.UFLS_STAGES[0][1])


def ufls_customer_ratio(loss_pu, classes=None):
    """Customers interrupted with priority shedding divided by customers interrupted with uniform shedding,
    for the same amount of load shed. Below 1 means fewer customers lose supply."""
    s = ufls_shed(loss_pu)
    return customers_curtailed(s, classes) / s
