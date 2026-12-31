# -*- coding: utf-8 -*-
"""Кодекс босса Сергея: уникальные атаки с подсказками, как их пережить.

В профиль игрока атака попадает ТОЛЬКО когда Сергей (или его компаньонка для
специфичных режимных атак) реально применяет её в бою через `profile.discover_attack(id)`.
"""
from __future__ import annotations

from game.core.config import MODE_ANYA, MODE_FAMSUL

# Общие атаки, которые Сергей может показать в любом из двух режимов:
COMMON_CODEX_IDS: tuple[str, ...] = (
    "melee_smack",
    "eye_lasers",
    "laser_sweep",
    "burgers_rain",
    "lemon_puddles",
    "sky_bombs_frag",
    "cluster_bombs",
    "phosphor_carpet",
    "air_raid_hymn",
    "rocket_warning",
    "tnt_chain",
    "shmup_fan",
    "spiral_mana",
    "charge_dash",
    "bullet_ring",
    "flag_barrage",
    "selfie_flash",
    "nerd_beam",
    "turn_right_wave",
    "companion_intercept",
    "crossfire",
    "split_fan",
    "gas_cloud",
    "gas_trail",
    "zigzag_fan",
    "triple_charge",
    "telegram_cards",
    "neuro_orbs",
    "split_orbs",
    "boss_landing",
    "phantom_clone",
    "vortex_67",
    "chess_game",
    "summer_snow",
)

CODEX_ID_MIGRATIONS: dict[str, str] = {
    # Сохраняем найденные ранее страницы после замены сельских атак Ани.
    "anya_bee_swarm": "anya_rush",
    "anya_carrot_mines": "anya_zone_control",
}

ALL_CODEX_IDS: tuple[str, ...] = COMMON_CODEX_IDS + ("anya_tomatoes", "anya_rush", "anya_zone_control", "famsul_heads", "shot_roulette_drink", "famsul_corks", "cork_salute", "lemonade_flood", "countdown_slams", "rave_spiral", "dozer", "ransomware", "electric_chair")

