INSERT INTO street_work (
    id, title_en, title_tr, street, district, kind, notice_en, notice_tr,
    starts_at, ends_at, route
)
SELECT id, title_en, title_tr, street, district, kind, notice_en, notice_tr,
       starts_at::timestamptz, ends_at::timestamptz, ST_GeomFromText(wkt, 4326)
FROM (VALUES
    ('kemeralti', 'Kemeraltı resurfacing', 'Kemeraltı asfalt yenilemesi', 'Kemeraltı Cd.', 'beyoglu', 'closure',
     'The carriageway is closed between Karaköy Square and the Tophane approach. Pedestrian access remains open.',
     'Karaköy Meydanı ile Tophane girişi arasında taşıt yolu kapalı. Yaya erişimi açık.',
     '2026-12-14 07:00+03', '2026-12-18 21:00+03',
     'LINESTRING(28.97576 41.02282,28.97690 41.02337,28.97841 41.02411,28.97911 41.02467)'),
    ('tophane', 'Tophane tram repairs', 'Tophane tramvay onarımı', 'Necatibey Cd.', 'beyoglu', 'lane',
     'One lane is reserved for track inspection crews. Use the signed pedestrian crossings.',
     'Bir şerit ray denetim ekiplerine ayrıldı. İşaretli yaya geçitlerini kullanın.',
     '2026-12-16 09:00+03', '2026-12-19 18:00+03',
     'LINESTRING(28.97852 41.02403,28.97905 41.02429,28.98030 41.02482,28.98167 41.02560)'),
    ('eminonu', 'Eminönü utility renewal', 'Eminönü altyapı yenilemesi', 'Ragıp Gümüşpala Cd.', 'fatih', 'utility',
     'Utility chambers are being renewed along the waterfront. Local access is maintained through signed diversions.',
     'Sahil boyunca altyapı bacaları yenileniyor. Yönlendirme levhalarıyla yerel erişim sürüyor.',
     '2026-12-14 08:00+03', '2026-12-17 20:00+03',
     'LINESTRING(28.96788 41.01896,28.96973 41.01844,28.97166 41.01793,28.97325 41.01767)'),
    ('sirkeci', 'Sirkeci junction works', 'Sirkeci kavşak çalışması', 'Ankara Cd.', 'fatih', 'closure',
     'A short junction closure lets crews replace the road surface and repaint pedestrian crossings.',
     'Kısa süreli kavşak kapanışında yol yüzeyi ve yaya geçidi çizgileri yenileniyor.',
     '2026-12-17 10:00+03', '2026-12-20 22:00+03',
     'LINESTRING(28.97322 41.01770,28.97405 41.01751,28.97553 41.01682,28.97602 41.01577)'),
    ('dolmabahce', 'Dolmabahçe curb repairs', 'Dolmabahçe bordür onarımı', 'Dolmabahçe Cd.', 'besiktas', 'lane',
     'The curbside lane is narrowed beside the palace frontage. Allow extra time for local buses.',
     'Saray önündeki en sağ şerit daraltıldı. Yerel otobüs yolculukları için ek süre ayırın.',
     '2026-12-15 07:30+03', '2026-12-18 18:00+03',
     'LINESTRING(28.99308 41.03706,28.99387 41.03804,28.99493 41.03900,28.99606 41.03985)'),
    ('istiklal', 'İstiklal duct inspection', 'İstiklal kanal denetimi', 'İstiklal Cd.', 'beyoglu', 'utility',
     'Inspection chambers will be opened in short sections. Signed walking routes remain available.',
     'Denetim bacaları kısa etaplarla açılacak. İşaretli yaya güzergâhları açık kalacak.',
     '2026-12-18 06:00+03', '2026-12-20 14:00+03',
     'LINESTRING(28.97695 41.03231,28.97828 41.03344,28.98007 41.03477,28.98144 41.03532)'),
    ('galata', 'Galata bridge inspection', 'Galata Köprüsü denetimi', 'Galata Köprüsü', 'fatih', 'lane',
     'Bridge maintenance takes place outside the initial viewing window.',
     'Köprü bakımı ilk görüntüleme aralığının dışında yapılıyor.',
     '2026-12-22 09:00+03', '2026-12-23 15:00+03',
     'LINESTRING(28.97417 41.01873,28.97445 41.01979,28.97478 41.02119)')
) AS demo(id, title_en, title_tr, street, district, kind, notice_en, notice_tr, starts_at, ends_at, wkt)
ON CONFLICT (id) DO NOTHING;
