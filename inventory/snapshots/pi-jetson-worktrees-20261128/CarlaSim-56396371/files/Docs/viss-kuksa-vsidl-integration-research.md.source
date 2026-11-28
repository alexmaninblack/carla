<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# VSIDL в демо AosEdge с VISS и KUKSA

25 ноября 2026 года. Исследование; реализация и состояние стенда не менялись.

**Поддержку VSIDL имеет смысл развивать на границе с Google SDV.**
Сохранить VISS/VDP/KUKSA для источников и Linux-сервисов, а выбранные
результаты публиковать через штатные Google SDV Comms в DomM и DomA.
Для демо лучший следующий шаг — уже предусмотренный Vehicle Health:
подтверждённые Gateway рекомендации Brake/Tire в DriverUI.
[Принятая архитектура][demo-decision], [пакет Vehicle Health][demo-health].

Это продолжение существующей интеграции. По журналу квалификации
скорость уже прошла из CARLA через VISS, VDP и KUKSA в Google Publisher,
Data Tunnel, HAR и AAOS. Новый интерфейс Vehicle Health пока имеет статус
**Planning only**, а необходимый `Advisory.ActiveDecision` — **Proposed**.
Их готовность нельзя выводить из успешной передачи скорости.
[Результат передачи скорости][demo-data], [контракт активного решения][demo-active].

## Что именно сравниваем

| Элемент | Роль | Что требуется в нашем демо |
| --- | --- | --- |
| VSS | Имена и смысл автомобильных данных: типы, единицы, структура | Сохранить согласованные профили и OEM-расширения |
| VISS | Доступ к автомобильным данным через Get/Set/Subscribe | Сохранить существующий контракт Vehicle Gateway |
| KUKSA Databroker | Локальный брокер VSS-данных для приложений | Сохранить текущий `kuksa.val.v1` и IAM-интеграцию |
| VSIDL | Описание сервисов и связей в Google SDV поверх protobuf | Описать выбранный Google-интерфейс и сгенерировать bindings |
| SDV Comms | Исполнение коммуникаций: discovery, Data Tunnel/RPC, авторизация | Использовать установленный Google runtime в DomM/DomA |

VSS задуман независимо от транспорта и сериализации. VSIDL описывает
protobuf-типы, публикации/подписки и RPC между service bundles; VSIDLC
генерирует код регистрации и взаимодействия с SDV middleware.
Следовательно, VSS и VSIDL могут сосуществовать: первый задаёт семантику
данных, второй — Google-контракт их потребления.
[COVESA VSS][vss], [Google VSIDL overview][g-vsidl].

В нашем коде «VISS KUKSA» — два участка: VDP принимает CARLA VISS 3.1
с выбранной VSS 6.0-compatible проекцией и пишет в KUKSA Databroker
0.5.0 с VSS 5.0 через `kuksa.val.v1`. Одинаковое имя сигнала ещё не
доказывает совпадение версий и семантики. Добавление VSIDL не требует
одновременно менять Databroker, SDK или эти профили.
[Реализация и ограничения VDP][demo-vdp].

Файл `.vsidl` сам по себе не создаёт сетевую совместимость. Сериализация
protobuf и успешный обычный gRPC-вызов также не доказывают прохождение
Google discovery, permissions и Data Tunnel. VSIDL не заменяет брокер
KUKSA и не переносит автоматически правила freshness, lease или
подтверждения бизнес-операции. Это вывод из разделения контрактов и
runtime в документации Google и нашего VDP.
[Логическая архитектура Google][g-logical], [VDP][demo-vdp].

## Что у нас уже есть

Принятое размещение и проверенный для скорости путь:

```mermaid
flowchart LR
    C[CARLA / Vehicle Gateway] -->|VISS| V[VDP в DomD]
    V --> K[KUKSA в DomD]
    K -->|VAL v1: read| B[DomD reader / gRPC client]
    B -->|private vehicle-data link| P[Google Publisher в DomM]
    P -->|SDV Comms / Data Tunnel| H[HAR в DomM]
    P -->|SDV Comms / Data Tunnel| G[IVI Gateway / VHAL в DomA]
```

На квалификации 14 ноября reader с точным IAM-разрешением
`read:Vehicle.Speed` передал 155 обновлений за 36 секунд. HAR обработал
`19.367035` km/h, AAOS VHAL — `5.379732` m/s: значения совпали после
пересчёта. При остановке источника KUKSA отметил недоступность, reader
остановил публикацию и затем возобновил её без перезапуска Publisher
или гостей. Это историческое подтверждение конкретного пути;
повторной проверки работающего стенда в этом исследовании нет.
[Запись квалификации][demo-data].

