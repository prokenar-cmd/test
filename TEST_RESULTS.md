# Результаты тестов

Среда Codex Cloud Linux, 28 ноября 2026 г. Node 24.22.3, Python 3.12.14, Rust 1.100.1, OpenJDK 21.0.13, Chromium 156.0.8078.79.

| Проверка | Фактический результат |
|---|---|
| Движок, корневой `cargo test --locked` | Сборка остановилась на `include_bytes!("segments.bin")` в `wasm-rt/src/segments.rs`. |
| Движок, `cargo test --locked -p engine-host -p engine-runtime` | 68 тестов и 1 doctest прошли. Среди них детерминизм планировщика, хостовые интерфейсы и режимы исполнения. |
| Движок, `python3 -m unittest discover -s tools -p 'test_*.py'` с исходниками `linked/` и Rust в PATH | unittest сообщил 64 запуска, 1 assertion failure и 1 ошибку в setUpClass. Оба препятствия вызваны отсутствием `segments.bin`. Остальные выполненные тесты прошли. |
| Движок, `node --test tools/browser_adapter.test.cjs tools/test_streaming_worker.cjs tools/test_shader_pass_contract.cjs` | 17 прошли и 2 пропущены. Моделированные Range, shared-memory views и приоритеты, AST и очередь ленивого запуска. Пропущены контракты, требующие внешних оригинальных входов. |
| Java, сборка `server/src` через ECJ 3.40.0 с `-17 -proc:none` | Компиляция успешна с 10 предупреждениями. `javac` отсутствовал. Проверка запуска использовала classpath, не выпускной JAR. |
| Java, запуск `offline.multiplayer.Main --host 127.0.0.1 --port 18765 --world-data none` | `GET /health` HTTP 200. WebSocket подключился. `hello` с требуемыми capabilities вернул `server_geometry_unavailable`. Подтверждено ограничение входа, полноценная Java-сессия не запущена. |
| Браузер, shared memory и Workers | На HTTP loopback `crossOriginIsolated=true`. Blob Worker принял буфер shared memory64 размером 65 536 байт. `navigator.gpu` есть, `requestAdapter()` вернул `null`. |
| Прототип, `CHROMIUM_PATH=/usr/bin/chromium npm test` | Один Playwright-сценарий прошёл. Два изолированных контекста, отображение игроков, изменение удалённых координат, посадка, передача движения транспорта, удаление водителя, освобождение места и повторный вход. |

Полная Linux-сборка, MIME и реальная загрузка игрового WASM, кеширование игровых файлов в браузере и gameplay не проверены. Получение адаптера WebGPU на слабом ПК, FPS и память игры также не измерялись. Для воспроизведения независимых тестов см. [BUILD.md](BUILD.md).

## Проверка диагностики ресурсов и браузера

- `python3 -m py_compile diagnostics/*.py` прошла. На временном дереве валидатор принял корректную тестовую запись и отклонил неверную версию, неверный размер, отсутствующий файл, дубликат, путь с выходом из каталога, внешний симлинк и ошибочную схему.
- Диагностическая страница проверена Playwright с Chromium 156 через локальный сервер. Изоляция origin и передача shared memory64 в Worker прошли. В штатной конфигурации `requestAdapter()` не вернул адаптер. В отдельной проверке с принудительным программным SwiftShader браузер вернул fallback-адаптер и выполнил тестовую GPU-команду. Аппаратный GPU и игровая нагрузка в этих результатах не проверены.
- Git blob `31b197a497bf39c59b34dfc042a13a0d2c02ad8b` у исследованного `io_worker.js` совпал с файлом релизного тега. Игровой комплект и данные отсутствовали, поэтому практической загрузки мира не было.
