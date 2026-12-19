# YAQEEN grid_sim — نموذج النظام الكامل لـ13 منطقة

سلسلة لكل منطقة: **توليد ← نقل 380 kV ← محطة الجملة 380/132 ← نقل فرعي 132 ← محطة التوزيع 132/13.8 ← مغذٍّ ابتدائي 13.8 kV ← محوّل ثانوي 13.8/0.38 ← المستهلك**، مع نموذج تردد للنظام (swing + governor + UFLS) وحماية (تيار زائد IEC) وإعادة قفل، ونموذج انقطاعات معايَر على SAIFI وCAIDI الرسميين من SERA.

## ما هو رسمي وما هو افتراض
| رسمي | افتراض (موسوم ASSUMED في الكود) |
|---|---|
| SAIDI و SAIFI لكل منطقة (SERA 2022–2024)، CAIDI = SAIDI/SAIFI | كل البارامترات الكهربائية (مقاومات، أطوال، أحجام محولات) |
| حدود التردد والجهد من كود الشبكة السعودي SAGC (مايو 2026): 60 Hz، نطاق 59.9–60.1، جدول 1 (حتى 57.0 Hz)، جهد ±5% عادي و±10% لنصف ساعة (110–380 kV) | نسبة الأتمتة لكل منطقة (SERA تنشر الرقم الوطني فقط) |
| معيار IEEE 1366 للمؤشرات، IEEE 738 للتحميل الحراري، IEC 60255 للمرحّل | توزيع الأسباب، أزمنة الاستعادة النسبية، نسبة الأعطال العابرة، حساسيات الخطر |
| | إعدادات UFLS (الكود يقول إنها في اتفاقية الربط، فلا نملكها) |

## التشغيل (بايثون: كله مُختبَر)
```
python -m unittest grid_sim.tests.test_grid_sim     # 19 اختبارًا
python -m grid_sim.run_all                          # يكتب grid_sim/RESULTS.md (حوالي 20 ثانية)
python -m grid_sim.export_for_matlab                # يكتب ملفات CSV لـ MATLAB
```

## التشغيل (MATLAB/Simulink: غير مُجرَّب)
لم أستطع تشغيل MATLAB أثناء الكتابة. لذلك: `yq_preflight` ثم `yq_build_model('Riyadh')` أولًا، وأي خطأ يطبعه السكربت بنصه (لا ينهار). أرسل لي القائمة المطبوعة ونصلحها معًا.
```
yq_preflight
yq_build_model('Riyadh')       % منطقة واحدة أولًا
sim('YAQEEN_Grid')             % اختبار تشغيل
yq_build_model()               % ثم الـ13 منطقة
T = yq_run_scenarios(20, 1);   % سيناريوهات عشوائية -> yq_scenarios.csv
```
قارن نتائج Simulink بـ `yq_expected_values.csv` (من البايثون): الجهد قبل العطل ±3%، نسبة تيار العطل ±15%، هبوط جهد محطة التوزيع ±0.05 pu. فروقات أكبر تعني خطأ في المعاملات أو التوصيل، وهذا بالضبط ما نحلله معًا.

## حدود يجب كتابتها في التقرير
- كل النتائج محاكاة، وليست أداءً ميدانيًا.
- العطل في بايثون ثلاثي الأطوار متوازن؛ الأعطال غير المتوازنة في Simulink فقط.
- مدة الاستعادة بعد قفل المرحّل **ليست فيزياء**: تُسحب من توزيع معايَر على CAIDI لكل منطقة.
- تردد واحد للنظام كله (لا تردد لكل منطقة)، ونموذج التردد في Simulink غير مربوط بأحمال المناطق في هذه النسخة.
- المعايرة على SERA تعيد إنتاج المؤشرات بالتصميم، فهي تتحقق من الكود لا من الافتراضات.

## AI controller (ai_controller.py, run_ai.py)
Closed loop on the circuit model: the circuit gives head current, bus voltage and frequency for each event;
gradient-boosted classifiers say what happened and in which feeder zone, and whether a fault will clear by itself;
the controller recloses, isolates and restores, transfers load or dispatches the crew; SAIDI/SAIFI are recomputed
under IEEE 1366 counting. Run: `python -m grid_sim.run_ai` (about 2 minutes) -> AI_RESULTS.md/.csv/.png.
Accuracy is measured on held-out simulated events; every action probability is an assumption listed in
`ai_controller.ASSUMPTIONS`. Not field performance. The Simulink model is NOT wired to the controller.

## Jazan reinforcement (run_jazan.py)
`python -m grid_sim.run_jazan` writes JAZAN_RESULTS.md/.csv and JAZAN_SAIFI.png. Levers on top of the AI controller:
fault passage indicators (p_fpi), self-resetting LV breakers (lv_auto), second source (a_alt), ties (a_tie),
automatic restoration after load shedding (gen_restore). All are scenario inputs. The controller no longer uses
fault resistance as a feature (a relay cannot measure it), so zone accuracy is about 68% in Jazan without indicators.
