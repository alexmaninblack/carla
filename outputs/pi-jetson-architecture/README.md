<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Архитектура стенда Raspberry Pi 5 и Jetson Orin Nano

## Переносимая среда AAOS, 29 ноября

Закреплены системные инструменты, AOSP prebuilts, Go/Rust runtime,
обёртки x86 ABI-инструментов, Git-кэш и Soong/host/Go-кэши. Шесть архивов
занимают 96,2 ГБ. Зависимость Cargo от GnuTLS закреплена отдельным публичным
Ubuntu-пакетом с проверенным SHA-256. Чувствительные входы и `out/target`
исключены; исходные тёплые кэши сохранены.

В отдельной VM без подключения диска Builder восстановлены и сверены
1279579 записей и 207,96 ГБ полезных данных. Совпали 41 запрос инструментов
и 824 пакетные записи; штатный fsck прошёл для 1076 Git-контекстов,
HEAD всех 1074 проектов совпали. Проверены шесть Rust-архивов и права
каталогов пользователя builder. В `downloads` нет Git-зеркал: прежний
счётчик отражал шесть распакованных Rust-пакетов; проверка исправлена
по запечатанному манифесту.

Исходный Builder, DNS-helper и проверочная VM остановлены. Временный диск
и транспорт удалены штатной Lab qualification. Сборки, source sync и
операции с работающим стендом не выполнялись; cache-hit и полная
пересборка остаются неквалифицированными.
[Отчёт и границы](aaos-portable-20261129/README.md) ·
[Реестр профиля](aaos-portable-20261129/portable.lock.json) ·
[Проверка восстановления](aaos-portable-20261129/sealed-verification.json).

## Переносимая среда Jetson, 29 ноября

Закреплены инструменты Ubuntu с GCC 11.4, Yocto GCC 13.5 и GCC 13.2 для
nvcc, sysroot-компоненты, download/Git-кэш и sstate. Пять архивов занимают
48,05 ГБ; реестр связывает их с манифестами файлов, чистой Ubuntu-базой,
декодером и firmware. Приватные и чувствительные входы исключены явно.

В отдельной VM без подключения диска исходного Builder восстановлены и
сверены 230552 записи и 55,97 ГБ полезных данных. Совпали 23 запроса
инструментов и 744 пакетные записи; проверены 124 Git-кэша, восемь слоёв,
54 пары mirror/commit из SBOM и 33 toolchain/kernel sstate-архива.
Для Poco сохранено точное исключение по историческим метаданным; остальные
131 Git-хранилище прошли штатный fsck. Полная сборка и cache-hit не проверялись.

Исходный Builder и проверочная VM остановлены. Временный диск, seed и
транспортные ключи удалены штатной Lab qualification; исходные тёплые кэши
сохранены. Работающий стенд не затронут.
[Отчёт и границы](jetson-portable-20261129/README.md) ·
[Реестр профиля](jetson-portable-20261129/portable.lock.json) ·
[Проверка восстановления](jetson-portable-20261129/sealed-verification.json).

## Внешние входы и цепочка Jetson, 28 ноября

Закреплены 128 внешних объектов общим объёмом 12,4 ГБ: загрузки исходников
и vendor-пакетов, 96 аутентичных Git-деревьев, исходные образы и boot-файлы,
пакеты Vision, ONNX и FP32-планы. Все 372 внешние ссылки из SBOM успешного
secondary-образа сопоставлены с копиями; у 283 HTTP-входов совпали SHA-256.
Проверка без VM восстановила все 619 файлов загрузок с точными байтами
и режимами и сверила 169451 запись в исходных Git-деревьях.

По сохранённым квитанциям прослежена цепочка: Aos build от 21 ноября
00:13 → delivery-диск → secondary/NFS-root 04:33 с исправлениями → пакеты
Perception 0.2.5 и Assessment 0.1.4 → миграция на NVMe → boot kit v0.11.
G011 завершился ошибкой и не подменяет эту цепочку. Исходный архив компиляции
нативной Assessment восстановлен из Git с точным совпадением записанного SHA.

Это привязка последнего сохранённого принятого состояния, без свежего опроса
оборудования. Приватные root/state не копировались; QSPI 36.4.7 остаётся
записанным аппаратным предусловием без дампа. На момент этой описи переносимый
компилятор и восстановление кэша ещё не были проверены; результат следующего
шага приведён выше. Чистая пересборка остаётся неквалифицированной.
Все четыре запущенных цикла Builder остановлены; работающий стенд не затронут.
[Цепочка и границы доказательств](jetson-inputs-20261128/README.md) ·
[Закреплённые входы](jetson-inputs-20261128/jetson-inputs.lock.json) ·
[Проверка восстановления](jetson-inputs-20261128/offline-sealed-verification.json).