У этой проверки есть существенная граница: исходный Google speed payload
не содержит времени источника и validity. Остановка reader ещё не
доказывает, что оба UI вовремя перестали показывать последнее значение.
Необходимо закрыть именно поведение потребителей при потере источника,
сохранив действующий Google speed contract совместимым.
[Signal and lifecycle contracts][demo-data].

В HAR updater также уже используется сгенерированный Rust RPC `Client`
с `sdv_comms` и `sdv_mw_rs_sdv_comms`. Это второй пример применения
Google service interfaces в нашей интеграции, но он не реализует
новый автомобильный каталог.
[Зависимости updater][demo-updater-build], [клиент updater][demo-updater-code].

## Польза и варианты

| Вариант | Результат | Оценка для текущего демо |
| --- | --- | --- |
| Развивать OEM publisher в DomM и reader в DomA | Управляемые Aos-сервисы дают результаты Google-потребителям через штатные Comms | Рекомендуется; соответствует принятой архитектуре |
| Сделать общий адаптер всего VSS-каталога | Большое число автоматически созданных Google-интерфейсов | Отложить до появления повторяющихся потребителей и согласованных правил mapping |
| Подключить Linux/Aos-сервис напрямую к Google Comms | Убрать часть промежуточного преобразования | Отдельное исследование порта; текущий стенд этот вариант исключает |
| Перенести Brake/Tire в Google service bundles | Бизнес-логика и lifecycle становятся Google-native | Другая цель: для чтения результатов в DriverUI перенос не требуется |

Рекомендованный вариант даёт видимый смысл демо: Brake/Tire остаются
независимо управляемыми Aos-сервисами, а Google-кокпит получает их
результат через собственный типизированный интерфейс. Снижается число
отдельных прикладных интеграций внутри Google-домена. Появляется
возможность проверять совместимость reader/publisher и доступ к точному
типу сообщения и topic. Конкретные выгоды по latency, CPU или памяти
потребуют измерений; это исследование их не устанавливает.
[Vehicle Health][demo-health], [Google authorization][g-auth].

Открытый код Google доступен, но в просмотренном Comms context,
включая закреплённую стендом ревизию
`7ab87b58959e638fc9f1e5a5860cfed20ed29cab`, есть зависимости от
`libbinder_rs`, `libbinder_tokio_rs` и SDV AIDL-интерфейсов. Документированный
VSIDLC workflow использует AOSP/Soong, `Android.bp`, Rust middleware
и APEX-конфигурацию. Компиляция protobuf для Linux не переносит эти
зависимости и системных агентов.
[Закреплённый Comms context][g-comms-context], [VSIDLC workflow][g-codegen].

Из этого нельзя заключать, что отдельный Linux-порт невозможен.
Практический вывод уже: он не является готовым способом «добавить
VSIDL в контейнер Aos». Для нашего сценария существующая DomM даёт
место исполнения Google-части без такого порта. Принятое решение
отдельно запрещает автоматически вводить Linux Comms port, дополнительную
Core VM, Android runtime container или SOME/IP-переходник.
[Решение о размещении][demo-decision].

Готовый поддерживаемый KUKSA↔VSIDL bridge не подтверждён просмотренными
официальными материалами и исходниками. Рассчитывать следует на нашу
узкую интеграцию. Поиск не доказывает отсутствия всех сторонних решений.

## Как реализовать следующий сценарий

### 1. Зафиксировать результат Vehicle Health

Не менять текущую управляющую цепочку:

```text
Brake / Tire → KUKSA → VDP → Vehicle Gateway
```

Для отображения использовать отдельную проекцию действующего решения:

```text
Gateway ActiveDecision + Availability
    → разрешённый vehicle-data путь и private ingress
    → OEM publisher в DomM
    → типизированный SDV Comms Data Tunnel topic
    → авторизованный DomA reader
    → Vehicle Health card в DriverUI
```

Именно этот read path предусмотрен пакетом DriverUI. Не следует
предполагать, что новый `ActiveDecision` уже находится в KUKSA или
доступен в текущем VDP V3. Его перенос, разрешения и совместимость
источника, provider и consumer должны быть закрыты в соответствующем
пакете реализации. Замороженный VDP-профиль нельзя расширять неявно.
[Vehicle Health][demo-health], [ActiveDecision integration][demo-active],
[профили VDP][demo-vdp].

