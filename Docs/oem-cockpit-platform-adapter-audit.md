<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Аудит платформенных адаптеров AosEdge и Sibros

19 ноября 2026 года. Дополнение к [аудиту общей трудоёмкости](oem-cockpit-repository-effort-audit.md).

**Текущий итог программы:** [расчёт при одинаковых функциях](oem-cockpit-equal-scope-delivery-budget.md)
использует дни адаптеров ниже и добавляет явные привязки кампаний и поддержанных
зависимостей. Он отдельно учитывает условные дополнения Sibros и плановый AosCloud.
Диапазоны этого документа относятся только к указанным здесь пакетам адаптеров.

**Уточнение по составу runtime:**
[сопоставление backend и функций стенда](oem-cockpit-backend-capability-comparison.md)
разделяет OTA installer hooks и полный managed-service lifecycle. Диапазон Sibros
ниже применим при готовом совместимом runtime/authority или явно согласованной
ограниченной семантике прототипа. Наличие SDK/startup scripts само по себе этого
не подтверждает; для сохранения полной семантики стенда проверяются дополнительные
пакеты lifecycle/permissions. Общий cloud backend кампаний Sibros не создаётся заново.

## Вывод для планирования

**Соотношение 5 против 10 человеко-месяцев проверкой не подтверждается.**
У AosEdge есть конкретные готовые привязки наших сервисов и VDP. У Sibros
документированы Linux/POSIX SDK, extension installers и Android updater integration.
Не следует оценивать их создание заново. Доступа к конкретному SDK/конфигурации
Sibros этого OEM и сопоставимого выполненного переноса нет.

После декомпозиции предварительный остаток **только адаптеров** составляет
**55–91 человеко-день AosEdge и 65–118 Sibros**, при выполнении перечисленных
ниже условий. Для обсуждения бюджета это примерно **3–5 и 3,5–6 чел.-мес.**
Точные суммы в днях — арифметика пакетов, не измеренная производительность.
Пять месяцев AosEdge можно сохранить как округлённый лимит этого сценария.
Десять месяцев Sibros следует считать сценарием с дополнительными незакрытыми
задачами, а не базовой стоимостью выбора платформы.

Развёртывание и сопровождение **нового AosCloud учитываются отдельно**.
Последующая [проверка облачной строки](oem-cockpit-aoscloud-prototype-operations-audit.md)
даёт ориентир 1–2 чел.-мес. на запуск и сопровождение за всю программу для
поддержанного контура OEM. Первоначальный запуск — 7–14 человеко-дней;
прежние 1–3 месяца не означали непрерывную установку.
Лицензия AosCloud для прототипа — **0 USD**. Инфраструктура учитывается отдельно.
У OEM уже есть Sibros; новая корпоративная облачная среда ему повторно не начисляется.

## Одинаковый результат и границы работ

Сравнивается ограниченный инженерный прототип: один кокпит с небольшим количеством
стендовых экземпляров, 1–2 готовых сервиса, VDP и AAOS system A/B. Используются
одинаковые разрешённые исходники и патчи стенда. Обновления HAR/Media и серийная
программа в эту оценку не входят.

Обе ветки должны дать запуск и независимое обновление сервиса, необходимые
ему сигналы и полномочия, ограничение ресурсов, сохранение состояния, обновление
VDP с Safe Stop/health/rollback и достоверный статус AAOS system update.
Критерии доступа, восстановления и приёмки одинаковы.

В предыдущей общей базе отдельно находятся BSP/Xen/Zephyr, периферия, Android
product builds, сигналы/алгоритмы, backend route, CI harness и нативный AAOS A/B.
**Здесь считаются только привязки выбранной платформы к этим механизмам.**
В частности, Android native payload/slot/boot confirmation и общий guest-side
OEM client не начисляются второй раз в строку платформенного API.

Оценки ниже предполагают:

- выбранная версия агента/SDK поддерживает целевой ARM64 Linux/Android,
  доступна и может быть собрана либо предоставлена как совместимый пакет;