## Закрепление AAOS и overlay-исходников, 28 ноября

Во внешнем хранилище сохранены точные копии 98 AAOS kernel/firmware-файлов,
исходный архив kernel и два полных Git bundle Aos Core C++/Core Lib.
Для каждого файла закреплены SHA-256, размер и режим. Проверка без VM
восстановила все 98 файлов и воспроизвела патчи базовых исходников,
17 source-слоёв и трёх известных изменений kernel.

Все 14 manager overlay-каталогов связаны с базовыми коммитами, сохранёнными
рабочими исходниками и каноническими патчами. Для 13 подтверждён исторический
порядок нижних слоёв. У `carplay-ota-cm-inventory-6e5hvEkK` сохранён и проверен
полный верхний слой, но исторический `lowerdir` не найден; его патч привязан
непосредственно к рабочей базе CM. Текущий kernel-патч отличается от прежнего
снимка, поэтому его связь с сохранённым Image не объявлена доказанной сборкой.

Дополнительное чтение исправило усечение первого пути в старом разборе Git
status. Прежние теги сохранены. Все запущенные для чтения Builder VM снова
остановлены; сборки и операции с работающим стендом не выполнялись.
Переносимость остальных внешних инструментов и полная цепочка установленного
Jetson остаются отдельными задачами.
[Отчёт и границы проверки](input-bindings-20261128/README.md) ·
[Закреплённые входы и патчи](input-bindings-20261128/bindings.lock.json) ·
[Проверка восстановления](input-bindings-20261128/offline-verification-sealed.json).

## Опись сборочных входов Builder VM, 28 ноября

По разрешению оператора последовательно обследованы четыре сохранённые
Builder VM. Все снова остановлены; сборки, установка пакетов, fetch/sync
и операции с работающим стендом не выполнялись.

У AAOS совпали базовые HEAD всех 1074 проектов из resolved manifest.
У Jetson совпали восемь upstream-слоёв. Найден более ранний secondary
boot archive с ожидаемым размером. Сохранены 204 записи с точными текстами
исходников и локальных вариантов, 564 наблюдения метаданных, версии
установленных пакетов и отдельные окружения инструментов Factory.

Главные оставшиеся пробелы — изменённые kernel/prebuilt файлы AAOS,
привязка overlay-каталогов к базовым исходникам и патчам, переносимые
внешние зависимости и полная цепочка фактически установленного Jetson.
Это опись входов, а не проверка пересборкой.
[Подробный отчёт](builder-inputs-20261128/README.md) ·
[Машинный реестр](builder-inputs-20261128/summary.json).

## Продолжение инвентаризации, 28 ноября

Запись в Git и каталоги обоих SSD проверена. Шесть тегов из предыдущей
передачи уже импортированы и совпадают с исходными bundles. Дополнительная
сверка выявила локальные изменения, не вошедшие в эти снимки. Для них теперь
есть семь локальных тегов `pi-jetson-worktree-sources-20261128`, по одному
в каждом репозитории владельца. Они сохраняют 491 исходный файл из 19
рабочих копий. Для каждой копии закреплены базовый коммит, точные байты,
режимы файлов и идентификатор восстановленного Git-дерева.

| Репозиторий | Рабочих копий с изменениями | Сохранённых файлов |
| --- | ---: | ---: |
| UnrealEngine5_carla | 1 | 13 |
| aos-vehicle-platform | 2 | 15 |
| aosedge-sdv-demo | 2 | 80 |
| carla | 1 | 65 |
| carla-ego-runtime | 2 | 28 |
| sdv-carplay | 10 | 284 |
| vision-pilot-services | 1 | 6 |

Это архивы восстановления в `inventory/snapshots`, а не принятые изменения
продукта. Исходные рабочие копии и их индексы сохранены. Архивные файлы имеют
суффикс `.source`, чтобы обычный поиск тестов и сборочные инструменты их не
подхватывали. Реестр указывает исходные пути. Генерируемые материалы
`outputs/`, Python bytecode, Finder metadata и ignored-файлы в эти архивы
не включены. Прежний пакет архитектуры и исходники G011 сохраняют свои теги.

Полная проверка восстанавливает все 19 Git-деревьев во временных
репозиториях. Отдельные unit-тесты проверяют материализацию файлов,
исполняемые биты, символьные ссылки, удаления и отказ при повреждении
архива. См. [дополнительный реестр](reproducibility/worktree-source-snapshots.json)
и [команды восстановления](reproducibility/README.md).
Результаты и точная граница проверок записаны в
[квитанции от 28 ноября](reproducibility/verification-20261128.json).

