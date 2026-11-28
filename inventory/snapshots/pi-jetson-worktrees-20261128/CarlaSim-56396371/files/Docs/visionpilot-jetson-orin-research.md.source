# VisionPilot на NVIDIA Jetson Orin

15 ноября 2026 года

Autoware Foundation и её партнёры запустили отдельные модели VisionPilot на Jetson AGX Orin и Orin Nano. AGX Orin 64 ГБ документирован как стенд для воспроизведения тестов восприятия. Для Orin NX 16 ГБ и полного стека VisionPilot v1.2 на любой модели Orin в изученных публичных материалах нет сопоставимого замера от кадра до команды управления и подтверждённого испытания с управлением реальным автомобилем.

## Измерения на Jetson

| Плата и условия | Опубликованный результат | Объём проверки |
| --- | --- | --- |
| Jetson **AGX Orin 64 ГБ**, JetPack 6.0, Ubuntu 22.04, ROS 2 Humble, TensorRT FP16 | SceneSeg **29,12 FPS**, DomainSeg **29,85 FPS**, Scene3D **29,90 FPS**. В FP32 около **17 FPS**. SceneSeg через ONNX Runtime показал **8 FPS**. | Отдельные модели восприятия. [Таблица Autoware Foundation](https://autowarefoundation.github.io/autoware.pov-reference-design-docs/latest/evaluation-and-testing/#arm-processors-and-nvidia-agx-orin) |
| Тот же класс AGX Orin, опубликованный прогон NEWSLab NTU от 9 октября 2025 года | **29,7–31,25 FPS** и **32–34 мс** на инференс в FP16. Визуализация добавляла примерно **9–24 мс**. | Записанное видео, 10 секунд на комбинацию модели и точности. В таблице памяти показан RSS процесса без памяти GPU. [Протокол и сырые логи](https://github.com/NEWSLabNTU/2025-vision-pilot-benchmark/blob/main/docs/BENCHMARK_RESULTS.md) |
| **Jetson Orin Nano**, TensorRT | SceneSeg **10,2 → 87,6 FPS**, Scene3D **10,0 → 91,4 FPS**, EgoLanes **20,5 → 104,3 FPS**. | Авторы одновременно заменили исходные модели на облегчённые Lite и перешли с FP32 на INT8. Замеры сделаны для отдельных моделей. Ёмкость памяти и режим питания платы в статье не указаны. [Публикация Autoware Foundation](https://autoware.org/introducing-lite-models/#int8-embedded-throughput-jetson-orin-nano) |

В ноябре 2025 года BrightDrive сообщила о **10+ FPS** при запуске SceneSeg, Scene3D, DomainSeg и AutoSpeed на записанных данных тестового автомобиля. В протоколе результат привязан к частоте записи и указан Jetson Orin без точного артикула. AGX Orin назван первой целевой платформой для полной интеграции. Строка о демонстрации автономного движения на автомобиле относится к плану на конец декабря. [Протокол рабочей группы](https://github.com/orgs/autowarefoundation/discussions/6553)

## Как поднимали и что доступно сейчас

Для тестов AGX Orin NEWSLab использовала Jetson Linux 36.3 / JetPack 6.0, ROS 2 и TensorRT. Опубликованы сценарии установки, сборки и прогона на записанном видео. В декабре 2025 года в VisionPilot приняли изменения для сборки ONNX Runtime на Orin и вариант прямого TensorRT для тогдашней реализации. [Стенд NEWSLab NTU](https://github.com/NEWSLabNTU/2025-vision-pilot-benchmark), [PR #215](https://github.com/autowarefoundation/vision_pilot/pull/215), [PR #216](https://github.com/autowarefoundation/vision_pilot/pull/216)

Тесты 2025 года относятся к ранней реализации. В релизе v1.2 используются AutoSpeed, AutoSteer и AutoDrive. Опубликованные бинарные `.deb` имеют маркировку `x86_64`, а GPU Dockerfile тега v1.2 скачивает ONNX Runtime для `linux-x64`. Ранее Open AD Kit публиковал `linux/arm64`-контейнер VisionPilot. Валидация той сборки охватывала запуск компонентов, а аппаратный GPU-прогон был отмечен отдельно как требующий проверки. Для Jetson нужна отдельная проверка сборки и GPU-зависимостей выбранного релиза. [Релиз v1.2](https://github.com/autowarefoundation/vision_pilot/releases/tag/v1.2), [GPU Dockerfile](https://github.com/autowarefoundation/vision_pilot/blob/v1.2/VisionPilot/docker/Dockerfile), [контейнеры Open AD Kit](https://github.com/autowarefoundation/vision_pilot/pkgs/container/visionpilot), [валидация PR #315](https://github.com/autowarefoundation/vision_pilot/pull/315)

Последний опубликованный тег — v1.2 от 10 августа 2026 года. На встрече 9 ноября рабочая группа обсуждала v1.3 и дальнейшие изменения интеграции CARLA. [История релизов](https://github.com/autowarefoundation/vision_pilot/releases), [протокол от 9 ноября](https://github.com/orgs/autowarefoundation/discussions/7400)

## Автомобиль и CARLA

В феврале 2026 года рабочая группа сообщила об успешном детектировании полос на полноразмерном автомобиле с камерой RealSense. В том же протоколе отмечены проблемы совместимости FP32 на Jetson. Для автомобильного теста не указана модель вычислителя и не описано управление рулём и тормозами. [Протокол от 9 февраля](https://github.com/orgs/autowarefoundation/discussions/6786)

Autoware показывает замкнутый контур в CARLA 0.9.16, где команды VisionPilot управляют виртуальным автомобилем. В открытом [issue #412](https://github.com/autowarefoundation/vision_pilot/issues/412) описан другой результат на Ubuntu 22.04 с Humble и пакетом v1.2. VisionPilot публиковал команды, но CARLA в режиме native ROS 2 их не применяла. Разработчик запросил повторную проверку на чистой установке CARLA. Отдельные сентябрьские прогоны на Town04 зафиксировали два круга по трассе без столкновений на обычной дороге, а также сбои на развилках и столкновения с остановившейся машиной. Модель вычислителя в этих отчётах не указана. [Демо и руководство](https://autowarefoundation.github.io/vision_pilot/docs/simulation/), [прогоны на трассе](https://github.com/autowarefoundation/vision_pilot/issues/432), [тест с остановкой впереди](https://github.com/autowarefoundation/vision_pilot/issues/431)

## Выбор платы для стенда CarlaSim

- **AGX Orin 64 ГБ** подходит, если покупка нужна для воспроизведения опубликованного теста NEWSLab на сопоставимой конфигурации.
- **Orin NX 16 ГБ** подходит как кандидат для пилота текущего VisionPilot с CUDA. До закупки нескольких плат нужен замер полной цепочки на одной плате: стабильная частота команд, задержка от кадра до команды, пиковая общая память и фактическое движение виртуального автомобиля. CARLA можно держать на отдельной машине, чтобы измерять нагрузку VisionPilot на Jetson.
- **Orin Nano 8 ГБ** имеет опубликованные результаты для облегчённых моделей восприятия. Достаточность 8 ГБ для текущего стека с ROS 2, визуализацией и другими сервисами требует замера на стенде.

Проверка выполнена по открытым исходникам, релизам, протоколам рабочей группы и данным тестов. Собственный запуск на Jetson не выполнялся. Ссылка на демонстрацию AGX Orin в руководстве Autoware запросила авторизацию, поэтому результаты сверены с открытой таблицей, методикой и логами NEWSLab.