- базовая конфигурация ОС, сеть и storage предоставлены общими работами;
- разрешённый исходный комплект передан, штатные функции платформ используются
  первыми; существующие signing keys/Unit identities лаборатории не переносятся OEM;
- для Sibros имеется способ привязать авторизованную workload identity и её
  разрешения к принятой KUKSA-модели; его ещё надо подтвердить по SDK;
- нативный AAOS update path будет закрыт общим пакетом и предоставит согласованный
  интерфейс координатору. До этого adapter можно проверить только с fixture.

Неподдержанный агент, несовместимый SDK или отсутствие подходящей workload authority
меняют объём, а не автоматически укладываются в эти границы.

## Что готово у платформы и что готово именно для нашего решения

| Область | AosEdge: существующий механизм и наша привязка | Sibros: документированный механизм и остающийся вопрос |
| --- | --- | --- |
| Устройство, cloud connection, сертификаты | Есть IAM/CM, модель Unit/Node и enrollment tooling. Стенд зарегистрирован; новому OEM нужны собственные записи и доверие [L1], [L2]. | SDK описывает TLS, provisioning и certificate lifecycle. Корпоративный контур уже есть по условию; новый кокпит и target config ещё нужны [S1]. |
| Запуск сервиса и ресурсы | SM использует OCI, systemd, namespaces/cgroups, mounts и persistence. В нашем source уже заданы bootstrap/resources/quotas [L3], [L4], [A1]. | Предоставляются extension applications, daemons/startup scripts/SELinux policy [S1]. Достаточность готовых hooks для наших lifecycle, квот и сохранения состояния неизвестна. Отсутствие OCI не означает необходимость разработать аналог всего SM. |
| Workload permissions → KUKSA | Наш compatibility helper вызывает IAM `GetPermissions`, выдаёт короткоживущий scoped JWT; отдельные resources и приватные token sessions уже определены [L3], [L5]. | Cloud/device certificate lifecycle подтверждён документацией, но это не доказательство per-service KUKSA permissions. Нужен конкретный identity/permission binding, сохранение scope и изоляции [S1]. |
| Установщик VDP | Наш `systemd-slot-component` содержит persistent transaction, Safe Stop, health и rollback, но зависит от AosCore interfaces [L6]. VM-flow квалифицирован отдельно; полный подписанный Pi/OEM цикл повторно проверяется [L7]. | Есть custom installers и update sequences [S1], [S3]. Локальные алгоритмы VDP можно переиспользовать; сам AosCore plugin не подключается к SDK Sibros без wrapper/адаптации. |
| Управление AAOS system update | Есть SM runtime extension point. Подтверждённого готового AAOS installer plugin в проверенной поставке нет. HAR inventory-only plugin не выполняет установку [L8], [L9]. | Поставщик описывает интеграцию с Android Update Engine и Device SDK [S2]. Совместимость с нашим Xen guest, host coordinator и точной версией Android должна быть показана отдельно. |
| Пакет, подпись, публикация и статус | Реальные package generation/signing/publication/observation инструменты существуют. Для OEM меняются identities, адреса, target metadata и доступы [L4], [L10]. | Есть cloud APIs и модель software packages; нужно отобразить на них наши release identity, installer callback и observed result [S1], [S4]. Облако и release backend заново не разрабатываются. |
| Проверки | Имеются source fixtures и кандидат-специфичные VM evidence. Порт на OEM требует новых доказательств [L7], [L11]. | Есть vendor reference implementations; наших Sibros-specific fixtures и квалификации в прочитанных репозиториях нет. Это дополнительная адаптация, а не основание удвоить всю QA-строку. |

По AosEdge проверены исходники и сохранённые отчёты нашего решения. По Sibros
проверены публичные материалы производителя, **не SDK и не установленная конфигурация
данного OEM**. Таблица сохраняет эту разницу в силе доказательств.

### Три конкретные границы переиспользования

