<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# AGL SoDeV и позиционирование AosEdge рядом с AAOS SDV

25 ноября 2026 года

**AGL определяет SoDeV как открытую референсную платформу для построения
SDV:** заранее интегрированный набор технологий для разделения доменов,
виртуализации устройств и переноса гостевого ПО между аппаратными платформами.
В её практические сценарии входит AAOS IVI рядом с AGL и Zephyr.
[Объявление доступности SoDeV][agl-release], [демонстрация Honda][agl-honda].

**Google AAOS SDV — более широкий стек, чем привычный Android infotainment.**
Он предлагает собственные среды исполнения автомобильных сервисов,
middleware, lifecycle, телеметрию и обновления. Поэтому AosEdge рядом с ним
нужно позиционировать с учётом уже имеющихся механизмов.
[Архитектура AAOS SDV][google-architecture], [обзор платформы][google-sdv].

**Предлагаемое место AosEdge — доставка и эксплуатация сервисов на уровне
парка автомобилей и координация их жизненного цикла в неоднородной бортовой
системе.** Это оценка позиционирования: Linux-сервисы исполняются через
AosCore, а Android-пакеты устанавливаются через штатные механизмы Android
с OEM-адаптером. Полнота такой интеграции должна подтверждаться для каждой
платформы. [Архитектура AosEdge][aos-platform],
[граница интеграции Google Update Manager][google-update].

## Как SoDeV определяет себя

SoDeV — инициатива AGL Software Defined Vehicle Expert Group. В её разработке
участвуют Panasonic Automotive Systems, Honda, Toyota, Mazda, AISIN,
Renesas и другие компании. В общий пакет входят AGL Unified Code Base,
контейнерные технологии, VirtIO, Xen, Yocto Project и Zephyr; отдельное
направление связано с ELISA и будущими safety-сценариями.
[Страница проекта][agl-sodev].

Участникам предлагается общая основа, на которой они могут создавать
собственные автомобильные функции. Так AGL уменьшает повторяющуюся
интеграционную работу и зависимость гостевого ПО от конкретного BSP.
AGL как организация ставит цель дать 70–80% исходной основы для серийного
проекта. Это заявленная цель AGL, а не измеренная готовность любой
конфигурации SoDeV. [Цели AGL][agl-about].

История выпуска различает два события: **5 декабря 2025 года** SoDeV
анонсировали, а **14 мая 2026 года** объявили начальную доступность в AGL
UCB Ultimate Unagi для Sparrow Hawk и облачных сред. Формулировка initial
availability задаёт более точный статус, чем утверждение о полностью
завершённой платформе для всех автомобильных доменов.
[Анонс][agl-launch], [начальная доступность][agl-release].

## Какие цели они ставят

| Цель | Что она меняет для OEM и поставщиков |
| --- | --- |
| Разработка ПО до готовности аппаратуры | Гостевые компоненты можно разрабатывать и проверять в виртуальном окружении |
| Перенос между поколениями SoC | VirtIO отделяет гостевой интерфейс устройства от реализации BSP и backend |
| Консолидация ECU | Разные функции сосуществуют в отдельных доменах на общем вычислителе |
| Повторное использование общей инфраструктуры | Участники разделяют затраты на виртуализацию, графику, сборку и интеграцию |
| Согласованная работа нескольких экранов | Unified HMI поддерживает построение распределённого cockpit UI |

Основание: [объявление SoDeV][agl-launch],
[обзор технической работы на COSCUP 2026][agl-coscup].

В сентябре 2026 года AGL изложила три горизонта развития:

| Горизонт AGL | Содержание | Как понимать статус |
| --- | --- | --- |
| Realistic | IVI и cluster на VirtIO, Unified HMI, референсная аппаратура | Ближайшая к серийному применению работа |
| Romantic | Real-time Linux, Zephyr, функциональная безопасность и safety islands | Более сложная инженерная и исследовательская область |
| Fantastic | Более глубокая интеграция с облаком, LXC, K3S и CNCF | Долгосрочное направление |

Это собственная классификация AGL. Она не задаёт календарных сроков и не
означает наличия общей safety-сертификации SoDeV.
[Объяснение целей руководителем SDV Expert Group][agl-goals].

## Архитектура и автомобильные домены

В реализации с Xen контрольный домен Dom0 управляет системой, DomD
обслуживает аппаратные устройства и VirtIO backend, а гостевые DomU
исполняют функции. Обзор Honda показывает AAOS infotainment, AGL instrument
cluster и Zephyr на одном SoC. Работа с Xen и ELISA формирует путь к
функциональной безопасности, который нужно отличать от сертификата
конкретной законченной системы. [Демонстрация Honda][agl-honda].