Первым содержательным условием является реализация предлагаемого
read-only `Advisory.ActiveDecision` для Brake и Tire. Текущий
`GatewayStatus` описывает последний status event: новый `REJECTED`
может сосуществовать с прежней активной рекомендацией. Его `requestId`
и время нельзя выдавать за идентичность и время действующего решения.
Новый projection собирает текущую lease в Gateway на одной границе
чтения. При readback установленного Gateway 22 ноября предложенных
путей в бинарнике не было.
[Проверенное поведение и предлагаемый контракт][demo-active].

### 2. Описать небольшой OEM-каталог

Создать protobuf snapshot и VSIDL-декларации publisher/subscriber
по существующему work packet. Snapshot содержит два независимо
валидных результата — Brake и Tire. Тип, topic и compatibility rules
фиксируются вместе с контрактом; этот документ не назначает им новые
публичные имена или номера protobuf-полей.
[Контракт Vehicle Health][demo-health].

| Содержимое | Требуемая семантика |
| --- | --- |
| Unit, run, source generation и ordered revision | Старые сессии, дубликаты и переставленные сообщения не возвращают очищенную рекомендацию |
| Decision/request identity, `appliedAt` | Только подтверждённое Gateway действующее решение |
| Recommendation и reason | Строгий mapping разрешённых значений Brake/Tire |
| `activeUntil` | Эффективная expiry из Gateway; bridge не продлевает lease |
| Source freshness, clear/unavailable/uninitialized | Отсутствие связи не превращается в подтверждение «рекомендаций нет» |
| Readiness | Отдельна от существования рекомендации и её lease |

Публиковать полный snapshot при изменении и с ограниченным refresh,
включая clear. Повторная публикация не обновляет время исходного
решения. Reader самостоятельно убирает просроченное или недостоверное
состояние даже без следующего сообщения. После boot/reconnect и смены
Unit/run требуется подтверждённо текущий snapshot. Межмашинное время,
допустимый clock skew и таймауты должны соответствовать договорённости
Gateway/consumer; произвольные новые численные лимиты здесь не вводятся.
[Правила freshness и expiry][demo-health], [Gateway lease][demo-active].

### 3. Собрать Google-часть в существующем runtime

На стороне DomM потребуются каталог `.proto`/`.vsidl`, build targets,
сгенерированные bindings, Rust publisher, bundle manifest, orchestration
и permission policies. Использовать закреплённые исходники и тёплый
ARM64 builder. Официальный workflow — `m vsidlc`, затем генерация
middleware и сборка нужного сервиса/APEX. Параметры генератора проверяются
по нашей закреплённой версии до изменения каталога.
[Генерация middleware][g-codegen], [source audit стенда][demo-source-audit].

В DomA сначала проверить поддержанный способ доступа DriverUI.
Официальный IVI Gateway позволяет Java/Kotlin-приложениям и native
сервисам обращаться к SDV Comms; native API использует Binder.
Наличие этого пути в документации не означает, что соответствующий
binding уже включён и разрешён в нашем DriverUI product. Использовать
поддержанный build binding, а если он не подходит — предусмотренный
work packet узкий OEM reader с локальным read interface только для
DriverUI. Не предполагать автоматически наличие Java codegen в VSIDLC:
документированный генератор middleware ориентирован на Rust.
[IVI Gateway][g-ivi], [VSIDLC][g-codegen], [DomA work packet][demo-health].

### 4. Закрыть обе границы доступа

KUKSA reader получает только необходимые read permissions через
существующий Aos IAM. Путь новых Gateway leaves требует точных VISS
read grants. Приватный ingress DomD→DomM должен ограничивать caller,
link и допустимые сообщения: Google Comms ACL не защищает этот вход
автоматически. Не создавать второй platform VISS session без проверки
существующего admission contract.
[Текущая архитектура доступа][demo-decision], [Gateway readback][demo-active].

В Google-домене нужны разрешения publisher/subscriber для точного
message/topic, product/app authorization и подписанные VM permissions
там, где их требует закреплённая сборка. Разрешение от Aos IAM не
является Google permission. Пакет Health уже требует отрицательные
проверки обеих сторон.
[Google authorization model][g-auth], [Vehicle Health][demo-health].

### 5. Сохранить владельцев lifecycle и обновлений

Aos управляет Linux-сервисами и VDP; Google LCM/Orchestrator — publisher
в DomM. Google-часть остаётся в совместимом подписанном APEX. AosEdge
может доставлять квалифицированный DomM payload через существующую
интеграцию с Google Update Manager. Для DriverUI и reader пакет
предусматривает заранее подготовленный подписанный DomA system image.
DomM APEX и DomA system image имеют отдельную активацию.
[План обновлений][demo-runtime], [Vehicle Health packaging][demo-health].

