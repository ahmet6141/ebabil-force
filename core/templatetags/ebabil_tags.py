from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe
import re

register = template.Library()

# ── Teknik Terimler Sozlugu ──────────────────────────────────────────
# Her terim icin: baslik (Turkce kisa aciklama) ve detay (uzun aciklama)
GLOSSARY = {
    # ── Kisaltmalar ──
    "VLM": {
        "title": "Girdap Kafes Yontemi",
        "detail": "Vortex Lattice Method — Kanat yuzeyini kucuk panellere bolerek her paneldeki girdap dagilimini hesaplayan aerodinamik cozucu. Hizli ve hafif oldugundan optimizasyonda yuzlerce tasarimi saniyeler icinde degerlendirir.",
    },
    "NSGA-II": {
        "title": "Baskin-Olmayan Siralamali Genetik Algoritma II",
        "detail": "Non-dominated Sorting Genetic Algorithm II — 2-3 amacli optimizasyon problemlerinde en yaygin kullanilan evrimsel algoritma. Kalabalik mesafesi (crowding distance) ile Pareto cephesinde cesitliligi korur.",
    },
    "NSGA-III": {
        "title": "Referans Yonlu Genetik Algoritma III",
        "detail": "Non-dominated Sorting Genetic Algorithm III — NSGA-II'nin cok-amacli (4+ amac) problemler icin genisletilmis hali. Referans noktalari kullanarak cesitliligi yonlendirir.",
    },
    "UCAV": {
        "title": "Insansiz Muharebe Hava Araci",
        "detail": "Unmanned Combat Aerial Vehicle — Pilot tasimadam hava muharebesi yapabilen otonom veya uzaktan kumandali askeri hava araci.",
    },
    "L/D": {
        "title": "Kaldirma/Suruklenme Orani",
        "detail": "Lift-to-Drag Ratio — Bir ucagin aerodinamik verimliliginin temel olcusu. Yuksek L/D, daha az yakit tuketimiyle daha uzun menzil anlamina gelir. Tipik degerler: planor ~40, yolcu ucagi ~18, savas ucagi ~8-12.",
    },
    "RCS": {
        "title": "Radar Kesit Alani",
        "detail": "Radar Cross Section — Bir nesnenin radar dalgalarini ne kadar yansittiginin olcusu (m\u00b2 veya dBsm). Dusuk RCS = daha dusuk gorunurluk (stealth). F-22 RCS'i ~ -40 dBsm (bir bocek buyuklugunde).",
    },
    "dBsm": {
        "title": "Desibel Metrekare",
        "detail": "Decibel Square Meters — RCS'nin logaritmik olcek birimidir. 0 dBsm = 1 m\u00b2, -10 dBsm = 0.1 m\u00b2, -20 dBsm = 0.01 m\u00b2, -40 dBsm = 0.0001 m\u00b2 (bir bocek).",
    },
    "AESA": {
        "title": "Aktif Elektronik Taramali Dizi Radar",
        "detail": "Active Electronically Scanned Array — Binlerce kucuk vericiden olusan modern radar sistemi. Mekanik hareketli parca icermez, isini elektronik olarak yonlendirir. Coklu hedef takibi yapabilir.",
    },
    "Mach": {
        "title": "Ses Hizi Orani",
        "detail": "Bir cismin hizinin ses hizina orani. Mach 1 = ses hizi (~1235 km/sa deniz seviyesinde). Mach 2 = ses hizinin 2 kati (~2470 km/sa). Supersonik = Mach 1 ustu.",
    },
    "MTOW": {
        "title": "Azami Kalkis Agirligi",
        "detail": "Maximum Take-Off Weight — Bir ucagin guvenle kalkis yapabilecegi en yuksek toplam agirlik. Yakit, silah, ekipman dahil tum yukleri icerir.",
    },
    "LOC": {
        "title": "Kod Satir Sayisi",
        "detail": "Lines of Code — Bir yazilim projesinin boyutunu olcmek icin kullanilan metrik. Bu projede ~74,500 satir Python kodu bulunur.",
    },
    "PBS": {
        "title": "Urun Kirilim Yapisi",
        "detail": "Product Breakdown Structure — Bir muhendislik projesini hiyerarsik alt bilesenlerine ayiran yapi. Her module benzersiz bir PBS kodu atanir (ornek: PBS-2000 = Aerodinamik).",
    },
    "CAD": {
        "title": "Bilgisayar Destekli Tasarim",
        "detail": "Computer-Aided Design — 3 boyutlu dijital modelleme yazilimi. Bu projede CadQuery + OpenCASCADE ile UCAV'in STEP formatinda 3D modeli uretilir.",
    },
    "STEP": {
        "title": "Urun Verisi Degisim Standardi",
        "detail": "Standard for the Exchange of Product Data — Uluslararasi 3D CAD dosya formati (ISO 10303). Farkli CAD yazilimlari arasinda model paylasimini saglar.",
    },
    "GPU": {
        "title": "Grafik Isleme Birimi",
        "detail": "Graphics Processing Unit — Paralel hesaplama icin optimize edilmis islemci. Derin ogrenme ve buyuk olcekli bilimsel hesaplamalar icin kullanilir. CUDA ile programlanir.",
    },
    "CUDA": {
        "title": "NVIDIA Paralel Hesaplama Platformu",
        "detail": "Compute Unified Device Architecture — NVIDIA GPU'larda genel amacli paralel hesaplama yapmayi saglayan platform. PyTorch, TensorFlow gibi kutuphaneler CUDA ile GPU hizlandirmasi kullanir.",
    },
    "VRAM": {
        "title": "Video Bellek",
        "detail": "Video Random Access Memory — GPU'nun kendi bellegi. Buyuk modeller ve veri setleri icin yeterli VRAM gerekir. RTX 6000 Pro: 48 GB VRAM.",
    },
    "ETA": {
        "title": "Tahmini Varis Suresi",
        "detail": "Estimated Time of Arrival — Bir islemin tamamlanmasina kalan tahmini sure.",
    },
    "FEM": {
        "title": "Sonlu Elemanlar Yontemi",
        "detail": "Finite Element Method — Karmasik muhendislik problemlerini kucuk elemanlara bolerek sayisal olarak cozen yontem. Yapisal analiz, isi transferi, akim simulasyonu icin kullanilir.",
    },
    "ISA": {
        "title": "Uluslararasi Standart Atmosfer",
        "detail": "International Standard Atmosphere — Yukseklige bagli sicaklik, basinc ve yogunluk degerlerini tanimlayan referans atmosfer modeli. Deniz seviyesi: 288.15 K, 101325 Pa.",
    },
    "CG": {
        "title": "Agirlik Merkezi",
        "detail": "Center of Gravity — Bir cismin tum kutlesinin yogunlastigi varsayilan nokta. Ucak tasariminda CG konumu stabilite ve kontrol icin kritiktir.",
    },
    "HV": {
        "title": "Hiperhaciim Gostergesi",
        "detail": "Hypervolume Indicator — Pareto cephesinin kalitesini olcen metrik. Daha buyuk HV, daha iyi yayilmis ve daha iyi performansli Pareto cephesi anlamina gelir.",
    },

    # ── Teknik Terimler ──
    "Pareto": {
        "title": "Pareto Optimallik",
        "detail": "Bir cozumun baska hicbir cozum tarafindan tum amaclarda ayni anda domine edilememesi durumu. Pareto cephesi (front), tum Pareto-optimal cozumlerin olusturdugu egredir. Bu projede kutle vs. L/D arasindaki en iyi dengeler Pareto cephesini olusturur.",
    },
    "Pipeline": {
        "title": "Islem Hatti",
        "detail": "Verilerin sirayla birden fazla islem asamasindan gecirildigi mimari desen. Bu projede: DesignVector → Geometri → VLM → Agirlik → Fitness → NSGA → CAD seklinde calisir.",
    },
    "Fitness": {
        "title": "Uygunluk Degerlendirmesi",
        "detail": "Evrimsel algoritmada bir bireyin (tasarimin) ne kadar iyi oldugunu olcen fonksiyon. Bu projede 2 amac (kutle, L/D) ve 89 kisiti birlikte degerlendirir.",
    },
    "Populasyon": {
        "title": "Birey Toplulugu",
        "detail": "Evrimsel algoritmada her nesilde degerlendirilen tasarim adaylarinin kumesi. Ornegin populasyon=100 demek her nesilde 100 farkli UCAV tasariminin degerlendirilmesi demektir.",
    },
    "Nesil": {
        "title": "Evrimsel Iterasyon",
        "detail": "Generation — Evrimsel algoritmada bir tur secilim, caprazlama ve mutasyon dongusunun tamamlanmasi. 500 nesil = populasyonun 500 kez evrilmesi.",
    },
    "Seed": {
        "title": "Rastgele Tohum Degeri",
        "detail": "Random Seed — Rastgele sayi uretecinin baslangic degeri. Ayni seed ile ayni sonuclar elde edilir (tekrarlanabilirlik). Varsayilan: 42.",
    },
    "Crossover": {
        "title": "Caprazlama (Genetik Operator)",
        "detail": "Iki ebeveyn tasarimin ozelliklerini birlestirerek yeni bireyler (cocuklar) olusturan genetik operator. SBX (Simulated Binary Crossover) yontemi kullanilir.",
    },
    "Mutation": {
        "title": "Mutasyon (Genetik Operator)",
        "detail": "Bir bireyin tasarim degiskenlerinden birini rastgele degistirerek yeni varyasyonlar kesfeden genetik operator. Polinom mutasyonu kullanilir, varsayilan oran: 1/124 = %0.8 degisken basina.",
    },
    "Convergence": {
        "title": "Yakinlasma / Yakinsama",
        "detail": "Optimizasyon algoritmasinin en iyi cozume dogru ilerlemesi. Yakinsama grafigi, nesil sayisi arttikca amac fonksiyonlarinin nasil iyilestigini gosterir.",
    },
    "Constraint": {
        "title": "Kisit / Sinir Kosulu",
        "detail": "Optimizasyon probleminde tasarimin saglamasi gereken fiziksel veya performans siniri. Ornek: kanat acikligi >= 2m, yapisal gerilme <= malzeme dayanimi. Bu projede 89 kisit vardir (g01-g90).",
    },
    "Supercruise": {
        "title": "Art Yakici Olmadan Supersonik Ucus",
        "detail": "Afterburner (art yakici) kullanmadan ses ustunde surekli ucabilme yetenegi. F-22: Mach 1.82, Bu UCAV hedef: Mach 1.5-1.8. Yakit verimliligi icin kritiktir.",
    },
    "Stealth": {
        "title": "Dusuk Gozlemlenebilirlik Teknolojisi",
        "detail": "Bir hava aracinin radar, kizilotesi ve diger algilayicilara karsi gorunurlugunu azaltan tasarim ozellikleri. RCS azaltma, RAM kaplama, sekil optimizasyonu icerir.",
    },
    "Flat Plate": {
        "title": "Duz Levha Analojisi",
        "detail": "En basit viskoz suruklenme hesaplama yontemi. Kanat yuzeyini duz bir levha gibi ele alir ve turbulanli surtunme katsayisini Karman-Schoenherr formuluyle hesaplar. Hizli ama en az dogru yontemdir.",
    },
    "Strip Theory": {
        "title": "Serit Teorisi",
        "detail": "Kanat boyunca her kesitte (serit) yerel aerodinamik kosullari (Cl, Re, Mach) hesaplayip 2D polarlari entegre eden yontem. NeuralFoil ile XFOIL kalitesinde sonuc verir. En dogru ama en yavas yontemdir.",
    },
    "NeuralFoil": {
        "title": "Sinir Agi Tabanli Kanat Profil Analizi",
        "detail": "Fizik-bilgili sinir agi ile 2D kanat profili aerodinamik polarlarini ~5ms'de hesaplayan kutuphane. XFOIL'un 10-30 saniyesine karsi milisaniye mertebesinde sonuc verir.",
    },
    "WebSocket": {
        "title": "Cift Yonlu Gercek Zamanli Baglanti",
        "detail": "Sunucu ile tarayici arasinda surekli acik kalan iki yonlu iletisim kanali. HTTP'den farkli olarak sunucu istemciye anlık veri gonderebilir. Optimizasyon ilerlemesi icin kullanilir.",
    },
    "Celery": {
        "title": "Dagitik Gorev Kuyrugu",
        "detail": "Python icin asenkron gorev kuyrugu sistemi. Uzun suren islemleri (optimizasyon gibi) arka planda calistirarak web sunucusunun kilitlenmesini onler.",
    },
    "Redis": {
        "title": "Bellek-Ici Veri Deposu",
        "detail": "Hizli, bellek-ici anahtar-deger veritabani. Celery'nin mesaj brokeri ve sonuc deposu olarak kullanilir. Saniyede milyonlarca islem yapabilir.",
    },
    "Pydantic": {
        "title": "Veri Dogrulama Kutuphanesi",
        "detail": "Python icin tip guvenli veri dogrulama ve ayar yonetimi kutuphanesi. DesignVector, AeroResult gibi veri modellerinin tipi ve araligi otomatik dogrulanir.",
    },
    "pymoo": {
        "title": "Cok Amacli Optimizasyon Kutuphanesi",
        "detail": "Python icin cok amacli evrimsel optimizasyon framework'u. NSGA-II, NSGA-III, MOEAD gibi algoritmalari icerir. Bu projenin optimizasyon cekirdegini olusturur.",
    },
    "DesignVector": {
        "title": "Tasarim Vektoru",
        "detail": "124 tasarim degiskenini (kanat acikligi, govde uzunlugu, profil parametreleri vb.) tek bir vektorde toplayan veri yapisi. Optimizasyonda her birey bir DesignVector'dur.",
    },
    "GeometryBuilder": {
        "title": "3D Geometri Olusturucu",
        "detail": "DesignVector'daki parametreleri (aciklik, veter, ok acisi vb.) kullanarak ucagin 3 boyutlu geometrisini olusturan modul. VLM cozucu icin panel agi uretir.",
    },
    "WeightEstimator": {
        "title": "Agirlik Tahmin Modulu",
        "detail": "Ucagin yapisal bilesenlerinin (kanat, govde, kuyruk, inis takimi vb.) agirliklarini ampirik ve yari-analitik yontemlerle tahmin eden modul.",
    },
    "FitnessEvaluator": {
        "title": "Uygunluk Degerlendirici",
        "detail": "Bir tasarimin 2 amac fonksiyonunu (kutle minimizasyonu, L/D maksimizasyonu) ve 89 kisiti hesaplayarak evrimsel algoritmaya geri bildiren modul.",
    },
    "SBX": {
        "title": "Simulasyonlu Ikili Caprazlama",
        "detail": "Simulated Binary Crossover — Gercek degerli degiskenler icin caprazlama operatoru. eta parametresi yerel/global arama dengesini kontrol eder (yuksek eta = daha yerel).",
    },
    "PO": {
        "title": "Fiziksel Optik Yontemi",
        "detail": "Physical Optics — Yuksek frekansli elektromanyetik dalga yansimalarini hesaplayarak RCS (radar kesit alani) tahmini yapan yontem. Stealth analizi icin kullanilir.",
    },
    "RAM": {
        "title": "Radar Sogurucu Malzeme",
        "detail": "Radar Absorbing Material — Radar dalgalarini emerek yansimalari azaltan ozel malzeme. Stealth ucaklarda govde kaplamasinda kullanilir. RCS'yi onemli olcude dusurur.",
    },
    "Tsai-Wu": {
        "title": "Kompozit Hasar Kriteri",
        "detail": "Fiber takviyeli kompozit malzemelerin cok eksenli gerilme altinda kirilip kirilmayacagini degerlendiren kriter. Kanat ve govde yapisal analizinde kullanilir.",
    },
}