1. **KUKSA:** в `Core::Issue` уже есть mapping permissions, TTL, renewal и
   подпись JWT. Интерфейс `IamClient::GetPermissions` выделен, но входной request
   и bootstrap сейчас связаны с Aos instance secret. Для Sibros можно сохранить
   часть логики, однако надо определить и проверить источник workload authority.
   VIN-level TLS identity сама по себе не заменяет авторизацию каждого сервиса [L5].
2. **VDP:** `SystemdSlotComponentRuntime` наследует Aos `RuntimeItf`; `Init`
   получает NodeInfo, ItemInfo, OCISpec, StatusReceiver и SystemdConn. В durable
   release хранится Aos `InstanceInfo`. Поэтому обещать простой вызов готового
   автономного installer binary через Sibros нельзя. Но и писать заново journal,
   health, Safe Stop и алгоритмы отката не требуется без выявленной причины [L6].
3. **Пакеты:** `brake-health-service/packaging/aos/config.yaml` — исторический
   scaffold, прямо так обозначенный в его README. Актуальный путь —
   `service_packages.py::package_configuration`, который читает квоты/paths из
   контрактов, задаёт bootstrap, permissions и resources; публикация отдельно
   проверяет владельца и результат. Именно этот source закрывает часть работы
   AosEdge, а не старый YAML [L4], [L10], [L12].

## Конкретные оставшиеся задачи

Один человеко-месяц для перевода ниже принят равным **20 рабочим человеко-дням**.
Это условие модели, а не утверждение о фактическом рабочем календаре OEM.
Диапазоны — оценки объёма кода/конфигурации и локальной проверки; они не получены
из количества строк или тестов. Ни один диапазон не является обязательством подрядчика.

| ID и результат задачи | Остаток для AosEdge | Остаток для Sibros | Чел.-дни A / S |
| --- | --- | --- | ---: |
| P1. Новый кокпит подключён и адресуется однозначно | OEM Unit/Node model, target metadata, собственные credentials, первое подключение/observed identity. Повторно используется enrollment tooling. | Cockpit/device/software model и target config, собственные credentials и connection check в существующем контуре. | 5–8 / 5–8 |
| P2. Сервис запускается с нужными mounts, квотами и state | Перенастроить существующие resources/quotas/endpoints; проверить boot/restart/persistence на целевой ОС. | Подключить штатные runtime/startup hooks, отобразить те же mounts/quotas/state; проверить boot/restart/persistence. | 4–7 / 6–12 |
| P3. Каждый сервис получает только свои KUKSA permissions | Перенести существующий IAM/helper/bootstrap binding и выбранный trust config; проверить выдачу/renewal/denial/peer isolation. | Реализовать SDK/OS-to-KUKSA binding на подтверждённой workload authority; переиспользовать допустимые mapping/token части. Новая authority целиком в эту строку не предполагается. | 6–10 / 10–20 |
| P4. Платформа управляет VDP installer и видит фактический результат | Подключить текущий plugin к выбранному SM, metadata и store; проверить повтор задания/restart/status/rollback на платформенной границе. | Подключить extension installer; адаптировать AosCore-зависимые interfaces локального runtime, map job/status и recovery. Local policy сохраняется. | 10–16 / 12–22 |
| P5. AAOS update job связан с общим native client | Реализовать component/API binding, передачу release identity, journal/reconciliation и terminal result. Inventory-only reporter не считается выполненной задачей. | Использовать Android updater integration/SDK, связать задание с тем же Xen/native-client boundary, проверить status/reconnect. Применимость vendor client ещё не доказана. | 10–18 / 8–18 |
| P6. Release публикуется и прослеживается до running version | Перенастроить готовую генерацию конфигурации, signing/publication profiles и platform-specific CI steps. | Отобразить исходные пакеты в SDK manifest/signing/upload и platform-specific CI steps. Не строить новый release backend. | 8–12 / 10–16 |
| P7. Пройдены дополнительные проверки связки адаптеров | Перенести готовые fixtures; проверить scoped target, отказ, duplicate job, interrupted callback и reconciliation трёх OTA-объектов. | Создать SDK bindings для тех же fixtures/проверок, сопоставить статусы и ошибки. | 8–14 / 10–16 |
| P8. Переданы конфигурации и platform runbook | Зафиксировать версии SDK/API, target IDs, конфигурации, ownership и порядок восстановления. | То же для выбранного Sibros SDK и callbacks. | 4–6 / 4–6 |
| **Всего адаптеры** | | | **55–91 / 65–118** |
| **Перевод в чел.-мес.** | | | **2,75–4,55 / 3,25–5,90** |

