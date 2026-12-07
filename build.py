#!/usr/bin/env python3
"""
Static site builder for the ZKG redesign.

  python3 build.py              -> dist/  (clean URLs: /kontakty/)
  python3 build.py --explicit   -> dist/  (links end with index.html — for file:// or artifact preview)

Each page in src/pages/*.html starts with a JSON front-matter comment:
  <!--meta {"slug": "kontakty/", "title": "...", "description": "...", ...} -->

Inside page sources:
  @/path/   -> link to a page of this site (rewritten relative to the current page)
  @asset/   -> link into /assets/
  https://zkg.ua/<path>  -> rewritten to an internal link when that page exists in the redesign
"""
import json
import re
import shutil
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src" / "pages"
DIST = ROOT / "dist"
SITE = "https://zkg.ua"
EXPLICIT = "--explicit" in sys.argv
# --base=/zkg/ : URL path the site is served from (GitHub Pages project sites live
# under /<repo>/). Only the 404 page needs it: it is served for any missing path, so
# its links cannot be relative.
BASE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--base=")), "/")
BASE = "/" + BASE.strip("/") + "/" if BASE.strip("/") else "/"
# --preview : staging copy (e.g. GitHub Pages) — keep it out of search engines so it
# does not compete with zkg.ua.
PREVIEW = "--preview" in sys.argv

# Pages rebuilt in the redesign (original URL paths are preserved for SEO).
INTERNAL = {
    "": "Головна",
    "yurydychni-posluhy-praktyky/": "Юридичні послуги для бізнесу",
    "yurydychni-posluhy-praktyky-2/": "Адвокатське бюро «Яновський і партнери»",
    "posluhy-advokata/": "Послуги адвоката",
    "buhhalterski-posluhy/": "Бухгалтерська компанія «Збережені активи»",
    "prof-treninhy/": "Академія професійного бухгалтера",
    "pro-nas/": "Про холдинг",
    "kontakty/": "Контакти",
    "holovna/polozhennia-pro-obrobku-ta-zakhyst-personal-nykh-danykh/": "Положення про обробку та захист персональних даних",
}