У SoDeV есть направления IVI, приборной панели, gateway VM и изолированных
доменов ADAS/AD. Их зрелость различается: консолидацию cockpit уже показывают,
а real-time и safety развиваются отдельно. [Направления SoDeV][agl-goals].

VirtIO даёт переносимый контракт устройств, но его применение требует
реальных backend, настройки загрузки, памяти, графики и аппаратного
разделения. AGL отдельно описывает эти трудности при переносе на ARM.
Поэтому обещание «поддерживает VirtIO» не заменяет квалификацию
конкретного аппаратного сочетания. [Технические доклады COSCUP][agl-coscup].

## Отношение к AAOS

**На уровне infotainment AGL UCB и AAOS предлагают разные варианты стека.**
У OEM есть выбор приложений, UI и платформенной экосистемы.
Это сопоставление назначения [AGL UCB][agl-about] и
[Android Automotive][google-aaos].

**На уровне SoDeV AAOS может быть одним из гостей.** Это подтверждено
не только схемой: AGL описывает демонстрацию Honda на R-Car V4H с AAOS IVI,
AGL cluster и Zephyr. Публичный workspace Raspberry Pi также содержит
отдельные варианты AGL cluster и AAOS DomA.
[Описание Honda][agl-honda], [репозиторий SoDeV для Raspberry Pi][agl-rpi].

Практическая интерпретация: производитель может выбрать Android для IVI,
AGL для части cockpit и RTOS для отдельной функции, используя общую
платформу виртуализации. Это позволяет AGL работать с OEM, уже выбравшими
Android, без обязательной замены их infotainment-стека.

AAOS относится к открытому AOSP. Google Automotive Services — отдельно
лицензируемый набор приложений и сервисов. Поэтому выбор AGL, AOSP и GAS
нужно обсуждать раздельно: противопоставление «открытый AGL против закрытого
Android» искажает положение дел. [Определения Android и GAS][google-aaos].

## Отношение к Google AAOS SDV

Под Google SDV здесь понимается **Android Automotive OS for Software Defined
Vehicles**, а не весь набор автомобильных продуктов Google и не отдельная
облачная услуга. В марте 2026 года Google описала расширение Android за
пределы IVI: core compute, body controls, cluster, связь сервисов и
независимые обновления. [Объявление Google][google-launch].

Публичная архитектура включает SDV Core, SDV Media и IVI, VirtIO,
VSIDL/Protobuf, собственные системные агенты и APEX-пакеты сервисов.
Display Safety включает HAR и Safety Monitor. Эти компоненты имеют
конкретные обязанности внутри Android-доменов.
[Обзор AAOS SDV][google-sdv], [логическая архитектура][google-logical].

| Вопрос | AGL SoDeV | Google AAOS SDV |
| --- | --- | --- |
| Основной предмет | Интеграция доменов и открытой инфраструктуры SDV | Android-платформа исполнения автомобильных функций |
| Отделение от аппаратуры | Hypervisor, driver domains, VirtIO backend/frontend | Android guest profiles и VirtIO-интерфейсы |
| Выбор гостевых систем | Примеры AGL, AAOS, Zephyr и Linux | SDV Core, Media и IVI на Android-основе |
| Приборная панель | AGL cluster и Unified HMI в референсных конфигурациях | Display Safety, HAR, Safety Monitor и связь с IVI |
| Связь сервисов | Собирается из интегрируемых проектов и интерфейсов | Собственный стек SDV Comms, VSIDL, discovery, SOME/IP integration |
| Жизненный цикл | Открытая интеграционная платформа; контейнерные и облачные направления развиваются | Orchestrator, Health Monitor и Update Manager внутри VM |

Сравнение является инженерной интерпретацией [материалов AGL][agl-sodev],
[целей SoDeV][agl-goals] и [системной архитектуры Google][google-architecture].

У них есть техническая основа для совместного размещения — гостевые домены
и VirtIO. Но демонстрация **AAOS IVI на SoDeV** не доказывает готовую поддержку
**SDV Core и SDV Media**. Дополнительно нужны проверка устройств,
междоменной связи, аттестации, графики, обновлений и Display Safety.
В изученных официальных материалах AGL подтверждён AAOS IVI; общей
квалифицированной комбинации SoDeV с Google Core/Media они не устанавливают.

