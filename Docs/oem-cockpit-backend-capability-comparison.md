<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Возможности backend и runtime Sibros и AosEdge для кокпита

19 ноября 2026 года.

## Вывод для нашей архитектуры

У Sibros развитая платформа управления connected vehicles: software configuration,
OTA delivery, staged rollouts, статусы, logging и remote commands. Считать её
простым транспортом файлов и оценивать создание campaign/backend заново неверно.
[Deep Updater][sibros-updater], [Vehicle modeling][sibros-model],
[Deep Connected Platform][sibros-dcp].

**Для нашего стенда существенна дополнительная функция — постоянное управление
сервисами на вычислителе.** AosEdge связывает cloud target state с локальным
OCI runtime, экземплярами сервисов, ресурсами, состоянием и permissions.
Наличие SDK для запуска произвольного installer ещё не устанавливает
эквивалентность этой функции у Sibros. В открытых материалах такая эквивалентность
не подтверждена; отсутствие подробной документации не доказывает отсутствия продукта.

Поэтому сравнивать следует **полный управляемый путь cloud → vehicle runtime**.
Из общего описания зрелости backend нельзя получить ни двукратную разницу
трудозатрат, ни гарантию одинаковой стоимости переноса.

## Что находится в cloud и что выполняется на машине

В AosEdge AosCloud управляет целевой конфигурацией и rollout. На Main Node
работает AosCore Communication Manager, который сопоставляет желаемое и текущее
состояния и координирует обновления. Service Manager запускает OCI instances,
задаёт ресурсы и сообщает их состояние; IAM участвует в идентичности и permissions.
Это функции разных частей одной платформы, а не всё исполнение внутри backend.
[Platform model][aos-platform], [CM][aos-cm], [SM][aos-sm].

В Sibros облако связано с in-vehicle Deep Updater и расширяемыми SDK/установщиками.
У него также есть локальное исполнение обновлений. Проверяемый вопрос — какой
готовый механизм после доставки управляет **service instance**, ресурсами,
состоянием и восстановлением нашей программы, а не только версией файла/ECU.
[Sibros SDK][sibros-sdk], [Embedded Linux integration][sibros-linux].

Наличие Kubernetes в облачной инфраструктуре любого поставщика само по себе
не отвечает на вопрос об оркестрации контейнеров внутри автомобиля.

## Сопоставление функций

Статус «документировано» ниже относится к публичному продукту. Он не означает,
что функция уже квалифицирована на нашем Pi или на целевой плате OEM.

| Функция стенда | AosEdge | Sibros | Практический вывод |
| --- | --- | --- | --- |
| SOTA/FOTA доставка и статусы | Общий deployable-item путь для services, layers и components; конкретный local installer зависит от target [A1] | Deep Updater управляет software/firmware updates, Linux и Android integration описаны [S1], [S3] | Обе стороны имеют готовую основу; не создавать новый OTA backend |
| Campaign management | Verification gate, staged strategies и unit sets документированы [A1] | Targeted groups и multi-stage rollouts документированы [S1] | Кампании сами по себе не обосновывают крупную надбавку Sibros |
| Software configuration и версии | Target/actual state и versioned deployable items [A1], [A2] | Vehicle model и software package задают конфигурацию ECU/вариантов [S2] | Обе стороны моделируют ПО; сопоставить schema и статусы конкретного OEM |
| OCI container lifecycle | SM/CM управляют экземплярами, start/stop, runtime state, quotas и storage [A2], [A3] | SDK описывает extension applications и custom installers; сопоставимый полный OCI lifecycle в рассмотренных материалах не установлен [S4] | Здесь нужен отдельный ответ и демонстрация Sibros; startup script не закрывает всю требуемую семантику |
| Размещение и ресурсы сервисов | CM launcher определяет размещение по Nodes, SM исполняет и ограничивает ресурсы [A2], [A3] | Готовый эквивалент service scheduling/resource model не подтверждён | Для базового однодоменного прототипа проверять требуемый один Node; полноценный multi-Node не добавлять в смету без scope |
| Workload identity и KUKSA permissions | Есть IAM и наша helper/bootstrap интеграция [L1] | Provisioning/certificates документированы; эквивалент per-service authority для наших scopes ещё не показан [S4] | Это конкретная интеграционная разница, а не «у Sibros нет безопасности» |
| Зависимости релизов | Component→component constraints и service→layer поддержка; cross-lifecycle граница оговорена ниже [A1], [L2] | Model/package management и custom update sequences документированы; точные version constraints, graph validation и admission semantics надо проверить [S2], [S3] | Нельзя объявлять ни полную эквивалентность, ни полное отсутствие dependency management |
| Эксплуатационная видимость | Deployable/instance state, monitoring, logs/alerts [A2], [A3] | OTA fleet visibility, Deep Logger и remote commands [S1], [S5] | Сопоставить fleet/ECU visibility с per-workload visibility; это разные уровни |