@register.filter(name="source_ref")
def source_ref(value):
    """Convert a source reference like 'src/optimizer/fitness.py:L280' into
    styled HTML with the ``source-ref`` CSS class.

    If the path contains a ``:L<number>`` suffix, it is rendered separately
    inside a ``<span class="line-num">`` element.  Otherwise the full path
    is rendered as-is.

    Usage::

        {{ "src/optimizer/fitness.py:L280"|source_ref }}
    """
    value = str(value).strip()
    match = re.match(r'^(.+?):(L\d+)$', value)
    if match:
        filepath = match.group(1)
        lineref = match.group(2)
        return mark_safe(
            f'<span class="source-ref">'
            f'<i data-lucide="file-code" style="width:12px;height:12px;flex-shrink:0;"></i>'
            f'{filepath}'
            f'<span class="line-num">:{lineref}</span>'
            f'</span>'
        )
    return mark_safe(
        f'<span class="source-ref">'
        f'<i data-lucide="file-code" style="width:12px;height:12px;flex-shrink:0;"></i>'
        f'{value}'
        f'</span>'
    )


@register.simple_tag
def term(key, display=None):
    """Render a glossary term with a hover tooltip.

    Usage::

        {% term "VLM" %}
        {% term "NSGA-II" "NSGA-II Algoritmasi" %}
    """
    entry = GLOSSARY.get(key)
    if not entry:
        return mark_safe(f'<span>{escape(display or key)}</span>')

    label = escape(display or key)
    title = escape(entry["title"])
    detail = escape(entry["detail"])
    return mark_safe(
        f'<span class="glossary-term" tabindex="0">'
        f'{label}'
        f'<span class="glossary-tooltip">'
        f'<span class="glossary-tooltip-title">{title}</span>'
        f'<span class="glossary-tooltip-detail">{detail}</span>'
        f'</span>'
        f'</span>'
    )