Мой стратегический вывод: SoDeV и AAOS SDV могут дополнять друг друга
при интеграции, но частично конкурируют за роль общей автомобильной основы.
Особенно пересекаются guest environments, cockpit, коммуникации, cloud
development и lifecycle. Описывать их как полностью независимые слои
было бы слишком сильным упрощением.

## Где остаётся место AosEdge

Документация AosEdge определяет его как платформу orchestration для edge:
AosCloud управляет подключёнными Units, а AosCore исполняет задания,
управляет сервисами, политиками и состоянием на устройстве.
Модель Unit/Node позволяет организовать несколько вычислительных узлов.
[Определение AosEdge][aos-platform], [модель Unit и Node][aos-unit-node].

Предлагаемая формулировка для OEM:

> AosEdge обеспечивает доставку, развёртывание и эксплуатацию автомобильных
> сервисов на уровне парка и нескольких бортовых вычислительных доменов.
> Он использует возможности выбранной SDV-платформы и связывает их
> с управлением версиями и состоянием автомобиля в облаке.

Для SoDeV это предложение готовой интеграции эксплуатационного слоя:
референсная виртуализированная система получает управляемые сервисы,
облачные назначения и проверяемые результаты обновлений. Конкретное
размещение AosCore в Linux-домене и его полномочия определяет OEM.

Для Google SDV это предложение OEM-координации обновлений и эксплуатации,
которая также охватывает Linux-сервисы и другие узлы вне Android-доменов.
Внутри Google VM сохраняются Google Orchestrator, локальные политики
и штатные установщики.

### Реальная точка интеграции с Google

Google прямо указывает: Update Manager обновляет **свою VM**, а клиент,
предоставляемый системным интегратором, доставляет payload и координирует
обновление автомобиля в целом. API использует VSIDL и доступен только
авторизованным клиентам. Это конкретная точка для OEM-интеграции AosEdge.
[Update Manager][google-update].

Предлагаемая схема ответственности:

| Участник | Что ему поручить |
| --- | --- |
| AosCloud | Назначение версии автомобилю или группе и учёт результатов |
| AosCore | Исполнение Linux-сервисов и координация поддержанных задач обновления |
| OEM-адаптер | Согласование задания Aos с API и состоянием нативного установщика |
| Android / SDV Update Manager | Проверка и применение APEX или системного OTA, управление локальным подтверждением и откатом |
| Платформа SoDeV или другая бортовая основа | Изоляция, I/O, VM lifecycle и доступность необходимых устройств |

Это предложение интеграции, а не утверждение о готовом upstream-коннекторе.
Протоколы, состояние и подписи Aos и Android должны согласовываться
явно. Общий откат нескольких VM также не следует автоматически из
поддержки rollback каждой отдельной VM.

### Где есть пересечение и конкуренция

| Область | Что уже есть у соседних платформ | Чем AosEdge должен подтверждать ценность |
| --- | --- | --- |
| Оркестрация | Google имеет Orchestrator и lifecycle service bundles | Работа с парком и несколькими типами runtime; ясная граница локального управления |
| OTA | Google имеет APEX/system update и Update Manager | Координация поддержанных установщиков, совместимость версий и достоверный итог кампании |
| Телеметрия | Google имеет telemetry; AGL развивает cloud/data routing | Эксплуатационная наблюдаемость сервисов и узлов, полезная OEM |
| Контейнеры | Они присутствуют в SoDeV и его направлениях развития | Проверяемое развёртывание и сопровождение сервисов через AosCloud/AosCore |
| Идентичность и доступ | У Google собственные security mechanisms; у Aos IAM | Согласованная модель доверия между доменами и облаком |

Основание для существующих возможностей: [AAOS SDV][google-sdv],
[системная архитектура и telemetry][google-architecture],
[предложение VSS/VISS и vehicle-to-cloud в AGL][agl-data],
[развёртывание AosCore][aos-deployment]. Правая колонка задаёт требования
к доказательству ценности в конкретной интеграции.

У AGL уже есть инициативы vehicle-to-cloud и обработки автомобильных данных.
Например, предложение EMQ описывает связь DDS/SOME-IP с MQTT/HTTP/gRPC
и обработку потоков. Поэтому простое наличие облачного соединения
не является достаточным отличием AosEdge. [Материалы AGL по данным][agl-data].

## Как представить предложение разным участникам