Это сравнение функционального соответствия. Публичные описания и наш доступ
к исходникам AosEdge не дают объективной шкалы, по которой весь backend одного
поставщика можно назвать «вдвое более развитым».

## Три разных смысла dependency management

Для оценки переносимости нужно разделить:

1. **Зависимости содержимого:** сервису нужен определённый shared layer/runtime.
2. **Зависимости версий компонентов:** одному FOTA-компоненту нужна совместимая
   версия другого компонента; cloud admission и update order должны это учитывать.
3. **Зависимость сервиса от платформенной функции:** Brake/Tire можно назначить
   только при подходящей FOTA-версии VDP, причём неподходящее назначение отклоняется
   до изменения desired state и передачи на Unit.

Первые два вида описаны для AosEdge. Третий в текущем принятом dashboard contract
стенда явно вынесен в roadmap: выпущенный Cloud/API не имеет документированного
Service-to-FOTA VDP admission rule. В AO-08 эта проверка помечена как PLANNED.
Readiness сервиса, local fail-closed проверка и ручной порядок обновлений не являются
тем же самым cloud-side отказом до передачи. [Точный claim boundary][lab-deps].

В текущем `service_packages.py` пакеты Brake/Tire формируются с `dependencies=[]`.
Поэтому сам этот generator не доказывает выполненную квалификацию графа зависимостей.
Он также не опровергает наличие dependency features платформы. [Package generator][lab-package].

Для Sibros нужно выяснить, задаётся ли допустимая совокупность версий как полный
software package, как зависимости отдельных update items или как custom installer
sequence. Все варианты могут решать часть задачи, но объём OEM integration и
поведение при частичной неудаче различаются. Публичное описание software twin
не заменяет проверки этой семантики по API и target evidence.

## Как это меняет оценку адаптеров

Прежняя оценка **3,5–6 чел.-мес. адаптеров Sibros** была условной для небольшого
прототипа с совместимыми runtime/identity hooks. Её нельзя трактовать как стоимость
воссоздания всех функций AosCore поверх произвольных startup scripts.

Если обязательный результат — тот же managed-service workflow, что у нашего решения,
нужно включить в приёмку desired-state reconciliation, независимые instance lifecycle,
ресурсы, persistence, полномочия и достоверный running status. Для Sibros требуются
либо готовые механизмы поставки/OEM, либо конкретные дополнительные integration
packages. Эти пакеты нельзя считать отсутствующими без проверки SDK, но нельзя
и считать готовыми из одного факта наличия extension API.

Поэтому мой прежний переход от «есть SDK/startup hooks» к небольшому остатку
runtime-интеграции был **слишком сильным допущением для полной эквивалентности**.
Он остаётся допустим только при подтверждённом runtime и согласованной ограниченной
семантике прототипа. Облако кампаний Sibros заново не разрабатывается в любом случае.

У AosEdge обоснованный источник сокращения работы — существующая связка
managed service delivery и локального runtime плюс наши интеграции. Масштаб
экономии определяется фактическим пробелом Sibros/OEM, а не рейтингом backend.
Преимущество не распространяется автоматически на BSP, native Android A/B,
недостающий cross-lifecycle admission или все методы атомарного rollback.

## Сопоставимая проверка для нашего однодоменного прототипа

Один и тот же вертикальный сценарий должен показать:

1. Назначить контейнерный сервис и увидеть running version и instance identity.
2. Применить CPU/RAM/storage/mount ограничения и сохранить service-private state.
3. Обновить сервис независимо от VDP и подтвердить результат по фактическому процессу.
4. Перезапустить вычислитель без cloud connection; восстановить допустимое
   состояние и затем согласовать actual/desired state после reconnect.
