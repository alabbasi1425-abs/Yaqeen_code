# YAQEEN — Predictive Fault Risk Detection System
### Energy Hackathon — Track 1: Smart Control

Working project folder for the team. This gets everyone running the
**actual live demo** on their own machine in about 5 minutes.

## Folder structure
```
Yaqeen_code/
├── app.py                 # run this for the live web demo (fault-risk dashboard)
├── src/                   # fault model, isolation/switching, IEEE 738, dispatch, reports
├── templates/             # dashboard page
├── grid_sim/              # Python simulation of the 13 regions: SAIFI/SAIDI, AI controller, load management
├── simulink/              # MATLAB/Simulink feeder model and comparison scripts
├── scada/                 # SCADA-style control dashboard (run_scada.sh / run_scada.bat)
├── experiments/           # additional experiments with their RESULTS files
├── tests/                 # automated tests (see RUN_ALL_TESTS.sh / .bat)
├── notebooks/             # step-by-step demo notebook
├── data/                  # runtime data files
├── requirements.txt
└── README.md, README_AR.md, RUN_GUIDE_AR.md, START_HERE.txt
```

## Setup (each team member does this once)

### 1. Install Python (skip if you already have it)
Check first:
```
python3 --version
```
Need 3.9 or newer. If you don't have Python:
- **Windows:** download from https://python.org/downloads — during install, CHECK the box "Add Python to PATH"
- **Mac:** `brew install python3` (or download from python.org)

### 2. Get the project files
If we're using GitHub (recommended for the team):
```
git clone https://github.com/alabbasi1425-abs/Yaqeen_code.git
cd Yaqeen_code
```
If someone just sent you the folder as a zip, unzip it and `cd` into it.

### 3. Create a virtual environment (keeps things clean)
```
python3 -m venv venv
```
Activate it:
- Mac/Linux: `source venv/bin/activate`
- Windows: `venv\Scripts\activate`

### 4. Install the required packages
```
pip install -r requirements.txt
```

