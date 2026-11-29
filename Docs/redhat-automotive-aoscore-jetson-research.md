<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Red Hat в automotive и интеграция AosCore на Jetson

25 ноября 2026 года

**Red Hat целится в общую Linux-платформу автомобильного вычислителя:** ADAS,
цифровой кокпит, телематику, шлюзы и совмещение функций разной критичности.
Автомобильный продукт называется Red Hat In-Vehicle Operating System
(RHIVOS). Его ключевое предложение — Linux с функциональной безопасностью
до ASIL B и изоляцией safety и QM workloads. QM здесь означает функции,
для которых не назначен автомобильный уровень полноты безопасности ASIL.
[Объявление RHIVOS][rh-launch], [архитектура mixed criticality][rh-mixed].

**AosCore технически можно портировать на Red Hat как слой поверх Linux.**
Исходный код уже содержит установку на обычный Linux с systemd. Однако
инструкция проверена на Ubuntu 24.04; перенос на RHEL и особенно размещение
в QM-окружении RHIVOS требуют адаптации и проверки. Это инженерный вывод,
а не подтверждение готовой поддерживаемой комбинации. [Установка AosCore][aos-install].

**На Jetson Orin Red Hat уже запускается официальным путём:** в мае 2026 года
Red Hat объявила общую доступность Device Edge с RHEL 9.8 для семейства Orin.
Это подтверждает практический путь для исследования AosCore на Jetson,
но не переносит safety-сертификацию RHIVOS на Jetson.
[Объявление Device Edge][rh-jetson-ga].

## Какие продукты Red Hat относятся к задаче

| Продукт | Роль | Значение для исследования |
| --- | --- | --- |
| RHEL | Enterprise Linux общего назначения | Возможная ОС для AosCore и официальный путь на Jetson Orin через специальный образ с JetPack |
| Red Hat Device Edge | RHEL, MicroShift и средства управления edge-устройствами | Предложение для edge AI и робототехники; наличие MicroShift не делает его обязательным для AosCore |
| RHIVOS | Коммерческая автомобильная Linux-платформа | Интересен для серийного центрального или доменного вычислителя с требованиями функциональной безопасности |
| AutoSD | Публичная upstream-платформа Automotive SIG для исследования технологий RHIVOS | Подходит для прототипирования; её сборку нельзя считать safety-сертифицированной поставкой RHIVOS |
| OpenShift и Developer Hub | Облачная инфраструктура и среда разработки | Часть предложения Red Hat для разработки SDV и взаимодействия автомобиля с облаком |

Позиционирование этих продуктов описано на [странице automotive][rh-auto],
в [объявлении Device Edge][rh-jetson-ga] и [документации Automotive SIG][autosd].
Вывод о необязательности MicroShift следует из установки AosCore как
самостоятельных Linux-служб, без Kubernetes. [Установка AosCore][aos-install].

## Автомобильные домены

| Домен | Что Red Hat заявляет или показывает | Практическая интерпретация |
| --- | --- | --- |
| ADAS | ADAS входит в заявленные сценарии RHIVOS; демонстрация DXC включает ADAS/ACC | ОС и изоляция для исполнения функций помощи водителю; алгоритмы добавляет интегратор |
| Приборная панель | DXC показывает instrument cluster с целевым ASIL B | RHIVOS интересен для части кокпита, связанной с безопасностью |
| Infotainment | Входит в заявленные сценарии; в примере DXC AAOS работает в собственной VM | Возможно соседство RHIVOS и Android Automotive на одном SoC |
| Телематика и connected services | Прямо перечислены в предложении | Естественное место для облачных сервисов, диагностики и управления приложениями |
| Gateways и domain controllers | Прямо перечислены в даташите | Платформа для консолидации автомобильных сервисов и обмена данными |
| Body control | Указан в объявлении продукта | Широкая область применения; пригодность конкретной функции определяет её safety case |

Основание: [объявление продукта][rh-launch], [даташит][rh-datasheet],
[демонстрация Red Hat и DXC от 14 октября 2026 года][rh-dxc].

Мой вывод из этого позиционирования: основной стратегический интерес Red Hat —
центральный автомобильный компьютер и консолидация Linux-нагрузок.
Infotainment является одним из сценариев. Подтверждающий пример — инициатива
Nissan от 11 мая 2026 года для следующего Central Vehicle Computer, включающая
**оценку** RHIVOS для Nissan Scalable Open Software Platform. Формулировка
об оценке не доказывает серийное внедрение. [Сообщение Nissan и Red Hat][rh-nissan].

