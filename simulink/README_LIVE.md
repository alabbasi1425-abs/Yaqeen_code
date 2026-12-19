# Live link: Simulink (plant) <-> Python panel + AI (controller)

Status: the Python side is tested (scada/tests_scada.py, stand-in plant). The MATLAB side (yq_build_live.m,
yq_live.m) was written without access to MATLAB and has NOT been run. Expect to fix a few block/parameter names;
yq_build_live prints every failed add_block/set_param/connection at the end. Send that list.

Setup
1. python simulink/export_live_params.py        (only if grid_sim changed; CSVs are included)
2. python -m scada.server                       -> http://127.0.0.1:5050, tick "live link to Simulink"
3. MATLAB, in this folder:  yq_build_live('Jazan')   (once)   then   yq_live
   (Needs Simulink + Simscape Electrical / Specialized Power Systems.)
4. In the panel inject a fault or operate a breaker. The panel commands the state, MATLAB simulates it and
   returns head current, bus voltage and zone-end voltages; protection and the AI act on those numbers.

Test the protocol without MATLAB:  python -m scada.live_plant_stub   (stand-in plant, same HTTP calls)

How it works
- Python owns the clock, the relay timing (IDMT) and the AI. Simulink supplies the electrical solution of each
  commanded state (breakers CB1-CB3, S1-S3, TIE, fault location and resistance, load scale): a phasor run of 0.8 s
  from steady state. It is quasi-static: no transient between states.
- While a fault is energized from the main source, panel time stands still until Simulink has reported that state.
  If MATLAB does not answer within 20 s the panel falls back to the internal Python model and says so in the log.
- Units: two reference runs calibrate voltage (open circuit = source EMF) and current (healthy feeder = S / (sqrt(3) V)).
  yq_live prints the factors; they should be explainable by rms/peak and sqrt(3).
- The AI is trained on the Python circuit and now diagnoses from Simulink's numbers. The fault resistance is not a
  feature, so a mismatch between the two circuits shows up as lower zone accuracy rather than being hidden.

Differences between the two plants (be explicit about these in the report)
- Upstream 380/132 kV chain is collapsed to a Thevenin source at the 13.8 kV bus; the 0.38 kV load is lumped on section 8.
- Simulink loads are constant impedance (RLC), Python loads are constant power: they differ under deep sag.
- Frequency events (generation loss) still come from grid_sim/frequency.py; the YAQEEN_Grid model has the swing-equation version.
- Open-circuit parts of the network may trigger "floating subsystem" warnings in Simscape; the breakers' snubbers normally avoid errors.


## Status (verified on MATLAB R2024b)
- The plant builds and runs; the 8 reference states match the Python circuit (head current -7% to +14%).
- The live loop ran end to end: panel -> Simulink -> measurements -> relay, AI diagnosis, isolation, tie closing.
- Zone sweep: `yq_zone_sweep('Jazan')` in MATLAB, then `python simulink/zone_sweep_score.py Jazan` -> ZONE_SWEEP.md.

## Zone sweep result (Jazan, 40 faults)
Python circuit 75% exact / 90% within one zone. Simulink raw 30% / 62%. Simulink with bus voltage divided by the 1.04 pu source
(scada/engine.py does this for measurements from an external plant) 65% / 92%. See ZONE_SWEEP.md.
