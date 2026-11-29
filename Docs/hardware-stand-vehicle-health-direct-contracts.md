<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Контракты прямого потока Vehicle Health

26 ноября 2026 года. **Проект v1 для рассмотрения.** Имена, поля и
численные параметры ниже предложены для нового профиля демо; это не
описание уже реализованных интерфейсов. [Архитектура и ответственность][architecture].

## Состав контрактов

| Контракт | Производитель | Потребитель | Назначение |
| --- | --- | --- | --- |
| C0 SourceContext | OEM platform integration | Health services, Bridge, затем Publisher/Reader | Общая привязка к Unit, Node и run |
| C1 HealthState | Отдельный Brake/Tire service | KUKSA → Bridge | Текущее доменное состояние одного сервиса |
| C2 Health relay | Bridge в DomD | Publisher в DomM | Защищённая доставка двух независимых State |
| C3 SDV Health view | Publisher | Reader в DomA | Pub/Sub и read-only bootstrap snapshot |
| C4 Reset result | Health service | Demo Control/backend и наблюдатели C1–C3 | Коррелированный сброс собственной модели |

Общая семантика C1 одна для KUKSA JSON и protobuf. Адаптер не заменяет
исходные timestamps, рекомендации, идентичность или expiry. Новые
transport fields находятся только в C2/C3 envelopes.

## Общие правила представления

- `schemaVersion` v1 равен `1`. Нулевые enum `UNSPECIFIED` не являются
  допустимым текущим состоянием.
- Время — UTC RFC 3339 с миллисекундами; в protobuf —
  `google.protobuf.Timestamp`. Произвольные локальные time strings запрещены.
- Все `uint64` в JSON — десятичные строки без знака и ведущих нулей,
  кроме значения `"0"`. В protobuf — `uint64`. Сравнение численное.
- UUID — canonical lowercase. Native Aos IDs остаются opaque nonempty
  strings до 128 UTF-8 bytes; не заменяются отображаемыми названиями.
- Один JSON leaf — один UTF-8 object, canonical RFC 8785, не более 4096
  bytes. Неизвестные JSON fields и несогласованные enum combinations
  делают запись невалидной. Каталог создаётся платформой заранее.
- Поля с допустимым `null` обязательны в JSON; protobuf сохраняет
  соответствующее presence. Отсутствие не превращается в нулевое время
  или в `NONE`.

## C0 SourceContext

Платформа публикует sensor current value
`Vehicle.OEM.SourceContext`, datatype `string`. Это отдельный новый
OEM leaf. Health-сервисы и Bridge получают только его чтение.

`SourceBinding` имеет поля:

| Поле | Тип | Семантика |
| --- | --- | --- |
| `unitId` | string | Native Unit, выбранный commissioning/attachment |
| `nodeId` | string | Ожидаемый Pi Main Node |
| `runId` | UUID | Текущий CARLA run |
| `contextId` | UUID | Идентификатор конкретного подключения источника |
| `contextGeneration` | uint64 | Монотонное поколение подключения для Unit |

`SourceContext` содержит `schemaVersion`, `unitId`, `nodeId`,
`contextGeneration`, `active`, nullable `runId`, `contextId`,
`firstFrameAt`, а также `observedAt` и `validUntil`.
Для active context все nullable поля заполнены; для inactive они `null`.
Только active, свежий C0 устанавливает `SourceBinding` для C1.

Context generation хранится платформой устойчиво и повышается перед
detach и перед новым attachment. При потере его persistent state
платформа требует нового управляемого binding; молча начинать счётчик
сначала в прежнем Unit нельзя. Bridge не создаёт run/context из Health
payload и не принимает их по URL от приложения.

Порядок source handover:

1. Опубликовать inactive context с новым поколением и инвалидировать
   старую телеметрию.
2. Подготовить новое поколение и первый полный frame нового источника.
3. Опубликовать active C0 с `firstFrameAt` этого frame.
4. Health-сервис читает C0 до и после получения требуемых входов.
   Оба чтения должны давать один свежий active binding; timestamps
   входов должны быть не раньше `firstFrameAt` и удовлетворять своему
   signal profile. Нельзя предполагать атомарность всех KUKSA leaves.