## Границы функциональной безопасности

RHIVOS сертифицирован как Safety Element out of Context по ISO 26262
до ASIL B. SEooC означает компонент с определёнными условиями применения;
безопасность всей автомобильной функции должен обосновать её интегратор.
Сертификацию подтверждает [реестр exida][exida].

В публичном описании архитектуры safety-приложения находятся в контролируемом
ASIL user space, а QM-приложения — в контейнерном окружении со своим systemd.
Для их совместной работы используются namespaces, cgroups, SELinux, seccomp
и ограничения доступа. Требования Assumptions of Use и Safety Guidance
определяют допустимую конфигурацию. [Архитектура RHIVOS][rh-mixed].

Демонстрация DXC на Qualcomm SA8775P использует гипервизор для разделения
AAOS и RHIVOS. Внутри RHIVOS показаны отдельные контейнеры ADAS/ACC и cluster.
При этом сама публикация называет расширенную схему с двумя ASIL-B
контейнерами перспективным направлением. Её нельзя читать как универсальное
разрешение размещать произвольные safety-контейнеры.
[Описание демонстрации][rh-dxc].

Сертификат ОС не распространяется автоматически на AosCore, новые приложения,
драйверы или произвольный SoC. В даташите RHIVOS названы R-Car S4 и Qualcomm
SA8775; для S4 отдельно отмечен safety scope. Точную комбинацию аппаратуры,
бинарных пакетов и конфигурации нужно проверять по поставке RHIVOS.
[Даташит][rh-datasheet].

## Почему перенос AosCore возможен

AosCore — набор процессов поверх Linux. В текущей архитектуре C++ основные
компоненты — Communication Manager, Service Manager, Identity and Access
Manager и Message Proxy. Они обеспечивают связь с AosCloud, развёртывание
сервисов, идентификацию и взаимодействие узлов. Состав можно выбирать при
сборке под роль узла. [Архитектура AosCore][aos-architecture].

Для исследования зафиксированы публичные исходники:

- `aos_core_cpp`: `39f9f7ef314b55e940da8e97ade4fdf601ce5c3b`,
  коммит `Bump v9.2.1` от 17 ноября 2026 года.
- `meta-aos`: `20fb52e4a40d7ad514bb22cabdb6d707f50350b4`;
  его [release include][aos-meta-release] указывает на ту же ревизию AosCore.

Это существенно для переноса: старые материалы описывают отдельные менеджеры
на Go, а часть документации C++ ещё описывает запуск через шаблонные systemd
units и CNI/iptables. В зафиксированном коде контейнерный runtime уже вызывает
**libcrun**, а сеть реализована через **netlink, nftables, tc и dnsmasq**.
Установку самих демонов по-прежнему обслуживает systemd.
[Container CMake][aos-container-cmake], [CrunRunner][aos-crun],
[описание сети в исходниках][aos-network],
[пример расхождения в документации Launcher][aos-launcher].

Поэтому конкретный порт нужно проектировать по выбранному релизу и его коду.
Наличие Podman в Red Hat не означает, что AosCore автоматически использует
Podman или унаследует его настройки.

## Варианты размещения AosCore

Следующие варианты — инженерные предложения для последующего прототипа.

| Вариант | Как устроен | Когда подходит | Что нужно доказать |
| --- | --- | --- | --- |
| Нативно на RHEL | Демоны AosCore как systemd-службы, сервисы через его runtime | Первичная проверка на Jetson и нагрузки без safety-претензии | Зависимости, SELinux, хранение, сеть и GPU при необходимости |
| Внутри QM RHIVOS | Демоны и управляемые приложения внутри QM; safety-приложения снаружи | Совместное размещение сервисов Aos и safety-функций | Работа libcrun, overlay, сети и cgroups внутри QM в пределах AoU |
| В отдельной Linux VM или на отдельном узле | AosCore получает собственную ОС; обмен с RHIVOS через согласованные интерфейсы | Когда ему требуются полномочия, недопустимые внутри QM | Поддержка гипервизора/BSP, разделение устройств и требования безопасности |
| Через адаптер к платформенному runtime | AosCore передаёт исполнение выбранному runtime платформы | Если штатный runtime Aos несовместим с ограничениями RHIVOS | Новый адаптер и полная проверка lifecycle, квот, отказов и состояния |

