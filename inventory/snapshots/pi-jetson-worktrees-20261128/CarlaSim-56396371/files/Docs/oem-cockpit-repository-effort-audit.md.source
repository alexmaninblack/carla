<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Аудит 91 человеко-месяца по репозиториям стенда

19 ноября 2026 года. Инженерный прототип цифрового кокпита.

**Текущий общий расчёт:** [равный объём SOTA/FOTA, runtime, кампаний и зависимостей](oem-cockpit-equal-scope-delivery-budget.md).
Общая база 57 чел.-мес. из этого аудита сохранена; новые итоги — 62,8 AosEdge,
63,3 Sibros при готовом эквивалентном слое или 71,1 при дополнениях и девятом
месяце. Иллюстрация 64/67 ниже является исторической, как и её бюджет.

**Последующее уточнение платформенных строк:**
[проверка адаптеров по задачам](oem-cockpit-platform-adapter-audit.md) не подтверждает
базовое соотношение 5/10 чел.-мес. Пять месяцев AosEdge остаются допустимым
округлённым лимитом предварительного сценария; десять Sibros требуют выявленных
дополнительных задач. Общая часть 41–73 ниже остаётся отдельной оценкой переноса.
Итоги 64/67 и соответствующий бюджет сохранены как предыдущая условная иллюстрация,
а не подтверждённая разница после проверки адаптеров.

## Вывод

**91 человеко-месяц нельзя считать подтверждённым остатком работ.** Это была
предварительная модель: 55 месяцев инженерной работы подрядчика и 36 месяцев
занятости OEM. В ней не было сопоставления каждой строки с готовым кодом,
квалифицированной конфигурацией и конкретным переносом на плату производителя.

По исходникам и записям испытаний уже существуют основные части кокпита, сигнального
тракта, сервисов, упаковки и проверок. Повторно оценивать их полную разработку
не следует. Однако действующая интеграция Raspberry Pi и VM-демо — разные
конфигурации, а переноса всего кокпита на автомобильную плату эти результаты
не доказывают.

Для предварительного планирования **на поддержанной автомобильной плате**, при
доступности всего выбранного комплекта интеграции, предлагается общая база
**41–73 чел.-мес., средний сценарий 57**. Это новая оценка оставшихся задач,
а не измеренные трудозатраты и не процент готовности, вычисленный из количества
строк кода. Без проверки платы и прав на входы диапазон не является обязательством
по сроку или стоимости.

В среднем сценарии платформенные работы дают ещё **7 чел.-мес. для AosEdge**,
включая новое развёртывание AosCloud, и **10 для Sibros** при существующем облачном
контуре. Прежние центральные 5/10 месяцев адаптеров сохранены как непроверенные
допущения: этот аудит не заменяет отсутствующий перенос SDK Sibros.
Получаются **64 и 67 чел.-мес. при одинаковом календаре**. Численное
преимущество AosEdge остаётся гипотезой: доступного SDK Sibros и выполненного
сопоставимого переноса нет. Предыдущие 98/105 месяцев и пики 12,5/13,2 ставки
не становятся подтверждёнными после этого аудита.

## Что именно проверялось

Проверены девять локальных репозиториев: CarlaSim, интеграционный SDV demo,
Gateway, vehicle platform, два in-vehicle сервиса, два backend и приватная
интеграция Pi-кокпита. Сопоставлены исходники, плагины и Yocto-патчи,
сборочные locks, тестовые сценарии и отчёты квалификации. Полные ревизии,
состояние рабочих деревьев и хеши выбранных несекретных файлов сохранены
в [машиночитаемом приложении](oem-cockpit-repository-effort-audit.json).

Короткие HEAD на момент чтения:

