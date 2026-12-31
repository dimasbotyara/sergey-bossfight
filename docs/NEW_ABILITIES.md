# План реализации: новые способности и улучшения (2026-12-31)

> **Этот файл — единственный источник истины по объёму задачи.** Если контекст
> диалога потеряется, реализовывать всё нужно строго отсюда. Ветка:
> `arena/b1ac5741-sergey-bossfight`, база `2d0be28`.

## 0. Жёсткие ограничения

1. **Экономика не меняется**: обычные 3000–3500, редкие 8000–9500, эпики
   20 000–28 000, легендарка 60 000, реролл витрины 1500. Одна победа даёт
   ~3400–4700 красных монет. Существующие цены не пересматриваем.
2. **Слотов способностей по-прежнему ровно 5** (`ABILITY_SLOT_COUNT = 5`,
   `ABILITY_SLOT_ACTIONS = ("dash", "slash", "parry", "shield", "blink")`),
   слотов улучшений 5. **Никаких новых клавиш и настроек управления**: новые
   активные способности (`time_stop`, `time_machine`) надеваются в любой из
   пяти существующих слотов и активируются клавишей этого слота (как `dig`).
3. **Парирование новых способностей нет** (по просьбе автора: «парирование уже
   слишком крутое»). Существующая старая покупная `mirror_parry` не трогаем.
4. **Иконки — только из `assets/kenney_1-bit-pack/tile_definitions.json`**,
   тип тайла `type == "icon"`, непустое `name`; поле `icon` = номер тайла.
   В UI иконки рисует `load_tile_icons()` из `game/map_editor.py`.
5. Все новые предметы — покупные (`starter=False`, `gift` нет), попадают в
   `PURCHASABLE_ITEMS` / `OFFERABLE_ITEM_IDS`, участвуют в витрине из 3 слотов
   и реролле за 1500. Стартовый профиль не меняется.
6. Одна активная версия на базу (`derive_stats` выбирает лучшую надетую),
   поэтому варианты одной базы не стакаются друг с другом.

## 1. Блок 1 — варианты 5 базовых способностей

### 1.1 Рывок (`base="dash"`)

Общие параметры добавляются в `DEFAULT_ABILITY_PARAMS["dash"]`:
`charges: 1`, `charge_cd: 2.2`, `tornado: False`, `laser_immune: False`.

| id | Название | Редкость | Цена | icon | Параметры / механика |
|---|---|---|---|---|---|
| `double_dash` | Двойной рывок | rare | 9000 | 40 (`wings2`) | `charges: 2, charge_cd: 2.2` — 2 заряда с независимым откатом 2.2 с каждый (`_dash_charge_timers`), `dash_cd` = минимум таймеров для HUD. |
| `tornado_dash` | Рывок-торнадо | rare | 9000 | 505 (`fire`) | `tornado: True` — в начале рывка отталкивает босса (если в радиусе ~260 px) и отражает до 6 ближайших вражеских снарядов в радиусе ~220 px. |
| `laser_dash` | Сквозь лазеры | common | 3500 | 188 (`yellow-eye`) | `laser_immune: True, iframe_mult: 2.0` — неуязвимость 0.26×2 = 0.52 с и полный игнор урона от лучей, пока идёт рывок (`dash_timer > 0`). |

### 1.2 Дуга (`base="slash"`)

Параметры: `fan360: False`, `vampire_every: 0`.