**G011 не является подтверждённой сборкой работающего образа Jetson.**
Сохранённый журнал показывает прерывание на этапе image и итог `FAILED`.
Квитанция подготовки NVMe указывает более ранний secondary boot archive
и базовый образ. Проверка 133 исходников G011 доказывает их сохранность,
а восстановление работающего образа требует замыкания отдельной цепочки
базового образа, secondary root, boot kit и миграционных изменений.
[Проверенные внешние входы и оставшиеся пробелы](reproducibility/external-inputs-audit.json).

Архивы локальные и не отправлены на сервер. Для новых архивных коммитов
использована настроенная EPAM identity оператора; DCO sign-off не добавлен
без подтверждения права на подачу. Исторические механические снимки с
identity `CarlaSim source inventory` сохранены без переписывания.

Далее требуется закрыть внешние сборочные входы Pi и фактическую цепочку
Jetson, затем отдельно квалифицировать сборки. Инвентаризация не запускала
Builder, не пересобирала образы и не меняла оборудование или облако.

**Срез на 27 ноября 2026 года.** Один автомобиль представлен одной AosCloud Test Unit с двумя вычислительными узлами. Raspberry Pi обслуживает кокпит и выполняет роль Main Node. Jetson выполняет обработку видео как Secondary Node. Источник движения, телеметрии и камеры — CARLA на Mac M4. Базовая интеграционная версия стенда — `sdv-carplay/v0.11` от 25 ноября. Манифест CarPlay от 27 ноября фиксирует более свежие APK на той же загрузочной базе Pi. Это сверка локальных исходников, манифестов и сохранённых стендовых проверок. Онлайн-опрос оборудования и облака во время инвентаризации не проводился. [База v0.11][v11] · [Состояние Pi 27 ноября][c109]

## Передача работы в новый диалог, 27 ноября

При повторной сверке в 17:05 по Франкфурту нашлись 47 из 55 рабочих копий исходного [реестра](checkouts.tsv). У всех 47 HEAD совпал с записью. Остальные восемь были отмечены как чистые. Все восемь коммитов доступны в репозиториях владельцев. Исторический реестр ниже сохранён на дату первой описи.

| Что зафиксировано | Результат |
| --- | --- |
| Теги стенда | Сверены объекты и коммиты 12 тегов `sdv-carplay`. Для 11 сверены манифесты в Git. Для `v0.4` сверены внешний манифест и хеш APK из аннотации тега. |
| Сборка Jetson G011 | Для всех 133 исходных файлов из архивной описи найдена восстанавливаемая версия в Git. 51 файл относится к `sdv-carplay`, 81 — к `aos-vehicle-platform`, один — к `vision-pilot-services`. Для 52 файлов точных байтов не было в сравниваемых базовых коммитах владельцев. |
| Текущая разработка Jetson | Отдельный тег сохраняет 102 файла рабочей копии `jetson-nvme-camera`, включая манифест сборщика, Yocto-слой, инструменты и тесты. Ещё один тег сохраняет восемь файлов TensorRT из корневой рабочей копии. Версии README и runtime-патча там отличаются от G011. |
| Vision boot kit и камера M4 | Сохранены 14 уникальных исходников из результатов прогонов. Ещё три привязаны к конкретным Git-блобам через коммит и путь в репозиториях владельцев. Сверены 19 выходных файлов сохранённого boot kit и цель его системной ссылки. |
| Права в этом сеансе | Файлы в рабочем каталоге CarlaSim доступны для записи. `CarlaSim/.git`, репозитории на `SDV-Lab` и `SDV-Dev`, каталог заметок на SSD и `SDV-Releases` доступны для чтения. Подготовленные теги находятся в локальных Git bundles. |

Полный [манифест релизов](reproducibility/pi-test-release-lock.json) описывает две конфигурации стенда. [Манифест исходников](reproducibility/jetson-source-snapshots.json) фиксирует новые коммиты, теги, обязательные базовые ревизии и SHA-256. [Инструкция по восстановлению и проверке](reproducibility/README.md) включает проверку из чистого временного репозитория.

На 28 ноября импорт тегов завершён. Открытые задачи — закрепить версии и доступные для восстановления копии внешних входов Pi и Jetson, затем отдельно квалифицировать сборки обоих образов и сверить результаты с релизными записями. Для исторических тегов требуется проверить доступность входов каждого релиза отдельно.

## Что работает на каждом узле