### 5. Run the live demo (this is the one to show at the hackathon)
```
python app.py
```
Wait a few seconds for "Training YAQEEN model branches..." to finish, then open:
```
http://127.0.0.1:5000
```
Pick a region, click **"Simulate live reading"**. Every click:
1. Generates one random plausible sensor reading
2. Runs it through the **actual trained model** for that region (Isolation
   Forest if it's a low-automation region, Gradient Boosting otherwise)
3. If the model flags it as risky, runs the **isolation algorithm** on a
   real feeder graph and draws the **live circuit diagram** showing exactly
   which switches it recommends opening, and how many consumers are saved
   versus no automation
4. Escalates to a **fire-response dispatch** instead of a routine
   maintenance crew when high fault probability coincides with elevated
   temperature (possible conductor overheating/arcing) — see
   `src/dispatch.py` for the exact rule
5. Reports **real measured computation latency** (milliseconds) next to an
   illustrative manual-detection baseline, so you can show the speed
   difference honestly instead of claiming a made-up number

Three buttons, three different purposes:
- **"Simulate live reading"** — random synthetic reading (the normal demo path)
- **"⚠ Test extreme scenario"** — deliberately extreme inputs, clearly
  labeled as a demo/test, for reliably showing the HIGH risk tier and fire
  dispatch without waiting on random luck
- **"🌐 Use real live weather"** — fetches the ACTUAL current temperature
  and wind for that region from the free Open-Meteo API (no key needed),
  and combines it with synthetic load/voltage readings (those aren't
  available from any public API). If the network call fails for any
  reason, it falls back to synthetic weather automatically and tells you
  so on screen — it will never crash the demo over a bad wifi connection.
  **This live call has not been run end-to-end against the real service
  during development (it needs internet access) — test it on your own
  network before relying on it live.**

Nothing here is hardcoded — refresh and click again for different (but
always model-computed) results. This is the thing to project on screen
during the presentation.

### 6. Or run the notebook (better for explaining the math / training)
```
jupyter notebook notebooks/YAQEEN_PoC_Demo.ipynb
```
This opens in your browser. Run cells top to bottom with Shift+Enter.

## Email notifications & PDF reports (team distribution list)
The 5 team emails are hardcoded as recipients in `src/notify.py`
(`TEAM_EMAILS`) — every notification goes to all 5 automatically, no
per-run setup needed for the recipient list.

Two emails get sent automatically once you configure a SENDING account:
1. **On detection** (the moment a dispatch is created): a quick email —
   region, status, ticket ID, risk probability, the reading.
2. **On resolution** (ticket reaches "Repaired" via the "Advance status"
   button): a full professional PDF incident report attached — reading
   values against the real SAGC voltage/frequency standards, model
   prediction, dispatch reason, isolation outcome, AI explanation, and
   the complete status timeline. You can also just download this PDF
   from the dashboard (📄 link next to a closed ticket) without email
   being configured at all.

**To enable the emails**, set these environment variables before
running `python app.py` (these are the credentials of your own
sending account; they are read from the environment and never stored in
the repository):
```
export YAQEEN_SMTP_HOST="smtp.gmail.com"
export YAQEEN_SMTP_PORT="587"
export YAQEEN_SMTP_USER="your_sending_gmail@gmail.com"
export YAQEEN_SMTP_PASSWORD="16-character Gmail App Password"
```
On Windows (cmd): `set YAQEEN_SMTP_HOST=smtp.gmail.com` etc., each on
its own line, before `python app.py` in the same terminal session.

**Gmail App Password, step by step:** Google Account → Security →
2-Step Verification (must be ON) → App Passwords → generate one for
"Mail" → use that 16-character code as `YAQEEN_SMTP_PASSWORD`, not your
real Gmail password (Gmail blocks plain-password SMTP login).

If these aren't set, both notification points do nothing and say so in
the dashboard (`not_configured`) — they never crash the request. The
ticket lifecycle, PDF generation and graceful failure are covered by the
automated tests; the actual email delivery was not tested end-to-end, so
test a real send yourself once configured.

## New in this version: map, trends, calculator, tests, feedback
- **Clickable regional map**: schematic (not survey-accurate) layout of
  all 13 regions, colored by SAIDI severity and updated live with each
  region's most recent simulated risk tier. Click a region to select it.
- **3-year SAIDI trend chart**: real 2022-2024 SERA data per region vs.
  the national average — see `src/history.py`. The dataset covers
  2022-2024 only.
- **Interactive economic calculator**: move the sliders to test your own
  incident-count/consumer-impact/reduction assumptions against the same
  formula as proposal Section 7 — no page reload needed.
- **Unit tests** (`tests/test_yaqeen.py`, stdlib `unittest`, no extra
  install): run with `python tests/test_yaqeen.py`. Covers the model,
  the isolation algorithm (isolation must never increase affected
  consumers), diagnosis rules, and dispatch escalation logic.
- **Human-in-the-loop feedback**: "Mark as false alarm" / "Confirm real
  fault" buttons under each ticket log a real, persisted operator label
  (`src/feedback.py`) and an honestly-computed false-alarm rate — not a
  claimed one.

## Real physics: IEEE 738 conductor temperature (new)
Fire-team escalation used to trigger on a flat "ambient air ≥ 45°C"
rule. It now runs the actual **IEEE Std 738** steady-state heat-balance
equation (`src/ieee738.py`) — the same standard cited by Moutis &
Sriram (2022) for real-time overhead-line fire-risk monitoring — to
estimate the conductor's own temperature from load current (derived
from `load_ratio` and a real published conductor spec, 336.4 kcmil ACSR
"Merlin", the larger of the two conductors in Saudi Energy specification 10-SDMS-01), wind speed, and ambient temperature, then checks that
against the conductor's real 75°C/90°C normal/emergency ratings.

**A genuine finding from building this properly:** high wind actually
*cools* a conductor (forced convection) rather than adding fire risk —
so a hot, overloaded, but windy line is not what real overheating looks
like; a hot, overloaded, *still-air* line is. The demo's "Test extreme
scenario" button was corrected to reflect this (low wind, not high
wind) once the real physics replaced the old flat threshold — this
is documented in `model.py`'s docstring as a deliberate fix, not
hidden. Calibration was cross-checked against the conductor's own
published rated ampacities (478, 594 and 219 A at 75 °C, 32 °C ambient, 0.6 m/s) (`tests/test_yaqeen.py::TestIEEE738`).

## Ops Copilot (new) — real LLM incident summarizer
`src/copilot.py` calls the real Anthropic API to summarize one incident
(reading, model score, diagnosis, isolation, dispatch) in plain
language for an engineer during a live incident. Needs your own
`ANTHROPIC_API_KEY` in `src/local_config.py` (same optional, gracefully-
degrading pattern as the email feature — reports "not_configured" if
unset, never crashes). Honesty note: the request/response handling
is tested with mocked HTTP calls (`tests/test_yaqeen.py::TestOpsCopilot`), not a live call —
the request format is correct per Anthropic's documented API, but "real
API integration, unit-tested" is the accurate claim here, not "tested
against a live response."