# ---------------------------------------------------------------------------
# Navigation (structure taken from the original site menu)
# ---------------------------------------------------------------------------
Z = SITE + "/"
NAV = [
    {
        "key": "legal",
        "label": "Юридичні послуги",
        "title": "Адвокатське бюро «Яновський і партнери»",
        "intro": "Юридичні послуги для бізнесу: від реєстрації та договорів до перевірок, захисту інтелектуальної власності й представництва в суді.",
        "href": Z + "yurydychni-posluhy-praktyky-2/",
        "cta": ("Усі юридичні послуги", Z + "yurydychni-posluhy-praktyky/"),
        "groups": [
            ("Юридичні послуги для бізнесу", Z + "yurydychni-posluhy-praktyky/", [
                ("Юридичний аудит бізнесу", Z + "yurydychnyy-audyt-biznesu/"),
                ("Абонентський юридичний супровід бізнесу", Z + "abonentskyy-iurydychnyy-suprovid-biznesu/"),
            ]),
            ("Послуги адвоката", Z + "posluhy-advokata/", [
                ("Адвокат для бізнесу", Z + "advokat-dlia-biznesu/"),
                ("Адвокат з корпоративного права", Z + "advokat-z-korporatyvnoho-prava/"),
                ("Податковий адвокат", Z + "podatkovyy-advokat/"),
                ("Адвокат з авторського права", Z + "advokat-po-avtorskomu-pravu/"),
                ("Адвокат по захисту інтелектуальної власності", Z + "advokat-po-zakhystu-intelektualnoi-vlasnosti/"),
                ("IT адвокат", Z + "it-advokat/"),
                ("Адвокат з господарських справ, спорів", Z + "advokat-po-hospodarskym-spravam-sporam/"),
                ("Адвокат по інвестиційним проектам", Z + "advokat-po-investytsiynym-proektam/"),
                ("Адвокат з трудового права", Z + "advokat-z-trudovoho-prava/"),
            ]),
            ("Правовий захист інтелектуальної власності", Z + "yurydychni-posluhy-praktyky/pravovyi-zakhyst-intelektualnoi-vlasnosti/", [
                ("Реєстрація торгових марок", Z + "yurydychni-posluhy-praktyky/pravovyi-zakhyst-intelektualnoi-vlasnosti/variant-reiestratsiia-torhovoi-marky-v-ukraini-chy-za-kordonom/"),
                ("Розпорядження правами на торгову марку", Z + "yurydychni-posluhy-praktyky/pravovyi-zakhyst-intelektualnoi-vlasnosti/rozporiadzhannia-pravamy-na-torhovu-marku/"),
                ("Реєстрація авторських прав", Z + "reiestratsiia-avtors-kykh-prav/"),
                ("Договори про передачу прав інтелектуальної власності", Z + "yurydychni-posluhy-praktyky/rozrobka-dohovoriv-peredachu-prav-iv/"),
                ("Реєстрація промислових зразків, захист дизайну, форми, вигляду товарів, сайтів", Z + "yurydychni-posluhy-praktyky/rejestratsiya-promyslovyh-zrazkiv/"),
                ("Захист і юридичне оформлення комерційних таємниць", Z + "zakhyst-i-iurydychne-oformlennia-komertsiynykh-taiemnyts/"),
                ("Юридичні послуги для творчих і технологічних індустрій", Z + "yurydychni-posluhy-praktyky/yurydychni-posluhy-dlya-tvorchyh-tehnolohichnyh-industrij/"),
                ("Правовий захист від недобросовісної конкуренції", Z + "yurydychni-posluhy-praktyky/pravovyi-zahyst-vid-nedobrosovisnoi-konkurentsii/"),
            ]),
            ("Правовий захист електронної комерції", Z + "yurydychni-posluhy-praktyky/pravovyy-zakhyst-elektronnoi-komertsii/", [
                ("Розробка публічних оферт", Z + "rozrobka-publichnyh-ofert/"),
                ("Розробка публічного договору", Z + "rozrobka-publichnoho-dohovoru/"),
            ]),
            ("Правові моделі відносин з персоналом", Z + "yurydychni-posluhy-praktyky/pravovi-modeli-vidnosyn-z-personalom/", [
                ("Класична модель трудового найму за трудовими договорами", Z + "klasychna-model-trudovoho-najmu-za-trudovymy-dohovoramy/"),
                ("Модель співпраці за цивільно-правовим договором з ФО", Z + "model-spivpratsi-za-tsyvilno-pravovym-dohovorom-z-fo/"),
                ("Модель співпраці роботодавця за господарським договором ЦПХ із ФОПом", Z + "model-spivpratsi-za-hospodarskym-dohovorom-iz-fopom/"),
            ]),
            ("Перевірки – від зустрічі до оскарження", Z + "yurydychni-posluhy-praktyky/perevirky-vid-zustrichi-do-oskarzhennia/", [
                ("Податкові перевірки – підготовка, зустріч, оскарження", Z + "yurydychni-posluhy-praktyky/podatkovi-perevirky-pidhotovka-zustrich-oskarzhennia/"),
                ("Перевірки та інспекційні відвідування Держпраці", Z + "yurydychni-posluhy-praktyky/perevirky-ta-inspektsiyni-vidviduvannia-derzhpratsi/"),
                ("Карткові платежі і банківська таємниця", Z + "yaki-podatkovi-naslidky-perekazu-z-kartky-na-kartku-fizychnoji-osoby-chym-tse-zahrozhuje-fopam/"),
            ]),
            ("Реєстрація, структурування, ліквідація бізнесу", Z + "yurydychni-posluhy-praktyky/reiestratsiia-strukturuvannia-likvidatsiia-biznesu/", [
                ("Реєстрація підприємств", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/"),
                ("Реєстрація змін до статуту", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/rejestratsiya-zmin-do-statutu-zmina-dyrektora-zmina-zasnovnykiv-prodazh-korporatyvnyh-prav/"),
                ("Зміна засновників та керівника ТОВ", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/zmina-zasnovnykiv-ta-kerivnyka-tov-osoblyvosti-protsedur/"),
                ("Зміна місцезнаходження, перереєстрація юридичної адреси", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/962-2/"),
                ("Реорганізація підприємств", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/posluhy-z-reorhanizatsiji-pidpryjemstv-shlyahom-zlyttya-pryjednannya-peretvorennya-podilu-abo-stvorennya-pidpryjemstv-shlyahom-vydilu/"),
                ("Ліквідація підприємств", Z + "protsedura-likvidatsiji-pidpryjemstva/"),
                ("Реєстрація підприємців ФОП", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/rejestratsiya-pidpryjemtsiv/"),
                ("Припинення діяльності підприємців", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/posluhy-z-prypynennya-fizychnoyu-osoboyu-pidpryjemnytskoji-diyalnosti-vidteper-za-1-den/"),
                ("Надання юридичної адреси у Львові", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/posluhy-z-nadannya-yurydychnoji-adresy-u-lvovi-orhanizatsiji-i-zabezpechennya-mistsya-znahodzhennya-ta-obrobky-korespondentsiji-kompaniji/"),
                ("Ліцензія на алкоголь", Z + "litsenziia-na-alkohol-prodazh-i-vyrobnytstvo-alkohol-noi-produktsii/"),
            ]),
            ("Оформлення дозвільних і реєстраційних документів", Z + "oformlennia-dozvil-nykh-dokumentiv-litsenzii-reiestratsiia-rro-akredytatsiia-na-mytnytsi-toshcho/", [
                ("Ідентифікаційний код іноземця, нерезидента", Z + "yurydychni-posluhy-praktyky/korporatyvne-pravo/identyfikatsijnyj-kod-nomer-platnyka-podatkiv-dlya-inozemnoho-hromadyanyna/"),
                ("Акредитація на митниці", Z + "yurydychni-posluhy-dlya-vlasnoji-spravy-posluhy-korporatyvnyh-yuryskonsultiv/akredytatsiya-na-mytnytsi/"),
            ]),
        ],
    },
    {
        "key": "accounting",
        "label": "Бухгалтерія",
        "title": "Бухгалтерська компанія «Збережені активи»",
        "intro": "Повністю обліковані активи, бездоганні звіти, розумно сплачені податки. Бухгалтерський аутсорсинг для компаній, ФОП та бізнес-груп.",
        "href": Z + "buhhalterski-posluhy/",
        "cta": ("Про бухгалтерські послуги", Z + "buhhalterski-posluhy/"),
        "groups": [
            ("Бухгалтерський аутсорсинг – послуги бухгалтера для компаній", Z + "buhhalterski-posluhy/posluhy-buhhaltera-buhhalterskyj-autsorsynh/", [
                ("Бухгалтерія для ІТ-компаній", Z + "buhhalteriya-dlya-it-kompanij/"),
            ]),
            ("Бухгалтерське обслуговування бізнес-груп", Z + "buhhalterski-posluhy/bukhhalterske-obsluhovuvannia-biznes-grup/", []),
            ("Бухгалтерія приватного підприємця", Z + "buhhalterski-posluhy/buhhalteriya-pryvatnoho-pidpryjemtsya/", [
                ("Податкові звіти ФОП", Z + "buhhalterski-posluhy/podatkovi-zvity-fizychnoho-osoby-pidpryjemtsya/"),
            ]),
            ("Податковий експрес-аудит", Z + "podatkovyj-ekspres-audyt/", []),
            ("Облік персоналу й кадрове діловодство", Z + "oblik-personalu-j-kadrove-dilovodstvo/", []),
            ("Кадровий аудит підприємства", Z + "buhhalterski-posluhy/kadrovyy-audyt-pidpryiemstva/", []),
            ("Податкове планування – збереження активів для бізнесу", Z + "podatkoe-planuvannya-zberezhennya-aktyviv-dlya-biznesu/", []),
            ("Вигоди та переваги бухгалтерського аутсорсингу", Z + "buhhalterski-posluhy/vyhody-ta-perevahy-posluh-z-buhhalterskoho-autsorsynhu/", []),
        ],
    },
    {
        "key": "academy",
        "label": "Академія",
        "title": "Академія професійного бухгалтера",
        "intro": "Курси, тренінги та практикуми для бухгалтерів — від початківців до профі, за національними та міжнародними стандартами.",
        "href": Z + "prof-treninhy/",
        "cta": ("Усі курси Академії", Z + "prof-treninhy/"),
        "groups": [
            ("Практична бухгалтерія для початківців – від Чайника до Profi", Z + "prof-treninhy/treninhova-prohrama-buhhalteriya-dlya-pochatkivtsiv/", [
                ("Модуль 1. Первинні документи: створення, оформлення, облік", Z + "prof-treninhy/treninhova-prohrama-buhhalteriya-dlya-pochatkivtsiv/809-2/"),
                ("Модуль 2. Основи бухгалтерського обліку", Z + "prof-treninhy/treninhova-prohrama-buhhalteriya-dlya-pochatkivtsiv/osnovy-buhhalterskoho-obliku-modul-2/"),
                ("Модуль 3. На «ТИ» з БухОбліком", Z + "prof-treninhy/treninhova-prohrama-buhhalteriya-dlya-pochatkivtsiv/817-2/"),
                ("Модуль 4. Податки для чайників", Z + "prof-treninhy/treninhova-prohrama-buhhalteriya-dlya-pochatkivtsiv/podatky-dlya-chajnykiv-modul-4/"),
            ]),
            ("Бухгалтерія і податки для Profi", Z + "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/", [
                ("Національні стандарти бухобліку без «СЕКРЕТІВ»", Z + "prof-treninhy/treninhova-prohrama-buhhalteriya-dlya-pochatkivtsiv/natsionalni-standarty-buhobliku-bez-sekretiv/"),
                ("Практикум: PROFI з податку на прибуток", Z + "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/profi-zahalnyj-kurs/treninh-ekspert-z-podatku-na-prybut/"),
                ("Практикум: PROFI з податку на додану вартість", Z + "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/profi-zahalnyj-kurs/863-2/"),
                ("Тренінг: Адміністрування податків, податкові перевірки і оскарження", Z + "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/profi-zahalnyj-kurs/treninh-administruvannya-podatkiv-podatkovi-perevirky-i-oskarzhennya-podatkovyh-povidomlen-rishen/"),
            ]),
            ("Міжнародні стандарти обліку", None, [
                ("Курс «Бухгалтерія від початківця до Profi за міжнародними стандартами»", Z + "prof-treninhy/kurs-buhhalteriya-vid-pochatkivtsya-profi-za-mizhnarodnymy-standartamy/"),
                ("Практикум «Перехід на МСФЗ»", Z + "prof-treninhy/praktykum-perehid-na-msfz/"),
            ]),
            ("Тематичні практикуми з обліку, податків та права", None, [
                ("Облік та оподаткування ЗЕД, валютні операції", Z + "prof-treninhy/oblik-ta-opodatkuvannya-zed-diyalnosti/"),
                ("Тренінг: Готівкові операції, РРО та касова дисципліна", Z + "prof-treninhy/treninh-hotivkovi-operatsiji-pro-ta-kasova-dystsyplina/"),
                ("Спеціалізований практикум «Бухгалтерія послуг»", Z + "spetsializovanyj-praktykum-buhhalteriya-posluh/"),
                ("Практикум «Бухгалтерія ФОП»", Z + "prof-treninhy/praktykum-buhhalteriya-fop/"),
            ]),
            ("Інші програми", None, [
                ("Собівартість – теорія та реальність в обліку", Z + "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/sobivartist-teoriia-ta-real-nist-v-obliku/"),
                ("Бухгалтерська правда – онлайн", Z + "prof-treninhy/buhgalterska-pravda/"),
                ("Практикум «Від ФОПа до власника компанії»", Z + "praktykum-vid-fopa-vlasnyka-kompaniji-perehid-na-novyj-riven-biznesu/"),
                ("ПДВ для медичних закладів", Z + "prof-treninhy/pdv-dlia-medychnykh-zakladiv/"),
                ("Індивідуальні програми для корпоративного навчання", Z + "prof-treninhy/indyvidualni-prohramy-dlia-korporatyvnoho-navchannia/"),
            ]),
        ],
    },
    {
        "key": "blog",
        "label": "Блог і медіатека",
        "title": "Блог і медіатека",
        "intro": "Публікації, довідкові матеріали, дайджести новин та відео з правової, бухгалтерської й податкової тематики.",
        "href": Z + "blog/vsi-publikatsiji/",
        "cta": ("Всі публікації", Z + "blog/vsi-publikatsiji/"),
        "groups": [
            ("Публікації", None, [
                ("Правова тематика", Z + "blog/publikatsiji-pravova-tematyka/"),
                ("Бухгалтерська тематика", Z + "blog/publikatsiji-buhhalterska-tematyka/"),
                ("Податкова тематика", Z + "blog/publikatsiji-podatkova-tematyka/"),
            ]),
            ("Довідкові матеріали", None, [
                ("Правова тематика", Z + "blog/dovidkovi-materialy-pravova-tematyka/"),
                ("Бухгалтерська тематика", Z + "blog/dovidkovi-materialy-buhhalterska-tematyka/"),
                ("Податкова тематика", Z + "blog/dovidkovi-materialy-podatkova-tematyka/"),
            ]),
            ("Відео", None, [
                ("Правова тематика", Z + "blog/video-pravova-tematyka/"),
                ("Бухгалтерська тематика", Z + "blog/video-buhhalterska-tematyka/"),
                ("Податкова тематика", Z + "blog/video-podatkova-tematyka/"),
            ]),
            ("Новини", None, [
                ("Дайджести новин", Z + "blog/dajdzhesty-novyn/"),
                ("Календар подій", Z + "calendar/"),
            ]),
        ],
    },
]

TOP_LINKS = [
    ("Про нас", Z + "pro-nas/"),
    ("Відгуки", Z + "vidhuky-klijenty-partnery/vidhuky/"),
    ("Портфоліо", Z + "portfolio/"),
    ("Вакансії", Z + "holovna/vakansiji-i-kadrovyj-rezerv-zkh/"),
    ("Календар подій", Z + "calendar/"),
]

# ---------------------------------------------------------------------------
# Icons (inline sprite)
# ---------------------------------------------------------------------------
ICONS = {
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "arrow-ur": '<path d="M7 17 17 7M8 7h9v9"/>',
    "chev": '<path d="m6 9 6 6 6-6"/>',
    "phone": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="m3 7 9 6 9-6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h10"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "shield": '<path d="M12 3 4.5 6v5.5c0 4.6 3.2 8.4 7.5 9.5 4.3-1.1 7.5-4.9 7.5-9.5V6L12 3Z"/><path d="m9 12 2 2 4-4"/>',
    "doc": '<path d="M14 3H7a1.5 1.5 0 0 0-1.5 1.5v15A1.5 1.5 0 0 0 7 21h10a1.5 1.5 0 0 0 1.5-1.5V7.5L14 3Z"/><path d="M14 3v4.5h4.5M9 12.5h6M9 16h6"/>',
    "scale": '<path d="M12 4v16M7 20h10M5 7h14M5 7l-2.5 6a3 3 0 0 0 5 0L5 7Zm14 0-2.5 6a3 3 0 0 0 5 0L19 7Z"/>',
    "brief": '<rect x="3" y="7" width="18" height="13" rx="1.5"/><path d="M9 7V5.5A1.5 1.5 0 0 1 10.5 4h3A1.5 1.5 0 0 1 15 5.5V7M3 12.5h18"/>',
    "audit": '<circle cx="10.5" cy="10.5" r="6"/><path d="m20 20-5.2-5.2M8 10.5l1.8 1.8L13 9"/>',
    "alert": '<path d="M12 3 2.5 20h19L12 3Z"/><path d="M12 10v4.5M12 17.5v.01"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4V5Z"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.2A6.5 6.5 0 0 1 21.5 20"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="10" rx="1.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
    "calc": '<rect x="5" y="3" width="14" height="18" rx="1.5"/><path d="M8 7h8M8 11h.01M12 11h.01M16 11h.01M8 14.5h.01M12 14.5h.01M16 14.5v3M8 17.5h.01M12 17.5h.01"/>',
    "book": '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4H11v16H5.5A1.5 1.5 0 0 1 4 18.5v-13ZM20 5.5A1.5 1.5 0 0 0 18.5 4H13v16h5.5a1.5 1.5 0 0 0 1.5-1.5v-13Z"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.7 5.6 3.7 9S14.5 18.4 12 21c-2.5-2.6-3.7-5.6-3.7-9S9.5 5.6 12 3Z"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "building": '<path d="M4 21V5.5A1.5 1.5 0 0 1 5.5 4h8A1.5 1.5 0 0 1 15 5.5V21M15 10h3.5A1.5 1.5 0 0 1 20 11.5V21M2.5 21h19M8 8h3M8 12h3M8 16h3"/>',
    "cart": '<path d="M3 4h2.5l2.2 11h10.6L20.5 7.5H6.5"/><circle cx="9" cy="19" r="1.4"/><circle cx="17" cy="19" r="1.4"/>',
    "stamp": '<path d="M9 13V9.5a3 3 0 1 1 6 0V13M5 13h14v3.5H5zM6.5 20h11"/>',
    "light": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.7.5 1.1 1.3 1.1 2.2h5c0-.9.4-1.7 1.1-2.2A6 6 0 0 0 12 3Z"/>',
    "cap": '<path d="m2.5 9 9.5-4.5L21.5 9 12 13.5 2.5 9Z"/><path d="M6.5 11v5c1.5 1.5 3.4 2.2 5.5 2.2s4-.7 5.5-2.2v-5M21.5 9v5"/>',
    "video": '<rect x="3" y="6" width="13" height="12" rx="1.5"/><path d="m16 10.5 5-3v9l-5-3"/>',
    "ext": '<path d="M14 4h6v6M20 4l-9 9M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
    "copy": '<rect x="9" y="9" width="11" height="11" rx="1"/><path d="M5 15V5a1 1 0 0 1 1-1h9"/>',
    "quote": '<path d="M9 7H5.5A1.5 1.5 0 0 0 4 8.5V12a1.5 1.5 0 0 0 1.5 1.5H9V7Zm0 6.5c0 2.2-1.3 3.5-3.5 3.5M20 7h-3.5A1.5 1.5 0 0 0 15 8.5V12a1.5 1.5 0 0 0 1.5 1.5H20V7Zm0 6.5c0 2.2-1.3 3.5-3.5 3.5"/>',
}


def sprite():
    out = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">']
    for k, v in ICONS.items():
        out.append(f'<symbol id="i-{k}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{v}</symbol>')
    # Brand mark — vectorised from the original ZKG logo (crimson square, grey roof-arrow, white inner square)
    out.append('<symbol id="mark" viewBox="0 0 100 100"><path fill="#DA1C5C" d="M0 0H49L21 28H28V72H72V75L100 47V100H0Z"/>'
               '<path fill="#A5A7A7" d="M56 0H100V40L72 68V28H28Z"/><rect x="28" y="28" width="44" height="44" fill="#fff"/></symbol>')
    out.append('<symbol id="mark-outline" viewBox="-1 -1 102 102" fill="none" stroke="currentColor" stroke-width="1" vector-effect="non-scaling-stroke">'
               '<path vector-effect="non-scaling-stroke" d="M0 0H49L21 28H28V72H72V75L100 47V100H0Z"/>'
               '<path vector-effect="non-scaling-stroke" d="M56 0H100V40L72 68V28H28Z"/>'
               '<rect vector-effect="non-scaling-stroke" x="28" y="28" width="44" height="44"/>'
               '<path vector-effect="non-scaling-stroke" stroke-dasharray="2 3" d="M49 0 0 49M100 47 47 100M28 28 0 0M72 72l28 28"/></symbol>')
    out.append("</svg>")
    return "".join(out)


def icon(name, cls="ico"):
    return f'<svg class="{cls}" aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'


# ---------------------------------------------------------------------------
# Link helpers
# ---------------------------------------------------------------------------
def rel_prefix(slug):
    if slug == "404.html":
        return BASE  # served for arbitrary paths — use root-absolute links
    depth = slug.count("/")
    return "../" * depth if depth else "./"


def page_href(target, slug):
    """Relative href from page `slug` to site path `target` (e.g. 'kontakty/')."""
    pre = rel_prefix(slug)
    if target == "":
        return pre + ("index.html" if EXPLICIT else "")
    return pre + target + ("index.html" if EXPLICIT and target.endswith("/") else "")


# Program pages that are listed in the original menu but currently redirect to the
# original home page (checked against zkg.ua). We keep the program names (they are
# facts from the original) but send visitors to the Academy enrolment form instead
# of a dead end.
DEAD = {
    "praktykum-vid-fopa-vlasnyka-kompaniji-perehid-na-novyj-riven-biznesu/",
    "prof-treninhy/kurs-buhhalteriya-vid-pochatkivtsya-profi-za-mizhnarodnymy-standartamy/",
    "prof-treninhy/oblik-ta-opodatkuvannya-zed-diyalnosti/",
    "prof-treninhy/praktykum-buhhalteriya-fop/",
    "prof-treninhy/praktykum-perehid-na-msfz/",
    "prof-treninhy/treninh-hotivkovi-operatsiji-pro-ta-kasova-dystsyplina/",
    "prof-treninhy/treninhova-prohrama-buhhalteriya-dlya-pochatkivtsiv/natsionalni-standarty-buhobliku-bez-sekretiv/",
    "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/profi-zahalnyj-kurs/863-2/",
    "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/profi-zahalnyj-kurs/treninh-administruvannya-podatkiv-podatkovi-perevirky-i-oskarzhennya-podatkovyh-povidomlen-rishen/",
    "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/profi-zahalnyj-kurs/treninh-ekspert-z-podatku-na-prybut/",
    "prof-treninhy/treninhova-prohrama-podatky-dlya-profi/sobivartist-teoriia-ta-real-nist-v-obliku/",
    "spetsializovanyj-praktykum-buhhalteriya-posluh/",
}


def resolve(url, slug):
    """Return (href, is_internal)."""
    if url.startswith(SITE):
        path = url[len(SITE):].lstrip("/")
        if path.split("#")[0] in DEAD:
            path = "prof-treninhy/#consultation"
        frag = ""
        if "#" in path:
            path, frag = path.split("#", 1)
            frag = "#" + frag
        if path in INTERNAL:
            return page_href(path, slug) + frag, True
    return url, False


def rewrite_links(html, slug):
    def repl_site(m):
        q, url = m.group(1), m.group(2)
        href, _ = resolve(url, slug)
        return f'href={q}{href}{q}'
    html = re.sub(r'href=(["\'])(https://zkg\.ua[^"\']*)\1', repl_site, html)
    html = re.sub(r'(href|src)=(["\'])@asset/', lambda m: f'{m.group(1)}={m.group(2)}{rel_prefix(slug)}assets/', html)

    def repl_at(m):
        attr, q, path = m.group(1), m.group(2), m.group(3)
        frag = ""
        if "#" in path:
            path, frag = path.split("#", 1)
            frag = "#" + frag
        return f'{attr}={q}{page_href(path, slug)}{frag}{q}'
    html = re.sub(r'(href)=(["\'])@/([^"\']*)\2', repl_at, html)
    return html


def is_current(group_url, slug):
    return group_url.startswith(SITE) and group_url[len(SITE):].lstrip("/") == slug


# ---------------------------------------------------------------------------
# Partials
# ---------------------------------------------------------------------------
def logo(light=False, tag="a", slug=""):
    cls = "logo logo--light" if light else "logo"
    inner = ('<svg class="logo__mark" aria-hidden="true"><use href="#mark"/></svg>'
             '<span class="logo__word" aria-hidden="true"><span>Західна</span><span>Консалтингова</span><span>Група</span></span>'
             '<span class="sr-only">Західна консалтингова група — на головну</span>')
    return f'<a class="{cls}" href="@/">{inner}</a>'


def header(meta):
    nav_key = meta.get("nav", "")
    items = []
    for n in NAV:
        groups = []
        for title, url, subs in n["groups"]:
            head = f'<a href="{url}">{escape(title)}</a>' if url else f'<span class="mega__group-title" style="display:block;font-weight:700;font-size:.95rem;margin-bottom:.45rem">{escape(title)}</span>'
            lis = "".join(f'<li><a href="{u}">{escape(t)}</a></li>' for t, u in subs)
            groups.append(f'<div class="mega__group">{head}{"<ul>" + lis + "</ul>" if lis else ""}</div>')
        active = " is-active" if n["key"] == nav_key else ""
        items.append(f'''
<li class="nav__item" data-mega>
  <button class="nav__link{active}" type="button" aria-expanded="false" aria-controls="mega-{n["key"]}">{escape(n["label"])}{icon("chev", "chev")}</button>
  <div class="mega" id="mega-{n["key"]}" role="region" aria-label="{escape(n["label"])}">
    <div class="container mega__inner">
      <div class="mega__intro">
        <p class="eyebrow">Напрям</p>
        <a class="mega__title" href="{n["href"]}" style="text-decoration:none">{escape(n["title"])}</a>
        <p>{escape(n["intro"])}</p>
        <a class="link-arrow" href="{n["cta"][1]}">{escape(n["cta"][0])}{icon("arrow")}</a>
      </div>
      <div class="mega__cols">{"".join(groups)}</div>
    </div>
  </div>
</li>''')
    contacts_active = ' aria-current="page"' if meta["slug"] == "kontakty/" else ""
    items.append(f'<li class="nav__item"><a class="nav__link" href="@/kontakty/"{contacts_active}>Контакти</a></li>')

    top_links = "".join(f'<li><a href="{u}">{escape(t)}</a></li>' for t, u in TOP_LINKS)
    ru = meta.get("ru", SITE + "/ru/" + meta["slug"])
    return f'''
<a class="skip-link" href="#main">Перейти до змісту</a>
<div class="topbar">
  <div class="container topbar__inner">
    <ul class="topbar__links">{top_links}</ul>
    <span class="topbar__status">Пн–Пт, 8:30–18:30 · працюємо офлайн і дистанційно</span>
    <ul class="topbar__contacts">
      <li><a href="tel:+380322444004">+38 (032) 244-40-04 <small>Львів</small></a></li>
      <li><a href="tel:+380443336044">+38 (044) 333-60-44 <small>Київ</small></a></li>
    </ul>
  </div>
</div>
<header class="header" data-header>
  <div class="container header__inner">
    {logo()}
    <nav class="nav" aria-label="Головна навігація">
      <ul class="nav__list">{"".join(items)}</ul>
    </nav>
    <div class="header__actions">
      <button class="icon-btn" type="button" data-search-open aria-label="Пошук по сайту" title="Пошук ( / )">{icon("search")}</button>
      <div class="lang" aria-label="Мова сайту"><span aria-current="true">UA</span><a href="{ru}" hreflang="ru" lang="ru">RU</a></div>
      <button class="btn btn--sm" type="button" data-callback>Передзвоніть мені</button>
      <button class="icon-btn burger" type="button" data-drawer-open aria-label="Відкрити меню" aria-expanded="false" aria-controls="drawer">{icon("menu")}</button>
    </div>
  </div>
</header>
{drawer(meta)}'''


def drawer(meta):
    lis = []
    for n in NAV:
        subs = [f'<li><a class="is-parent" href="{n["href"]}">{escape(n["title"])}</a></li>']
        for title, url, children in n["groups"]:
            if url:
                subs.append(f'<li><a href="{url}">{escape(title)}</a></li>')
            else:
                for t, u in children:
                    subs.append(f'<li><a href="{u}">{escape(title)}: {escape(t)}</a></li>')
        open_attr = " open" if n["key"] == meta.get("nav") else ""
        lis.append(f'<li><details{open_attr}><summary>{escape(n["label"])}{icon("chev", "chev")}</summary><ul class="m-nav__sub">{"".join(subs)}</ul></details></li>')
    for t, u in [("Про нас", Z + "pro-nas/"), ("Контакти", "@/kontakty/")]:
        lis.append(f'<li><a href="{u}">{t}{icon("arrow", "ico")}</a></li>')
    extra = "".join(f'<li><a href="{u}">{escape(t)}</a></li>' for t, u in TOP_LINKS[1:])
    return f'''
<div class="drawer" id="drawer" data-drawer aria-hidden="true">
  <div class="drawer__panel" role="dialog" aria-modal="true" aria-label="Меню">
    <div class="drawer__head">
      {logo()}
      <button class="icon-btn" type="button" data-drawer-close aria-label="Закрити меню">{icon("close")}</button>
    </div>
    <div class="drawer__body">
      <ul class="m-nav">{"".join(lis)}</ul>
      <ul class="m-nav__sub" style="margin-top:1.25rem">{extra}</ul>
    </div>
    <div class="drawer__foot">
      <div class="m-contacts">
        <a href="tel:+380322444004">+38 (032) 244-40-04 · Львів</a>
        <a href="tel:+380443336044">+38 (044) 333-60-44 · Київ</a>
      </div>
      <button class="btn btn--block" type="button" data-callback>Передзвоніть мені</button>
      <button class="btn btn--ghost btn--block" type="button" data-search-open>{icon("search")}Пошук послуги</button>
    </div>
  </div>
</div>'''


def footer(meta):
    return f'''
<footer class="footer">
  <svg class="motif motif--footer" aria-hidden="true" viewBox="-1 -1 102 102"><use href="#mark-outline"/></svg>
  <div class="container">
    <div class="footer__top">
      <div class="footer__about">
        {logo(light=True)}
        <p>Холдинг професійних послуг для бізнесу з 2003 року: юридичні послуги, бухгалтерський аутсорсинг, податкове планування і навчання бухгалтерів.</p>
      </div>
      <div>
        <h2>Напрями</h2>
        <ul>
          <li><a href="{Z}yurydychni-posluhy-praktyky-2/">Адвокатське бюро «Яновський і партнери»</a></li>
          <li><a href="{Z}yurydychni-posluhy-praktyky/">Юридичні послуги для бізнесу</a></li>
          <li><a href="{Z}buhhalterski-posluhy/">Бухгалтерська компанія «Збережені активи»</a></li>
          <li><a href="{Z}prof-treninhy/">Академія професійного бухгалтера</a></li>
          <li><a href="{Z}blog/vsi-publikatsiji/">Блог і медіатека</a></li>
        </ul>
      </div>
      <div>
        <h2>Компанія</h2>
        <ul>
          <li><a href="{Z}pro-nas/">Про холдинг</a></li>
          <li><a href="{Z}vidhuky-klijenty-partnery/vidhuky/">Відгуки</a></li>
          <li><a href="{Z}portfolio/">Портфоліо</a></li>
          <li><a href="{Z}holovna/vakansiji-i-kadrovyj-rezerv-zkh/">Вакансії</a></li>
          <li><a href="{Z}calendar/">Календар подій</a></li>
          <li><a href="{Z}karta-sajtu/">Карта сайту</a></li>
        </ul>
      </div>
      <div class="footer__contacts">
        <h2>Контакти</h2>
        <ul>
          <li><small>Львів</small><a href="tel:+380322444004">+38 (032) 244-40-04</a></li>
          <li><small>Київ</small><a href="tel:+380443336044">+38 (044) 333-60-44</a></li>
          <li><small>Мобільний</small><a href="tel:+380503172737">+38 (050) 317-27-37</a></li>
          <li><small>E-mail</small><a href="mailto:office@zkg.ua">office@zkg.ua</a></li>
          <li><small>Офіс</small>вул. Пасічна 93 Б, м. Львів</li>
        </ul>
      </div>
    </div>
    <div class="footer__sub">
      <div><strong>Щотижневий дайджест новин</strong><p>Будьте в курсі змін у праві, обліку й податках — без зайвого спаму.</p></div>
      <a class="btn btn--ghost-dark" href="{Z}subscribe/">Підписатися{icon("arrow", "ico ico--arrow")}</a>
    </div>
    <div class="footer__bottom">
      <span>© 2003–2026 ТОВ «Західна консалтингова група», ЄДРПОУ 32712219</span>
      <ul>
        <li><a href="{Z}holovna/polozhennia-pro-obrobku-ta-zakhyst-personal-nykh-danykh/">Положення про персональні дані</a></li>
        <li><a href="{Z}zamovyty-posluhy/zahalni-dohovirni-umovy-i-pravyla-nadannya-posluh-klientam/">Загальні договірні умови</a></li>
        <li><a href="https://bit.ly/44ajTcc" rel="noopener">Профіль у Google</a></li>
      </ul>
    </div>
  </div>
</footer>'''


def lead_form(form_id, mail="office@zkg.ua", subject="Заявка з сайту zkg.ua", button="Надіслати заявку", dark=False, compact=False):
    """Callback / consultation form. Submits to data-endpoint when configured, otherwise opens a pre-filled e-mail."""
    msg = "" if compact else f'''
      <div class="field">
        <label for="{form_id}-msg">Коротко про ваше питання</label>
        <textarea id="{form_id}-msg" name="message" rows="3" placeholder="Наприклад: потрібно перевірити договір з постачальником"></textarea>
      </div>'''
    return f'''
<form class="form" data-lead-form data-mail="{mail}" data-subject="{escape(subject)}" data-endpoint="" novalidate>
  <div class="form__row">
    <div class="field">
      <label for="{form_id}-name">Ім'я <span class="req" aria-hidden="true">*</span></label>
      <input id="{form_id}-name" name="name" type="text" autocomplete="name" required placeholder="Як до вас звертатися">
      <span class="field__error">Вкажіть, будь ласка, ім'я</span>
    </div>
    <div class="field">
      <label for="{form_id}-phone">Телефон <span class="req" aria-hidden="true">*</span></label>
      <input id="{form_id}-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" required placeholder="+380" pattern="[+0-9()\\s-]{{10,20}}">
      <span class="field__error">Вкажіть номер у форматі +380…</span>
    </div>
  </div>
  <div class="field">
    <label for="{form_id}-email">E-mail</label>
    <input id="{form_id}-email" name="email" type="email" autocomplete="email" placeholder="name@company.ua">
    <span class="field__error">Перевірте адресу e-mail</span>
  </div>{msg}
  <label class="consent">
    <input type="checkbox" name="consent" required>
    <span>Надсилаючи форму, я приймаю <a href="{Z}holovna/polozhennia-pro-obrobku-ta-zakhyst-personal-nykh-danykh/">умови обробки і захисту персональних даних</a> і даю згоду на їх обробку.</span>
  </label>
  <button class="btn btn--block" type="submit">{button}{icon("arrow", "ico ico--arrow")}</button>
  <p class="form__note">Час роботи: пн–пт, 8:30–18:30. Відповідаємо в робочий час.</p>
  <div class="form__success" role="status" aria-live="polite" tabindex="-1">
    <strong>Дякуємо! Заявку сформовано.</strong>
    <p data-success-text>Ми зв'яжемося з вами найближчим часом у робочий час.</p>
  </div>
</form>'''


def globals_html(meta):
    return f'''
<dialog class="modal" id="callback" aria-labelledby="callback-title">
  <div class="modal__head">
    <div><h2 id="callback-title">Передзвоніть мені</h2><p>Хочу знати детальніше про умови надання послуг.</p></div>
    <button class="icon-btn" type="button" data-close aria-label="Закрити">{icon("close")}</button>
  </div>
  <div class="modal__body">{lead_form("cb", subject="Передзвоніть мені — заявка з сайту zkg.ua", button="Чекаю на дзвінок")}</div>
</dialog>
<dialog class="search" id="search" aria-label="Пошук по сайту">
  <div class="search__bar">{icon("search")}<input type="search" placeholder="Пошук послуги, курсу або теми…" aria-label="Пошук" data-search-input autocomplete="off"><kbd>Esc</kbd></div>
  <ul class="search__results" data-search-results role="listbox" aria-label="Результати пошуку"></ul>
</dialog>
<div class="mbar" data-mbar>
  <a class="btn btn--ghost" href="tel:+380322444004">{icon("phone")}Подзвонити</a>
  <button class="btn" type="button" data-callback>Консультація</button>
</div>
<div class="cookie" data-cookie role="region" aria-label="Повідомлення про cookies">
  Ми використовуємо cookies для вашої зручності та аналітики відповідно до <a href="{Z}holovna/polozhennia-pro-obrobku-ta-zakhyst-personal-nykh-danykh/">Положення про обробку та захист персональних даних</a>. Натискаючи «Погоджуюсь», ви даєте згоду на використання cookies.
  <div class="btn-row"><button class="btn btn--sm" type="button" data-cookie-accept>Погоджуюсь</button></div>
</div>'''


def cta_section(meta, title="Обговорімо ваше питання", text=None, phones=None, mail="office@zkg.ua", form_id="lead", subject=None):
    text = text or "Опишіть ситуацію — фахівець холдингу зв'яжеться з вами, уточнить деталі та запропонує формат роботи: разову консультацію, супровід або комплексне рішення."
    phones = phones or [("Львів", "+38 (032) 244-40-04", "+380322444004"), ("Київ", "+38 (044) 333-60-44", "+380443336044")]
    ph = "".join(f'<li><span>{escape(l)}</span><a href="tel:{t}">{escape(p)}</a></li>' for l, p, t in phones)
    return f'''
<section class="section section--navy" id="consultation" aria-labelledby="cta-title">
  <svg class="motif motif--cta" aria-hidden="true" viewBox="-1 -1 102 102"><use href="#mark-outline"/></svg>
  <div class="container cta">
    <div class="cta__aside">
      <div class="stack">
        <p class="eyebrow">Консультація</p>
        <h2 class="h2" id="cta-title">{title}</h2>
        <p class="lead">{text}</p>
      </div>
      <ul class="cta__contacts">{ph}<li><span>E-mail</span><a href="mailto:{mail}">{mail}</a></li></ul>
    </div>
    <div class="cta__form reveal">
      <h3>Залиште заявку</h3>
      <p>Поля, позначені *, обов'язкові.</p>
      {lead_form(form_id, mail=mail, subject=subject or "Заявка на консультацію — " + meta["title"])}
    </div>
  </div>
</section>'''


# ---------------------------------------------------------------------------
# Page assembly
# ---------------------------------------------------------------------------
def crumbs_html(meta):
    if not meta.get("crumbs"):
        return ""
    items = ['<li><a href="@/">Головна</a></li>']
    for label, href in meta["crumbs"]:
        if href:
            items.append(f'<li><a href="{href}">{escape(label)}</a></li>')
        else:
            items.append(f'<li><span aria-current="page">{escape(label)}</span></li>')
    return f'<nav class="crumbs" aria-label="Хлібні крихти"><ol>{"".join(items)}</ol></nav>'


def jsonld(meta):
    url = SITE + "/" + meta["slug"]
    data = [{
        "@context": "https://schema.org",
        "@type": "ProfessionalService",
        "name": "Західна консалтингова група",
        "alternateName": "ZKG",
        "url": SITE + "/",
        "logo": SITE + "/assets/img/logo.svg",
        "email": "office@zkg.ua",
        "telephone": "+380322444004",
        "foundingDate": "2003-11-21",
        "address": {"@type": "PostalAddress", "streetAddress": "вул. Пасічна 93 Б", "addressLocality": "Львів", "addressCountry": "UA"},
        "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "08:30", "closes": "18:30"}],
    }]
    if meta.get("crumbs"):
        el = [{"@type": "ListItem", "position": 1, "name": "Головна", "item": SITE + "/"}]
        for i, (label, href) in enumerate(meta["crumbs"], start=2):
            item = {"@type": "ListItem", "position": i, "name": label}
            item["item"] = href if href and href.startswith("http") else url
            el.append(item)
        data.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": el})
    if meta.get("faq"):
        data.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in meta["faq"]]})
    return "".join(f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>' for d in data)


def render(meta, body):
    slug = meta["slug"]
    canonical = SITE + "/" + slug if slug != "404.html" else SITE + "/"
    body = body.replace("{{crumbs}}", crumbs_html(meta))
    body = re.sub(r"\{\{icon:([a-z\-]+)\}\}", lambda m: icon(m.group(1)), body)
    body = re.sub(r"\{\{icon-arrow\}\}", icon("arrow", "ico ico--arrow"), body)
    if "{{faq}}" in body:
        import html as _h
        items = []
        for i, (q, a) in enumerate(meta.get("faq", [])):
            items.append(f'<details{" open" if i == 0 else ""}><summary>{_h.escape(q)}<span class="pm" aria-hidden="true"></span></summary><div class="acc__body"><p>{_h.escape(a)}</p></div></details>')
        body = body.replace("{{faq}}", "\n      ".join(items))
    if "{{cta}}" in body:
        body = body.replace("{{cta}}", cta_section(meta, **meta.get("cta", {})))
    body = re.sub(r"\{\{form:([a-z0-9\-]+)\}\}", lambda m: lead_form(m.group(1), subject="Заявка — " + meta["title"]), body)
    robots = '<meta name="robots" content="noindex">' if meta.get("noindex") or PREVIEW else ""
    html = f'''<!DOCTYPE html>
<html lang="uk" class="no-js" data-root="{rel_prefix(slug)}" data-explicit="{str(EXPLICIT).lower()}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(meta["title"])}</title>
<meta name="description" content="{escape(meta["description"])}">
{robots}
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="uk" href="{canonical}">
<meta name="theme-color" content="#021938">
<meta property="og:type" content="website">
<meta property="og:locale" content="uk_UA">
<meta property="og:site_name" content="Західна консалтингова група">
<meta property="og:title" content="{escape(meta.get("og_title", meta["title"]))}">
<meta property="og:description" content="{escape(meta["description"])}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}/assets/img/og.png">
<link rel="icon" href="@asset/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="@asset/img/apple-touch-icon.png">
<link rel="preload" href="@asset/fonts/manrope-cyrillic-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="@asset/css/main.css">
<script>document.documentElement.classList.replace('no-js','js')</script>
{jsonld(meta)}
</head>
<body class="page-{meta.get("body", "default")}">
{sprite()}
{header(meta)}
<main id="main" tabindex="-1">
{body}
</main>
{footer(meta)}
{globals_html(meta)}
<script src="@asset/js/main.js" defer></script>
</body>
</html>
'''
    return rewrite_links(html, slug)


def search_index():
    """Index of every navigation destination for the client-side search palette."""
    entries = []
    seen = set()

    def add(title, url, section):
        if not url or url in seen:
            return
        seen.add(url)
        path = url[len(SITE):].lstrip("/") if url.startswith(SITE) else None
        if path in DEAD:
            path = "prof-treninhy/"
        entries.append({"t": title, "s": section, "u": url, "p": path if path in INTERNAL else None})

    for p, t in INTERNAL.items():
        add(t, SITE + "/" + p, "Розділ сайту")
    for n in NAV:
        add(n["title"], n["href"], n["label"])
        for title, url, subs in n["groups"]:
            add(title, url, n["label"])
            for t, u in subs:
                add(t, u, f'{n["label"]} · {title}')
    for t, u in TOP_LINKS:
        add(t, u, "Компанія")
    return entries


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT / "assets", DIST / "assets")
    (DIST / "assets" / "js" / "search-data.js").write_text(
        "window.ZKG_SEARCH=" + json.dumps(search_index(), ensure_ascii=False) + ";", encoding="utf-8")
    count = 0
    for f in sorted(SRC.glob("*.html")):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"\s*<!--meta\s+(\{.*?\})\s*-->", raw, re.S)
        if not m:
            raise SystemExit(f"{f.name}: missing meta")
        meta = json.loads(m.group(1))
        body = raw[m.end():]
        html = render(meta, body)
        slug = meta["slug"]
        out = DIST / (slug + "index.html" if slug.endswith("/") or slug == "" else slug)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        count += 1
    if PREVIEW:
        (DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    else:
        (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")
    urls = "".join(f"<url><loc>{SITE}/{p}</loc></url>" for p in INTERNAL)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    print(f"Built {count} pages -> {DIST}{' (explicit index links)' if EXPLICIT else ''}")


if __name__ == "__main__":
    build()