| Узел и среда | Компоненты | Что видно на стенде |
| --- | --- | --- |
| Mac M4, macOS | CARLA/Unreal, Vehicle Gateway/VISS, Driving Control, агент фронтальной камеры и обмен контекстом кадра | Один выбранный сеанс движения питает оба борта. Driving Control управляет режимом движения и подтверждает Safe Stop. Камера публикует фронтальное изображение по RTSP/TCP. |
| Pi 5 D0, 16 ГиБ, локальный NVMe | Загрузочная цепочка, Xen, Zephyr Dom0 | Dom0 управляет доменами. Из подписанного профиля поднимаются DomD, DomA и DomM. В облаке они представлены одним узлом Pi. |
| Pi DomD, Linux/Yocto | AosCore Main (CM, SM, IAM), Vehicle Data Provider (VDP), KUKSA Databroker, мост к Google Publisher, адаптеры доставки компонентов и реле видео | Локальная граница телеметрии и выдачи приложениями разрешённого доступа. Компоненты, установленные внутри Android-гостей, доступны для доставки через DomD. |
| Pi DomA, AAOS | IVI SDV Gateway, VHAL/CarService, CarPlay receiver, RadioService, DriverUI | Центральный экран показывает AAOS или проекцию iPhone. DriverUI формирует Android-часть приборного экрана: медиа, навигацию или Vision. |
| Pi DomM, Google SDV Media | Vehicle Data Publisher, SDV Comms/Data Tunnel, HAR, Safety Monitor, Google Update Manager | HAR формирует приборы и сигнализаторы, выделяет область DriverUI и отвечает за fallback при потере heartbeat. Update Manager активирует HAR APEX внутри гостя. |
| Jetson Orin Nano Super, 8 ГиБ, локальный NVMe | Tegra Linux/Yocto, AosCore Secondary (SM, IAM), GPU Perception, CPU Assessment, системная служба публикации RGB | Обрабатывает кадры CARLA и отдаёт Pi изображение с детекциями и траекторией. Результат Vision информационный. Управление симулируемой машиной остаётся на M4. |
| За пределами машины | AosCloud, Demo Control/Presenter, независимые Brake и Tire backends | AosCloud ведёт назначения, доставку, версии и отчёты узлов. Presenter — операторский интерфейс интеграционного проекта. Функциональные backends хранят историю сервисов. |

Зафиксированные проверки охватывают физические HDMI-выходы, подписанную загрузку Pi и обмен между бортами. Presenter и Health-сценарии имеют отдельные границы готовности. [Проверка физического запуска][cold] · [Устройство кокпита][cockpit] · [Исходники развёрнутого стенда][audit] · [Роли оператора и сервисов][owners]

## Как проходят данные

```mermaid
flowchart TD
    C["M4 · CARLA и Driving Control"] --> G["M4 · Vehicle Gateway"]
    C --> F["M4 · фронтальная камера"]
    G -->|VISS 3.1| V["Pi DomD · VDP и KUKSA"]
    V -->|мост телеметрии| P["Pi DomM · Google Publisher"]
    P -->|SDV Comms| H["Pi DomM · HAR"]
    P -->|SDV Comms| A["Pi DomA · IVI Gateway и VHAL"]
    F -->|RTSP/TCP 720p| J["Jetson · Perception и Assessment"]
    J -->|RGB24 по TLS через DomD| U["Pi DomA · DriverUI"]
    I["iPhone"] -->|Wireless CarPlay| R["Pi DomA · receiver"]
    R -->|проекция| D["Центральный экран"]
    R -->|медиа и навигация| U
    H --> K["Приборный экран"]
    U --> K
```

| Поток | Кто производит и кто потребляет | Контракт и граница |
| --- | --- | --- |
| Автомобильные сигналы | Gateway на M4 → VDP → KUKSA в DomD → мост → Google Vehicle Data Publisher в DomM | Gateway публикует VSS/VISS 3.1 с исходным временем. На Pi сервисы читают локальный KUKSA VAL. У скорости, оборотов и передач есть явное преобразование между VSS, Google topics и свойствами Android. HAR и DomA IVI Gateway получают данные через Google SDV. [Инвентарь сигналов][signals] |
| Камера и контекст | Камера на M4 → Jetson по RTSP/TCP, контекст выбранного кадра и калибровка — отдельным обменом с M4 | Вход 1280×720. Совпадение кадра с контекстом проверяется до использования результата. Коррекция CARLA сохраняет заголовок именно захваченного кадра при чтении с GPU. [Манифест CARLA][v11] · [Протокол камеры][rtsp] |
| Результат Vision | Perception (GPU) → Assessment (CPU) → аннотация на Jetson → прозрачное TCP-реле DomD → DriverUI | Автозапускаемая `sdv-vision-cluster.service` использует установленные релизы и стендовые рабочие процессы. Результат — RGB24 640×360 по TLS/TCP, с идентичностью сеанса, кадра, калибровкой и временем. TLS заканчивается на DriverUI. При потере источника или просрочке картинка убирается. Отдельный прототип RTSP-клиента DriverUI в v0.11 исключён. [Транспорт RGB][raw] · [Состав boot kit][cold] |
| CarPlay и композиция | iPhone → receiver в DomA → центральный экран; Android media session или отдельная поверхность карты → DriverUI; HAR + DriverUI → кластер | Bluetooth и iAP2 участвуют в установлении сессии, Wi-Fi несёт беспроводную проекцию. RadioService — отдельный подписанный Android-пакет. Композиция DriverUI/HAR объединяет медиа и навигацию с приборами. [Кокпит и медиа][media] · [Релиз CarPlay][carplay] |
| Управление ПО | AosCloud → CM/SM в составе Unit → целевой узел → нативный установщик → отчёт AosCloud | VDP использует слот в DomD. CarPlay и DriverUI доставляются как отдельные компоненты с APK в DomA, HAR — как компонент с APEX в DomM. Perception и Assessment имеют независимые Aos service packages. Подтверждение Safe Stop относится к операции обновления. Для версии внутри гостя используется также нативное считывание состояния. [Каталог][catalog] · [Активирование DriverUI][d15] |