| Репозиторий | HEAD | Значение для оценки |
| --- | --- | --- |
| CarlaSim | `77e28df3c872` | Описание стенда, источник CARLA, исследование и Renesas build record |
| aosedge-sdv-demo | `d5923748ba3e` | Контракты, сборка, orchestration и квалификация VM-демо |
| carla-ego-runtime | `19354402594a` | Vehicle Gateway, VISS, состояние и advisory |
| aos-vehicle-platform | `81d098e5a958` | VDP, KUKSA, Yocto, AosCore-привязки и локальный updater |
| brake-health-service | `efdbd258b9a2` | Готовая функциональная логика Brake и runtime |
| tire-health-service | `830a07764329` | Готовая функциональная логика Tire и runtime |
| brake-health-cloud | `660b45fe3955` | Приём результатов, durable store, история и API |
| tire-health-cloud | `3c5669a1350a` | Независимый backend Tire |
| aosedge-domd-platform, приватный worktree | `1eec5875a20e` | Реальная Pi-интеграция, AAOS/HAR, телефон и boot |

HEAD не является идентификатором установленного артефакта. Public source lock
VM-демо закрепляет другие, более ранние ревизии; rc.4 имеет собственный build receipt.
Рабочее дерево Pi содержит незакоммиченные изменения, включая свежие отчёты:
одного `git clone HEAD` недостаточно для их воспроизведения. Использованы отдельно
lock Pi и датированные отчёты, а не предположение, что любой текущий исходник уже
установлен на стенде. [E1], [E2], [E3].

**Ограничение проверки:** новых сборок, тестов на аппаратуре, обращений к облаку
и независимого воспроизведения результатов не было. Числа PASS ниже — результаты
прочитанных отчётов, а не результаты текущего аудита. Секреты, исходные SDK,
образы и приватные ключи в приложение не копировались.

## Что готово, а что переносится или разрабатывается

| Блок прежних 91 месяцев | Что уже есть | Что остаётся OEM и интегратору | Что меняет AosEdge |
| --- | --- | --- | --- |
| BSP / Xen / Zephyr / периферия, 23 | На Pi работают четыре домена, два экрана, audio/touch, virtio и автоматический запуск. Последний холодный тест включает проверенный DomD boot с dm-verity [E4]. | Проверить BSP новой платы; memory map, device tree, GPU/display/audio/touch, assignment устройств, virtio, ресурсы и устойчивый запуск. Pi-патчи не универсальны. | Сохраняет готовую интеграцию AosCore в DomD. Не переносит GPU, Xen и Zephyr на новый SoC автоматически. |
| AAOS / IVI, 12 | Собранный гость, VHAL, native интерфейс и реальная ограниченная проекция телефона; есть build lock, ARM64 build route, pairing, video/audio/touch записи [E3–E5]. | Новый product target и драйверная привязка, OEM-тема, выбранные приложения, lifecycle/фокус/сеть, повторная проверка телефона. Доступ к внешним SDK обязателен в обоих вариантах. | Основная работа одинаковая. AosEdge-агент и управляющий интерфейс относятся к платформенным адаптерам. |
| SDV Media / HAR, 7 | Второй Android-гость, HAR и Safety Monitor, транспорт данных до двух гостей; проверен цикл скорости на холодной загрузке [E4], исходники bridge и VHAL subscriber [E6]. | Целевая графика и маршрутизация, перечень сигналов и единиц, unavailable/stale, только выбранные telltales, совместимость гостей. В DomM остаётся Permissive; необходимый режим прототипа надо закрепить явно [E4], [E7]. | Не заменяет Google Media/HAR integration и не превращает работающий renderer в квалифицированную функцию безопасности. |
| Данные и бизнес-логика, 2 | Gateway, VDP, KUKSA, Brake/Tire, outbox и backend уже реализованы; функциональное VM-демо имеет отдельную квалификацию [E1], [E8], [E9], [E16]. | Дополнить выбранные 10–20 сигналов, перенести сервисы в DomD, закрыть backend route и health/advisory projection на Pi/плате OEM. Не разрабатывать алгоритмы заново. Эта строка была скорее слишком маленькой [E10]. | Сокращает привязку runtime, полномочий и выпуска. Алгоритмы и backend доступны обеим веткам. |
| Нативный AAOS A/B, 4 | Есть Android update infrastructure и проект интеграции; есть отдельный HAR APEX v1→v2→v1 тест в изолированной VM [E11]. | Сделать и проверить slot-aware Xen boot, Boot Control, соответствующие kernel/ramdisk/AVB, target-files/payload, health/boot confirmation, interruption и rollback. В обследованной конфигурации фиксируется `_a`, B-заголовки пусты [E12]. | Доставка пакета и статус не заменяют загрузочный тракт. Основная нативная работа общая. |
| Сквозные проверки, 5 | Имеются сценарии, unit/contract tests, source checks, VM API/UI campaigns и реальные Pi-проверки [E1], [E4], [E6]. | Перенести окружение, повторить одинаковую матрицу на OEM hardware, выполнить недостающие restart/offline/failure/rollback проверки и оформить evidence. | Можно повторно использовать platform-specific fixtures AosEdge. Результаты и критерии качества общие. |
| Сборки / CI, 2 | Locks, manifests, recipe/patch inputs, gates, receipt и packaging tooling уже существуют [E2], [E3], [E6], [E8]. | Передать весь набор входов; собрать изменённые targets; подключить OEM credentials, artifacts, CI и reproducibility check. Fresh full-source closure VM-демо не признана полностью turnkey [E1]. | Aos-пакеты и release scripts требуют меньше переделок. Общая сборка Android/BSP и выдача прав одинаковы. |
| Роли OEM, 36 | Репозитории задают контракты и ownership, но не табель трудозатрат OEM. | Зафиксировать scope и architecture, предоставить плату/доступы/идентичности, принимать результаты и управлять подрядчиками. Загрузка должна следовать задачам и этапам. | Не устраняет ответственность OEM. Более короткий календарь уменьшает только действительно сохраняемую занятость. |