QM имеет свой systemd и поддерживает вложенные контейнеры, что даёт основание
исследовать второй вариант. Однако документирована прежде всего работа
штатного контейнерного стека QM; совместимость произвольного libcrun-launcher
из этого не следует. [Документация QM][qm],
[mixed criticality в AutoSD 9][autosd-mixed].

Предлагаемая граница управления: AosCore отвечает за свои QM-сервисы,
платформенный supervisor — за QM-окружение и safety-приложения.
Если используется BlueChi, один и тот же процесс не должен одновременно
получать независимые команды запуска от BlueChi и AosCore.
Это условие интеграции, а не уже реализованная схема.

## Что потребуется адаптировать

1. **Сборка и упаковка.** Подготовить RPM-пакеты AosCore и зависимостей
   для выбранной версии RHEL/RHIVOS. `meta-aos` является Yocto-слоем;
   его рецепты полезны как перечень зависимостей и настроек. В Red Hat
   они не заменяют RPM spec и описание образа. Для RHIVOS ОС собирают
   из квалифицированных подписанных бинарных пакетов Red Hat через
   Automotive Image Builder. [Рецепт SM][aos-sm-recipe], [даташит RHIVOS][rh-datasheet].

2. **Установка без побочных изменений платформы.** Использовать установочную
   процедуру AosCore как материал для портирования. Она проверена на Ubuntu
   24.04 и меняет настройки dnsmasq, OpenSSL/PKCS#11, CA и nftables.
   Эти изменения требуется встроить в конфигурацию образа Red Hat.
   [Инструкция установки][aos-install].

3. **Файловая система и совместимость сервисов.** Предусмотреть отдельный
   RW-раздел `/var/aos`, проверить overlay, quotas и сохранность состояния
   при обновлении ОС. AosCore использует host rootfs как базовый слой
   сервисов, поэтому сервисные слои и их библиотеки нужно проверить
   против новой ОС. Совпадения архитектуры ARM64 недостаточно.
   [Требования интеграции][aos-integration], [код файловой системы][aos-filesystem].

4. **Контейнерный runtime и ограничения ресурсов.** Проверить доступность
   совместимой libcrun, поддержку namespaces, seccomp, cgroups и разрешённых
   устройств. В QM отдельно проверить делегирование cgroups и итоговые
   ограничения CPU, RAM и I/O. Полномочия менеджера должны оставаться
   в выделенном окружении. [Зависимости runtime][aos-container-cmake],
   [устройство QM][qm].

5. **Сеть и SELinux.** Развести области управления nftables, bridge/veth,
   DNS и traffic control между платформой и AosCore. Перенести необходимые
   SELinux-домены, метки файлов и разрешения в политику выбранного Red Hat.
   Готовую Yocto refpolicy нельзя считать проверенной политикой RHEL.
   [Сеть AosCore][aos-network], [изоляция QM][autosd-mixed].

6. **Идентичность и ключи.** Адаптировать IAM provisioning и PKCS#11
   к доступному TPM/HSM. SoftHSM подходит для лабораторного сценария;
   для продукта выбрать защищённое хранение ключей и его lifecycle.
   [Архитектура IAM][aos-iam], [интеграция защищённых модулей][aos-integration].

Сборка AosCore через Conan в этой ревизии также подтягивает собственные
версии библиотек, включая OpenSSL и crun. Их происхождение, обновление и
совместимость с правилами поставки Red Hat требуют отдельного решения.
[Conan dependencies][aos-conan].

### Обновления приложений и базовой ОС

Для первого прототипа целесообразно ограничить AosCore контейнерными
QM-сервисами. В выбранном исходном коде `container`, `boot` и `rootfs`
являются отдельно включаемыми runtimes. Это позволяет исследовать SOTA
без одновременного переноса управления загрузкой и rootfs.
[Фабрика runtimes][aos-runtimes], [параметры сборки][aos-build].

