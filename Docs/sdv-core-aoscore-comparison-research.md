<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Основные отличия Google SDV Core от AosCore

25 ноября 2026 года

**Google SDV Core — автомобильная операционная среда на основе Android
с middleware и системными службами для распределённых автомобильных
функций. AosCore — набор компонентов управления сервисами и узлами,
интегрируемый поверх выбранной ОС.** Они пересекаются в исполнении,
идентификации, мониторинге и обновлении сервисов, но имеют разные границы.
[SDV Core integration guide][g-core], [архитектура AosCore][a-architecture].

Для OEM SDV Core предлагает готовый контракт разработки автомобильных
сервисов: интерфейсы, обнаружение, доверие, режимы автомобиля и lifecycle.
AosCore предлагает управляемую среду размещения и эксплуатации приложений.
Прикладные контракты и автомобильные системные функции интегратор может
добавить отдельными компонентами. Это вывод из сравнения возможностей
ниже, а не заявление о полной взаимозаменяемости.

**Для нашего демо уточнение особенно важно:** отдельной Google Core VM
у нас нет, но SDV Media основана на Core и включает его функциональность.
Мы сохранили Google runtime и updater в Media, а собственные сервисы
разместили в Linux/AosCore. [База SDV Media][g-media],
[архитектура демо][demo-design].

## Объём и версии сравнения

Сравниваются бортовые компоненты SDV Core и AosCore. AosCloud учитывается
как внешняя система управления, с которой AosCore штатно взаимодействует.
Функции облачного продукта не приписываются самому AosCore.

- Google: актуальная документация на дату исследования; состав AOSP
  проверен по `android-17.0.0_r1`. Для `device/google/sdv` тег разрешился
  в коммит `f4bfa128d5d9fb21adca8430694cc16c90b6144a`.
- Aos: Linux-реализация `aos_core_cpp` v9.2.1,
  `39f9f7ef314b55e940da8e97ade4fdf601ce5c3b`, и библиотека
  `aos_core_lib_cpp` v9.2.1. Это также текущая публичная `main`
  Linux-реализации на дату исследования.

У Aos есть отдельная [реализация для Zephyr][a-zephyr]. Её возможности
нужно оценивать отдельно: Linux-контейнерный runtime нельзя автоматически
приписывать RTOS-порту. Основная таблица относится к Linux-пути AosCore,
используемому в нашем демо.

## Из чего состоит SDV Core

SDV Core использует GKI, Android init, native libraries и системные
службы Android. Java VM, Java framework и обычный GUI в этот профиль
не входят. Поддерживаются виртуализированное и bare-metal размещение.
[Определение SDV Core][g-core].

В исходной сборке Android 17 выделены следующие группы:

| Группа | Компоненты и назначение |
| --- | --- |
| Прикладные коммуникации | RPC и data transport agents, Service Discovery, VSIDL и middleware libraries |
| Исполнение сервисов | Service Bundle Registry, Lifecycle Manager, service bundle runner |
| Правила работы | Orchestrator и Vehicle Mode and Power Management |
| Наблюдение | Health Monitor и telemetry agent |
| Обновления | SDV Update Manager, APEX и системный A/B update path |
| Связь с автомобильными ECU | SOME/IP broker и подключаемая реализация SOME/IP stack |

Состав проверен по [core services][g-packages],
[automotive services][g-automotive-packages],
[telemetry packages][g-telemetry-packages] и
[init-описанию агентов][g-agents]. OEM выбирает реализации и конфигурацию
обязательных платформенных частей; наличие интерфейса в стеке не
означает готовность конкретного автомобильного устройства.

## Сводное сравнение

