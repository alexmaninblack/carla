<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Vehicle Health в сервисной архитектуре Google SDV

26 ноября 2026 года

**По модели Google SDV Health-сервис может публиковать своё состояние
непосредственно для потребителей через типизированный topic. Возврат
результата в источник исходной телеметрии для обязательного утверждения
не следует из этой модели.** Это архитектурный вывод из официальной
документации Google, а не подтверждение Google конкретной интеграции
Aos/KUKSA. Локальные контракты демо не используются как основание
для предлагаемой ниже архитектуры.
[SDV Core][core], [VSIDL service architecture][architecture].

## Сервис обрабатывает сигналы и публикует результат

Google описывает SDV Core как распределённую локальную систему.
Типовой сервис получает несколько сигналов, обрабатывает их и делится
результатом с другими сервисами. Сервисы могут размещаться на разных
SDV instances и взаимодействовать по сети.
[SDV Core integration guide][core].

В документации VSIDL есть конкретный пример: service bundle
`TirePressureMonitoring` публикует protobuf-сообщения `TirePressure`
в topic `front-left`, а `BodyControl` подписывается на тот же тип/topic.
В quick start похожая пара `Manager`/`Monitor` демонстрирует одновременно
публикацию давления и RPC `TireService`.
[Пример TirePressureMonitoring][architecture], [quick start][quickstart].

Применение этого принципа к Vehicle Health:

```mermaid
flowchart TD
    S[Датчики / ECU / источник телеметрии] --> V[Vehicle-data provider]
    V --> B[Brake Health service]
    V --> T[Tire Health service]
    B -->|typed state topic| C[SDV Comms / Data Tunnel]
    T -->|typed state topic| C
    C --> I[IVI SDV Gateway и UI subscriber]
    I --> D[DriverUI: maintenance card]
    C --> O[Другие авторизованные потребители]
```

Это проектная схема для Health, выведенная из Google-модели; готовые
Google API Brake Health/Tire Health здесь не подразумеваются. Конкретные
типы сообщений и topics определяет OEM.

При нативной реализации Google сам Health service bundle содержит
publisher. Отдельный процесс «Publisher», через который обязана
проходить вся бизнес-логика, не требуется. Generated middleware
обеспечивает работу endpoint, а прикладной код формирует сообщения.
[Logical architecture][logical], [generated publisher example][quickstart].

## Владелец состояния и роль middleware

Google различает два способа взаимодействия:

| Задача | Документированный механизм | Применение к Health |
| --- | --- | --- |
| Сообщать изменяющееся состояние | Publish/Subscribe, typed topics | Текущая оценка и рекомендация Brake/Tire |
| Запросить действие и получить результат | RPC, service type и channel | Отдельная операция управления, если она нужна продукту |

Такое разделение описано прямо в VSIDL service architecture.
Пример Health-команд является проектным применением, а не готовым
Google-контрактом.
[Pub/Sub and RPC][architecture].

Для простой функции оценки состояния разумный владелец результата —
сам доменный Health-сервис. Он определяет, как входные данные меняют
его текущую оценку. UI интерпретирует согласованное состояние для
отображения. Если несколько сервисов требуют общей политики приоритета
или единого водительского предупреждения, OEM может выделить отдельный
доменный сервис. Это прикладное решение, а не обязательное свойство
VSIDL или Data Tunnel.

SDV Comms решает обнаружение и передачу данных, а политики задают,
кто может публиковать и читать конкретный message/topic либо вызывать
RPC. Разрешённая публикация не определяет политику оценки износа
или момент бизнес-применения рекомендации.
Эти правила должны быть частью прикладной модели Health.
[Communication model][logical], [authorization][authorization].

Для устойчивого Health-интерфейса OEM следует согласовать смысл текущего
состояния, время и качество исходных данных, сброс оценки, поведение при
перезапуске, отсутствие свежих данных и появление нового подписчика.
Это рекомендации для нашего проектирования, а не утверждение о наличии
таких полей и поведения в любом Google-generated сообщении. Protobuf
и VSIDL позволяют описать контракт; они не создают эти правила сами.
[VSIDL overview][vsidl], [compatibility guidelines][compatibility].

## Где размещать Health

Наиболее прямое применение платформы Google — реализовать Brake Health
и Tire Health как service bundles на SDV runtime. Bundle соответствует
процессу, получает отдельные разрешения, запускается LCM/Orchestrator
и поставляется в APEX. Один APEX может содержать несколько bundles;
именно APEX является единицей обновления. Если нужны независимые
обновления Brake и Tire, это нужно учитывать при разделении пакетов.
[Deployment and lifecycle][logical].

Отдельная Core VM для каждой функции из этой модели не следует.
SDV Media включает полную функциональность SDV Core и Comms stack.
Поэтому размещение publisher или совместимого Health bundle в Media
архитектурно возможно. Выбор VM остаётся решением интегратора с учётом
изоляции, зависимостей запуска и ресурсов; наличие Core в Media само
по себе не гарантирует пригодность любой конкретной композиции.
[SDV Media integration][media], [распределённые instances][core].

## Как вписываются Aos/Linux и KUKSA

Для сервиса, остающегося в Aos/Linux, возможна гибридная схема:

