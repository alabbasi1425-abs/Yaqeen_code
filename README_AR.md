# يقين: المشروع كامل (بايثون + الذكاء الاصطناعي + لوحة التحكم + Simulink)

## ما الذي يعمل مع ماذا
- `python -m scada.server` يشغّل لوحة التحكم على http://127.0.0.1:5050 وفيها الحماية والمتحكّم الذكي. وتشتغل لكل المناطق الـ 13 (اختر المنطقة من اللوحة).
- ربط Simulink الحي: في اللوحة فعّل "live link to Simulink". وفي MATLAB (داخل مجلد simulink): `yq_live`.
  عند تغيير المنطقة في اللوحة يعيد MATLAB بناء الدائرة تلقائيًا للمنطقة الجديدة.
- ملفات MATLAB للربط الحي لم تُشغَّل من كاتبها (لا يوجد MATLAB عنده). أخطاء أسماء البلوكات تُطبع في آخر `yq_build_live`.

## الترتيب المقترح
1. أولًا Simulink وحده: `yq_run_13` (انظر simulink/README_RUN13.txt) لتسجيل قياسات المناطق الـ 13. ثم من جذر المشروع: `python simulink/score_13.py`.
2. بعدها الربط الحي: (أ) `pip install -r requirements.txt` (ب) `python -m scada.server` (ج) في MATLAB: `yq_build_live('Jazan')` ثم `yq_live` (د) في اللوحة فعّل live link وحقن عطلًا.
3. اختبار البروتوكول بلا MATLAB: `python -m scada.live_plant_stub`.

## الاختبارات
`python -m unittest discover -s tests` (55 اختبارًا) و`python -m scada.tests_scada`.