5. Bridge проверяет C1 против текущего C0 ещё раз перед передачей.

C0 heartbeat подтверждает действительность attachment, а не свежесть
телеметрии или выполненной оценки. Frozen telemetry не становится
свежей из-за нового C0 heartbeat.

## C1 Публикация состояния в KUKSA

| Производитель | Leaf | Entry type и используемое поле |
| --- | --- | --- |
| Brake Health | `Vehicle.OEM.BrakeHealth.State` | sensor, `datapoint` current value |
| Tire Health | `Vehicle.OEM.TireHealth.State` | sensor, `datapoint` current value |

Это State sensors, не actuator targets и не запросы на внешнее
применение. Успешный KUKSA `Set` подтверждает публикацию записи в broker;
он не подтверждает доставку в DomM или показ на cluster.

### Поля HealthState

Каждому полю в таблице назначен предлагаемый protobuf field number.
JSON использует те же имена. Package общего типа:
`org.aosedge.vehicle.health.v1`.

| № | Поле | Тип | Правило |
| --- | --- | --- | --- |
| 1 | `schemaVersion` | uint32 | Только 1 |
| 2 | `kind` | enum | `BRAKE` или `TIRE`, строго по leaf/topic |
| 3 | `context` | SourceBinding | Совпадает с active C0 |
| 4 | `producerInstance` | ProducerInstance | Native `serviceId`, `subjectId`, `instanceIndex`, `instanceId` |
| 5 | `serviceVersion` | string | Фактическая package version, provenance |
| 6 | `modelVersion` | string | Версия модели/калибровки из qualified package |
| 7 | `producerGeneration` | uint64 | Устойчиво увеличивается перед каждым стартом producer |
| 8 | `sequence` | uint64 | С 1, строго растёт на каждую новую публикацию в generation |
| 9 | `emittedAt` | Timestamp | Время новой публикации producer |
| 10 | `availability` | enum | `INITIALIZING`, `READY`, `UNAVAILABLE`, `FAULTED` |
| 11 | `assessmentState` | enum | `NOT_EVALUATED`, `ASSESSED` |
| 12 | `recommendation` | enum | `NONE`, `BRAKE_INSPECTION`, `TIRE_INSPECTION`, `TIRE_REPLACEMENT` |
| 13 | `reason` | enum | Согласованная причина из таблицы ниже |
| 14 | `assessmentId` | nullable UUID | Заполнен только для `ASSESSED` |
| 15 | `assessedAt` | nullable Timestamp | Момент оценки, не heartbeat |
| 16 | `inputObservedAt` | nullable Timestamp | Самый ранний timestamp среди последних обязательных входов текущей проверки |
| 17 | `inputValidUntil` | nullable Timestamp | Минимальный expiry обязательных входов по qualified signal profile |
| 18 | `validUntil` | Timestamp | Ограниченный срок пригодности State |
| 19 | `lastResetId` | nullable UUID | Последний действительно применённый Reset в этом context |

`SourceBinding` protobuf fields 1–5 соответствуют порядку его таблицы.
`ProducerInstance` fields 1–4: `serviceId` string, `subjectId` string,
`instanceIndex` uint32, `instanceId` string. Native identity и версия
в payload служат корреляции; авторизация исходит из IAM/KUKSA, а не
из заявленного приложением имени или номера release.

### Допустимые состояния

| Случай | availability | assessmentState | recommendation | reason |
| --- | --- | --- | --- | --- |
| Запуск | INITIALIZING | NOT_EVALUATED | NONE | STARTING |
| Данные пригодны, оценки ещё нет | READY | NOT_EVALUATED | NONE | NOT_EVALUATED |
| Оценка выполнена без рекомендации | READY | ASSESSED | NONE | NONE |
| Brake recommendation | READY | ASSESSED | BRAKE_INSPECTION | PREDICTED_BRAKE_DEGRADATION |
| Tire recommendation | READY | ASSESSED | TIRE_INSPECTION или TIRE_REPLACEMENT | PREDICTED_TIRE_WEAR |
| Применён Reset | READY или UNAVAILABLE | NOT_EVALUATED | NONE | RESET |
| Нет пригодных входов | UNAVAILABLE | NOT_EVALUATED | NONE | SOURCE_UNAVAILABLE, INPUT_STALE, INVALID_INPUT или CONTEXT_CHANGED |
| Внутренняя ошибка | FAULTED | NOT_EVALUATED | NONE | MODEL_UNAVAILABLE или INTERNAL_ERROR |