5. Отклонить доступ другого сервиса к данным/секретам; проверить правильный
   scope после обновления или удаления назначения.
6. Обновить VDP с согласованными Safe Stop/health/recovery правилами,
   отдельно от native AAOS boot и без заявления общего атомарного rollback.
7. Проверить каждый требуемый тип зависимости отдельно; cross-lifecycle admission
   не считать реализованным в AosEdge до поставки соответствующего roadmap capability.

Для prototype-scale campaign проверки достаточно ограниченного целевого набора.
Развёртывать два больших fleet backends и демонстрировать массовый production rollout
для сравнения не требуется. Эти live-сценарии в текущем исследовании не запускались.

## Связанные результаты

[Аудит адаптеров](oem-cockpit-platform-adapter-audit.md) описывает remaining work,
conditional runtime/authority additions и роли. [Проверка AosCloud](oem-cockpit-aoscloud-prototype-operations-audit.md)
отдельно оценивает развёртывание и сопровождение за программу: ориентир 1–2
чел.-мес. для поддержанного OEM-контура, лицензия 0 USD. Это разные строки.

## Источники

Проверено 19 ноября 2026 года. Sibros сопоставлен по публичным первичным материалам;
конкретный SDK OEM, внутренний backend code и его target deployment не проверены.
Часть прямых страниц Sibros отдаёт краткую оболочку; полные описания сопоставлены
с индексированными официальными страницами, что не заменяет актуальный SDK.

- **A1:** [Deployable items][aos-items] — категории артефактов, cloud workflow,
  component dependencies и campaigns.
- **A2:** [Communication Manager][aos-cm] — локальная оркестрация Unit и размещение.
- **A3:** [Service Manager][aos-sm] и [Launcher][aos-launcher] — OCI instances,
  resources, storage, IAM integration и lifecycle.
- **S1:** [Deep Updater][sibros-updater] — OTA и staged fleet deployment.
- **S2:** [Vehicle modeling][sibros-model] — конфигурации и software packages.
- **S3:** [Embedded Linux integration][sibros-linux] и [Android integration][sibros-android]
  — installer/native update integration.
- **S4:** [APIs and SDKs][sibros-sdk] — extension capabilities, cloud API и provisioning.
- **S5:** [Deep Connected Platform][sibros-dcp] — logging/updates/commands.
- **L1:** [Service runtime input contract](/Users/alexagizim/OpenAI/aos-vehicle-platform/docs/service-runtime-inputs.md:12)
  и [KUKSA helper](/Users/alexagizim/OpenAI/aos-vehicle-platform/authorization/aos-kuksa-compat/src/core.cpp:209).
- **L2:** [Machine-readable AO-08 boundary][lab-deps]
  и [coverage matrix](/Users/alexagizim/OpenAI/aosedge-sdv-demo/docs/research/demo-foundation/automotive-orchestration-coverage-matrix.md:64).

[aos-platform]: https://docs.aosedge.tech/docs/aos-edge/platform-model
[aos-items]: https://docs.aosedge.tech/docs/aos-cloud/entities/deployable_item
[aos-cm]: https://docs.aosedge.tech/docs/aos-core/architecture/communication-manager/
[aos-sm]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/
[aos-launcher]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/launcher
[sibros-updater]: https://sibros.tech/products/oems/deep-updater
[sibros-model]: https://sibros.tech/resource-center/vehicle-modeling
[sibros-dcp]: https://sibros.tech/deep-connected-platform
[sibros-sdk]: https://sibros.tech/products/developers/apis-sdks
[sibros-linux]: https://sibros.tech/post/inside-automotive-technology-overcoming-ota-challenges-for-embedded-linux-systems
[sibros-android]: https://sibros.tech/post/sibros-and-android-integrations-capabilities
[lab-deps]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/contracts/software-delivery-dashboard/coverage-matrix.v1.json:108
[lab-package]: /Users/alexagizim/OpenAI/aosedge-sdv-demo/apps/demo-orchestrator/src/aosedge_demo_orchestrator/service_packages.py:151