Для обновления базовой ОС потребуется отдельная интеграция. AutoSD 9
документирует OSTree, AutoSD 10 — bootc; образ JetPack for RHEL также
поставляется через bootc. Нельзя заменять эти механизмы стандартной
схемой Aos для squashfs/rootfs без проверки всей загрузки, целостности
и отката. [AutoSD 9 OSTree][autosd-ostree],
[AutoSD 10 bootc][autosd-bootc], [JetPack for RHEL][rh-jetson-install].

Возможное направление — адаптер, который принимает согласованное задание
от Aos, вызывает штатный механизм обновления ОС и возвращает результат
после перезагрузки и проверки здоровья. Владельцем применения обновления,
boot state и rollback должен оставаться один определённый компонент.
Такого готового адаптера это исследование не подтверждает.

## Red Hat на Jetson

### Что подтверждено

| Комбинация | Публичное основание | Вывод |
| --- | --- | --- |
| RHEL 9.8 / Device Edge и Jetson Orin | Объявление GA от 12 мая 2026 года; названы Orin Nano, Orin NX и AGX Orin | Есть официальный путь запуска |
| JetPack for RHEL 9 | Каталог содержит ARM64 bootc-образ `nvidia/nvidia-jetpack-for-rhel9` | Есть специальный образ для Jetson; обычный ARM64 ISO не заменяет эту интеграцию |
| RHIVOS и Jetson Orin | Jetson отсутствует в опубликованном списке платформ даташита RHIVOS | Поддержку и safety scope на Jetson считать неподтверждёнными |
| Старый Jetson Nano, Xavier и другие поколения | Объявление GA относится к Orin | Его выводы нельзя автоматически распространять на другие Jetson |

Источники: [GA Device Edge][rh-jetson-ga], [каталог образа][rh-jetson-image],
[RHIVOS hardware enablement][rh-datasheet].

В каталоге на дату исследования отображалась версия образа
`6.2.3_5.14.0-687.58.1` с обозначением RHEL `9.8-1792674107`.
Для воспроизводимого прототипа нужно выбрать конкретный tag и digest,
согласованные с firmware и платой. [Каталог JetPack for RHEL 9][rh-jetson-image].

Публичное описание Red Hat подтверждает поставку JetPack for RHEL как bootc;
полная процедура установки и актуальные границы аппаратной поддержки
на Customer Portal требуют подписки. Поэтому точный набор поддержанных
carrier boards и периферии должен быть установлен перед выбором
образа для стенда. [Установка][rh-jetson-install],
[границы аппаратной поддержки][rh-jetson-support].

### GPU и камеры

Red Hat опубликовала процедуру запуска CUDA, cuDNN, TensorRT и DeepStream
в контейнерах на Jetson под RHEL. Это подтверждает возможность ускоренных
нагрузок. Однако процедура относится к RHEL 9.4 / JetPack 6.0 Tech Preview;
её команды и таблицу ограничений нельзя выдавать за текущую матрицу RHEL 9.8.
В том preview CSI-камеры не поддерживались, USB-камеры поддерживались.
Текущий статус CSI, Argus, GStreamer, кодеков и графики нужно проверить для
конкретного GA-образа. [Процедура проверки GPU и её матрица][rh-jetson-gpu].

Для AosCore остаётся дополнительный вопрос: пример Red Hat запускает
GPU-контейнер через Podman с GPU device selection, а AosCore выбранной
ревизии использует libcrun напрямую. Потребуется проверить передачу
устройств, библиотек и нужных runtime-настроек NVIDIA в OCI-конфигурацию Aos.
Успех GPU-примера Podman ещё не доказывает работу VisionPilot как Aos-сервиса.
[Пример Red Hat][rh-jetson-gpu], [CrunRunner Aos][aos-crun].

Для нашего Orin Nano разумный кандидат на последующий эксперимент —
**RHEL 9.8 с официальным JetPack bootc-образом и AosCore для QM-сервисов**.
Сначала проверяются ОС и GPU на штатном контейнерном стеке, затем тот же
минимальный workload под управлением Aos. Для автомобильной конфигурации
RHIVOS отдельно выбирается подтверждённая аппаратная платформа.

## Что должно закрыть последующее техническое исследование