### Границы готовности, которые меняют смету

1. **VM-демо и физический кокпит нельзя объединять в одну приёмку.** В rc.4
   recorded retained-Test API — 115/115 и visible UI — 42/42. Это VM-профиль,
   а не доказательство тех же сервисов и SOTA/FOTA на Pi. На Pi есть Factory VDP,
   реальный сигнальный тракт и Cloud inventory; подписанный successor, Safe Stop
   и rollback VDP вместе с Brake/Tire имеют отдельные открытые этапы [E1], [E8], [E10].
2. **Свежая физическая проверка лучше раннего плана.** 19 ноября зафиксированы
   постоянный verified DomD boot после снятия питания, Enforcing в DomD,
   автоматический запуск обоих гостей, сохранённый provisioning, CarPlay и
   `[0,36,72,36,0]` км/ч в HAR / `[0,10,20,10,0]` м/с в AAOS [E4].
   Это снимает часть старых boot-неопределённостей Pi; не доказывает Android OTA,
   DomD mesh enrollment или перенос на automotive SoC.
3. **Inventory не равно updater.** HAR runtime сообщает установленную версию
   и отказывает в изменении содержимого. На Pi updater READY и чтение APEX по NFS
   проверялись отдельно; Prepare/Activate/Commit на физическом кокпите этим
   не подтверждены. DomD-to-DomM mesh enrollment остаётся открытым даже после
   холодного verified boot [E4], [E11], [E13], [E14].
4. **Не весь работающий стенд — готовый публичный OSS-комплект.** Публичные
   сервисы и platform layer доступны; текущая cockpit integration находится
   в приватном worktree и использует локальные SDK, receipts и signing inputs.
   Для расчётной экономии нужен передаваемый набор разрешённых исходников,
   патчей и build inputs для обеих платформ. Исходные SDK/ключи не становятся
   открытыми от наличия lock-файла [E3]. Без этого условия нужна отдельная оценка
   восстановления интеграции; его нельзя скрыть в «переиспользовании OSS».
5. **Renesas build пока не является automotive cockpit port.** Существует
   успешная Yocto-сборка Ironhide, но её запись прямо исключает hardware boot
   и периферийную квалификацию. Подтверждения четырёхдоменного кокпита на Ironhide
   в проверенных материалах нет [E15].

## Пересчёт общей работы

Единица — человеко-месяц полной занятости. Диапазоны ниже — инженерные допущения
для **переноса существующего решения**, а не новая статистика исполнения.
Средний столбец — середина диапазона для обсуждения бюджета.
Низ и верх — согласованные границы объёма задач, не доверительный интервал.