## Репозитории и владельцы исходников

11 репозиториев проекта и его форков образуют основную карту. Дополнительно учтена локальная копия upstream VisionPilot. Для каждого дерева [приложен реестр Git](checkouts.tsv) с абсолютным путём, веткой, полным HEAD, состоянием локальных изменений и адресом проектного remote. В реестре 55 рабочих копий, из них 32 принадлежат одному `sdv-carplay`. Путь, в котором открыт корень этого репозитория, указывает на ветку `codex/lab-jetson-build-drafts`. Версия v0.11 и обе линии от 27 ноября открыты в других рабочих копиях. [Границы репозиториев][owners] · [Реестр сдачи v0.11][audit]

| Репозиторий | Какими компонентами владеет | Где искать исходник или точку интеграции |
| --- | --- | --- |
| `alexmaninblack/carla` (локально `CarlaSim`) | Симулятор, сенсоры, выдача RGB, пример RTSP и документация физического стенда | `Unreal/CarlaUnreal/Plugins/Carla`, `PythonAPI`, `Docs`. Тег `sdv-demo-2026-11-25`, main `86e5a2cb8`, исходная ревизия собранного RGB-профиля `8c2d2bd7e`. `origin` ведёт на carla-simulator, remote `personal` — на форк. [Манифест сборки/установки][v11] |
| `alexmaninblack/UnrealEngine` (локально `UnrealEngine5_carla`) | Движок, на котором собирается CARLA для M4 | Отдельное дерево UE. Локальный main `796eadfc6` — HEAD исходников. Использовать манифест CARLA для идентификации установленного бинарника. [Проектная карта][repomap] |
| `alexmaninblack/carla-ego-runtime` | Vehicle Gateway, VISS/VSS, управление ego, Driving Control, контроллеры сцен | `src/`, `tools/`, `vss/`. На M4 зафиксирован main `1935440` **плюс** патч селектора и интеграция Safe Stop из `sdv-carplay`. Для Driving Control совпали Mach-O UUID и кодовая секция, полный хеш отличался. [Аудит M4][audit] |
| `alexmaninblack/sdv-carplay` | Физическая интеграция обоих бортов: Pi Xen/гости, платформенные изменения Android, CarPlay, DriverUI/HAR, bridge/relay, Lab CLI, сборка и доставка компонентов, Jetson BSP и boot kit | `src/{aaos,iap2,mfi,session,transports}`, `platform/{manifests,patches,overlays}`, `tools/{backend,build,integration,lab}`, `releases/`. Физический стенд закреплён тегами и отдельными стендовыми артефактами. [Границы интеграции][cockpitowners] · [v0.11][v11] |
| `alexmaninblack/aos-vehicle-platform` | Общий VDP для CARLA→KUKSA, Yocto-интеграция KUKSA/Aos, платформа доступа сервисов, runtime и контракты обновления VDP | `providers/carla-viss-kuksa/`, `meta-aos-vehicle-platform/`, `authorization/`, `packaging/`. Для физического Pi отдельно прослеживается адаптация VDP 1.2.3 в `sdv-carplay` (`c1880ef`). [Базовая архитектура][owners] · [Привязка версии Pi][audit] |
| `alexmaninblack/vision-pilot-services` | Два независимо версионируемых приложения: Perception с AutoDrive/AutoSteer/AutoSpeed и Assessment с fusion и расчётом результата | `apps/perception/`, `apps/assessment/`, `common/`, `third_party/`. У идентичности приложения, FP32-адаптера TensorRT и системного запуска разные источники. Jetson-адаптер и интеграцию процессов см. ниже. [Исходники приложений][vservices] · [Адаптер TensorRT][trt] |
| `alexmaninblack/brake-health-service` | Анализ торможений, состояние модели, outbox и Brake advisory. Независимый in-vehicle SOTA | `src/`, `include/`, `packaging/`. Предусмотренное место на физическом стенде — Pi DomD. [Границы функций][owners] · [Статус на Pi][catalog] |
| `alexmaninblack/tire-health-service` | Оценка состояния шин, локальный результат, outbox и Tire advisory. Собственный SOTA | `src/`, `include/`, `tools/`. Собственная версия и привязка к профилю VDP. [Статус на Pi][catalog] |
| `alexmaninblack/brake-health-cloud` | Brake backend, приём и запрос событий, хранение и уведомления | `apps/`, `packages/`, `migrations/`, собственный контейнер. [Границы функций][owners] |
| `alexmaninblack/tire-health-cloud` | Tire backend, приём и хранение наблюдений, API | `src/`, `Dockerfile`, собственный контейнер. Установленный операторский интерфейс референсной лаборатории объединён в Presenter. [Границы функций][owners] |
| `alexmaninblack/aosedge-sdv-demo` | Интеграция решения, Presenter, Demo Control, контракты, подготовка стендовых релизов, VM-лаборатория и сквозная квалификация | `apps/presenter-ui/`, `apps/demo-orchestrator/`, `contracts/`, `components/`, `workspace/repository-map.json`. Отдельная ветка `codex/demo-stand-update-catalog` описывает физический Test. Инструмент `lab` физического кокпита принадлежит `sdv-carplay`. [Карта владельцев][repomap] · [Каталог для двух плат][catalog] |