Округлённые бюджетные коридоры **3–5 / 3,5–6** удобны для обсуждения, но нижние
и верхние суммы разных платформ не являются парными прогнозами одного исполненного
проекта. Не следует вычитать произвольные границы и выдавать результат за доказанный
выигрыш. Средняя точка диапазона также не становится измерением от её вычисления.

Тесты реализации входят в свои задачи. P7 — проверки соединённых platform adapters,
а не повтор полной общей приёмки кокпита. P6 не включает сборку всего BSP/AAOS;
P8 — только platform runbook, а не общую передачу проекта. Новые алгоритмы сервисов
и физический backend route здесь не считаются.

### Проверка прежних пяти строк

| Прежняя строка A / S, чел.-мес. | Что показала декомпозиция |
| --- | --- |
| Регистрация 1 / 1 | Реальный общий по смыслу остаток. Для ограниченного prototype target это не подтверждённый полный месяц каждой стороны. Tenant deployment AosCloud вынесен отдельно. |
| Service runtime/identity 1 / 4 | Реальный Aos-задел. Но у Sibros существуют SDK, startup/installer hooks и policy inputs. Четыре месяца не обоснованы без выявленного отсутствия подходящего workload binding. P2+P3 раскрывают проверяемую задачу. |
| VDP/Android installers 2 / 2 | В Aos уже есть VDP plugin, но не готовый AAOS installer. У Sibros есть Android reference integration. Нет доказанного одинакового остатка по каждому installer; смотреть P4 и P5 отдельно. |
| Release automation включена / 1 | Aos generation/publication есть; у Sibros меняется manifest/API wrapper, не создаётся новая платформа релизов. Оценивать по P6. |
| Adapter tests 1 / 2 | Готовые Aos fixtures полезны, но автоматический коэффициент 2 не подтверждён. Результат и матрица приёмки одинаковы; P7 оценивает только новый binding. |

## Когда у Sibros действительно получается около десяти месяцев

Дополнительные пакеты включаются **только после проверки SDK и принятого решения**:

| Условие | Дополнительная работа сверх P1–P8 | Ориентир, чел.-дни |
| --- | --- | ---: |
| Нет подходящего управляемого service lifecycle/resource binding | Интегрировать или разработать ограниченный исполнитель для 1–2 сервисов: assignment/start/stop, mounts/state, restart и observed state. Не копировать весь AosCore. | 15–30 |
| Нет подходящей workload identity/permission authority | Согласовать и реализовать источник service identity/permissions и его жизненный цикл; заменить Aos-specific credential entry, сохранив принятые гарантии доступа. | 20–35 |
| Эти новые части требуют собственной дополнительной квалификации | Проверить новые authority/lifecycle modules, их recovery и соединение с SDK. Это дополнительный код, а не повтор всей QA-программы. | 10–20 |
| **Если потребовались все три пакета** | **Сверх базового диапазона** | **45–85** |

При всех этих условиях получается **110–203 человеко-дня, или 5,5–10,15
чел.-мес.** Это объясняет, при каком объёме десять месяцев могут быть реалистичны.
В доступных материалах отсутствие всех трёх механизмов у OEM не установлено.
Существующее использование Sibros может, наоборот, означать уже готовые внутренние
wrappers и специалистов. Назначать ему сложный сценарий заранее было бы необоснованно.