Условия: поддержанная ARM64 automotive dev board с пригодным Xen/Android BSP,
два экрана, 10–20 сигналов из CARLA/bench gateway, 1–2 готовые демонстрационные
функции, простая тема, ограниченная существующая телефонная проекция; локальный
сервис, VDP и **AAOS system A/B** входят в OTA-приёмку. Обновления Media OS/HAR
APEX, новая электроника, реальный автомобиль и серийная программа не включены.

| Общая работа | Было | Низ | Средний | Верх | Основание новой оценки |
| --- | ---: | ---: | ---: | ---: | --- |
| OEM: требования, архитектура, интерфейсы, приёмка и координация | 36 | 15 | 20 | 25 | Частичная загрузка владельцев; не четыре ставки автоматически на девять месяцев |
| Подрядчик: BSP, Xen, Zephyr, периферия | 23 | 8 | 12 | 16 | Fit check 1–2; boot/domain integration 3–6; I/O/graphics/audio 3–6; стабилизация 1–2 |
| Подрядчик: AAOS / IVI | 12 | 4 | 5,5 | 7 | Product/build 1–2; тема/поверхности 1–2; VHAL, телефон и lifecycle 2–3 |
| Подрядчик: Media / HAR | 7 | 2 | 3 | 4 | Target/render integration 1–2; сигналы и выбранные представления 1–2 |
| Подрядчик: данные, сервисы и backend route | 2 | 2 | 3 | 4 | Дополнение сигналов 0,5–1; перенос готовых функций 1–2; backend route 0,5–1 |
| Подрядчик: AAOS native A/B | 4 | 4 | 5,5 | 7 | Payload/target files 1–2; boot/slot/recovery 2–3; health/confirmation 1–2 |
| Подрядчик: общие сквозные проверки | 5 | 4 | 5,5 | 7 | Перенос harness 1–2; интеграционные кампании/исправления 2–3; failure/приёмка 1–2 |
| Подрядчик: сборки, CI и комплект передачи | 2 | 2 | 2,5 | 3 | Сборочные входы/рецепты 1–1,5; CI, воспроизведение и передача 1–1,5 |
| **Подрядчик, общая часть** | **55** | **26** | **37** | **48** | Без платформенных адаптеров и AosCloud |
| **Общая часть всего** | **91** | **41** | **57** | **73** | Одинакова для двух платформ |

Внутри OEM средние 20 месяцев складываются из product/PM — 4, architecture — 5,
владельца сигналов/интерфейсов — 3, независимой приёмки — 4, UX — 2,
security/identity решений — 1,5, procurement/release — 0,5.
На восемь месяцев это **2,5 ставки суммарной занятости**, распределённых между
несколькими людьми. Это организационное допущение, а не экономия, доказанная кодом.

Разница 91→57 состоит из **18 месяцев пересмотра инженерных пакетов** и
**16 месяцев пересмотра загрузки OEM**. Нельзя объявлять все 34 месяца
«сэкономленными AosEdge»: открытый комплект одинаков в обоих вариантах,
а организационная часть вообще не выводится из готовности исходников.

Границы пакетов исключают повторный счёт: BSP закрывает устройства/guest transport;
AAOS и HAR — соответствующие product/app integrations; data — семантику и готовые
функции; native A/B — платформенно независимый путь установки и загрузки;
адаптеры ниже — только связь платформы с этими механизмами. Компонентные проверки
включены в свои пакеты, общая QA-строка — повторные сквозные кампании.

## Где именно AosEdge сокращает остаток

Одинаковое использование наших OSS-компонентов означает доступность Gateway,
VDP, сервисов, KUKSA, контрактов и повторно используемой логики локального
установщика. Действующие SM/IAM и AosCloud образуют платформенную ветку AosEdge.
Установка AosCore под Sibros возможна как отдельный гибридный вариант, но тогда
сравнение уже не измеряет замену этого runtime. Такой вариант здесь не добавлен.

