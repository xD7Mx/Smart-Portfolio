# اتّجاهُ الشركات من أحجام عقودها (`H258`)

مجلّدُ العمل ‎`/tmp/saqr_lab` ولا يُحفظ منه شيءٌ في المستودع. الترتيب:

1. `occ_get.py` — حجمُ الكول والبوت لكلّ شركةٍ كلَّ يوم، للعملاء والمؤسّسات وصنّاع السوق. المصدر: The Options Clearing Corporation، نقطتُها المنشورة للدفعات `marketdata.theocc.com/volume-query`، سنتان فقط، وثلاثُ ثوانٍ بين الطلبين، ويتوقّف عند الرفض.
2. `px.py` ثمّ `opt_all.py` — سعرُ السهم وعقودُه بعرضها وطلبها من `post-no-preference/options` على DoltHub (‏https://www.dolthub.com/repositories/post-no-preference/options · CC BY-SA 4.0).
3. `flow_test.py` — أيتحرّك السهمُ في جهة أحجامه؟ · `oneday.py` — أهو غيرُ الارتداد المعتاد، وهل يربحه عقدٌ يُباع غداً؟
4. `flow_opt.py` — العقدُ بهدف ‎+40٪ في كلّ حالة · `flow_all.py` — مُختارٌ يرى كلَّ ما نملك معاً. وكلُّ عقدٍ اختير يُحسب، ولو غاب سعرُه لاحقاً (`opt_eval.py`).