| Проверка | Какой вывод она позволит сделать |
| --- | --- |
| Provisioning IAM, соединение CM с AosCloud, регистрация SM | Базовые компоненты AosCore совместимы с выбранной ОС |
| Развёртывание сервиса v1, замена на v2, восстановление после ошибки и reboot | Проверен lifecycle сервиса и сохранность состояния |
| GPU workload сначала через Podman, затем через Aos | Проверена интеграция NVIDIA с runtime Aos |
| Камера или RTSP и TensorRT на конкретной плате | Проверен требуемый путь данных стенда |
| CPU/RAM/I/O stress и отрицательные проверки доступа внутри QM | Проверены конкретные границы изоляции; для safety остаётся выполнение AoU |
| Обновление базового образа и откат штатным механизмом | Проверена отдельная интеграция OTA ОС |

Это перечень будущих проверок. В рамках текущей задачи выполнен анализ
публичных материалов и исходного кода; сборки, установки, подключения
к AosCloud и испытания на Jetson или RHIVOS не выполнялись.

[rh-auto]: https://www.redhat.com/en/solutions/automotive
[rh-launch]: https://www.redhat.com/en/about/press-releases/red-hat-prepares-new-future-software-defined-vehicles-upcoming-general-availability-red-hat-vehicle-operating-system
[rh-datasheet]: https://www.redhat.com/en/resources/in-vehicle-operating-system-datasheet
[rh-mixed]: https://www.redhat.com/en/resources/in-vehicle-operating-system-detail
[rh-dxc]: https://www.redhat.com/en/blog/one-soc-two-worlds-zero-compromise-how-red-hat-vehicle-operating-system-and-dxc-amber-come-together-mixed-criticality-software-defined-vehicle-solution
[rh-nissan]: https://www.redhat.com/en/about/press-releases/nissan-and-red-hat-co-engineer-future-software-defined-vehicles
[exida]: https://www.exida.com/SAEL-Safety/red-hat-rhivos
[autosd]: https://sigs.centos.org/automotive/
[autosd-mixed]: https://sigs.centos.org/automotive/autosd-9/features-and-concepts/con_mixed-criticality/
[autosd-ostree]: https://sigs.centos.org/automotive/autosd-9/features-and-concepts/con_ostree/
[autosd-bootc]: https://sigs.centos.org/automotive/autosd-10/building/con_bootc-image-building.html
[qm]: https://qm.readthedocs.io/en/latest/
[aos-architecture]: https://docs.aosedge.tech/docs/aos-core/architecture/
[aos-iam]: https://docs.aosedge.tech/docs/aos-core/architecture/identity-access-manager/
[aos-launcher]: https://docs.aosedge.tech/docs/aos-core/architecture/service-manager/launcher
[aos-install]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/doc/install.md
[aos-meta-release]: https://github.com/aosedge/meta-aos/blob/20fb52e4a40d7ad514bb22cabdb6d707f50350b4/include/aos-core-release.inc
[aos-integration]: https://github.com/aosedge/meta-aos/blob/20fb52e4a40d7ad514bb22cabdb6d707f50350b4/doc/integration.md
[aos-sm-recipe]: https://github.com/aosedge/meta-aos/blob/20fb52e4a40d7ad514bb22cabdb6d707f50350b4/recipes-aos/aos-servicemanager/aos-servicemanager_git.bb
[aos-container-cmake]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/launcher/runtimes/container/CMakeLists.txt
[aos-crun]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/launcher/runtimes/container/crunrunner.cpp
[aos-filesystem]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/launcher/runtimes/container/filesystem.cpp
[aos-network]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/networkmanager/networkmanager.md
[aos-runtimes]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/src/sm/launcher/runtimes.cpp
[aos-build]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/build.sh
[aos-conan]: https://github.com/aosedge/aos_core_cpp/blob/39f9f7ef314b55e940da8e97ade4fdf601ce5c3b/conan/conanfile.py
[rh-jetson-ga]: https://www.redhat.com/en/blog/red-hat-device-edge-now-available-run-nvidia-jetson-orin
[rh-jetson-image]: https://catalog.redhat.com/en/software/containers/nvidia/nvidia-jetpack-for-rhel9/69f3515ef9bfdf66a2e3e67f
[rh-jetson-install]: https://access.redhat.com/solutions/7140448
[rh-jetson-support]: https://access.redhat.com/solutions/7145045
[rh-jetson-gpu]: https://developers.redhat.com/learning/learn:rhel:install-red-hat-device-edge-nvidia-jetson-orin-and-igx-orin/resource/resources:validate-jetson-gpu-support