| Платформенный пакет | AosEdge: низ / средний / верх | Sibros: низ / средний / верх | Проверяемое различие |
| --- | ---: | ---: | --- |
| Новое устройство, модель, identity/provisioning | 0,5 / 1 / 1,5 | 0,5 / 1 / 1,5 | Новый кокпит нужен обеим платформам; существующий корпоративный Sibros не регистрирует его автоматически |
| Запуск сервисов, ресурсы, KUKSA credentials/permissions | 0,5 / 1 / 1,5 | 2 / 4 / 6 | В Aos готовы SM/IAM, resources и bootstrap. Для Sibros нужен совместимый runtime/identity binding; не создание всей платформы заново |
| VDP installer и связь платформы с AAOS coordinator | 1 / 2 / 3 | 1 / 2 / 3 | Локальная логика слотов доступна обеим веткам; нативный Android boot уже посчитан выше |
| Упаковка и release scripts | В предыдущем пакете | 0,5 / 1 / 1,5 | Aos-конфигурация/подпись уже есть; объём преобразования для SDK Sibros не проверен |
| Дополнительные тесты адаптеров | 0,5 / 1 / 1,5 | 1 / 2 / 3 | Тестируется новая связь API/статусов/идентичностей. Общая приёмочная матрица не сокращается |
| Новое развёртывание и сопровождение AosCloud | 1 / 2 / 3 | 0 | У OEM уже есть Sibros; для AosCloud считаются трудозатраты установки и эксплуатации прототипа |
| **Всего платформенная часть** | **3,5 / 7 / 10,5** | **5 / 10 / 15** | Сопоставимого SDK-переноса в исследовании нет |
| **Весь проект с общей частью** | **44,5 / 64 / 83,5** | **46 / 67 / 88** | Границы не включают неопределённый новый BSP или восстановление недоступных SDK |

Техническое основание выигрыша реально: исходники `resources-demo-services.cfg`,
bootstrap, KUKSA compatibility helper и `systemd-slot-component` уже связывают
пакет, Service instance, полномочия, локальные слоты и статусы [E8], [E9].
[Документация SM][aos-sm] подтверждает готовые lifecycle, resources и IAM interfaces.
При этом VDP runtime — **наша интеграция**, а не универсальный upstream updater
для всех Android-гостей. IAM-to-KUKSA helper тоже содержит нашу compatibility
границу, которую надо перенести и проверить [E8], [E9].

Публичная [интеграция Sibros с Android][sibros-android] уже описывает Update Engine,
Package Installer для APK/APEX, VHAL и SDK. Поэтому ей не начисляется разработка
Android OTA с нуля. Если SDK OEM уже закрывает сервисный runtime, identity или
готовый pipeline, соответствующие 4 и 1 месяца уменьшаются. В проверенных
каталогах исходников готового Sibros binding не найдено; это ограничение доступных
материалов, а не доказательство отсутствия функций у поставщика.

В среднем сценарии AosEdge сокращает адаптерную работу на **5 месяцев**:
5 против 10. Новое развёртывание AosCloud возвращает **2 месяца** в Aos-ветку.
**Чистая расчётная разница — 3 месяца**, а не все 34 месяца пересмотренной общей
базы. Диапазоны перекрываются, поэтому положительный эффект в каждом OEM-проекте
пока не доказан.

## Люди и календарь

На восемь месяцев средние 64/67 дают **8,0/8,375 ставки**. Разница 0,375 ставки
не означает, что можно гарантированно убрать одного конкретного сотрудника.
Перенос BSP/Xen, Android, graphics/media, QA/CI и архитектура нужны обеим веткам.
AosEdge прежде всего уменьшает потребность в отдельной разработке service runtime,
identity и release adapters; специалист по интеграции может совместить эти задачи.

Для планирования до аппаратного fit check разумно сохранить исходное окно
**8–12 месяцев для обеих платформ**. Репозитории дают последовательность зависимостей,
но не длительность её переноса на неизвестную плату. Пример рабочего восьмимесячного
сценария при закрытых входах:

