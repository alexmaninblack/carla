<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Архитектура Vehicle Health через KUKSA и Google SDV

26 ноября 2026 года. **Проект для рассмотрения, без реализации.**

Brake Health и Tire Health остаются независимыми сервисами AosCore в Pi
DomD. Каждый публикует своё текущее состояние в KUKSA. OEM-адаптер передаёт
его в SDV Publisher в DomM, а DriverUI в DomA получает состояние через
Google SDV Comms. Владельцем оценки является соответствующий Health-сервис.
M4 поставляет исходные данные, но не подтверждает Health-рекомендации.

Документ задаёт новый вариант демо по запросу оператора. Его интерфейсы
определены в [контрактах прямого потока][contracts]. Существующие
исполняемые контракты, профили и образы автоматически не изменяются.
Основание выбора — [разбор модели Google SDV][google-research].

## Состав и размещение

```mermaid
flowchart TD
    subgraph M4[Источник симуляции M4]
        C[CARLA и Vehicle Gateway]
    end
    subgraph DomD[Pi DomD Linux и AosCore]
        V[VDP и platform source context]
        K[KUKSA Databroker]
        B[Brake Health]
        T[Tire Health]
        R[Vehicle Health Bridge]
        A[AosCore CM SM IAM]
        V -->|телеметрия и контекст| K
        K -->|телеметрия| B
        K -->|телеметрия| T
        B -->|Brake State| K
        T -->|Tire State| K
        K -->|read-only состояния и контекст| R
        A -.-> B
        A -.-> T
        A -.-> R
    end
    subgraph DomM[Pi DomM Google SDV Media]
        P[VehicleHealthPublisher bundle]
        G[SDV Comms Data Tunnel и Service Discovery]
        P --> G
    end
    subgraph DomA[Pi DomA AAOS]
        S[IVI SDV Gateway и OEM Health Reader]
        U[DriverUI Vehicle Health card]
        S --> U
    end
    C -->|VISS исходных данных| V
    R -->|OEM gRPC mTLS private link| P
    G -->|Brake и Tire topics| S
```

Логическая цепочка **KUKSA → SDV Publisher → DriverUI** имеет две части
адаптера. Bridge читает KUKSA в DomD через штатный Aos IAM, Publisher
работает с Google Comms внутри DomM. Это позволяет сохранить локальную
границу выдачи KUKSA credentials и не переносить Google middleware в Linux.
Адаптер не выполняет Health-анализ и не заводит отдельную базу рекомендаций.

Начальная Linux-база остаётся на KUKSA Databroker 0.5.0 и `kuksa.val.v1`.
Новые State sensors входят в OEM VSS overlay; глобальное обновление VSS
или Databroker не является частью этого проекта. Точные исходники Google,
VSIDLC и Android products закрепляются совместимым release manifest.
Проверка требуемых bindings на этой базе предшествует реализации UI.

Google документирует service bundles, типизированные Pub/Sub topics и
IVI Gateway для Android-приложений. Разделение нашего адаптера на Bridge
и Publisher — OEM-проектное решение. SDV Media содержит функциональность
Core, поэтому отдельная Core VM для Publisher не требуется.
[Google service architecture][g-services], [IVI integration][g-ivi],
[SDV Media][g-media].

## Зоны ответственности