Для `ASSESSED` обязательны assessment identity/time и input timestamps;
для `NOT_EVALUATED` assessment identity/time равны `null`. Nullable input
fields допускаются только когда соответствующие входы ещё не установлены
либо невалидны. Non-ready State не переносит прежнюю рекомендацию как
текущую; прежняя оценка может оставаться в истории сервиса/backend.
Для `READY` оба input fields обязательны и должны быть пригодны.

Producer публикует изменение состояния и heartbeat при неизменной
оценке. Heartbeat меняет `sequence`/`emittedAt`, но не создаёт новое
`assessmentId`/`assessedAt`. Продлевать пригодность оценки можно только
после проверки актуальных входов и применимости модели к текущему run.
Для `READY` State:

```text
validUntil <= min(emittedAt + stateValidity, inputValidUntil)
```

При потере входов публикуется non-ready State. При остановке процесса
последнее значение в KUKSA истекает без дополнительного сообщения.
`producerGeneration` хранится в private persistent service data и не
сбрасывается операторским Reset или package update. Sequence хранится
в памяти generation. Потеря generation state требует нового managed
binding; принимать перезапущенный счётчик как прежнего producer нельзя.

Generation store принадлежит logical slot `(Unit, kind)` и сохраняется
при смене package/native process instance. Его привязка к persistent
Aos data должна быть подтверждена при реализации. В профиле допускается
ровно один активный producer каждого kind, с affinity на Pi Main Node;
дополнительные экземпляры не получают право публикации этого slot.

### Права публикации

Для ресурса IAM `kuksa` предлагается новый режим `p`:

| IAM mode | KUKSA scope | Ограничение |
| --- | --- | --- |
| `r` | `read:<exact-path>` | Как в текущей интеграции |
| `rw` | `actuate:<exact-path>` | Прежняя семантика, не используется для новых State |
| `p` | `provide:<exact-State-path>` | Только новый qualified Health publisher profile и собственный leaf |

Helper получает разрешения из native IAM при issue/renewal и проверяет
конечное соответствие kind/owner/path по OEM integration manifest.
Caller не выбирает scope, owner или signing input. Режим `p` не выдаёт
`create`, wildcard, публикацию peer State, телеметрии или SourceContext.
Краткоживущий Service JWT остаётся отдельным от VDP Provider credential.
Это **проект расширения**, отсутствующий в нынешнем helper.
[Текущее mapping][current-auth].

### Пример Brake State

Пример содержит условные идентификаторы, не данные работающего Unit.

```json
{
  "schemaVersion": 1,
  "kind": "BRAKE",
  "context": {
    "unitId": "test-unit-example",
    "nodeId": "pi-main-example",
    "runId": "00000000-0000-4000-8000-000000000001",
    "contextId": "00000000-0000-4000-8000-000000000002",
    "contextGeneration": "12"
  },
  "producerInstance": {
    "serviceId": "brake-service-id-example",
    "subjectId": "brake-subject-id-example",
    "instanceIndex": 0,
    "instanceId": "brake-instance-id-example"
  },
  "serviceVersion": "30.0.0",
  "modelVersion": "brake-model-example",
  "producerGeneration": "7",
  "sequence": "142",
  "emittedAt": "2026-11-26T14:00:00.000Z",
  "availability": "READY",
  "assessmentState": "ASSESSED",
  "recommendation": "BRAKE_INSPECTION",
  "reason": "PREDICTED_BRAKE_DEGRADATION",
  "assessmentId": "00000000-0000-4000-8000-000000000003",
  "assessedAt": "2026-11-26T13:59:58.000Z",
  "inputObservedAt": "2026-11-26T13:59:59.900Z",
  "inputValidUntil": "2026-11-26T14:00:04.900Z",
  "validUntil": "2026-11-26T14:00:03.000Z",
  "lastResetId": null
}
```