| Область | Google SDV Core | AosCore в Linux |
| --- | --- | --- |
| Уровень поставки | Android OS profile с собственными kernel/userspace boundaries | Пользовательские компоненты поверх ОС и BSP интегратора |
| Единица исполнения | Native service bundle instance в отдельном процессе | Service instance в контейнерном или другом подключённом runtime |
| Пакет приложения | Подписанный APEX с одним или несколькими service bundles | OCI-образы и слои сервисов; component images для соответствующих runtimes |
| Контракт связи приложений | VSIDL/Protobuf, RPC, pub/sub, discovery и service identity | IP-сеть, DNS и правила доступа; прикладной протокол выбирают сервисы и интегратор |
| Решение о запуске | Локальный Orchestrator учитывает vehicle, power и custom modes | CM согласует desired state с узлами и ресурсами; SM исполняет назначения |
| Несколько вычислителей | Взаимодействующие SDV instances и сервисы в распределённой автомобильной системе | Unit с Main/Secondary Nodes, общей координацией и отчётом в AosCloud |
| Режимы автомобиля | Штатный VPM и его связь с Orchestrator | Требуется платформенная интеграция автомобильных режимов |
| Доверие | Android boot/attestation, DICE, идентичность VM и service bundles, communication authorization | IAM, сертификаты, provisioning, PKCS#11 и permissions сервисных инстансов |
| Работоспособность | Health Monitor: heartbeats, recovery state, communication QoS, VM health | Состояние исполнения, restart, ресурсные метрики, alerts и журналы |
| Автомобильная телеметрия | Настраиваемые data sources, triggers, aggregators и reports | Штатный мониторинг узлов и сервисов; прикладная телеметрия добавляется сервисами |
| Обновления | Нативный Update Manager своей VM, APEX и системные A/B updates | Координация SOTA/components, подключаемые исполнители и платформенные адаптеры |
| Облачное управление | Клиенты и backend интегратора вокруг бортовых API | CM имеет штатный протокол взаимодействия с AosCloud |

Детали и источники для каждой области приведены далее. Таблица сопоставляет
назначение механизмов; она не является результатом performance benchmark.

## Операционная система и перенос приложений

SDV Core задаёт Android GKI, ABI и границы аппаратной интеграции.
Текущие требования предписывают GKI и размещение аппаратных дополнений
в соответствующих vendor-модулях и интерфейсах. Это позволяет сохранять
общую системную основу между аппаратными платформами.
[SDV Core requirements][g-requirements].

AosCore Linux устанавливается как набор systemd-служб. ОС, драйверы
и аппаратная поддержка являются отдельными входами интеграции.
Это даёт возможность использовать подходящий BSP, но перенос зависимостей
и конфигурации остаётся инженерной работой. [Установка AosCore][a-install].

Для приложения разница практическая: существующий Linux-сервис с Python,
glibc и GPU-библиотеками естественно интегрировать в Linux-runtime Aos.
Для SDV Core нужно подготовить Android-совместимые зависимости и native
service bundle, а также подключить необходимые API. Поддержка ARM64
обеими платформами не создаёт бинарной совместимости между ними.

Контейнерные слои Aos тоже имеют платформенные зависимости: выбранный
runtime использует host filesystem binds и overlay. Наличие OCI-формата
само по себе не доказывает запуск любого Docker-образа без адаптации.
[Файловая система runtime Aos][a-filesystem].

## Middleware и связь с ECU

В Google разработчик задаёт RPC и публикуемые данные через VSIDL и
Protobuf. Сгенерированные библиотеки участвуют в регистрации endpoints,
discovery и связи между сервисами. Логическая модель использует topics
для pub/sub и channels для RPC. [VSIDL][g-vsidl],
[логическая архитектура][g-logical].

AosCore настраивает адреса, namespaces, bridge/veth, DNS, firewall и
ограничения сетевого трафика. Это инфраструктура связи, на которую
приложения ставят свой протокол. [Networking AosCore][a-network].

**Внутренний gRPC между CM, SM, IAM и MP не является аналогом VSIDL
для всех автомобильных приложений.** Он обслуживает управление AosCore.
В рассмотренном составе AosCore нет общего прикладного middleware,
эквивалентного связке VSIDL, Service Discovery и SDV Comms.
Это граница проверенного состава, а не запрет использовать gRPC, DDS,
MQTT или иной middleware внутри Aos-сервисов.
[Архитектура AosCore][a-architecture].

Google также имеет отдельную точку подключения SOME/IP stack через
broker и AIDL-интерфейс. Доступна reference implementation на vsomeip;
integration guide отдельно отмечает её непроизводственный статус.
Готовность собственного ECU-стека определяет выбранная интеграция.
[SOME/IP overview][g-someip], [SDV Core integration][g-core].

В нашем демо автомобильные данные обеспечивают VDP, KUKSA и OEM-интерфейсы.
Это компоненты платформы вокруг AosCore. VSS-дерево сигналов и API KUKSA
не равны всей модели сервисов и коммуникаций Google; между ними нужен
явный контракт преобразования. [Архитектура стенда][demo-functional].