| Компонент и владелец | Ответственность | Граница |
| --- | --- | --- |
| CARLA / Vehicle Gateway, simulation team | Исходная телеметрия, идентичность run, управление симуляцией и подтверждение Safe Stop | Не утверждает Health-оценки |
| VDP и source-context integration, vehicle platform team | Проверенная телеметрия, исходные timestamps, привязка Unit/run/context, инвалидация при смене источника | Не рассчитывает износ и рекомендации |
| KUKSA и authorization helper, vehicle platform team | Каталог данных, точные права, атомарная публикация одного State leaf | Не определяет бизнес-достоверность оценки |
| Brake Health, Brake service team | Brake-модель, текущая оценка, рекомендация, пригодность её исходных данных, собственный Reset | Не меняет Tire и не командует движением |
| Tire Health, Tire service team | Tire-модель, текущая оценка, рекомендация, пригодность её исходных данных, собственный Reset | Не меняет Brake и не командует движением |
| AosCore и OEM Linux integration | Размещение, запуск, остановка, IAM identity, persistent data и отчёт о пакетах Brake/Tire/Bridge | Не подтверждает правильность аналитического вывода |
| Vehicle Health Bridge, vehicle platform team | Read-only KUKSA access, проверка контракта и контекста, ограниченный relay в DomM | Не продлевает валидность и не исправляет payload |
| SDV Publisher, Google integration team | Проверка ingress, ограниченный cache, два SDV topics и read-only bootstrap RPC | Не преобразует рекомендацию в новую доменную «подтверждённую оценку» |
| Google LCM / Orchestrator | Lifecycle Publisher и Google-служб | Не управляет Brake/Tire в AosCore |
| OEM Health Reader и DriverUI, cockpit team | Подписка, bootstrap, freshness/order checks, сопоставление состояния с UI | Не меняет модели и не выполняет Reset |
| HAR / Safety Monitor, cockpit team | Инструменты, telltales, композиция DriverUI и fallback | Health maintenance card не становится safety telltale |
| Demo Control / Presenter и функциональные backends | Операторский Reset, история и наблюдение результата с provenance | Backend ACK и cloud inventory не заменяют локальное Health-состояние |

Права Aos IAM и Google SDV permissions принадлежат разным границам.
Наличие одного вида разрешения не выдаёт другой.
[Google authorization][g-auth].

## Состояние и его владелец

Для Brake и Tire используются два независимых текущих State leaf и
два SDV topic. Общий protobuf-тип обеспечивает одинаковые правила
доставки; точный path/topic фиксирует вид сервиса. Одновременные
рекомендации показываются вместе. Изменение, ошибка или Reset одного
сервиса не заменяет состояние второго.

Нормативное состояние модели, включая данные, необходимые для восстановления,
принадлежит persistent data соответствующего Aos-сервиса. KUKSA содержит
текущую опубликованную проекцию, а Publisher и Reader — ограниченные
производные caches. Восстановленная из диска оценка допускается к новой
публикации только после проверки текущего контекста и пригодности модели
с актуальными входами. Cloud/backend history остаётся историей.

State раздельно описывает доступность входов/модели и наличие выполненной
оценки. `READY + NOT_EVALUATED` не означает исправность автомобиля.
`ASSESSED + NONE` означает отсутствие maintenance recommendation по
данной модели, а не подтверждение ремонта или безопасности.

## Источник и границы сессии

Platform integration владеет SourceContext с Unit, Node, run и монотонным
поколением подключения. Она публикует его в KUKSA и переводит в inactive
до смены источника. Health-сервис допускает только входы, принадлежащие
активному контексту. Bridge независимо проверяет тот же контекст.
[Контракт C0][contracts].

Перезапуск Health-сервиса меняет его producer generation, но не run и
не состояние peer-сервиса. Перезапуск Bridge меняет relay session;
перезапуск Publisher меняет publisher epoch и сбрасывает его cache.
Эти идентификаторы не подменяют друг друга. При смене Unit/run/context
Reader сразу убирает обе рекомендации и выполняет новый bootstrap.

Отключение M4 всё ещё может лишить Health-сервисы исходной телеметрии.
Удаляется обратный Health round trip через M4, а не зависимость симуляции
от источника данных.

## Доступ и доверие

1. Brake получает чтение своих телеметрических входов и SourceContext,
   а также публикацию только Brake State. Tire получает аналогичные
   права только для Tire State. Wildcard и создание путей не допускаются.
2. Bridge получает только чтение двух State и SourceContext. Он не
   получает права менять рекомендацию или отправлять VISS-команды.
3. Ingress в DomM — отдельный OEM gRPC/mTLS interface на private link.
   Сертификат клиента привязан к разрешённым Unit/Node и роли Bridge.
   Credential material выдаёт platform provisioning; оно не входит в payload.
4. Publisher получает Google publisher permissions на два точных
   message/topic и server permission на read-only bootstrap RPC.
5. Reader получает соответствующие subscriber/client permissions.
   Локальный read interface Reader доступен только DriverUI.