CODEX_LIST: list[dict] = [
    dict(id="triple_charge", title="Тройной заряд «67 OKAK»", hint="Стикер lasers3: сначала бьёт левый глаз, потом правый, потом оба веером по диагоналям. У каждой стадии своя прицельная линия — уходи вбок от пунктира!", sticker="lasers3", mode="both", mode_label="Оба режима (фаза 3 — быстрее наводка)", emote="evil"),
    dict(id="telegram_cards", title="Скриншоты «Это пиздец.....»", hint="Сергей швыряет прямоугольные скриншоты телеги! Красный прямоугольник на траве — зона падения карточки. Выйди за его углы до удара!", sticker="ohhiunderstanditnow", mode="both", mode_label="Оба режима", emote="shocked"),
    dict(id="neuro_orbs", title="Нейро-орбы короля нейронки", hint="Фиолетовые орбы сами подруливают за тобой, но медленно. Резкая смена направления, рывок или парирование [R] сбивают им «нейронку»!", sticker="nerd", mode="both", mode_label="Оба режима (фаза 3 — злее наводка)", emote="nerd"),
    dict(id="split_orbs", title="Разделяшки", hint="Большой зелёный орб на полпути делится в веер из трёх мелких. Не стой на линии деления — сместиться вбок или отбить большой орб парированием до разделения!", sticker="shocked", mode="both", mode_label="Оба режима", emote="SOshocked"),
    dict(id="boss_landing", title="Приземление Сергея", hint="Сергей прыгает на то место, где ты стоял при взлёте! Тень и красный эллипс на траве показывают зону посадки. Уйди с эллипса до удара — волна кольцом долетит не так далеко.", sticker="scaryface", mode="both", mode_label="Оба режима", emote="very-scared"),
    dict(id="phantom_clone", title="Клон-фантом", hint="Прозрачный двойник Сергея встаёт напротив и несётся тараном по розовому коридору. Шаг вбок спасает, а парирование [R] развеивает фантома с «parry-ultrakill»!", sticker="chill2", mode="both", mode_label="Оба режима (с фазы 2 — два тарана)", emote="evil"),
    dict(id="vortex_67", title="Вихрь «67»", hint="Фиолетовая воронка «67 OKAK» тянет сильнее, чем ты бегаешь, и засасывает снаряды! До взрыва выберись за круг: нужны рывок и блинк вместе. Рывок сквозь сам взрыв не спасает.", sticker="lasers3", mode="both", mode_label="Оба режима (фаза 3 — две воронки)", emote="headache"),
    dict(id="chess_game", title="Шахматы с Сергеем", hint="Сергей разворачивает доску 8×8 прямо вокруг тебя и делает легальные ходы чёрными каждую секунду (с шансом на «Блестящий ход!!»). Фигуры бьют слабо, но старайся не стоять под движущейся фигурой!", sticker="nerd", mode="both", mode_label="Оба режима", emote="nerd"),
    dict(id="gas_cloud", title="Газовая атака", hint="Зелёный круг показывает опасную область заранее. Выйди из круга до появления газа!", sticker="burgers", mode="both", mode_label="Оба режима", emote="gross"),
    dict(id="gas_trail", title="Газовый след", hint="Три небольших облака появляются по очереди с предупреждением. Уходи в промежутки между ними!", sticker="scaryface", mode="both", mode_label="Оба режима", emote="gross"),
    dict(id="zigzag_fan", title="Зигзаг из маны", hint="Три медленных веера меняют направление; проход между снарядами всегда остаётся открытым.", sticker="nerd", mode="both", mode_label="Оба режима", emote="nerd"),
    dict(id="crossfire", title="Пульсирующий крест", hint="Сергей готовит три медленных крестовых залпа. Следи за поворотом лучей и проходи между снарядами.",
         sticker="nerd", mode="both", mode_label="Оба режима", emote="nerd"),
    dict(id="split_fan", title="Разорванный веер", hint="После предупреждения Сергей выпускает три веера с заметной щелью посередине. Займи проход или уходи вбок.",
         sticker="shocked", mode="both", mode_label="Оба режима", emote="shocked"),
    dict(id="melee_smack", title="Околпач — ладошкой!", hint="Подойдёшь вплотную — Сергей тут же замахивается ладошкой, ДАЖЕ поверх уже идущей атаки и лимита сложности! Красный сектор — честная зона удара: за 0.7 секунды замаха отойди в сторону или нажми Пробел (рывок).",
         sticker="areyouserious", mode="both", mode_label="Оба режима", emote="VERYangry"),
    dict(id="eye_lasers", title="Фирменный луч из глаз", hint="Два луча строго из глаз стикера «lasers»! Сначала узкие прицельные линии (почти секунду на увод), потом бьёт плазма — уходи с линии вбок.",
         sticker="lasers", mode="both", mode_label="Оба режима", emote="evil"),
    dict(id="laser_sweep", title="Двойная зачистка глазами", hint="Стикер «lasers2» вращает два луча в стороны веером. Двигайся ПО кругу вместе с вращением, не перебегай луч насквозь!",
         sticker="lasers2", mode="both", mode_label="Оба режима", emote="shocked"),
    dict(id="burgers_rain", title="Бургерный облёт", hint="На траве появляются тени бургеров — бургеры падают именно туда. Выйди из красных кругов за секунду!",
         sticker="burgers", mode="both", mode_label="Оба режима", emote="gross"),
    dict(id="lemon_puddles", title="Кислый лимонад", hint="Сергей с лимоном заливает газон кислыми лужами. Не стой в жёлтых лужах — там больно (кроме ачивки «Кислая любовь», если очень хочется!).",
         sticker="withlemon", mode="both", mode_label="Оба режима", emote="hot"),
    dict(id="sky_bombs_frag", title="Осколочные с неба", hint="Чёрные тени на земле растут — сверху падают осколочные бомбы. Помни про зажатую Пробел рывковую неуязвимость.",
         sticker="scaryface", mode="both", mode_label="Оба режима", emote="scared"),
    dict(id="cluster_bombs", title="Кассета на всю поляну", hint="Крупные бомбы разрываются над ареной и рассыпают десяток мелких бомбочек на свободные тайлы. Вставай в пустоты между вторичными тенями!",
         sticker="scaryface", mode="both", mode_label="Оба режима", emote="very-scared"),
    dict(id="phosphor_carpet", title="Фосфорная дорожка", hint="Три параллельные линии светятся бело-зелёным перед падением фосфора. Огненные клочья горят долго — не перебегай их посреди горения!",
         sticker="sybau-shutyourbitchassup", mode="both", mode_label="Оба режима", emote="cold"),
    dict(id="air_raid_hymn", title="Авианалёт под гимн", hint="Под звучный гимн над ареной летят настоящие пиксельные самолёты из пака и бомбят полосы! Вставай ВНЕ полос с красными линиями между ними.",
         sticker="withisraelflagsonbg", mode="both", mode_label="Оба режима (чаще с Аней)", emote="SOshocked"),
    dict(id="rocket_warning", title="Ракетная сирена", hint="Слышишь сирену — скоро ракеты! Красные кресты показывают точки удара за полторы секунды до взрыва.",
         sticker="scaryface", mode="both", mode_label="Оба режима", emote="shocked"),
    dict(id="tnt_chain", title="Динамитная цепочка", hint="Сергей выкладывает ряд банок TNT с шипящим фитилём. Не стой в линию выкладки — динамит взрывается по очереди как домино!",
         sticker="sybau-shutyourbitchassup", mode="both", mode_label="Оба режима", emote="pissedoff"),
    dict(id="shmup_fan", title="Шутер-веер пуль", hint="Классический веер жёлтых пуль как в kenney pixel-shmup. Проскальзывай В ПРОМЕЖУТКИ между веерами — не беги прямо от них.",
         sticker="shocked", mode="both", mode_label="Оба режима", emote="nerd"),
    dict(id="spiral_mana", title="Украденная спираль маны", hint="Перекрученные синие спирали вращаются вокруг Сергея. Иди в противофазе к вращению или отрази орбы своим парированием [R]!",
         sticker="nerd", mode="both", mode_label="Оба режима", emote="nerd"),
    dict(id="charge_dash", title="Таран «Сергей на звуке»", hint="Длинный красный коридор — ВЕСЬ путь и честная ширина тарана. Шаг вбок из коридора спасает от удара (и тогда звучит «parry-ultrakill», он промахнулся!).",
         sticker="sybau-shutyourbitchassup", mode="both", mode_label="Оба режима", emote="evil"),
    dict(id="bullet_ring", title="Кольцо вокруг себя", hint="Круговой залп во все стороны с интервалами между сферами. Держись на дистанции, кольцо расширяется и редеет.",
         sticker="chill2", mode="both", mode_label="Оба режима", emote="shocked"),
    dict(id="flag_barrage", title="Барабан с флагами", hint="Стикер с флагами на фоне выпускает ровные колонны знамен — в каждой стене есть широкие проходы. Найди щель и спокойно проходи.",
         sticker="withisraelflagsonbg", mode="both", mode_label="Оба режима", emote="judging"),
    dict(id="selfie_flash", title="Селфи со вспышкой", hint="Сергей вылезает со стикером «selfie» и делает яркую вспышку вокруг себя. Отбеги за внешний голубой круг радиуса (~445) до щелчка!",
         sticker="selfie", mode="both", mode_label="Оба режима", emote="amazed"),
    dict(id="nerd_beam", title="Очкастый луч занудства", hint="Сначала красная пунктирная линия-прицел целую секунду МЕДЛЕННО ползёт за тобой — сойди с неё! Потом фиолетовый луч так же медленно идёт следом: боковой рывок, блинк или щит честно спасают. Резко смени направление.",
         sticker="nerd", mode="both", mode_label="Оба режима", emote="nerd"),
    dict(id="turn_right_wave", title="Стикер «Turn right» — волна!", hint="Появляется неоновая стрелка «ПОВЕРНИ НАПРАВО» и красная полоса волны справа от босса. Уйди из подсвеченной полосы за 1.3 секунды!",
         sticker="turn-right", mode="both", mode_label="Оба режима", emote="dumb"),
    dict(id="companion_intercept", title="Галантный щит босса", hint="Если ты бьёшь компаньонку (Аню или Фам Суль) или летишь к ней — Сергей перехватывает удар НА СЕБЯ! Курсор покажет «запрет», а компаньонка не получит ни единицы урона.",
         sticker="chill2", mode="both", mode_label="Оба режима", emote="hug"),
    dict(id="anya_tomatoes", title="Томатный артиллерист — Аня", hint="Аня приплясывает рядом с Сергеем и швыряет помидоры наугад вокруг тебя — смотри на красные круги посадки помидоров.",
         sticker="areyouserious", mode=MODE_ANYA, mode_label="Только с Аней", emote="pissedoff"),
    dict(id="anya_rush", title="Анин рывок-перехват", hint="Аня фиксирует направление, затем резко несётся по розовой линии к отмеченной точке. Сверни с траектории или парируй [R]. Только бой с Аней.", sticker="scaryface", mode=MODE_ANYA, mode_label="Только с Аней", emote="evil"),
    dict(id="anya_zone_control", title="Неоновое зонирование", hint="Три длинных розовых барьера на секунду перекрывают проходы. Ищи безопасный промежуток между линиями и выйди из него до вспышки. Только бой с Аней.", sticker="lasers2", mode=MODE_ANYA, mode_label="Только с Аней", emote="shocked"),
    dict(id="famsul_heads", title="Головокружительный спин-шот", hint="Фам Суль запускает вращающиеся головы листа! Они летят цепочками и веером — их можно отбить парированием [R].",
         sticker="tryingnottolaugh", mode=MODE_FAMSUL, mode_label="Только с Фам Суль", emote="drunk"),
    dict(id="shot_roulette_drink", title="Шот-рулетка богини", hint="В бою с Фам Суль (по таймеру или по клавише [B]) вызывается барный раунд! Все рюмки одинаковые; какие крепости стоят на стойке — слева без порядка, а трюк «Проверка» розовым пламенем раскрывает одну. Вода −3 снижает твой хмель, а две крепкие рюмки налетают на шкалу Фам Суль до переполнения 40/40 — и перегар бьёт ТОЛЬКО Сергея!",
         sticker="tryingnottolaugh", mode=MODE_FAMSUL, mode_label="Только с Фам Суль", emote="drunk"),
    dict(id="famsul_corks", title="Пробки Пандемониума", hint="Фам Суль выстреливает пробками шампанского: они отскакивают от края круглой арены до 10 раз и после отскока снова летят в твою сторону! Не зевай: читай отскоки или отбивай пробку парированием [R].", sticker="tryingnottolaugh", mode=MODE_FAMSUL, mode_label="Только с Фам Суль", emote="yay"),
    dict(id="cork_salute", title="Салют гигантских пробок по дропу", hint="Только под DEMON'S SHOT и строго по таймингу песни: на стартах дропов Фам Суль выпускает ровно ТРИ гигантские пробки веером — каждая в 5 раз крупнее обычной, с хитбоксом радиуса 50 и уроном 30! Каждая отскакивает от края круглой арены до 10 раз и возвращается в твою сторону. Читай рикошеты или отбивай пробки парированием [R].", sticker="tryingnottolaugh", mode=MODE_FAMSUL, mode_label="Только с Фам Суль (DEMON'S SHOT, скрипт песни)", emote="yay"),
    dict(id="lemonade_flood", title="Лимонадный потоп", hint="Под бас DEMON'S SHOT Сергей заливает поляну ОГРОМНЫМИ лужами лимонада. Внутри не бьют по HP — они забирают ТРЕЗВОСТЬ: хмель растёт, пока стоишь в луже. Видишь жёлтый круг с предупреждением — выходи!", sticker="withlemon", mode=MODE_FAMSUL, mode_label="Только с Фам Суль (DEMON'S SHOT, скрипт песни)", emote="gross"),
    dict(id="countdown_slams", title="Три — два — один: удар по биту", hint="За 2 секунды до дропа DEMON'S SHOT Фам Суль отсчитывает три удара по арене. Золотой круг и цифра показывают следующую точку: уходи из неё за 0,48с до взрыва! Ивент только по скрипту песни, не выпадает случайно.", sticker="scaryface", mode=MODE_FAMSUL, mode_label="Только с Фам Суль (DEMON'S SHOT, скрипт песни)", emote="yay"),
    dict(id="rave_spiral", title="Неоновый рейв-спираль", hint="На финальном рейве DEMON'S SHOT Сергей запускает две разноцветные спирали орбов от себя. Следи за вращением и двигайся по дуге; все орбы можно отбить парированием [R]. Только по таймкоду 3:52, вне случайной ротации.", sticker="lasers3", mode=MODE_FAMSUL, mode_label="Только с Фам Суль (DEMON'S SHOT, скрипт песни)", emote="evil"),
    # Дозер — спец-атака вне случайного пула (ролл в `_cast_next_attack`, до 2 раз за бой): поэтому id живёт в ALL_CODEX_IDS, а НЕ в COMMON_CODEX_IDS.
    dict(id="dozer", title="Дозер", hint="Жёлтый смайлик в центре экрана покачивается с закрытыми глазами, а через 1.5 секунды открывает глаза. В открытую секунду замри: не двигайся и не применяй способности (рывок, щит, блинк, выстрелы) — иначе смерть через 0.6 с. Курсор двигать и поворачиваться можно. Переживёшь — откроется скрытая ачивка «rip grace»!", sticker="scaryface", mode="both", mode_label="Оба режима (очень редко, максимум 2 раза за бой)", emote="dead"),
    dict(id="ransomware", title="Вирус-вымогатель", hint="Окно вируса «ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ!» с таймером: за 30 секунд набери 25 золота монетами с арены (обычная монетка +2, гора монет +5; монет на карте с запасом), уворачиваясь от атак Сергея. Успел — вирус исчезает: Сергей получает 100 урона и стан, а потом появляется «СПАСИБО». Не успел — смерть от вируса!", sticker="nerd", mode="both", mode_label="Оба режима (очень редко, максимум 1 раз за бой)", emote="skull"),
    dict(id="electric_chair", title="Электрический стул", hint="Над поляной 10 секунд идёт ливень, и в голубые метки одна за другой бьют молнии — многие прямо рядом с тобой. От метки до удара 0.8 секунды: не стой на месте и ищи просветы!", sticker="lasers3", mode="both", mode_label="Оба режима (очень редко, как Дозер)", emote="shocked"),
    dict(id="summer_snow", title="Снег летом", hint="На траве появляются белые метки, Сергей секунду готовится — и стреляет в них снегом. Сугробы лежат 5 секунд: внутри ты ходишь вдвое медленнее и теряешь 5 HP в секунду. Рывок помогает выскочить!", sticker="chill2", mode="both", mode_label="Оба режима", emote="cold"),
]

CODEX_MAP: dict[str, dict] = {c["id"]: c for c in CODEX_LIST}
assert set(CODEX_MAP) == set(ALL_CODEX_IDS)

__all__ = ["COMMON_CODEX_IDS", "CODEX_ID_MIGRATIONS", "ALL_CODEX_IDS", "CODEX_LIST", "CODEX_MAP"]