## Оркестрация и режимы автомобиля

Orchestrator Google работает локально в каждой SDV VM. Он определяет,
когда создавать, запускать, останавливать и уничтожать service bundle
instances по конфигурации vehicle, power и custom modes. Исполнение
обслуживает Lifecycle Manager. [Orchestrator][g-orchestrator].

В Aos CM выбирает, на каком Node/runtime запускать инстанс, учитывая
совместимость платформы, labels, ресурсы и приоритеты. SM выполняет
назначение. Это более явный механизм размещения приложений между
управляемыми узлами. [Scheduling and Placement][a-placement],
[launcher в библиотеке v9.2.1][a-lib-launcher].

Эти механизмы отвечают на разные вопросы: Google прежде всего задаёт
условия жизненного цикла функции, Aos — состав и размещение управляемых
инстансов. У обоих есть локальная логика исполнения; противопоставлять
«Google работает локально, Aos требует облачного вызова для каждого
запуска» неверно. Aos хранит состояние и поддерживает восстановление
инстансов, а допустимая работа без облака зависит в том числе от offline
TTL. [Service Lifecycle][a-lifecycle], [Launcher][a-launcher].

VPM Google распространяет vehicle modes и отдельное power state для
каждой VM, взаимодействуя с платформой. Аналогичного общего автомобильного
VPM в рассмотренном AosCore нет. В нашем проекте Safe Stop — собственная
интеграция для определённых операций обновления. Она не покрывает весь
контракт ignition, sleep/resume и mode-based lifecycle.
[VPM][g-power], [Safe Stop в демо][demo-safe-stop].

Наличие нескольких Google VM не означает облачного планировщика ресурсов,
а перебалансировка Aos не означает live migration памяти процесса:
описанный механизм переразмещает инстансы через stop/start.
[Aos rebalancing][a-placement].

## Идентичность и безопасность

Google SDV использует identity service bundles и доверие к VM на основе
цепочки загрузки. SDV DICE profile связывает идентичность с ПО, boot state
и версиями безопасности. Политики разрешают конкретное взаимодействие
сервисов. [Service identity][g-identity], [DICE profile][g-dice],
[размещение authorization policies][g-authz].

В Aos IAM управляет provisioning и X.509-сертификатами компонентов;
межкомпонентная связь защищается mTLS. PKCS#11 позволяет использовать
аппаратное хранение ключей. Для доступа инстансов к functional servers
IAM поддерживает secret-based permissions. [Security Model AosCore][a-security].

Сертификат клиента отвечает на вопрос о его идентичности, а attestation
дополнительно доказывает свойства загруженного ПО. Поэтому IAM и DICE
нельзя считать двумя названиями одного механизма. Secure Boot и проверку
образов можно обеспечить платформой Aos, но это само по себе не создаёт
совместимость с Google SDV Secure Mesh и его политиками.

## Health monitoring и телеметрия

Google Health Monitor принимает сигналы aliveness, отслеживает recovery
и communication QoS и формирует VM health. OEM listener принимает
системное решение о реакции, например диагностике или перезапуске VM.
Наличие HM не означает, что безопасная реакция уже определена за OEM.
[Health Monitor][g-health].

AosCore собирает CPU, RAM, disk и network metrics для узла и инстансов,
формирует alerts и предоставляет журналы. Контейнерный runner также
отслеживает состояние исполнения и перезапуски. Это полезная эксплуатационная
наблюдаемость, но она не доказывает, что приложение выдаёт правильный
результат в требуемый срок. [Monitoring AosCore][a-monitoring],
[runner v9.2.1][a-runner].

У Google Telemetry есть отдельная модель конфигурируемых кампаний:
источники данных, triggers, aggregators и reports. Она позволяет менять
сценарии сбора и обработки данных без обновления самой функции.
[Metrics configuration][g-telemetry].

В Aos такую прикладную аналитику можно реализовать отдельными управляемыми
сервисами и backend. Наши Brake/Tire и Vision-компоненты являются
прикладными функциями; их результаты следует отличать от штатной
ресурсной телеметрии AosCore. [Контракты демо][demo-functional].

## Пакеты и обновления

В Google минимальная единица обновления — APEX, который может содержать несколько
service bundles одного издателя. Каждый запущенный bundle instance
соответствует отдельному процессу. Обновляется весь APEX;
это не та же гранулярность, что отдельный RPC endpoint.
[Логическая архитектура][g-logical].