### Откуда берутся базовые платформы

| Слой | Исходники или внешние входы | Что хранит проект |
| --- | --- | --- |
| Xen, Zephyr Dom0, Pi BSP | Xen Troops: `meta-xt-prod-devel-rpi5`, `meta-xt-rpi5`, `meta-xt-common`, `zephyr-dom0-xt`, Moulin | Для обзора upstream есть отдельный перечень проверенных ревизий. Точный подписанный FIT, verity root DomD и AVB DomA зафиксированы в квалификации конкретной загрузки. [Upstream-перечень][upstreams] · [Boot manifest][boot] |
| AAOS, SDV Media, HAR, DriverUI | AOSP, включая `device/google/sdv`, `device/google/sdv_display_safety`, `platform/packages/services/display_safety`, `platform/packages/apps/Car/DriverUI` | В базовом снимке 1 074 AOSP-проекта с индивидуальными HEAD. Патчи и новые файлы лежат в `platform/patches` и `platform/overlays`. Ревизия Google DriverUI для изменения 0.0.15 — `bfed6edc`. [Полный список AOSP][aosp] · [DriverUI 0.0.15][d15] |
| AosCore и KUKSA | AosEdge CM/SM/IAM, Yocto `meta-aos`, Eclipse KUKSA Databroker/VAL. AosCloud — внешний сервис управления | Платформенные рецепты, адаптация образов, разрешения и KUKSA helper находятся у `aos-vehicle-platform` и в board integration. В проекте Health указан KUKSA 0.5.0, `kuksa.val.v1`. [Владение платформой][owners] · [Профиль Health][health] |
| Jetson BSP и GPU | OE4T `tegra-demo-distro`, `meta-tegra`, Poky/OE Scarthgap, `meta-aos`. Манифест сборщика задаёт L4T 36.5.2 и JetPack 6.2.3 | Свой слой `platform/jetson/meta-aos-jetson` и `tools/build/jetson*` в worktree `jetson-nvme-camera`; CUDA/TensorRT и движки входят в отдельные сборочные входы. [Полные ревизии слоёв][jetmanifest] · [Описание сборщика][jetbuild] |
| Модели Vision | `autowarefoundation/vision_pilot`; адаптированные файлы импортированы по ревизии `e7e5c614`. Отдельный исследовательский checkout на SSD имеет другой HEAD | В `vision-pilot-services/dependencies/upstream.json` перечислены исходники и изменения. ARM64/CUDA bridge, Python backend и патч runtime находятся в `sdv-carplay/tools/integration/jetson-vision-perception/`. Установленная GPU-версия использует три FP32 TensorRT-плана. [Пин импорта][visionup] · [Jetson backend][trt] |
| Apple CarPlay | Ограниченные входы SDK R19/MFi и аппаратная аутентификация FT260. Проект владеет своим Android receiver, iAP2, транспортами и интеграцией | Оригинальные материалы и ключи остаются у владельцев. В Git находятся собственные исходники и ссылки на происхождение входов. [Границы исходников][cockpitowners] |