Для AosEdge тоже есть условия выхода за P1–P8: несовместимая версия SM с нашим
plugin, непереносимая factory/storage integration, незакрытый guest control client,
несовместимые trust/signing inputs. Готовность Pi не исключает эти работы на новой
плате. Без выявленного условия отдельная надбавка не начисляется ни одной стороне.

## Люди: где можно сократить загрузку, а где роль остаётся

| Навык / роль | AosEdge | Sibros | Организационный вывод |
| --- | --- | --- | --- |
| Linux/platform integrator | Переносит SM resources, plugin, config и status binding | Связывает SDK hooks с runtime/resources и installer | Нужен обеим веткам; существующие Aos-привязки могут уменьшить его загрузку |
| Identity/KUKSA engineer | Проверяет и переносит готовый binding | Проверяет SDK authority, пишет adapter; при её отсутствии закрывает дополнительный пакет | Здесь наиболее содержательная потенциальная разница. Этот навык может быть у того же platform integrator |
| Android update integrator | Пишет platform-to-native client binding | Использует и проверяет готовую Android integration/SDK | Не подтверждено, что AosEdge требует меньше этой работы |
| Release/CI engineer | Настраивает существующий generator/signer/publisher | Делает формат/API mapping в существующий контур | Частичная занятость; инфраструктура проекта и native build остаются общими |
| QA/automation | Переносит fixtures и собирает target evidence | Подключает SDK bindings и ту же матрицу | Нужен обеим веткам; нельзя объявить половину QA ненужной |

**Для самого потока адаптеров** отправная организация — один Linux/platform
интегратор, Android/update специалист с частичной занятостью и точечное участие
identity, CI и QA. Это роли/навыки, не пять штатных сотрудников. Если identity
и update умеет закрывать основной интегратор, отдельный человек не обязателен.
У Sibros аналогичное совмещение возможно при готовых SDK/internal wrappers.

Чтобы говорить «на одного человека меньше», надо показать конкретный пакет,
который занимает почти полную ставку в определённый период в одной ветке
и отсутствует в другой. При условном исчезновении одного месяца работы за четыре
месяца это 0,25 ставки средней занятости, а не автоматически один сотрудник.
В сложном Sibros-сценарии дополнительные 45–85 дней уже могут потребовать
отдельного исполнителя на несколько месяцев, но этот сценарий пока не установлен.

Развёртывание нового AosCloud требует DevOps-участия в Aos-ветке. Считать
экономию service integrator и забывать этого человека/занятость было бы неверно.
Аналогично уже имеющегося специалиста Sibros внутри OEM нельзя считать бесплатным:
его фактическая новая загрузка входит в соответствующие задачи.

## Срок: зависимости важнее суммы человеко-месяцев

```mermaid
flowchart LR
    OS["Общая ОС, SDK и доступы готовы"] --> REG["P1: устройство подключено"]
    CLOUD["Контур управления готов"] --> REG
    OS --> SVC["P2–P3: сервис и полномочия"]
    REG --> REL["P6: release опубликован"]
    REL --> VDP["P4: VDP binding"]
    REL --> AND["P5: AAOS binding"]
    AB["Общий native AAOS A/B готов"] --> AND
    REG --> SVC
    SVC --> QA["P7–P8: проверка и передача"]
    VDP --> QA
    AND --> QA
```

Новые adapters можно разрабатывать с fixtures параллельно, но итоговое доказательство
зависит от реального native A/B, устройства и работающего облака. P6 может готовиться
до регистрации; диаграмма показывает финальный проверенный выпуск.

При двух условных полных ставках **вся трудоёмкость** 55–91 и 65–118 дней даёт
арифметический нижний предел примерно **5,5–9,1 и 6,5–11,8 рабочих недель**.
Это расчёт `человеко-дни / (2 × 5)`, **не календарный план**: специализации,
последовательные зависимости и ожидания могут сделать срок больше. Ставки должны
включать всю работу таблицы, в том числе QA/CI; добавлять этих людей поверх
двух ставок без пересчёта этого примера нельзя.