| id | Название | Редкость | Цена | icon | Параметры / механика |
|---|---|---|---|---|---|
| `fan_slash` | Дуга-веер 360° | common | 3500 | 330 (`sword5`) | `fan360: True, reach_mult: 0.85` — `half_cone = pi`, отражение снарядов и удар по боссу со всех сторон, радиус чуть короче; `slash_arc_fx(..., half=math.pi)`. |
| `vampire_slash` | Вампирская дуга | rare | 8500 | 131 (`bat2-with-spikes`) | `vampire_every: 2` — +1 HP за каждый второй отражённый снаряд (#2, #4, #6 … в одном взмахе). |

### 1.3 Парирование (`base="parry"`)

**Новых способностей нет.** `PARITY_NEW_ABILITIES = ("parry",)` оставляем.

### 1.4 Щит (`base="shield"`)

Параметры: `battery: False`, `leech: 0.0`.

| id | Название | Редкость | Цена | icon | Параметры / механика |
|---|---|---|---|---|---|
| `thorn_shield` | Щит-колючка | rare | 9000 | 186 (`shield2-mono`) | **УЖЕ ЕСТЬ** в каталоге и реализована (`_try_thorn_reflect`): задетые щитом снаряды летят в босса с уроном ÷3 (мин. 1). Не дублировать! |
| `battery_shield` | Щит-батарея | common | 3200 | 219 (`diamond`) | `hp: 30.0, duration: 3.5, cost_base: 20.0, battery: True` — реген маны ×1.3, пока щит жив. |
| `leech_shield` | Щит-пиявка | rare | 8500 | 417 (`octopus`) | `hp: 45.0, duration: 3.5, cost_base: 20.0, leech: 0.2` — 20% поглощённого щитом урона возвращается в HP (в `_hurt_player` при `absorbed`). |

### 1.5 Блинк (`base="blink"`)

Параметры: `return_blink: False`, `charge: False`, `secret: False`,
`max_range: 380.0`, `charge_time: 1.0`.

| id | Название | Редкость | Цена | icon | Параметры / механика |
|---|---|---|---|---|---|
| `return_blink` | Блинк-возврат | rare | 9000 | 528 (`cursor-win`) | `return_blink: True` — второе нажатие в течение 2 с (`_blink_return_timer`) телепортирует на точку старта (`_blink_return_pos`), бесплатно, без КД. |
| `charge_blink` | Блинк-зарядка | common | 3500 | 526 (`cursor`) | `charge: True` — чем дольше держать клавишу (`_blink_hold`), тем дальше прыжок (230 → 380 px за 1.0 с) и дешевле (12 → 4.2 маны). Круг дальности в `_draw_blink_range` растёт вместе с зарядом. |
| `secret_blink` | Тайный блинк | epic | 22000 | 490 (`diamond-lock`) | `secret: True, cost_base: 0.0` — не требует маны и восстанавливает 2% макс. маны (2 маны) при использовании. |

## 2. Блок 2 — новые активные способности (без новых слотов и клавиш)

Обе — обычные покупные способности в каталоге `ABILITIES` с новыми базами
(`"time_stop"`, `"time_machine"`), добавляются в `ABILITY_BASES` и
`DEFAULT_ABILITY_PARAMS`. Активируются клавишей своего слота в `_update_player`
(eddy по образцу `dig`), отображают КД в HUD через `_base_cd`.

| id | Название | Редкость | Цена | icon | Параметры / механика |
|---|---|---|---|---|---|
| `time_stop` | Секундная пауза | rare | 9500 | 627 (`sand-timer`) | `duration: 4.0, slow: 0.25, cd: 40.0, cost_base: 20.0` — 4 с все вражеские снаряды движутся в 4 раза медленнее (`proj_dt = dt * slow` в `_update_projectiles` для `not from_player`: age, life, координаты, spin). |
| `time_machine` | Машина времени | legendary | 60000 | 1061 (`rocket1`) | `rewind: 1.5, cd: 40.0, cost_base: 0.0` — откат игрока на 1.5 с назад вместе с HP из кольцевого буфера снимков `_time_snapshots` (время, позиция, HP); после отката снимки будущего отбрасываются. |

## 3. Блок 3 — пассивные улучшения (`kind="upgrade"`)

### 3.1 Выживаемость

| id | Название | Редкость | Цена | icon | `params` |
|---|---|---|---|---|---|
| `thick_skull` | Крепкая башка | common | 3000 | 34 (`helmet3`) | `{"max_hp_bonus": 30.0}` (+30 макс. HP) |
| `thick_skin` | Толстая кожа | common | 3200 | 82 (`chestplate1`) | `{"damage_taken_mult": 0.90}` (вх. урон −10%) |
| `mana_accumulator` | Мана-аккумулятор | common | 3200 | 193 (`watering-can`) | `{"max_mana_bonus": 30.0}` (+30 макс. маны) |
| `last_line` | Последний рубеж | rare | 8500 | 1069 (`nuclear-warning`) | `{"low_hp_dr": 0.30, "low_hp_threshold": 0.30}` (при HP < 30% вх. урон −30%) |
| `death_dash` | Предсмертный рывок | epic | 28000 | 139 (`nuke`) | `{"last_stand": True, "last_stand_dur": 3.0, "last_stand_dmg_mult": 2.0}` (смертельный удар → 3 с неуязвимости и ×2 урона вместо смерти, 1 раз за попытку; флаг `_last_stand_used`) |
| `shield_healing` | Лечение от щита | rare | 8000 | 531 (`half-heart`) | `{"shield_heal_per_sec": 2.0}` (пока щит активен, +2 HP/с) |

### 3.2 Урон и точность

| id | Название | Редкость | Цена | icon | `params` |
|---|---|---|---|---|---|
| `vampiric_fang` | Вампирский клык | rare | 9000 | 620 (`bone`) | `{"boss_dmg_heal_pct": 0.005}` (лечит 0.5% от каждого удара по боссу в `damage_boss`) |
| `mana_vampire` | Мана-вампир | rare | 8500 | 768 (`scroll`) | `{"mana_on_hit": 0.6}` (+0.6 маны за каждое попадание в `damage_boss`) |
| `critical_mana` | Критическая мана | rare | 9000 | 1064 (`warning-icon`) | `{"crit_chance": 0.10, "crit_mult": 1.5, "crit_red": True}` (10% шанс крита ×1.5 по боссу, цифра урона красная `(255, 64, 80)`) |

### 3.3 Скорость, мана, откаты

| id | Название | Редкость | Цена | icon | `params` |
|---|---|---|---|---|---|
| `turbo_boots` | Турбоботинки | common | 3000 | 89 (`boots2`) | `{"move_speed_mult": 1.10}` |
| `mana_turbine` | Мана-турбина | rare | 9000 | 574 (`bubbles`) | `{"mana_regen_mult": 1.5}` |
| `adrenaline` | Адреналин | epic | 20000 | 504 (`campfire`) | `{"adrenaline": True, "adrenaline_hp_threshold": 0.40, "adrenaline_speed_mult": 1.25, "adrenaline_cd_mult": 0.80}` (при HP < 40% скорость +25%, все откаты способностей −20% через `_cd_scale()`) |
| `drunk_calculation` | Нетрезвый расчёт | rare | 9000 | 674 (`auestion-mark`) | `{"drunk_dmg_mult": 1.20, "drunk_sobriety_threshold": 75.0}` (при трезвости < 75% урон по боссу +20%) |

**Итого новых предметов: 25** (12 способностей + 13 улучшений; «Щит-колючка»
уже была). Каталог после реализации: `ABILITIES` = 25, `UPGRADES` = 23,
`PURCHASABLE_ITEMS` = 42, `OFFERABLE_ITEM_IDS` = 43.

## 4. Точки интеграции в `game/game/battle.py`

1. `__init__`: LOADOUT-статы:
   `max_player_mana = PLAYER_MAX_MANA + stats["max_mana_bonus"]`, `player_mana = max_player_mana`.
   Новые поля: `_dash_charge_timers`, `_dash_invuln_t`, `_blink_return_pos`,
   `_blink_return_timer`, `_time_stop_timer`, `_time_stop_cd`, `_time_machine_cd`,
   `_time_snapshots`, `_shield_heal_acc`, `_last_stand_timer`, `_last_stand_used`.
   В `_respawn_fight_state` — полный сброс всех этих полей и `player_mana = max_player_mana`.
2. `_update_player`:
   - тик новых таймеров (заряды рывка, возврат блинка, секундная пауза, КД
     машин времени, предсмертный рывок, реген от щита);
   - бонус регена маны ×1.3 под щитом-батареей;
   - скорость ×1.25 при адреналине (HP < 40%);
   - проверка доступности рывка по зарядам (`_dash_ready()`);
   - диспетч новых баз `time_stop` / `time_machine` в цикле слотов;
   - блинк-возврат при втором нажатии, передача `_blink_hold` в `try_blink`;
   - запись снимка в `_time_snapshots` (раз в кадр, буфер ~3 с).
3. `do_dash`: заряды, торнадо (отталкивание босса + отражение ближайших
   снарядов), `iframe_mult`, `_cd_scale()`.
4. `do_slash`: `fan360` (`half_cone = pi`, `slash_arc_fx(..., half=pi)`),
   `vampire_every` (+1 HP за каждый 2-й отражённый), `_cd_scale()`.
5. `do_shield`: параметры батареи/пиявки, `_cd_scale()`.
6. `try_blink(..., hold=None)`: возврат, зарядка (дальность/цена), тайный
   блинк (бесплатно +2% маны), `_cd_scale()`.
7. `_draw_blink_range`: дальность с учётом зарядки.
8. `_hurt_player`: `low_hp_dr` (Последний рубеж), `leech` (Щит-пиявка),
   `last_stand` (Предсмертный рывок до феникса: 3 с неуязвимости + ×2 урона).
9. `_damage_player_with_beams`: игнор лучей при `laser_immune` и `dash_timer > 0`.
10. `_update_projectiles`: `proj_dt = dt * slow` для вражеских снарядов при
    `_time_stop_timer > 0`.
11. `damage_boss`: `drunk_dmg_mult`, `critical_mana` (×1.5, 10%, красная цифра),
    `boss_dmg_heal_pct`, `mana_on_hit`, `last_stand_dmg_mult` (×2).
12. `_draw_hud`: `_base_cd` для `time_stop` / `time_machine`, визуальная
    подсказка активной «Секундной паузы».
13. `game/fx/fx_manager.py`: `slash_arc_fx(..., half=0.72)` для 360° дуги.

## 5. Обновление существующих тестов и новые быстрые тесты

- Обновить счётчики каталога в `tests/test_loadout_shop_wardrobe.py`
  (25 способностей, 23 улучшения, 42 покупных, 43 offerable), убрать
  устаревшие `assert "last_stand" not in ...` / `"vampire_fang" not in ...`
  (наши id намеренно другие, но проверка на отсутствие новых id не нужна).
- `test_prices_fit_coin_economy` должен продолжить проходить без правки
  диапазонов (все новые цены в рамках), проверить новым тестом точные диапазоны
  из ТЗ: common 3000–3500, rare 8000–9500, epic 20000–28000, legendary 60000.
- Новый `tests/test_new_abilities_2026.py`: проверка всех 25 id, иконок по
  `tile_definitions.json`, цен/редкостей, `derive_stats`, и быстрые боевые
  проверки ключевых механик (заряды рывка, торнадо, 360°, вампирская дуга,
  батарея/пиявка, возврат/зарядка/тайный блинк, секундная пауза, машина
  времени, последний рубеж, предсмертный рывок, лечение от щита, вампирский
  клык, мана-вампир, крит красным, адреналин, нетрезвый расчёт).
- Прогнать `pytest -q` (быстрые тесты) перед PR.

## 6. GitHub

Создать коммит на `arena/b1ac5741-sergey-bossfight`, `git push`, открыть PR
в `main` и сделать `gh pr merge <number> --merge` (быстрые тесты до/после).

## 7. Вёрстка магазина и гардероба: инвентарь со прокруткой

Предметов стало 42 (было 17), в один ряд они физически не влезают. Поэтому
`StoryDay3Scene._loadout_layout` держит инвентарь как **прокручиваемую сетку**:

* ячейка сохраняет родную ширину `metrics["cell"]` (76 px) — короткие подписи
  («Тень-рывок» и т. п.) влезают целиком, ничего не обрезается многоточием;
* высота ячейки подбирается под свободное место (`44…76`), в магазине виден
  1 ряд, в гардеробе — 2;
* `lay["inventory_rows"] = (всего_рядов, видимых_рядов, max_scroll)` — по нему
  колесо мыши (`inp.wheel_y`) листает `_inv_scroll`; в `lay["inventory"]`
  попадают только видимые ячейки, поэтому hit-test/драг работают как раньше;
* `tests/test_loadout_layout.py::test_inventory_scrolls_and_every_item_is_reachable`
  проверяет, что каждый предмет достижим прокруткой и ничего не вылезает
  за панель/полосу подсказок.

## 8. Статус реализации (что уже сделано в этой ветке)

- `game/data/loadout.py` — каталог: 25 способностей, 23 улучшения, 42 покупных,
  43 offerable; `ABILITY_BASES` + `time_stop`/`time_machine`; новые ключи
  `DEFAULT_ABILITY_PARAMS` и `derive_stats`.
- `game/game/battle.py` — все механики блоков 1–3 (см. §4), включая
  `last_stand` в `_hurt_player`, замедление снарядов, крит красной цифрой,
  лечение/ману за удар, сброс полей в `_respawn_fight_state`, HUD-подсказки.
- `game/fx/fx_manager.py` — `slash_arc_fx(..., half=…)` для 360°-веера.
- `game/game/day3.py` — превью новых статов в `_stat_preview_lines` и
  прокрутка инвентаря (§7).
- Тесты: обновлены счётчики каталога и устаревшие проверки отсутствия пассивок;
  добавлен `tests/test_new_abilities_2026.py` + тест прокрутки.