Для wire JSON этот object canonicalized перед публикацией; indentation
выше оставлен для чтения.

## C2 Bridge и Publisher

OEM ingress использует обычный gRPC/protobuf с mTLS, а не публичный
VSIDL endpoint. Предлагаемый service:
`org.aosedge.vehicle.health.ingress.v1.HealthRelay`. Listener разрешён
только на private DomD–DomM link; адрес/порт берутся из product manifest.

Сервер проверяет доверенную цепочку и роль клиента Bridge, разрешённые
Unit/Node, а Bridge проверяет identity сервера Publisher. Provisioning
назначает отдельную интеграционную identity; токены KUKSA и `AOS_SECRET`
не передаются в DomM. Google mesh authorization применяется уже после
этой границы и сама по себе ingress не защищает.

### OpenRelay

Запрос содержит `schemaVersion`, `bridgeInstanceId` UUID, устойчиво
возрастающий на каждом запуске `bridgeGeneration`, возрастающий в нём
`openSequence` и свежий `SourceContext`, прочитанный Bridge из KUKSA.
Ответ содержит новый `relaySessionId` UUID и `publisherEpoch` UUID.

Publisher держит максимум одну active relay session для разрешённого
Unit/Node. Новый authenticated session инвалидирует старый. Publisher
сохраняет high-water context generation для Unit между собственными
рестартами; меньший context generation отвергается. При том же поколении
должен совпадать весь binding. Новый session начинает с пустого cache.
В пределах текущего Publisher epoch tuple `(bridgeGeneration, openSequence)`
тоже только растёт: меньший OpenRelay отвергается, точный повтор с теми
же bytes возвращает прежний session и не очищает cache повторно.
При неоднозначном timeout Bridge повторяет тот же OpenRelay, а не
создаёт конкурирующие sessions. После нового Publisher epoch он
подтверждает текущий C0 и открывает новый session.

Producer high-water tuples текущего context сохраняются между relay
sessions, даже когда display cache очищен. Reconnect не разрешает
снова принять более старую оценку. Между Publisher restarts сохраняются
context и bridge-generation high waters; восстановление самих оценок
выполняется только свежим чтением через Bridge. Retired relay sessions
не могут возобновить публикацию.

### PushSnapshot

Запрос содержит session ID, возрастающий `relaySequence`, актуальный C0
и ровно два именованных slot: `brake` и `tire`. Каждый slot содержит
ровно один вариант: `stateJson` bytes с исходным canonical C1 либо
`sourceReadOutcome` из `NOT_SEEN`, `NOT_AVAILABLE`, `STALE`, `INVALID_STATE`.
Bridge не сериализует payload заново; Publisher проверяет исходные bytes
и переводит C1 в typed C3. Это полный текущий snapshot,
а не очередь старых событий. Absent slot — ошибка envelope.

Publisher проверяет session, certificate binding, C0, обе записи и
их temporal/order rules. Невалидный envelope/context отвергает запрос
целиком. Невалидный slot инвалидирует только соответствующий Health view;
peer продолжает обрабатываться. Запрос с inactive C0 снимает оба views
и сохраняет новое поколение detach; Health payload в нём не допускается.

Ответ содержит `relaySequence`, per-slot outcome и `publisherEpoch`.
Outcomes: `ACCEPTED`, `DUPLICATE`, `REJECTED_STATE`. Envelope errors
возвращают gRPC error с конечным reason: `UNAUTHORIZED`, `BAD_SESSION`,
`CONTEXT_MISMATCH`, `CONTEXT_ROLLBACK`, `INVALID_SCHEMA`, `STALE`, `REPLAY`.
ACK подтверждает приём/валидацию relay, но не бизнес-применение и не UI.

Bridge держит только последний snapshot и максимум один in-flight RPC.
Он передаёт изменения и heartbeat, объединяет промежуточные повторы,
использует bounded retry и не воспроизводит backlog после reconnect.
Повтор одного relaySequence допустим только с byte-equivalent payload.
Новый relaySequence с прежними C1 bytes обновляет лишь liveness связи.