## OT/ICS security note (per external review)
The Remote Tie-Switch Command above is a plain HTTP call — fine for
this local demo, but NOT how a real utility would command field
switchgear. A production version would need to run over an actual OT
protocol with real security: IEC 60870-5-104 (typically with TLS per
IEC 62351) or DNP3 with Secure Authentication (IEEE 1815-2012), plus
device-level authentication, command authorization/interlocking, and
a properly segmented OT network (IEC 62443 zones/conduits). This demo
does not implement any of that — it is a UX/workflow concept for what
a supervisory operator would trigger, stated plainly rather than
implied to be production-ready. The same logic applies to `src/weather.py`
calling a public internet API (Open-Meteo): fine for this demo, but a
production deployment adjacent to real OT/SCADA infrastructure would
need a local weather proxy on the utility's own private network, not
a direct public-internet call from anything OT-adjacent.

## Production roadmap (new) — synthetic data to real SCADA
A phased path from this proof-of-concept to a real deployment,
included here rather than assumed:
1. **Data validation** — replace synthetic training data with a
   retrospective run against Saudi Energy's real historical SCADA/outage
   records, if and when access is granted; re-validate every metric in
   this README against real fault rates, not just re-calibrate SAIDI.
2. **Read-only pilot** — connect to a real SCADA historian in
   read-only mode (no control actions) for one feeder or substation,
   to validate the model's alerts against real operator judgment
   before any automation is trusted.
3. **OT-secured control path** — only after (1) and (2), implement the
   real protocol/security stack above for the remote tie-switch
   feature, with a human supervisor still required to authorize any
   live switching action.
4. **Phased regional rollout** — starting with a single low-automation
   region (where the reliability gap is largest), not a national
   rollout, so real-world performance can be validated against a
   smaller, more observable pilot first.
This is explicitly a proposed roadmap for future work, not a claim
that any of these phases has been executed.

## Remote tie-switch command (new) — real DA/FLISR distinction
Added a genuine distinction the isolation calculation always implied
but never made explicit or interactive: the DE-ENERGIZED (faulted)
zone needs a physical crew (the ticket workflow above), but the
BACKFED zone only needs a REMOTE SWITCHING COMMAND — no manual
intervention — if the tie switch is remote-controllable, exactly what
real distribution automation (FLISR) does. `src/remote_switching.py`
exposes this as an explicit, testable action with a REAL measured
execution latency (not a fabricated number), separate from the
physical dispatch ticket. In the dashboard, whenever a fault's
isolation zone doesn't reach the end of the feeder (a real
adjacent-feeder backfeed exists to restore), a "⚡ Execute Remote
Tie-Switch Close" button appears next to the circuit diagram.

## Corrections to external review feedback (points verified against the actual code)
Two review points, checked carefully against the live code rather than
accepted at face value:
- **"24.5% vs 20% automation inconsistency"**: not actually the same
  metric. 24.5% (Ministry of Energy, 2023) is the real national
  distribution-automation rate, cited consistently everywhere in this
  project. The "20%" the reviewer likely saw is a SEPARATE, unrelated
  figure in the original research proposal — a planning assumption for
  projected compensation-cost reduction (an economic modeling choice),
  not an automation percentage. The proposal wording was still updated
  to state this explicitly, since two similar-looking percentages
  appearing close together in one paragraph was a fair readability
  complaint even though the numbers themselves were never in conflict.
- **"IEEE 738 ignores solar radiation"**: not accurate — `solar_heat_gain_w_per_m()`
  (the qs term) has been part of the heat-balance equation in
  `src/ieee738.py` since it was first written, and is used in every
  temperature solve. Verified again while responding to this review; no
  change was needed here, and the record is corrected rather than
  "fixing" something that wasn't broken.