## Какая версия подтверждена

| Объект | Последняя подтверждённая версия в изученных записях | Что именно проверяли |
| --- | --- | --- |
| База Pi | `v0.11`, main `2012d63`, NVMe stage `f2026777cacb0fd75f7f0d265a29ce64` | 25 ноября — программный reset подписанной сборки, ACL IVI, DomD verity, Android Enforcing и меняющаяся картинка на HDMI. 24 ноября — физическое обесточивание обеих плат на предшествующей стадии Pi, при работающем M4. [Релиз][v11doc] · [Квалификация][bootdoc] |
| CarPlay receiver / RadioService | `1.0.9`, APK 30 / platform-signed APK 39 | 27 ноября, исходники receiver `2bc59f2`. Receiver доставлен через AosEdge при Safe Stop, RadioService установлен Android Package Manager. Переключение на второй iPhone, проекция и Now Playing подтверждены. Причина периодического сбоя iAP2 и fast reconnect открыты. [Релиз][carplay] |
| DriverUI | `0.0.15`, Android versionCode 15 | Доставка и нативная версия подтверждены 27 ноября. После рестарта DomA проверена подписка на активного пользователя. При первом считывании трек не играл; физическая проверка обеих медиакарточек при воспроизведении — отдельное условие. [Отчёт DriverUI][d15] |
| HAR / VDP | `18.0.0` / `1.2.3` | Обе версии присутствуют в манифесте 27 ноября. HAR вернул нативный READY перед завершением доставки DriverUI. На Pi зафиксирована версия VDP с восстановлением подписки VISS. [Манифест][c109] · [VDP source audit][audit] |
| Jetson Perception / Assessment | `0.2.5` GPU TensorRT FP32 / `0.1.4` CPU | Пакеты и boot kit привязаны к v0.11. После парного холодного запуска на прежней стадии Pi появились новые кадры, траектория и детекции на физическом кластере. Релиз от 27 ноября уточняет состояние Pi; из него нельзя датировать новую проверку Jetson. [Манифест пары][v11] · [Холодный запуск][cold] |
| Brake и Tire | Два независимых ARM64-сервиса. Последний явный статус назначения из проверенного каталога — оба не назначены на этот Test | Существуют сервисы и backends для референсного демо. Сведения о готовых версиях в каталоге не подтверждают выполнение на этой Pi. Манифесты ноября не содержат квалификации полного потока Health на физическом кластере. [Каталог][catalog] · [Проект контрактов][contracts] |

**Vehicle Health имеет две разные архитектурные записи.** В прежнем контракте сервис отправляет advisory через KUKSA/VDP, а авторитетное решение подтверждает Gateway на M4. В проекте от 26 ноября каждый сервис сам владеет своим Brake/Tire State. Предложенная цепочка: KUKSA в DomD → Vehicle Health Bridge → OEM gRPC/mTLS → Publisher в DomM → Google SDV Comms → Reader и DriverUI в DomA. Для этого требуются права публикации двух новых VSS-сигналов и новые компоненты Bridge/Publisher/Reader. В документах явно стоит статус «проект для рассмотрения». [Ранний сценарий][spec] · [Проект архитектуры][health] · [Контракты C0–C4][contracts]

## Где искать материалы и что можно воспроизвести

| Каталог | Что в нём искать |
| --- | --- |
| `/Volumes/SDV-Dev/sdv/workspace` и `/Volumes/SDV-Dev/sdv/worktrees` | Репозитории платформы, сервисов, backends, оркестратора и их рабочие ветки. Одинаковое имя ветки или каталога у разных владельцев встречается. В частности, `vision-pilot-single-node` — рабочая копия оркестратора, а `vision-pilot-services` — репозиторий приложений. |
| `/Volumes/SDV-Lab/sdv-carplay` | Интеграционное Git-дерево физического стенда. В `.local/worktrees/pi-test-v0.11-integration` лежит main с v0.11; в `carplay-wifi-recovery` и `driverui-media-recovery` — записи от 27 ноября. |
| `/Volumes/SDV-Lab/Raspberry Pi 5 - SDV Cockpit` и `/Volumes/SDV-Lab/Jetson Orin Nano - AosEdge` | Раздельные рабочие области оборудования: VM сборщиков, образы, NVMe, результаты и протоколы проверок. Здесь же лежат внешние входы отдельных стендовых сценариев. |
| `/Volumes/SDV-Lab/demo-update-artifacts` | Подготовленные пакеты для стенда. Конкретный релиз указывает файл и SHA-256. Наличие файла само по себе ещё не означает установку. |
| `/Volumes/SDV-Lab/AAOS SDV Cockpit`, `Xen - Raspberry Pi 5`, `Apple - CarPlay`, `VisionPilot - AosEdge`, `Lab Infrastructure` на том же томе | Материалы по платформам, upstream, лабораторная инфраструктура и отдельные рабочие копии. Для текущего профиля исходную сборку сверяют с release manifest. |
| `/Users/alexagizim/OpenAI/CarlaSim` и `/Volumes/SDV-Releases` | На Mac — форк CARLA и сквозные спецификации. На томе релизов — в том числе DMG программной лаборатории. Воспроизводимый программный стенд и физический Pi Test имеют свои манифесты. |