Зафиксировать матрицу совместимых DomA, publisher, protobuf/VSIDL,
VDP и Health releases. Google отдельно различает передачу байтов и
сохранение поведения после изменения каталога. Нельзя считать
любое protobuf-изменение безопасным или ожидать атомарного обновления
двух VM. Новые типы/topic должны применяться поэтапно с проверенным
старым и новым reader, когда требуется совместное существование версий.
[VSIDL compatibility guidelines][g-compat].

## Что подтвердить до заявления о готовой поддержке

Это предлагаемый порядок квалификации в рамках уже описанного work
packet; в текущем исследовании он не выполнялся.

1. **Контракт и build:** bindings на закреплённых версиях; строгий mapping;
   неизвестные enum, missing records, clear и uninitialized.
2. **Доверие:** разрешённые и запрещённые reader/publisher, VISS leaves,
   private ingress, VM/app policies. Без расширения общих прав.
3. **Состояние:** accepted SET → rejected другой SET сохраняет прежнее
   действующее решение; независимый Reset Brake/Tire; expiry без новых
   сообщений; duplicates, out-of-order и старый run не восстанавливают card.
4. **Отказы:** source loss, bridge/publisher/reader restart, reconnect,
   clock skew; свежесть не восстанавливается повторением старого payload.
   Проверить зависимость IVI delivery от DomM restart.
5. **Физический результат:** реальные Brake/Tire maneuvers → Gateway
   decision → полученный snapshot → card на cluster одновременно с
   media/Maps. HAR heartbeat/fallback и protected telltales проверяются
   независимо от исправности health feed.
6. **Эксплуатация:** квалифицированная доставка DomM APEX, native version
   readback, сохранность DomA/CarPlay, восстановление и повторяемость.
   Измерить gateway-to-display, stale-to-hidden, CPU и memory.

Перечень основан на [Vehicle Health qualification][demo-health],
[Gateway interoperability][demo-active] и [vehicle-data acceptance][demo-data].

## Рекомендация для продукта

Позиционировать результат как **OEM vehicle services под управлением
AosEdge, доступные Google SDV через VSIDL/SDV Comms**. Это демонстрирует
взаимодействие двух сред и сохраняет прикладную логику переносимой:
Google adapter зависит от Google runtime, Brake/Tire — от своих
согласованных vehicle-data contracts. Та же архитектурная граница
позволяет независимо исследовать адаптер для другого cockpit stack;
это возможность развития, а не уже доказанная совместимость.

Приоритеты: закрыть source-loss semantics существующей скорости и
реализовать запланированный Vehicle Health interface. Общий
VSS→VSIDL generator имеет смысл оценивать после второго повторяющегося
сценария. Подключение команд/актуаторов потребует отдельного контракта
полномочий, подтверждения, идемпотентности и допустимых режимов;
read-only Health pilot не предоставляет такой возможности автоматически.

Исследование включает актуальную документацию Google/COVESA/KUKSA,
выборочные открытые build definitions, принятые решения и сохранённые
результаты демо. Проверены локальные ссылки и оформление документа.
VSIDLC, сборки, тесты и стенд не запускались. Реализация, измерения
и аппаратная квалификация остаются работой соответствующего пакета.

[vss]: https://github.com/COVESA/vehicle_signal_specification
[g-vsidl]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl
[g-logical]: https://source.android.com/docs/automotive/sdv/core-areas/what-service
[g-codegen]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/generate-middleware
[g-auth]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/overview
[g-comms-context]: https://android.googlesource.com/platform/system/software_defined_vehicle/middleware/+/7ab87b58959e638fc9f1e5a5860cfed20ed29cab/sdv_comms/ctx/Android.bp
[g-ivi]: https://source.android.com/docs/automotive/sdv/sdv-gateway-on-ivi
[g-compat]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/vsidl
[demo-decision]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/decisions/0005-media-hosted-vehicle-data-publisher.md
[demo-data]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/media-vehicle-data-plan.md
[demo-vdp]: /Users/alexagizim/OpenAI/aos-vehicle-platform/providers/carla-viss-kuksa/README.md
[demo-health]: hardware-stand-driverui-vehicle-health-work-packet.md
[demo-active]: hardware-stand-gateway-active-advisory-contract.md
[demo-runtime]: hardware-stand-update-runtime-plan.md
[demo-source-audit]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/platform/manifests/media-vehicle-data-preparation.json
[demo-updater-build]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/platform/overlays/har-update-client/Android.bp
[demo-updater-code]: /Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/platform/overlays/har-update-client/src/main.rs