SDV Update Manager управляет обновлением своей VM: подготовкой,
активацией, подтверждением и откатом. APEX активируется после reboot.
Доставку payload и координацию автомобиля в целом выполняет клиент
системного интегратора. [Update Manager][g-update].

AosCore принимает desired state, организует получение образов и
поручает применение выбранным runtimes. В Linux v9.2.1 есть container,
boot и rootfs; OEM может добавить собственный адаптер.
Контейнерный сервис может обновляться без reboot всей ОС, но перезапуск
его экземпляра и непрерывность функции нужно оценивать отдельно.
[Фабрика runtimes][a-runtimes], [container runner][a-runner].

Для Android-цели адаптер Aos использует нативный Google updater.
Штатный Linux rootfs runtime не заменяет Android APEX/AVB/Boot Control.
Такая интеграция уже продемонстрирована для HAR на Pi: AosCloud
доставляет релиз, координатор Aos ждёт Safe Stop, Google применяет APEX,
затем проверяется версия и отправляется результат.
[Результат Safe Stop][demo-safe-stop], [парный APEX-релиз][demo-paired].

## Несколько узлов и облако

SDV Core разработан для локальной распределённой автомобильной системы:
экземпляры обмениваются данными между VM или вычислителями.
Aos объединяет Nodes в Unit, где Main Node координирует SM остальных
узлов и агрегирует статус для AosCloud.
[Системная архитектура Google][g-architecture],
[Multi-Node AosCore][a-multinode].

Это различие области управления: у Google стандартизирован бортовой
стек сервисов, у Aos есть штатное соединение бортовой системы с AosCloud.
При этом Google предоставляет API для внешнего управления и инструменты
облачной разработки; наличие слова cloud в обеих экосистемах не делает
их облачные компоненты функционально одинаковыми.

## Что это означает для нашего демо

В исходной архитектуре AosCore размещает собственные vehicle services
вместо отдельной Core VM. **Точная формулировка: выбран другой runtime
для наших сервисов, при этом Google Core-derived runtime остаётся
в SDV Media.** В AOSP `sdv_media_arm64` наследует `sdv_core_arm64`, а тот
использует общую Core base. База включает Orchestrator, LCM, registry,
health, update и communication agents.
[Makefile Media][g-media-makefile], [Core packages][g-packages].

Это описание наследования исходных сборок. Набор фактически включённых
и запущенных агентов конкретного образа демо определяется его
конфигурацией. Работа Google Update Manager и коммуникаций в DomM
подтверждена сохранёнными HAR-прогонами. [Результат на Pi][demo-paired].

| Область в демо | Что уже выбрано или доказано | Какой вывод допустим |
| --- | --- | --- |
| Собственные сервисы | Linux/AosCore, VDP и KUKSA; отдельные версии прикладных сервисов | Есть собственная сервисная среда; она не доказывает эквивалентность всему SDV Core |
| HAR APEX | AosCloud → Aos coordinator → Google Update Manager, Safe Stop и DomM-only reboot | Доказана интеграция доставки Aos с нативным Google установщиком |
| Автомобильные режимы | Safe Stop для заданных обновлений | Это конкретная OEM-функция, а не полная реализация VPM |
| Middleware данных | VDP/KUKSA и OEM-проекции в Google-домены | Интерфейсы соединены под наши сценарии; общий SDV Comms за пределами Android этим не реализован |
| Health и telemetry | Ресурсный мониторинг Aos и проверки конкретных функций | Общий аналог Google HM и конфигурируемой Telemetry требует отдельного решения |
| Полные OS updates | Media OTA — отдельная инженерная работа, AAOS OTA отложена | Успешный HAR update не подтверждает обновление всей Android ОС |

Основание по статусам: [архитектура][demo-design],
[текущий объём работ][demo-work], [квалификация HAR][demo-safe-stop].

Для нашей продуктовой формулировки корректно говорить:

> AosCore исполняет и сопровождает наши автомобильные сервисы в выбранной
> Linux-среде и связывает их с AosCloud. Google SDV Media и AAOS выполняют
> свои функции, а обновления Google-компонентов проходят через нативные
> механизмы с OEM-координацией Aos.

Если требуется именно заменить SDV Core для определённой продуктовой
функции, сравнивать нужно весь состав: Linux, AosCore, middleware,
режимы автомобиля, health, trust и update adapters. Добавлять все
функции Google автоматически не требуется; необходимый набор задают
требования конкретного автомобиля.

