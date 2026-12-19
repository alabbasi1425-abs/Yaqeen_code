# YAQEEN – لوحة التحكم

تشغيل:
    pip install -r requirements.txt
    python -m scada.server          # ثم افتح http://127.0.0.1:5050
    (Windows: run_scada.bat  |  Linux/Mac: ./run_scada.sh)

الدائرة: مصدر رئيسي ← CB1 ← محول ← CB2 ← باص ← CB3 ← مغذي بأربع مناطق (A–D) يفصلها S1,S2,S3، ومغذي احتياطي عبر TIE.
التحكم: اضغط على أي قاطع/فاصل في الرسم لفتحه أو إغلاقه. من لوحة المشغّل: حقن عطل (عابر/دائم)، فقد المصدر، فقد توليد، حمل زائد، فريق صيانة، تطبيع.
الذكاء (AI): ثلاث أوضاع: off (يدوي) / advisory (يقترح وتوافق أنت) / auto (يشخّص ويفصل المنطقة ويعيد التغذية).
القيم: SAIFI/SAIDI/MAIFI تُحسب لحظياً، والتيار والجهد والتردد من حل الدائرة (grid_sim).
اختبارات: python -m unittest scada.tests_scada

ملاحظات: محاكاة محلية بدون مصادقة؛ أزمنة إجراءات الذكاء افتراضات في grid_sim/ai_controller.py (ASSUMPTIONS).
الواجهة القديمة: python app.py (المنفذ 5000).

ربط حي مع Simulink: انظر simulink/README_LIVE.md (خانة 'live link to Simulink' في اللوحة). الجانب البايثوني مختبر بمحطة بديلة (python -m scada.live_plant_stub)، وجانب MATLAB لم يُشغَّل.