## Fixes applied from external review (real bugs/gaps, now fixed)
- **UFLS staging** (`src/grid_standards.py::ufls_action`): SAGC's
  exceptional frequency band (57.0-62.5 Hz) didn't previously trigger
  any emergency action. Added real NERC/ERCOT-pattern staged
  under-frequency load shedding (59.3 Hz/5%, 58.9 Hz/15%, 58.5 Hz/25%
  — a cited, real industry staging pattern, not SAGC's own unpublished
  table) and wired it into `diagnosis.py` as the top-priority check,
  independent of local load (a real UFLS event can occur with normal
  local load if the imbalance is system-wide). A genuine boundary bug
  was caught and fixed during testing: the first version picked the
  wrong, less-severe stage exactly AT a threshold value; see
  `tests/test_yaqeen.py::TestUFLS`.
- **Conductors** (`src/ieee738.py::CONDUCTOR_TYPES`): Merlin (336.4 MCM, 472 A)
  and Quail (2/0, 251 A), the two conductors in Saudi Energy specification 10-SDMS-01
  (13.8 and 33 kV overhead conductors, ACSR/AW). That specification gives no
  ampacity values (it requires a rating at 90 C conductor and 45 C ambient), so
  data come from the Prysmian TransPowr ACSR catalogue (galvanised steel core,
  rated at 75 C / 32 C); the AW core difference is not modelled. The model
  reproduces 472.4 A and 249.8 A at 75 C (within 0.5%). Every region uses Merlin.
  The older Raven/Hawk/Linnet assignment is kept only in
  `simulink/legacy_raven.py` to compare with the first MATLAB run. Still (no real per-feeder conductor inventory exists for this
  proof-of-concept) — just a more realistic one than one size for the
  whole country.

## Documented as future work, not implemented (real limitations, stated honestly)
- **GIS/geographic + historical weather fusion for low-automation
  regions**: a live weather feed is already integrated (`src/weather.py`),
  but genuine GIS terrain/vegetation-risk layers and multi-year historical
  weather correlation are not — this would be a real, valuable extension
  to the Isolation Forest branch, cited as a concrete direction (see
  Li & Deka, 2021, on incorporating structural/topological information
  for exactly this kind of sparse-observation region).