**Граница воспроизводимости.** В проверенной копии `jetson-nvme-camera` Git показывает `platform/jetson/` и манифест сборщика как untracked. В корневом `sdv-carplay` то же относится к `tools/integration/jetson-vision-perception/`. Версионированный boot kit использует также сохранённую стендовую fixture. Для восстановления нужны точная ревизия, подписанные артефакты и локальные входы из соответствующей записи. Один checkout `v0.11` не описывает все эти байты. [Сборщик][jetbuild] · [Состав релиза][v11] · [Состав boot kit][cold]

**Пределы реестра.** В TSV перечислены зарегистрированные Git worktrees основных владельцев, отдельный checkout оркестратора `sdv/source` и локальный upstream VisionPilot. Статус отражает видимые Git изменения на момент описи, без ignored-файлов и содержимого submodules. HEAD дерева не доказывает развертывание этой ревизии. Вложенные AOSP-проекты перечислены в отдельном [проверенном манифесте][aosp], Yocto-слои — в [манифесте Jetson][jetmanifest]. Целостность больших образов заново не пересчитывалась.

[v11]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/releases/v0.11/manifest.json>
[c109]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/carplay-wifi-recovery/releases/carplay-pi-test-1.0.9/manifest.json>
[cold]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/docs/research/pi-test-vision-cold-start.md>
[cockpit]: </Users/alexagizim/OpenAI/CarlaSim/Docs/hardware-stand-presenter-raspberry-pi.md>
[audit]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/releases/qualifications/pi-test-20261125/source-audit.md>
[owners]: </Volumes/SDV-Dev/sdv/workspace/aosedge-sdv-demo/docs/architecture/repository-boundaries.md>
[signals]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/docs/aosedge-pi-cockpit-signal-inventory.md>
[rtsp]: </Users/alexagizim/OpenAI/CarlaSim/Docs/rtsp_camera.md>
[raw]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/docs/research/pi-vision-pilot-raw-video.md>
[media]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/docs/carplay-driverui-release.md>
[carplay]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/carplay-wifi-recovery/docs/releases/carplay-pi-test-1.0.9.md>
[catalog]: </Volumes/SDV-Dev/sdv/worktrees/demo-stand-update-catalog/docs/development/demo-stand-update-catalog.md>
[d15]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/driverui-media-recovery/docs/research/pi-driverui-media-recovery.md>
[repomap]: </Volumes/SDV-Dev/sdv/workspace/aosedge-sdv-demo/workspace/repository-map.json>
[cockpitowners]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/docs/repository-boundaries.md>
[vservices]: </Volumes/SDV-Dev/sdv/worktrees/vision-pilot-services/README.md>
[trt]: </Volumes/SDV-Lab/sdv-carplay/tools/integration/jetson-vision-perception/README.md>
[upstreams]: </Volumes/SDV-Lab/AAOS SDV Cockpit/manifests/upstreams.yaml>
[boot]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/releases/qualifications/pi-test-20261125/manifest.json>
[aosp]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/platform/manifests/aosp-projects.json>
[health]: </Users/alexagizim/OpenAI/CarlaSim/Docs/hardware-stand-vehicle-health-direct-architecture.md>
[jetmanifest]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/jetson-nvme-camera/platform/manifests/jetson-orin-nano-build.json>
[jetbuild]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/jetson-nvme-camera/docs/jetson-orin-nano-builder.md>
[visionup]: </Volumes/SDV-Dev/sdv/worktrees/vision-pilot-services/dependencies/upstream.json>
[bootdoc]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/releases/qualifications/pi-test-20261125/README.md>
[v11doc]: </Volumes/SDV-Lab/sdv-carplay/.local/worktrees/pi-test-v0.11-integration/docs/releases/v0.11.md>
[contracts]: </Users/alexagizim/OpenAI/CarlaSim/Docs/hardware-stand-vehicle-health-direct-contracts.md>
[spec]: </Users/alexagizim/OpenAI/CarlaSim/Docs/hardware-stand-functional-specification.md>