```mermaid
flowchart TD
    B[Brake / Tire services в Aos/Linux] --> K[KUKSA: текущее Health-состояние]
    K --> A[OEM adapter: KUKSA reader]
    A -->|ограниченный inter-domain API| P[SDV publisher bundle в Google VM]
    P -->|VSIDL + SDV Comms / Data Tunnel| G[IVI SDV Gateway / subscriber]
    G --> D[DriverUI]
```

Здесь Google-потребитель видит обычный SDV endpoint. Происхождение
результата из Aos/Linux скрывает OEM adapter. Разделение reader и
publisher на схеме логическое: точное размещение и защищённый API
нужно выбрать при интеграции. Готовый KUKSA API внутри Google middleware
этой схемой не предполагается.

На границе адаптера нужно отдельно установить доверие к внешнему
источнику. Google publisher/subscriber permissions регулируют SDV
endpoint, а доступ к KUKSA и входному междоменному API должен быть
согласован интегратором. Это следствие двух разных границ доступа.
[Гранулярность SDV permissions][authorization].

Для такого вывода есть два основания в документации Google:

- В Display Safety `vehicledata` описан как SDV Data Tunnel publisher,
  использующий gRPC. Это пример преобразования входного vehicle-data
  интерфейса в SDV-публикацию, а не готовый Health/KUKSA connector.
  [Display Safety code structure][display-code].
- Для внешних ECU Google отдельно документирует SOME/IP broker,
  отображающий внешний протокол на SDV RPC/Data Tunnel через VSIDL.
  Это подтверждает сам подход к адаптации внешних сервисов; конкретный
  KUKSA adapter остаётся OEM-разработкой. Вводить SOME/IP только ради
  рассматриваемой схемы не требуется.
  [SOME/IP integration][someip].

Таким образом, гибридная схема согласуется с документированными
паттернами Google, но это наш вывод об интеграции. Полностью нативный
Google-вариант использует Health bundles в SDV runtime, тогда как
вариант с Aos сохраняет отдельную среду исполнения и требует адаптера.

## Два разных Gateway

**Google SDV Gateway на IVI** предоставляет Android Java/Kotlin apps
и native services доступ к удалённым SDV services. Документированы
`ISdvGateway`, client libraries, discovery, Data Tunnel и RPC.
VHAL proxy — один из потребителей этого механизма.
[Use the SDV Gateway on IVI][ivi].

Это не требование установить универсальный центральный сервис,
который утверждает каждую Health-рекомендацию перед публикацией.
Такого этапа нет в рассмотренных Google-примерах Pub/Sub. Его добавление
потребовало бы отдельного продуктового основания.
[Прямой publisher/subscriber example][architecture].

VHAL имеет смысл использовать, когда функция действительно должна
быть частью Android vehicle-property API. Прямое подключение OEM
Android app к SDV через Gateway также документировано, поэтому
проводить каждую OEM Health-модель через VHAL не является единственным
доступным путём. Это вывод из двух моделей интеграции IVI.
[IVI Java/native integration][ivi].

## Отображение в DriverUI

Google разделяет DriverUI и HAR: DriverUI — привилегированное Android
приложение для обычного содержимого cluster, HAR выводит safety-relevant
и regulatory элементы. HAR также управляет прозрачной областью DriverUI
по heartbeat и показывает fallback при его недоступности.
[DriverUI architecture][driverui].

Для обычной maintenance recommendation естественное применение этой
границы — OEM-карточка в DriverUI, получающая Health-состояние через
SDV subscriber. Это проектный вывод, не готовая Google Vehicle Health
карточка. Если продукт относит сообщение к safety/regulatory предупреждениям,
его размещение и полный тракт должны проектироваться в соответствующем
контуре. Исправный heartbeat DriverUI подтверждает доступность UI,
а свежесть конкретного Health-результата требует собственного правила.

## Архитектурный вывод

При проектировании с нуля логическая цепочка — **vehicle data → Health
analysis → typed state publication → authorized consumers → UI**.
Состояние оценки принадлежит доменной функции; transport/discovery и
отображение имеют отдельные обязанности. В этой цепочке достаточно
одного определённого владельца Health-состояния, без обязательного
возврата результата в источник симулированной телеметрии.

Для нативной Google-реализации Health публикует через VSIDL-generated
middleware из собственного service bundle. Для Aos/Linux эту границу
реализует OEM adapter к SDV publisher. Обе схемы сохраняют основной
принцип сервисной композиции; различаются runtime, упаковка и стоимость
интеграции. Это исследование архитектуры, без реализации и runtime-проверок.

[core]: https://source.android.com/docs/automotive/sdv/workstreams/core/integration-guide
[architecture]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/define-service-arch
[quickstart]: https://source.android.com/docs/automotive/sdv/workstreams/core/service-bundle-development
[logical]: https://source.android.com/docs/automotive/sdv/core-areas/what-service
[authorization]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/overview
[vsidl]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl
[compatibility]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl/vsidl
[media]: https://source.android.com/docs/automotive/sdv/workstreams/media/integration-guide
[display-code]: https://source.android.com/docs/automotive/sdv/display-safety/code-structure
[someip]: https://source.android.com/docs/automotive/sdv/some-ip-integration
[ivi]: https://source.android.com/docs/automotive/sdv/sdv-gateway-on-ivi
[driverui]: https://source.android.com/docs/automotive/sdv/display-safety/driverui