Обоснование сокращения срока AosEdge возникает только на цепочке P2–P3/P4,
если именно её ждёт интеграционная приёмка. Если обе ветки заканчивают её до
готовности общего native A/B, более ранняя готовность Aos-адаптеров **не сокращает
срок кокпита**. Подтверждённой разницы на один календарный месяц этот аудит не даёт.
Существующая Android integration Sibros и готовое облако также могут сокращать
его собственный путь — это надо учитывать симметрично.

Если сохранить прежние 2 чел.-мес. на новый AosCloud, **преимущество только адаптеров
может быть поглощено облачным развёртыванием**. Расчёт нетто:
`работа Sibros adapters − работа Aos adapters − новая работа AosCloud`.
Положительный знак и тем более сокращение срока из исходников не следуют автоматически.
Нулевая лицензия не означает нулевую инженерную загрузку.

## Что конкретно подтвердить по SDK до фиксации чисел

Для каждого пункта нужен API/header/config/example и результат на согласованном
target, а не ответ «поддерживается» на уровне маркетингового описания:

1. Agent/SDK version, ARM64/Android target, build/install path и доступные OEM wrappers.
2. Start/stop/update/status hooks, mounts/state, quotas и восстановление после restart
   для одного и двух независимых сервисов.
3. Источник workload identity/permissions, срок жизни, отзыв/удаление, отказ чужому
   сервису и допустимый способ связать это с KUKSA scope.
4. VDP installer callback, accepted package metadata, async progress/result,
   повтор задания и восстановление известного transaction после disconnect.
5. Android updater integration для точного гостя и связь с DomD/Xen coordinator;
   boot selection/native confirmation не заменяются cloud job success.
6. Software manifest, upload/signing APIs, observed running version и различие
   accepted/downloaded/installed/healthy.

Это ограниченный технический просмотр и один сопоставимый вертикальный сценарий,
а не предложение начинать две полные программы. Новые live-тесты/облака/SDK-переносы
в рамках текущего исследования не запускались.

## Источники и проверка

Локальные исходники и записи:

- **L1:** [enrollment entry](/Users/alexagizim/OpenAI/aosedge-sdv-demo/apps/demo-orchestrator/src/aosedge_demo_orchestrator/cloud_enrollment.py:183)
  — существующая orchestration, не готовая identity OEM.
- **L2:** [Pi inventory recovery](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-component-inventory.md:200)
  — фактический Unit/Node/component reporting, отдельно от OTA-приёмки.
- **L3:** [service runtime inputs](/Users/alexagizim/OpenAI/aos-vehicle-platform/docs/service-runtime-inputs.md:12)
  — resources, private credentials, boot projection и verification boundary.
- **L4:** [реальный package generator](/Users/alexagizim/OpenAI/aosedge-sdv-demo/apps/demo-orchestrator/src/aosedge_demo_orchestrator/service_packages.py:106)
  — contract-driven quotas/permissions/bootstrap; release/signing entry в том же файле.
- **L5:** [permission/token logic](/Users/alexagizim/OpenAI/aos-vehicle-platform/authorization/aos-kuksa-compat/src/core.cpp:209)
  и [IamClient interface](/Users/alexagizim/OpenAI/aos-vehicle-platform/authorization/aos-kuksa-compat/include/kac/core.hpp:45)
  — фактическая граница переносимости identity binding.
- **L6:** [VDP runtime interfaces](/Users/alexagizim/OpenAI/aos-vehicle-platform/meta-aos-vehicle-platform/recipes-aos/aos-servicemanager/files/systemd-slot-component/runtime.hpp:19),
  [transaction implementation](/Users/alexagizim/OpenAI/aos-vehicle-platform/meta-aos-vehicle-platform/recipes-aos/aos-servicemanager/files/systemd-slot-component/runtime.cpp:550)
  и [ADR](/Users/alexagizim/OpenAI/aos-vehicle-platform/docs/decisions/0001-service-manager-component-runtime.md:17)
  — наш plugin и его связь с AosCore.