| Аудитория | Предлагаемое сообщение | Что показать |
| --- | --- | --- |
| AGL SDV Expert Group | AosEdge как подключаемая интеграция доставки и эксплуатации сервисов для SoDeV | Публично воспроизводимая сборка и обновление Linux-сервиса в гостевом домене |
| OEM с AAOS и Google SDV | Единая эксплуатационная модель для поддержанных Android и Linux-компонентов | Android update через штатный API рядом с независимым обновлением Linux-сервиса |
| OEM с несколькими SoC и поставщиками | Управление сервисами и версиями между вычислительными узлами | Назначение, состояние и восстановление при отказе одного узла |
| Tier 1 и интегратор | Повторно используемые адаптеры и контракты вместо новой уникальной интеграции | Явные владельцы lifecycle, матрица версий и проверяемый результат установки |

Сильный демонстрационный сценарий: на одной SDV-платформе работают
AAOS IVI, отдельная приборная среда и Linux-сервис; AosCloud назначает
обновление, AosCore обновляет свой сервис, OEM-клиент вызывает нативный
Android updater, а после перезапуска видно фактически установленную
версию и функциональный результат. Ошибка одного компонента должна
отображаться как частичный результат с определённым восстановлением.
Это предложенный критерий демонстрации, не результат текущего исследования.

У нас уже есть локальный [проект интеграции AosEdge OTA с AAOS и HAR][local-ota]
и [офлайн-сборка SoDeV для Pi 5][local-agl]. Первый описывает архитектуру,
второй — подготовленный образ с открытыми аппаратными проверками.
Они дают исходный материал для такой демонстрации, но не подтверждают
завершённую общую интеграцию AosEdge с upstream SoDeV и Google SDV.

Обещания поддержки любых ОС, safety-сертификации всей системы,
горячей замены любого Android-компонента и общего атомарного rollback
потребовали бы отдельных доказательств. Внешнее позиционирование следует
ограничить опубликованными и воспроизводимо проверенными сочетаниями.

Исследование основано на публичных заявлениях проектов, технической
документации и сохранённых проектных материалах. Новых сборок,
изменений архитектуры и испытаний стенда в его рамках не выполнялось.

[agl-about]: https://www.automotivelinux.org/about/
[agl-launch]: https://www.linuxfoundation.org/press/agl_sodev
[agl-release]: https://www.linuxfoundation.org/press/automotive-grade-linux-releases-open-source-sodev-reference-platform-for-software-defined-vehicles-and-welcomes-five-new-members
[agl-sodev]: https://lf-automotivelinux.atlassian.net/wiki/spaces/VE/pages/602996743/AGL+SDV+Reference+Platfrom+-+SoDeV
[agl-goals]: https://www.automotivelinux.org/blog/no-single-vendor-can-build-the-software-defined-vehicle-alone-why-agls-sodev-exists/
[agl-honda]: https://www.automotivelinux.org/blog/hondas-chief-architect-on-sdv-it-is-impossible-to-achieve-it-alone/
[agl-coscup]: https://www.automotivelinux.org/blog/software-defined-vehicle-accelerated-by-open-source-agls-track-at-coscup-2026/
[agl-rpi]: https://github.com/automotive-grade-linux/sodev-demo-workspace-rpi
[agl-data]: https://lf-automotivelinux.atlassian.net/wiki/spaces/VE/pages/629014536/Interoperable+VSS+VISS+layer+of+SoDev
[google-aaos]: https://source.android.com/docs/automotive/start/what_automotive
[google-launch]: https://android-developers.googleblog.com/2026/03/Beyond-Infotainment-Extending-Android-Automotive-OS-for-Software-defined-Vehicles.html
[google-sdv]: https://source.android.com/docs/automotive/sdv
[google-architecture]: https://source.android.com/docs/automotive/sdv/sdv-system-architecture
[google-logical]: https://source.android.com/docs/automotive/sdv/core-areas/what-service
[google-update]: https://source.android.com/docs/automotive/sdv/core-areas/sdv-update-manager
[aos-platform]: https://docs.aosedge.tech/docs/aos-core/system-overview/what-is-aosedge
[aos-unit-node]: https://docs.aosedge.tech/docs/aos-core/system-overview/unit-and-node-model
[aos-deployment]: https://docs.aosedge.tech/docs/aos-core/deployment-flows/
[local-ota]: /Users/alexagizim/OpenAI/aosedge-google-sdv-ota-design.md
[local-agl]: /Volumes/SDV-Lab/AGL%20SoDeV/results/offline-20261105T055259Z/delivery/README.md