В каждом slot порядок C1 — лексикографическая пара
`(producerGeneration, sequence)` в текущем context. Меньшая пара
отвергается; равная с теми же bytes идемпотентна; равная с изменёнными
bytes — `REPLAY`. Greater generation допустима после полной валидации.
High-water для producer не уменьшается при temporary unavailability.
Source timestamps и `validUntil` при relay не обновляются.

## C3 Publisher и Reader

### Google catalog

| Элемент | Предлагаемое значение |
| --- | --- |
| Package общих types | `org.aosedge.vehicle.health.v1` |
| Service bundle | `org.aosedge.vehicle.health.publisher.VehicleHealthPublisher` |
| APEX package | `org.aosedge.vehicle.health.publisher` |
| Тип сообщения | `org.aosedge.vehicle.health.v1.HealthView` |
| Brake topic | `aosedge-brake-health-v1` |
| Tire topic | `aosedge-tire-health-v1` |
| Read-only RPC service | `org.aosedge.vehicle.health.v1.VehicleHealthRead` |
| RPC channel | `aosedge-vehicle-health-v1` |
| RPC method | `GetSnapshot` |

Publisher/subscriber declarations ссылаются на общий protobuf catalog.
Generated bindings собираются совместимым закреплённым VSIDLC. Точное
Soong deployment и product policies фиксируются в реализации; название
topic не заменяет права на него.
[Google VSIDL][g-vsidl], [Google permissions][g-auth].

В product выбирается ровно один active Publisher для данного Unit.
Только его bundle получает publisher grants на эти два topics.
Конкурирующие fake/demo publishers и разрешения «любой publisher»
не допускаются; Reader не разрешает конфликт по правилу last writer wins.

### HealthView

| № | Поле | Тип | Семантика |
| --- | --- | --- | --- |
| 1 | `schemaVersion` | uint32 | 1 |
| 2 | `kind` | enum | Фиксирован по topic |
| 3 | `publisherEpoch` | UUID string | Новый на каждый процесс Publisher |
| 4 | `publicationSequence` | uint64 | Строго растёт в каждом topic в epoch |
| 5 | `context` | nullable SourceBinding | Текущий active binding; null при detach |
| 6 | `deliveryState` | enum | CURRENT, NOT_SEEN, SOURCE_UNAVAILABLE, INVALID_STATE, STALE, LINK_LOST, NO_CONTEXT |
| 7 | `sourceState` | nullable HealthState | Неизменённая семантика C1; заполнен для CURRENT |
| 8 | `publishedAt` | Timestamp | Время transport envelope; не время оценки |
| 9 | `lastIngressAt` | nullable Timestamp | Только диагностическое время |

`CURRENT` означает свежий, contract-valid C1 от пригодной relay session.
При `availability=UNAVAILABLE` валидный C1 может иметь delivery `CURRENT`:
связь исправна, но доменная функция недоступна. `SOURCE_UNAVAILABLE`
используется, когда KUKSA чтение вернуло NotAvailable. Для остальных
non-CURRENT views `sourceState=null`; details остаются в диагностике,
но не выглядят текущей рекомендацией.

Publisher публикует оба views на изменении и heartbeat, включая
NOT_SEEN/STALE/NO_CONTEXT. Новый envelope не продлевает C1 expiry.
Cache ограничен двумя slots и ordering metadata. Доменное состояние
из persistent cache Publisher после рестарта не восстанавливается.

### GetSnapshot и bootstrap

`GetSnapshot` — read-only RPC. Запрос: schema version и случайный
`requestNonce` UUID. Ответ: те же version/nonce, текущие `publisherEpoch`,
`SourceContext`, два HealthView с их publication watermarks. Ответ
формируется из текущего bounded cache после expiry checks; отсутствие
свежих данных возвращает unavailable views, а не старое CURRENT.

Reader знает ожидаемые Unit/Node из trusted product provisioning.
Он не выбирает произвольный Unit из payload. Bootstrap:

1. Очистить отображаемые Health records; обнаружить разрешённый service.
2. Подписаться на два topics и временно буферизовать до четырёх последних
   views каждого kind, не показывая их.