| Этап | Кто нужен | Что OEM оставляет у себя | Что передаётся интегратору |
| --- | --- | --- | --- |
| М1: source/rights closure и аппаратный fit check | OEM technical lead, владелец scope, BSP/Xen, Android lead, CI; специалист выбранной платформы | Scope/acceptance, выбор платы и доступов, доверие и identities | Воспроизведение выбранных inputs, проверка BSP/virtualization, план переноса |
| М2–М3: два гостя, экраны и данные | BSP/Xen/Zephyr, graphics/audio/virtio, AAOS, Media/HAR, data engineer; OEM architect и владелец сигналов | Решения по интерфейсам и допустимым ограничениям | Перенос domain/driver integration, VHAL/HAR, сигналов и OEM-темы |
| М3–М5: сервисы и platform bindings, параллельно | Linux/AosCore либо Sibros integrator, backend/data, QA; DevOps для AosCloud | Разрешения, release approval и доступ к средам | Привязка готовых функций, сервисного runtime, backend route, упаковки и cloud setup |
| М4–М6: native AAOS A/B и recovery | Android update/boot engineer, Xen/BSP, platform integrator, QA | Политика health/boot confirmation и критерии восстановления | Нативный boot/slot path, payload и adapter; failure/restart/rollback кампании |
| М6–М8: стабилизация и приёмка | Общая QA/automation, точечно BSP/Android/media/platform; OEM acceptance и technical lead | Независимая приёмка, scope изменений и решение о готовности | Исправления, воспроизводимость, документация и передача |

Один человек может закрывать несколько навыков, специалист поставщика — часть
подрядчика. Реалистичная отправная организация — **2–3 ставки OEM суммарно**
плюс **5–6 ставок интегратора в среднем** с привлечением узких экспертов по этапам.
Пик и число уникальных людей требуют поимённого ресурсного плана; прежние дробные
пики из искусственных профилей загрузки здесь не повторяются как результат аудита.

Сокращение календаря именно AosEdge возможно только если цепочка
`platform adapter → работающий сервис/обновление → приёмка` оказывается критической.
Если критический путь проходит через target BSP, GPU, Android boot/rollback
или SDK телефона, он общий и AosEdge его не сокращает. AosCloud может
развёртываться параллельно, но до первой cloud-driven проверки должен быть готов.

Дополнительный месяц нельзя автоматически умножать на прежние четыре ставки OEM.
В условном среднем сценарии сохраняемая занятость — 2,5 ставки; действительный
остаток людей и закупок определяется незавершёнными пакетами.

**Одновременно меньше средней команды и меньше срок — более сильное условие.**
Нужно `N_A / N_S < T_A / T_S`. Для средних 64/67 и ускорения с 9 до 8 месяцев
без дополнительной загрузки OEM потребовалось бы `N_A < 59,56`, а оценка AosEdge
пока 64. Следовательно, этот
сценарий допускает меньше работы и более ранний результат, но **большую среднюю
загрузку** при ускорении. Выигрыш по пику или уникальному числу людей отдельно
не установлен. Организационную гипотезу нельзя подтвердить одним сокращением месяцев.

## Как меняется бюджет

Ниже только иллюстрация нового среднего сценария: обе платформы восемь месяцев,
OEM — 15 000 USD/чел.-мес., подрядчик — 18 000; прежние одинаковые покупки
сохранены. Рыночные котировки и коммерческие предложения в аудит не входили.

| Статья | AosEdge | Sibros |
| --- | ---: | ---: |
| Общая работа OEM, 20 месяцев | 300 000 USD | 300 000 USD |
| Общая работа подрядчика, 37 месяцев | 666 000 | 666 000 |
| Платформенные адаптеры, 5 / 10 месяцев | 90 000 | 180 000 |
| Развёртывание/сопровождение AosCloud, 2 месяца | 36 000 | 0 |
| Общие фиксированные покупки/SDK/BSP/сессии | 139 000 | 139 000 |
| Общие CI/backend, 2 500 × 8 месяцев | 20 000 | 20 000 |
| Инфраструктура AosCloud, условные 4 500 × 8 месяцев | 36 000 | 0, используется существующая среда |
| Лицензия AosCloud для прототипа | **0** | — |
| **Известная расчётная база** | **1 287 000** | **1 305 000** |
| **С резервом 20%** | **1 544 400 USD** | **1 566 000 USD + 1,2S** |

S — только дополнительный платёж Sibros за этот прототип; он неизвестен и может
быть нулём при покрытии действующим договором. Корпоративная подписка целиком
повторно не начисляется. Лицензия/платформенная плата AosCloud по условию пользователя
равна нулю; инженерная помощь учтена в людях, отдельная плата за поддержку не добавлена.