**Необходимое изменение платформы:** нынешний Aos/KUKSA helper отображает
`r` в `read`, а `rw` в `actuate`; Service-публикация sensor current value
сейчас запрещена. Новый контракт добавляет конечный режим `p` только
для двух новых State sensors. Он отображается в `provide` на собственный
leaf после проверки native IAM. Старые mapping остаются прежними.
Сервисы не получают credentials доверенного VDP Provider.
[Текущая auth boundary][platform-auth], [C1 publication rights][contracts].

Это новый профиль платформенной авторизации, который потребует отдельной
квалификации. `AOS_SECRET` остаётся у bootstrap, краткоживущий KUKSA JWT
используется локально. Нельзя заявлять немедленное аннулирование уже
установленной KUKSA-сессии, если закреплённый broker его не поддерживает;
TTL состояния и порядок остановки/запуска проверяются независимо.

## Поведение при сбоях

| Событие | Требуемый результат |
| --- | --- |
| Brake готов, Tire ещё не оценён | Показать только действующую Brake-рекомендацию |
| Brake state malformed или stale | Скрыть Brake, зарегистрировать причину; Tire продолжает работать |
| Повтор старого payload | Не продлевать его expiry и не возвращать старую рекомендацию |
| Остановка Bridge или private link | Publisher отмечает потерю relay, Reader убирает карточки по bounded deadline |
| Перезапуск Publisher / DomM | Cache пуст; Reader заново получает current snapshot; старые queued frames не допускаются |
| Перезапуск DriverUI / Reader | Начать с пустой card, bootstrap и проверка freshness до отображения |
| Нет функционального backend или AosCloud | Локальный анализ и показ продолжаются при пригодных локальных данных и действующей offline-политике AosCore |
| Истёк offline runtime eligibility сервиса | Остановка принадлежит AosCore; последнее State истекает и скрывается |
| Потеря source context / изменение Unit или run | Скрыть обе рекомендации, сбросить прежнее attachment state |
| Health feed недоступен | Media, Maps, DriverUI heartbeat и HAR fallback остаются независимыми |

В v1 предлагаются heartbeat 1 с, максимальная валидность State 3 с и
проверка исчезновения карточки не позднее deadline плюс 250 мс.
Это параметры проекта для квалификации, а не измеренные показатели стенда.
Полные правила времени, bootstrap и порядка сообщений заданы в контрактах.

## DriverUI и операторский Reset

Reader поддерживает две read-only записи. DriverUI показывает три
договорённых текста: `Brake inspection recommended`, `Tire inspection
recommended`, `Tire replacement recommended`. Tire replacement заменяет
Tire inspection. Карточка скрыта, если нет актуальных рекомендаций.
Недоступность данных не отображается как «всё исправно»; диагностическое
состояние доступно оператору.

Reset остаётся операторской операцией Demo Control для одного сервиса.
Health-сервис сбрасывает собственную модель, сохраняет reset correlation
и публикует новый `NOT_EVALUATED` State. Подтверждение локального Reset
и подтверждение доставки на display — разные наблюдения. Успешный Reset
не требует Gateway на M4 и не зависит от доступности DriverUI.
[Контракт C4][contracts].

При восстановлении DriverUI heartbeat HAR открывает его область по
своим правилам, а Reader отдельно проверяет актуальность Health.
Google разделяет обычное DriverUI content и safety/regulatory HAR
content; maintenance card проектируется в первой категории.
[DriverUI architecture][g-driverui].

## Пакеты и обновления

| Артефакт | Lifecycle и доставка | Граница изменения |
| --- | --- | --- |
| Brake Health | Независимый AosCore SOTA service | Модель, State producer, Reset |
| Tire Health | Независимый AosCore SOTA service | Модель, State producer, Reset |
| Vehicle Health Bridge | Отдельный OEM service под AosCore | KUKSA reader и relay, без Health-моделей |
| KUKSA catalogue, auth extension и SourceContext integration | OEM Factory/System и квалифицированный platform release | Новый capability `health-state-v1`; не скрытое расширение замороженного VDP profile |
| `org.aosedge.vehicle.health.publisher` APEX | Google Update Manager; OEM delivery adapter из AosEdge после квалификации | Publisher bundle, protobuf/VSIDL, Google policies |
| Reader и DriverUI card | Подписанный DomA system image для первого демо | Reader, локальный read interface, UI и product permissions |
| HAR и shared design | Совместимый HAR APEX и подготовленная композиция | Отдельная квалификация при изменении viewport/fallback |