3. Выполнить GetSnapshot с новым nonce. Проверить ответ по текущему
   authenticated channel, Unit/Node, context, epoch и temporal rules.
4. Установить snapshot baseline и применить буферизированные views
   только того же context/epoch и с большим per-kind sequence.
5. Дальше игнорировать меньшие/равные sequences. При смене context,
   epoch или обнаруженного Publisher очистить оба records и повторить
   bootstrap. Буфер сам по себе не устанавливает current context.

Это закрывает окно между snapshot и подпиской без предположения, что
Data Tunnel хранит гарантированно свежий retained state для нового reader.
Heartbeat HAR/DriverUI выполняется отдельно и не блокируется bootstrap.

### Правило отображения

```text
show(kind) = deliveryState == CURRENT
          && sourceState.availability == READY
          && sourceState.assessmentState == ASSESSED
          && sourceState.recommendation != NONE
          && context/ordering/expiry checks pass
```

| recommendation | Текст DriverUI |
| --- | --- |
| BRAKE_INSPECTION | Brake inspection recommended |
| TIRE_INSPECTION | Tire inspection recommended |
| TIRE_REPLACEMENT | Tire replacement recommended |

Тексты принадлежат UI, не принимаются произвольной строкой от сервиса.
Отсутствие card не интерпретируется операторскими surfaces как GOOD.
Reader использует поддержанный IVI Gateway client либо native OEM reader
с локальным read interface только для DriverUI. Product manifest задаёт
точную caller identity/permission, а не wildcard app access.
[Google IVI Gateway][g-ivi].

## Время и допустимые задержки

Начальные параметры v1 предлагаются для проверки на Test; это требования
к кандидату, не результаты измерений и не Google platform defaults.

| Параметр | Значение |
| --- | --- |
| C0 / C1 heartbeat | 1000 мс |
| Максимальная validity C0 / C1 | 3000 мс от собственного observedAt/emittedAt |
| Relay heartbeat | 1000 мс |
| Publisher views heartbeat | 1000 мс |
| Link timeout | 3000 мс без admitted PushSnapshot |
| Допустимая неопределённость UTC между участниками | не более 100 мс |
| RPC timeout для PushSnapshot / GetSnapshot | 500 мс |
| Retry backoff | от 250 до 1000 мс; latest snapshot only |
| Максимум State writes / relay snapshots / views | 10 в секунду на producer, relay session и topic соответственно |
| Максимум C2 request / C3 snapshot response | 16 KiB каждый |
| Очередь Data Tunnel на topic | 8 сообщений, latest-state semantics у Reader |
| Допустимая задержка скрытия после expiry/link deadline | до 250 мс |
| Цель source state change → физическая card | до 1000 мс при исправном тракте |

Signal-specific freshness budgets и готовность аналитической модели
задаются qualified Brake/Tire input profiles. Общая validity не расширяет
их. `emittedAt` не позже local UTC + 100 мс; `validUntil` должен быть
в будущем, не раньше emittedAt и не дальше его максимальной validity.
Для assessed State также проверяются порядок assessment/input times,
принадлежность контексту и `validUntil <= inputValidUntil`.
`assessedAt` и `inputObservedAt` не раньше `firstFrameAt` текущего context
и не позже `emittedAt + clockUncertainty`; `inputValidUntil` не раньше
`inputObservedAt`. Последние входы heartbeat могут быть новее самой
оценки. После смены run необходима новая assessment identity текущего
context; старая оценка не переносится простым изменением runId.

На приёме deadline переводится в monotonic timer консервативно:

```text
remaining = min(validUntil - localUtc - clockUncertainty,
                maximumStateValidity)
```

Неположительный remaining означает stale. Повтор той же producer tuple
не переносит уже установленный monotonic deadline: берётся более ранний.
Изменение UTC не продлевает существующий timer; потеря гарантии clock
uncertainty инвалидирует affected feed до восстановления времени.
Bridge, Publisher и Reader проверяют expiry независимо. Context/relay
timeout дополнительно ограничивает пригодность обоих records.