- **L7:** [VM baseline](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/qualification/current-baseline.md:23)
  и [Pi planned update sequence](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/aosedge-pi-component-inventory.md:521)
  — разные среды и квалификационные границы.
- **L8:** [guest update design](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/google-sdv-guest-updates-20261118.md:82)
  — неготовый platform-to-native update binding и нативный A/B остаток.
- **L9:** [inventory-only limitation](/Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/aosedge-cockpit-component-inventory-20261118.md:62)
  — запрет mutation вместо installer; HAR не входит в базовый OTA scope.
- **L10:** [service publication](/Users/alexagizim/OpenAI/aosedge-sdv-demo/apps/demo-orchestrator/src/aosedge_demo_orchestrator/service_publication.py:91),
  [component API](/Users/alexagizim/OpenAI/aosedge-sdv-demo/apps/demo-orchestrator/src/aosedge_demo_orchestrator/component_cloud.py:146)
  и [signing decision](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/architecture/decisions/0016-unsigned-packages-and-session-scoped-signing.md:17).
- **L11:** [runtime input tests](/Users/alexagizim/OpenAI/aosedge-sdv-demo/tests/test_service_runtime_inputs.py:17)
  и [publication contract tests](/Users/alexagizim/OpenAI/aosedge-sdv-demo/tests/test_artifact_publication_profile.py:25)
  — существующие fixtures, не новый PASS этого исследования.
- **L12:** [scaffold boundary](/Users/alexagizim/OpenAI/brake-health-service/packaging/aos/README.md:6)
  — старый YAML нельзя считать текущей конфигурацией продукта.

Публичные первичные источники, проверены 19 ноября 2026 года:

- **A1:** [Aos Service Manager][aos-sm] и [Launcher][aos-launcher] — runtime,
  resources, IAM integration и extension point.
- **S1:** [Sibros APIs & SDKs][sibros-sdk] — POSIX/Android SDK, custom installers,
  startup/policy inputs, cloud APIs и provisioning. Это описание возможностей,
  не доказательство совместимости с нашей KUKSA-моделью.
- **S2:** [Sibros Android integration][sibros-android], 15 мая 2024 — Update Engine,
  APK/APEX paths, reference/build/policy integration и Device SDK. Конкретный
  Android/Xen target всё равно нуждается в проверке.
- **S3:** [Sibros Embedded Linux OTA][sibros-linux], 6 декабря 2023 — system-specific
  integration и custom update sequences; не обещание готового VDP plugin.
- **S4:** [Sibros vehicle modeling][sibros-model] — existing model/package target mapping.

У сайта Sibros отдельные прямые URL сейчас возвращают краткую оболочку страницы;
содержательные SDK/Android разделы прочитаны также через индексированный текст
официальных страниц. Это дополнительная причина проверять актуальный OEM SDK,
а не превращать продуктовую страницу в заключение о его точном API.

Ревизии трёх основных source owners при чтении: `aosedge-sdv-demo d5923748ba3e`,
`aos-vehicle-platform 81d098e5a958`, private Pi worktree `1eec5875a20e`.
У интеграционного demo и private worktree есть локальные изменения; снимок выбранных
несекретных файлов и ledger сохранены в [JSON-приложении](oem-cockpit-platform-adapter-audit.json).
Проверены арифметика, границы повторного счёта и локальные ссылки. Новые builds,
hardware/cloud campaigns и квалификация Sibros SDK не выполнялись.

[aos-sm]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/
[aos-launcher]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/launcher
[sibros-sdk]: https://sibros.tech/products/developers/apis-sdks
[sibros-android]: https://sibros.tech/post/sibros-and-android-integrations-capabilities
[sibros-linux]: https://sibros.tech/post/inside-automotive-technology-overcoming-ota-challenges-for-embedded-linux-systems
[sibros-model]: https://sibros.tech/resource-center/vehicle-modeling