Упаковка Publisher отдельно от HAR позволяет обновлять транспорт без
обязательного обновления renderer. В Google единицей обновления является
APEX; наличие bundles в одном APEX связывает их обновление.
[Google deployment model][g-logical].

AosCore не начинает управлять процессом Publisher внутри DomM. AosEdge
может доставлять native payload через интеграционный adapter, но запуск,
установка и собственный status остаются за Google runtime. Первый демо
пинит DomA и совместимый DomM. Обновление publisher APEX через AosCloud
включается только после qualification именно этого package/signer,
а не по факту прежних HAR update passes.

## Переход и план реализации

Новый direct profile не переиспользует смысл прежних `Advisory.Request`,
`GatewayStatus` и Gateway-confirmed Reset. DriverUI v1 читает только новый
Health contract; автоматического fallback на старые рекомендации нет.
Старый профиль может оставаться отдельной восстановимой конфигурацией.
Переключение выполняется между явными профилями: прежние command intents
и leases завершаются в прежнем профиле до переключения. Новый профиль
не запускает прежний Health write path в M4 параллельно прямому потоку.

Порядок подготовки нового Test profile:

1. Зафиксировать C0–C4, VSS overlay, Google catalog и матрицу совместимости.
2. Подготовить platform capability: auth `p`, SourceContext, IAM/SELinux,
   service persistent generation и private-link credentials.
3. Подготовить Bridge, Publisher APEX и Reader в signed DomA; проверить
   контракт и отрицательные доступы на fixtures до сборки образов.
4. Подготовить отдельные Brake/Tire releases, публикующие C1. Декларировать
   новую функциональную совместимость, не переименовывать старые payloads.
5. На изолированном Test profile проверить холодный boot, независимые
   оценки/Reset, source loss, reconnect, updates и физическую композицию.
6. До включения direct profile актуализировать stand specification,
   DriverUI work packet, Reset completion, Presenter evidence и release matrix.
   Gateway ActiveDecision перестаёт быть prerequisite этого профиля.

Критерии приёмки включают unauthorized/cross-service writes, malformed
values, старые contexts/generations, out-of-order и duplicate delivery,
expiry без сообщений, раздельный Reset, отсутствие Cloud/backend,
сохранность peer-сервиса, restart всех звеньев, native version readback
и физическую карточку рядом с media/Maps. Отдельно проверяются clock steps,
source handover и отсутствие transient old card при bootstrap.

Manifest кандидата связывает Unit/Node, Factory/VDP capability, broker,
auth profile, service/Bridge versions, contract version, Google catalog,
Publisher APEX, DomA build и shared design. Номера пакетов и thresholds
Health-моделей назначаются их владельцами в пакете реализации; текущий
документ не меняет диагностическую калибровку.

## Проверка проекта

Проверены локальные ссылки, структура Markdown и отсутствие trailing
whitespace. JSON-пример C1 проверен на состав полей, UUID/counter types,
enum pairing, размер и temporal bounds; таблица protobuf содержит поля
1–19 без пропусков. JSON Schema/VSIDL ещё не созданы, генератор и сборки
не запускались, runtime и физическая приёмка остаются этапом реализации.

[contracts]: hardware-stand-vehicle-health-direct-contracts.md
[google-research]: google-sdv-vehicle-health-reference-architecture-research.md
[platform-auth]: /Users/alexagizim/OpenAI/aos-vehicle-platform/authorization/aos-kuksa-compat/README.md
[g-services]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/define-service-arch
[g-ivi]: https://source.android.com/docs/automotive/sdv/sdv-gateway-on-ivi
[g-media]: https://source.android.com/docs/automotive/sdv/workstreams/media/integration-guide
[g-auth]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/overview
[g-driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
[g-logical]: https://source.android.com/docs/automotive/sdv/core-areas/what-service