4 500 USD/месяц инфраструктуры перенесены как параметр прежней модели, а не как
минимально необходимый размер контура. **При S=0 денежный выигрыш AosEdge здесь
зависит от реального размещения:** разница трудозатрат 54 000 USD уменьшается
на 36 000 инфраструктуры. Остаются 18 000 до резерва, 21 600 с резервом —
около 1,4% известной сметы Sibros. Если OEM предоставляет более дешёвую имеющуюся
среду, результат улучшается; если дороже — ухудшается. Формула разницы до резерва
при одинаковых восьми месяцах: `54 000 − 8 × I + S`, где I — инфраструктура AosCloud
в месяц. Резерв 20% — бюджетный параметр; он не делает неподтверждённый BSP пригодным.

Если отдельно предположить девять месяцев Sibros против восьми AosEdge и
сохранение 2,5 ставки OEM на девятый месяц, добавятся 37 500 USD людей и 2 500
CI/backend, или 48 000 USD с резервом. Это **условное следствие календаря**,
не подтверждённая разница платформ и не часть равного восьмимесячного сравнения.

## Что нужно закрыть для подтверждения оценки

1. Передаваемый source/input manifest: публичная часть, разрешённые private patches,
   обязательные SDK и независимое воспроизведение выбранных targets. Для обеих
   платформ одинаковые входы и доступы.
2. Fit check выбранной automotive платы: Xen/Zephyr/DomD и два Android-гостя,
   GPU/два экрана/audio/touch, доступные BSP/firmware и требуемая схема хранения.
   Без этого 8–16 месяцев BSP не фиксируются; общий верх может быть превышен.
3. Одинаковый вертикальный сценарий одного сервиса и VDP: identity, разрешённый
   и запрещённый доступ к сигналам, ресурсы, persistence, signed update, restart,
   rollback и согласованный observed version. Для Sibros сначала использовать
   фактический SDK и готовые возможности OEM, затем оценивать оставшийся binding.
4. Отдельный AAOS system OTA gate: оба слота, boot attempts, matching kernel/ramdisk,
   health confirmation и recovery. HAR/Media OTA остаётся отдельным расширением
   объёма; незакрытый DomD mesh для HAR не должен незаметно входить в базовый scope.
5. Учёт часов по пакетам, ожиданий SDK/платы/поставщиков и одновременно занятых
   специалистов. Только после этого утверждаются разница календаря и реальное
   сокращение пикового или постоянного состава команды.

## Источники и границы доказательств

Обозначения [E1]–[E16] относятся к следующим локальным файлам. Ссылки ведут
на содержательную точку; выбранные файлы и их хеши есть в JSON-приложении.

- **E1.** [Current demo baseline](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/qualification/current-baseline.md:23)
  и [rc.4 evidence](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/qualification/current-rc4.md:28):
  точная VM-квалификация и оставшиеся ограничения.
- **E2.** [Sources lock](/Users/alexagizim/OpenAI/aosedge-sdv-demo/workspace/inputs/sources.lock.json:1):
  frozen source selection, отдельно от HEAD.
- **E3.** [Pi cockpit build lock](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/pi-cockpit-build-lock.md:3)
  и [manifest](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/platform/manifests/pi-cockpit-lab-lock.json:1):
  artifact/source pins, external SDK и receipts.
- **E4.** [Permanent physical cold acceptance](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/rpi5-d0-verified-boot-integration-plan-20261119.md:588):
  самый свежий прочитанный физический boot/signal/media результат, открытая mesh граница.
- **E5.** [Media/HAR profile](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/lab-media-har-profile.md:186):
  D0 audio repair, реальный телефон, два экрана и touch.
- **E6.** [KUKSA→Google bridge](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/tools/integration/kuksa_google_speed.py:16),
  [VHAL subscriber](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/platform/overlays/ivi-vehicle-data/SdvSpeedSubscriber.cpp:92),
  [контрактные тесты](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/tests/test_pi_factory_vdp_cockpit.py:22):
  реализация и исходники тестов, не новый PASS аудита.