Для JSON datapoint KUKSA timestamp устанавливается producer emission
time; `assessedAt` и input time остаются внутри State. Расхождение outer
timestamp и emittedAt сверх clock budget делает запись невалидной.
Повторная упаковка в protobuf не меняет эти значения.

## C4 Reset и его подтверждение

Командный путь остаётся операторским: Demo Control → service-specific
backend command delivery → соответствующий Health service. DriverUI
и HealthRead RPC не предоставляют командного API.

Reset envelope содержит command UUID, ожидаемые Unit/Node, active
SourceBinding, native producer instance, `issuedAt`, `expiresAt` и
фиксированную операцию `RESET_MODEL`. Максимальный command TTL — 60 с.
Чужой, просроченный или привязанный к прежнему run/instance Reset не
выполняется. Повтор UUID идемпотентен и не сбрасывает модель второй раз.

Порядок применения:

1. Сохранить intent в private service state и сбросить только свою модель
   и текущий capture. Не менять generation/sequence, версии, credentials,
   source context, peer, outbox или историю.
2. Сохранить факт применения UUID; сформировать новый C1 с
   `NOT_EVALUATED`, `NONE`, `reason=RESET`, `lastResetId=commandId` и новой
   sequence. availability определяется фактической пригодностью входов.
3. После успешной публикации этого C1 в KUKSA вернуть `APPLIED` с exact
   producer tuple и reset ID. При отказе публикации сообщать
   `APPLIED_PUBLICATION_PENDING` и восстанавливать публикацию из intent.
   Сбой ACK или повтор delivery не повторяет сброс.
4. Bridge/Publisher ACK и UI evidence отдельно подтверждают delivery.
   Они не являются условием изменения модели и не переименовываются
   в `APPLIED` от имени Health-сервиса.

Конечные command outcomes: `APPLIED`, `REJECTED`, `EXPIRED`, `FAILED`,
`APPLIED_CONTEXT_ENDED`;
переходное состояние после уже выполненного сброса —
`APPLIED_PUBLICATION_PENDING`. Истечение срока после локального применения
не отменяет факта Reset: до reconciliation outcome сохраняет явный
applied-but-unconfirmed статус. При завершении context он закрывается
как `APPLIED_CONTEXT_ENDED`, без публикации старого State в новый run.
`lastResetId` сохраняется в текущем context и очищается на его смене.

Operator surface различает «сброс применён», «результат ещё не доставлен»
и «карточка снята». Сброс не формирует фиктивную оценку GOOD и не означает
ремонт автомобиля.
Это новый versioned command/result profile: существующий Gateway-CLEARED
ответ не переинтерпретируется как новое локальное подтверждение.

## Совместимость и объём реализации

Разделить версии: contract v1, функциональные профили Brake/Tire,
package releases, model versions, Google catalog и platform capability
`health-state-v1`. Release number не выдаёт compatibility или authority.

JSON v1 закрыт. При additive extension сначала обновляются validators
и согласуется профиль; protobuf unknown fields сами по себе не делают
полный тракт совместимым. Field numbers не переиспользуются, удалённые
reservируются; enum `UNKNOWN` не отображается как NONE. Breaking change
требует нового major package/topics и управляемого перехода Reader.
[Google compatibility guidelines][g-compat].

До реализации нужно оформить машиночитаемые JSON Schema, VSS overlay,
protobuf/VSIDL catalog, manifest permissions и golden positive/negative
fixtures по этому документу. Затем квалифицировать C0 handover, C1
authorization/ordering/expiry, C2 identity/reconnect, C3 bootstrap/physical
display и C4 idempotent Reset. Документ не содержит runtime-кода,
сгенерированных bindings или утверждения о прохождении этих проверок.

[architecture]: hardware-stand-vehicle-health-direct-architecture.md
[current-auth]: /Users/alexagizim/OpenAI/aos-vehicle-platform/authorization/aos-kuksa-compat/README.md
[g-vsidl]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/define-service-arch
[g-auth]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/overview
[g-ivi]: https://source.android.com/docs/automotive/sdv/sdv-gateway-on-ivi
[g-compat]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/vsidl