## Пределы выводов

Это сравнение документации и исходных составов. Оно не устанавливает,
какой стек быстрее, экономнее или безопаснее на одной и той же нагрузке.
Опубликованные минимальные требования SDV Core не являются замером
потребления; сопоставимого измерения AosCore здесь нет.

Работы с кодом продукта, сборки и новые стендовые испытания не выполнялись.
Проверены ссылки, структура записки и соответствие ключевых выводов
документации и выбранным исходным ревизиям.

[g-core]: https://source.android.com/docs/automotive/sdv/workstreams/core/integration-guide
[g-requirements]: https://source.android.com/docs/automotive/sdv/workstreams/core/requirements
[g-architecture]: https://source.android.com/docs/automotive/sdv/sdv-system-architecture
[g-logical]: https://source.android.com/docs/automotive/sdv/core-areas/what-service
[g-vsidl]: https://source.android.com/docs/automotive/sdv/core-areas/vsidl
[g-orchestrator]: https://source.android.com/docs/automotive/sdv/core-areas/orchestrator
[g-power]: https://source.android.com/docs/automotive/sdv/core-areas/power-management
[g-health]: https://source.android.com/docs/automotive/sdv/core-areas/health-monitor
[g-identity]: https://source.android.com/docs/automotive/sdv/core-areas/service-identity
[g-dice]: https://source.android.com/docs/automotive/sdv/workstreams/core/vm-attestation/dice-profile
[g-authz]: https://source.android.com/docs/automotive/sdv/workstreams/core/comms-authorization/deployment
[g-someip]: https://source.android.com/docs/automotive/sdv/some-ip-integration
[g-telemetry]: https://source.android.com/docs/automotive/sdv/workstreams/telemetry/metrics-configuration
[g-update]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager
[g-media]: https://source.android.com/docs/automotive/sdv/workstreams/media/integration-guide
[g-packages]: https://android.googlesource.com/device/google/sdv/+/refs/tags/android-17.0.0_r1/sdv_core_base/sdv_packages_core_services.mk
[g-automotive-packages]: https://android.googlesource.com/device/google/sdv/+/refs/tags/android-17.0.0_r1/sdv_core_base/sdv_packages_automotive_services.mk
[g-telemetry-packages]: https://android.googlesource.com/device/google/sdv/+/refs/tags/android-17.0.0_r1/sdv_core_base/sdv_packages_telemetry.mk
[g-agents]: https://android.googlesource.com/device/google/sdv/+/refs/tags/android-17.0.0_r1/sdv_core_base/sdv.agents.rc
[g-media-makefile]: https://android.googlesource.com/device/google/sdv/+/refs/tags/android-17.0.0_r1/sdv_media_arm64/sdv_media_arm64.mk
[a-architecture]: https://docs.aosedge.tech/docs/aos-core/architecture/
[a-install]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/doc/install.md
[a-zephyr]: https://github.com/aosedge/aos_core_zephyr
[a-lifecycle]: https://docs.aosedge.tech/docs/aos-core/service-lifecycle/
[a-placement]: https://docs.aosedge.tech/docs/aos-core/service-lifecycle/scheduling-and-placement
[a-network]: https://docs.aosedge.tech/docs/aos-core/network/
[a-security]: https://docs.aosedge.tech/docs/aos-core/security-model/
[a-monitoring]: https://docs.aosedge.tech/docs/aos-core/monitoring/
[a-launcher]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/launcher
[a-multinode]: https://docs.aosedge.tech/docs/aos-core/multi-node/
[a-lib-launcher]: https://github.com/aosedge/aos_core_lib_cpp/blob/v9.2.1/src/core/cm/launcher/launcher.md
[a-filesystem]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/launcher/runtimes/container/filesystem.cpp
[a-runner]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/launcher/runtimes/container/runner.cpp
[a-runtimes]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/launcher/runtimes.cpp
[demo-design]: /Users/alexagizim/OpenAI/aosedge-google-sdv-ota-design.md
[demo-functional]: hardware-stand-functional-specification.md
[demo-work]: hardware-stand-runtime-work-list.md
[demo-safe-stop]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/aosedge-domd-platform/docs/research/har-safe-stop.md>
[demo-paired]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui/docs/research/pi-driverui-carplay-map-releases-20261121.md>