- **Ring-main/mesh FDIR via graph theory**: the isolation algorithm
  assumes a radial feeder with at most one backfeed tie switch, not a
  general mesh/multi-source network. Full graph-theory-based FDIR
  supporting arbitrary ring/mesh topologies with multiple sources is a
  substantial architecture change beyond this proof-of-concept's scope,
  and is stated as a known limitation rather than silently assumed away
  (see "Known Limitations" below and Section 6.6's feeder-topology note).
- **Local weather proxy for OT isolation**: `src/weather.py` calls a
  public internet API (Open-Meteo), which is fine for this demo but
  would be a real security concern for a system adjacent to actual OT/
  SCADA infrastructure. A production deployment would need a local
  weather proxy reachable only over the utility's own private network
  (e.g. a private APN or site-to-site link), not a direct call to a
  public internet API from anything OT-adjacent. Added to the
  Production Roadmap and OT/ICS Security Considerations section below.

## Topology-aware risk features (new) — a genuine technical contribution
Every part of this project up to this point used the same 5 electrical
readings (temp, wind, load, voltage, frequency) regardless of WHERE on
the feeder a reading came from — the model had no concept of network
position. Added two new features grounded in a real, standard
distribution-engineering fact: voltage drop grows with electrical
distance from the substation (V_drop proportional to I x Z x distance),
and segments further out have real-world exposure patterns (more
conductor length, more weather/vegetation exposure) that plausibly
raise fault likelihood. `distance_from_substation` and
`downstream_consumers` are now part of `model.py`'s feature set.

**Validated before integrating, not assumed**: `experiments/topology_ablation.py`
is a standalone, controlled ablation run BEFORE touching the real
model — it showed a measured ROC-AUC improvement (0.526 to 0.575) from
adding these two features alone on a benchmark specifically designed
so topology matters. After integrating into the real model, holdout
metrics improved substantially (Gradient Boosting precision 0.131 to
0.323; Isolation Forest precision 0.109 to 0.144) — reported honestly,
including the caveat that the exact MAGNITUDE of this improvement
depends on how strongly the synthetic data generator couples distance
to voltage and fault probability, a modeling choice, not a measured
real-world relationship. Backward-compatible: `predict()` falls back
to neutral defaults if a reading doesn't specify these two features,
so no existing caller breaks (`tests/test_yaqeen.py::TestTopologyAwareFeatures`).
In the live dashboard, the reading and the isolation plan now refer to
the SAME feeder segment (`app.py`), rather than two independently
random positions as before.

## Safe Restoration Engine (new) — the headline addition
Per review: YAQEEN previously reported a backfeed candidate ("these
consumers COULD be restored via the tie switch") without checking
whether doing so was actually SAFE. `src/restoration_engine.py` now
runs three real checks before recommending a restoration:
1. **Feeder capacity** — does the adjacent feeder have spare ampacity
   for the extra load?
2. **Thermal limit** — re-runs the real IEEE 738 model (same equation
   used elsewhere) at the new total current; rejects if it would push
   the conductor past its normal rating.
3. **Voltage drop** — a simplified proportional proxy (not a full
   load-flow calculation, which would need real network impedance data
   this proof-of-concept doesn't have) checked against the same
   SAGC-derived tolerance band used throughout.

If any check fails, the engine doesn't just say "no" — it searches for
a smaller SAFE partial restoration (75%/50%/25%/10% of the backfeed
zone) and recommends that instead, re-verifying the partial itself
actually passes all three checks (tested explicitly:
`tests/test_yaqeen.py::TestSafeRestorationEngine`). The dashboard's
"Execute Remote Tie-Switch Close" button is now gated on this
assessment — it does not appear at all for an unsafe full restoration;
a partial-restoration button appears instead when one is safe.

Explicit modeling assumptions (see `restoration_engine.ASSUMPTIONS`,
no real per-feeder loading/topology data exists for this proof-of-
concept): adjacent feeder baseline loading (65% of rated capacity, a
representative N-1 contingency planning figure), and a simplified
voltage-drop-per-loading-fraction proxy (6% at full rated load).

## Fixes applied from a further round of external review (real bugs)
- **Wind speed unit bug (safety-relevant)**: Open-Meteo's live weather
  API returns wind speed in km/h by default, but the IEEE 738 thermal
  model (and every other consumer) expects m/s — the same units
  synthetic wind data always used. The raw km/h value was being passed
  straight through with NO conversion, meaning live-weather mode could
  have significantly UNDERESTIMATED real fire risk (a k m/h value
  treated as m/s looks far windier — and therefore far cooler — than
  the conductor really is). Fixed at the single point live data enters
  the system (`src/weather.py::fetch_live_weather`, divides by 3.6),
  so every downstream module's "wind is always in m/s" assumption is
  now actually true regardless of source. This exact bug was hiding in
  a limitation the project had already disclosed: this module's live
  path was "reviewed but never run end-to-end" (no live network call was made
  during development) — precisely the kind of gap a unit-mismatch bug
  slips through. Locked in with a mocked-API unit test.
- **Isolation Forest wasn't genuinely unsupervised**: `contamination`
  was previously set to the TRUE training label rate
  (`float(ya_tr.mean())`) — reading labels directly into a core
  hyperparameter of a model described as "unsupervised." Fixed to a
  disclosed, fixed domain assumption (0.05) instead, so `.fit()` never
  sees `y` at all. The alert THRESHOLD is still chosen using held-out
  labels afterward (`_best_f1_threshold`) — now explicitly described as
  a separate "semi-supervised deployment calibration" step, not blurred
  into the same "fully unsupervised" claim as the model's training.
- **"Calibrated probability" overclaim**: Gradient Boosting's
  `predict_proba()` is a genuine probability estimate, but calling it
  "calibrated" implies post-hoc calibration (Platt scaling / isotonic
  regression against measured reliability) this project doesn't
  perform. Relabeled "Estimated fault probability" everywhere
  (`model.py`'s `score_label`); the `is_calibrated_probability` field
  was also renamed to `is_probability_estimate` for the same reason.
- **SAGC voltage limits applied outside their stated scope**: SAGC
  Section 2.4.3 explicitly covers TRANSMISSION voltage levels
  (110-380 kV) — this project's own code comment already said so, but
  the limits were still applied to a DISTRIBUTION-level model without
  flagging the mismatch. No public Saudi-specific distribution-voltage-
  tolerance standard was found for this research; `grid_standards.py`
  now discloses explicitly that the same percentage bands are applied
  as a cross-level approximation (consistent with general international
  LV distribution practice, e.g. IEC 60038's tolerance conventions),
  not because SAGC itself regulates distribution voltage at this figure.
- **Frequency/UFLS made structurally system-level**: frequency isn't a
  property of one feeder. `grid_standards.py` now documents this
  explicitly as the shared source both feeder-level (voltage) and
  system-level (frequency/UFLS) checks read from, rather than
  conflating a system-wide signal into one "this feeder is at fault"
  narrative — consistent with `diagnosis.py`'s UFLS check already
  firing independent of local load.
- **Single hardcoded conductor for all regions**: see "Real physics:
  IEEE 738" section above — now three real, per-region conductor specs.

## Documented as future work, not implemented in this round
- **Data-Quality/Observability Score instead of region-name automation
  tiers**: a real improvement — routing each feeder to Isolation Forest
  vs. Gradient Boosting based on a computed observability score (e.g.
  derived from its own switch_nodes count, already varies by feeder)
  rather than a hardcoded per-region name lookup (`LOW_AUTOMATION_REGIONS`)
  would be more principled and generalize better. Not implemented this
  round — it touches the core branch-routing logic that all of this
  project's headline metrics (AUC 0.63 vs 0.70, etc.) are measured
  against, and changing it requires re-running and re-validating every
  metric in this README, not just adding a function.
- **Proper Train/Validation/Test split for threshold selection**: alert
  thresholds are currently chosen on the same held-out set used to
  report final precision/recall (`_best_f1_threshold(ya_te, scores_a)`
  and the Gradient Boosting equivalent) — a genuine methodological
  weakness the review correctly identified (the reported metrics are
  optimistic to an unmeasured degree). Fixing this properly means a
  three-way split (train the model / validate to pick the threshold /
  test to report final, honest metrics) and re-running every reported
  number in this project with the corrected protocol — a real
  validation-methodology fix, not a quick patch, and not completed in
  this round so as not to publish partially-redone metrics.
- **GIS/historical-weather fusion, ring-main/mesh FDIR, local weather
  proxy**: unchanged from the previous round's assessment — see the
  Production Roadmap and Known Limitations sections.

## Genuine time-series prediction (new) — addressing a real critique
An external review correctly pointed out that the main model
(`src/model.py`) classifies a single CURRENT reading — that's Anomaly
Detection / Risk Assessment, not Fault *Prediction* in the strict
sense, even though the project used that word. Rather than just
rewording the claim, `src/temporal_model.py` builds the thing that was
actually asked for: a model trained on lagged history (t-1, t-2, t-3)
that forecasts the probability of a fault within the next 30 minutes.

**This was validated honestly before being adopted, not assumed:**
- A synthetic benchmark specifically designed with an "elevated but
  stable, no fault coming" trap scenario (readings that sit at an
  elevated level without escalating) — the case a magnitude-only model
  can't always resolve.
- On that benchmark, a trend feature (`freq_trend`, i.e. the frequency's
  own rate of change) ranked as the **2nd most important feature**
  (26.6% importance) to the trained model — real evidence the model
  uses temporal information, not just labeling the same thing
  differently.
- ROC-AUC: 0.93 (tuned to a ~10s training budget) vs. ~0.94 for a
  200-estimator version tested during development — an explicit,
  measured time/accuracy tradeoff, documented in the module.

**Important distinction:** this does NOT replace the instantaneous
classifier, which still drives real-time dispatch decisions on the
latest reading (that's still the right tool for "is this reading bad
right now"). The temporal model is a separate, genuinely time-series
capability for early-warning forecasting — see the "30-min fault
forecast" panel in the dashboard, distinct from the older "Fault
detection lead time" panel (which just re-runs the instantaneous
classifier repeatedly and was always honestly labeled as such).

## Real electrical standards, incident tracking, and org structure (new)
- **Real grid standards**: voltage (±5% normal / ±10% exceptional) and
  frequency (60Hz nominal, 59.9–60.1Hz normal) are the actual Saudi
  Arabian Grid Code (SAGC 2021, Sections 2.4.2/2.4.3) limits — see
  `src/grid_standards.py`. The model was retrained on these real ranges.
- **Incident history**: every alert is logged to `data/incident_log.json`
  and survives restarts. Ask "has this happened before" via the Regional
  Manager role view, or the National rollup via Executive view.
- **Ticket workflow**: every dispatch creates a real ticket that
  progresses Request received → Dispatch initiated → En route → Arrived
  on site → Repaired. Advancing a stage is a manual "Advance status"
  button (this demo has no real field crews to report back automatically)
  — see `src/workflow.py`.
- **Email notification** (optional, off by default): set
  `YAQEEN_NOTIFY_EMAIL`, `YAQEEN_SMTP_HOST`, `YAQEEN_SMTP_PORT`,
  `YAQEEN_SMTP_USER`, `YAQEEN_SMTP_PASSWORD` as environment variables
  before running `python app.py`, and a real email gets sent on every
  dispatch. See `src/notify.py` docstring for exact setup — **the
  actual email delivery was not tested end-to-end; test it yourself.**
- **Organizational view**: the Executive role view shows Saudi Energy's real,
  publicly verified leadership (Chairman, CEO) and business segments
  (Generation, Transmission/National Grid SA, Distribution, Customer
  Service) — not a fabricated chart. See `src/org_chart.py` for exactly
  what's real vs. illustrative design on top of it.
- **What's still NOT real, honestly**: there is no way to show "actual
  consumers connected to power right now" — that number only exists
  inside Saudi Energy's real SCADA/GIS systems, which this project has no access
  to. The consumer-impact numbers shown (e.g. "1,415 consumers kept in
  service") come from the synthetic feeder simulation in `src/feeder.py`,
  not a live utility feed. Say this plainly if asked.

## Security (demo-appropriate, not production-grade)
Implemented in `src/security.py`, applied to every route in `app.py`:
- **Rate limiting**: max 60 requests/minute per IP, in-memory. Tested —
  request 61 within a minute gets HTTP 429.
- **Security headers**: `X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`, `Content-Security-Policy` on every response.
- **Input validation**: malformed/missing JSON, unknown regions, and
  invalid modes all return a clean 400 instead of crashing the server.
- **Optional access code** (off by default, so the demo works out of the
  box): set an environment variable before running, e.g.
  ```
  # Mac/Linux
  YAQEEN_ACCESS_CODE=yourcode python app.py
  # Windows (cmd)
  set YAQEEN_ACCESS_CODE=yourcode && python app.py
  ```
  Then the browser needs `http://127.0.0.1:5000/?code=yourcode`, and any
  direct API call needs an `X-Access-Code: yourcode` header.

**What this is NOT**: real HTTPS (needs a signed certificate — not
meaningful on localhost, and adds setup risk right before a demo), and
not real per-user authentication (the access code is one shared secret,
not individual accounts). Both are legitimate Phase 2+ items — see
proposal Section 8 — once this moves toward an actual pilot deployment
with real SCADA integration, not a hackathon demo on one laptop.

## Team roles (fill in / adjust)
- **Data:** cleans and prepares any real datasets, drops them in `data/`
- **Model:** works in `src/model.py`, improves features/model performance
- **Interface:** works on `templates/index.html`, makes the live demo look sharper
- **Economics/Feasibility:** owns the proposal's economic and roadmap sections
- **Lead:** coordinates, owns the overall story and final presentation

## What this system is — and isn't — honestly
- ✅ Real: the model trains on every startup and makes real predictions; the
  isolation algorithm runs a real (if simplified) graph computation.
- ❌ Not real: the underlying training data is synthetic (calibrated to real
  2024 SAIDI figures, see proposal Section 4.4) — there's no live SCADA feed
  or real utility telemetry behind this. Say this plainly if asked; it's the
  correct, defensible answer, not a weakness to hide.

## If something breaks
- "command not found: python3" → Python isn't installed or isn't on PATH — reinstall and check the PATH box (Windows)
- "No module named flask" / "No module named sklearn" → you forgot to activate the venv, or forgot step 4
- "Address already in use" on port 5000 → another instance of app.py is still running; close it or change `port=5000` in app.py
- Notebook won't open → make sure `jupyter` installed correctly (`pip show jupyter`)


## Setting your email password once (no retyping every session)
Instead of `export`ing the SMTP variables every time you open a
terminal, copy `src/local_config.py.example` to `src/local_config.py`
and fill in your real values there:
```
cp src/local_config.py.example src/local_config.py
```
Then edit `src/local_config.py` with your real Gmail address and App
Password. `app.py` picks it up automatically on the next run — no
`export` needed.

**`local_config.py` is for your machine only.** Never send it to
teammates, never upload it anywhere shared, and if this project ever
goes into git, add `local_config.py` to `.gitignore` first. Only
`local_config.py.example` (with placeholder values) is meant to be
shared — that's why the two are separate files.


Load management (priority curtailment on overload / under-frequency shedding):
  python -m grid_sim.run_load_management   (results: grid_sim/LOAD_MANAGEMENT_RESULTS.md)
  Off by default (lm_avail=0.0 in grid_sim/ai_controller.py); class table and availability are assumptions.