- **E7.** [Signal inventory](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-cockpit-signal-inventory.md:32):
  реальные mappings, отсутствующие источники, единицы и квалификационные границы.
- **E8.** [Repository boundaries](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/repository-boundaries.md:60),
  [VDP runtime decision](/Users/alexagizim/OpenAI/aos-vehicle-platform/docs/decisions/0001-service-manager-component-runtime.md:17)
  и [runtime implementation](/Users/alexagizim/OpenAI/aos-vehicle-platform/meta-aos-vehicle-platform/recipes-aos/aos-servicemanager/files/systemd-slot-component/runtime.cpp:550):
  source ownership, собственный plugin, A/B lifecycle и storage caveats.
- **E9.** [Service runtime resources](/Users/alexagizim/OpenAI/aos-vehicle-platform/docs/service-runtime-inputs.md:12),
  [IAM-to-KUKSA helper](/Users/alexagizim/OpenAI/aos-vehicle-platform/authorization/aos-kuksa-compat/src/core.cpp:213)
  и [актуальный package generator](/Users/alexagizim/OpenAI/aosedge-sdv-demo/apps/demo-orchestrator/src/aosedge_demo_orchestrator/service_packages.py:106):
  существующая Aos-привязка; перенос и проверка на OEM остаются.
  Ссылка на generator уточнена при последующем аудите: старый
  `brake-health-service/packaging/aos/config.yaml` описывает scaffold.
- **E10.** [Pi health design](/Users/alexagizim/OpenAI/CarlaSim/Docs/hardware-stand-vdp-health-design.md:48)
  и [Pi VDP boundary](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-component-inventory.md:502):
  VM reuse против ещё не квалифицированного полного health/update сценария на Pi.
- **E11.** [Isolated HAR APEX update/rollback](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/google-sdv-guest-updates-20261118.md:206)
  и [Pi status/NFS checks](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-har-v1-pi-qualification-20261118.md:113):
  разные среды и разные результаты.
- **E12.** [System A/B findings](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/google-sdv-guest-updates-20261118.md:62)
  и [slot-A admission check](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/tools/integration/stage_aosedge_s2_guests.py:198):
  неготовность подтверждённого slot-aware system OTA.
- **E13.** [HAR inventory-only runtime](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-cockpit-component-inventory-20261118.md:106):
  reporting не устанавливает другую версию.
- **E14.** [DomD-to-DomM mTLS boundary](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-har-domd-mtls-20261118.md:92):
  Linux client/fixtures и незакрытая аппаратная enrollment/attestation граница.
- **E15.** [Ironhide build record](/Users/alexagizim/OpenAI/CarlaSim/Util/Renesas/SESSION-STATE.txt:8):
  source build PASS при отсутствии hardware boot/peripheral proof.
- **E16.** [Brake product](/Users/alexagizim/OpenAI/brake-health-service/src/runtime/product.cpp:26),
  [Tire runtime](/Users/alexagizim/OpenAI/tire-health-service/src/runtime.cpp:34),
  [Brake durable receipts](/Users/alexagizim/OpenAI/brake-health-cloud/apps/backend/src/brake-data-store.ts:141),
  [Tire durable receipts](/Users/alexagizim/OpenAI/tire-health-cloud/src/store.mjs:78)
  и [Gateway advisory](/Users/alexagizim/OpenAI/carla-ego-runtime/src/qm_advisory.cpp:22):
  существующая логика функций, хранения и advisory, доступная обеим платформам.

Публичные первичные источники, проверенные 19 ноября 2026 года:
[Aos Service Manager][aos-sm], [Aos Launcher][aos-launcher],
[Sibros Android integration][sibros-android], [Google Update Manager][google-updates].
Они описывают возможности продуктов и границы нативных механизмов, но не определяют
человеко-месяцы OEM-проекта. Таблицы оценки и расчёт бюджета сверены с JSON;
новая аппаратная квалификация, SDK-перенос Sibros и коммерческие предложения
в этом исследовании не выполнялись.

[aos-sm]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/
[aos-launcher]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/launcher
[sibros-android]: https://sibros.tech/post/sibros-and-android-integrations-capabilities
[google-updates]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager
