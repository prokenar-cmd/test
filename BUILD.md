# Сборка и запуск

## Независимый прототип

Нужны Node.js 24 и npm. Команды из корня этого репозитория.

```sh
npm ci
npm start
npx playwright install --with-deps chromium
npm test
```

При уже установленном Chromium можно выполнить `CHROMIUM_PATH=/usr/bin/chromium npm test`. HTTP и WebSocket слушают loopback. Другой порт задаётся переменной `PORT`. Прототип отдаёт COOP `same-origin`, COEP `require-corp` и CORP `same-origin`.

## Движок

1. Зафиксировать проверенный commit из [AUDIT.md](AUDIT.md) в отдельном checkout.
2. Сверить доступность и права на парные входы `game.wasm` и `game.js`. Проверить SHA-256 WASM по upstream. Сборка требует исходный WASM, даже если перевод функций уже доступен в Git.
3. Установить хостовый C/C++ linker, Python 3.12, Node.js и npm, Rust 1.99.1 с соответствующим `rust-src`. PowerShell применяется в альтернативном Windows-рецепте. Linux-рецепт использует shell, версия PowerShell ему не требуется.
4. В изолированном checkout выполнить `python3 tools/w2r/gen_segments.py inputs/game.wasm wasm-rt/src` и `npm ci --prefix tools`.
5. Собрать `engine-linked` через `linked/Cargo.toml` для `wasm64-unknown-unknown` с `-Z build-std=std,panic_abort` и исходными параметрами сборки shared memory/atomics/SIMD. Начать с одного задания Cargo. Выполнить `split_memory`, перенести отчёт в `memory-config.json`, запустить `node tools/browser_adapter.cjs`.
6. Разместить комплект вместе с совместимыми loader, GPU/IO Workers, шейдерами и разрешёнными данными ресурсов. Проверить изолированный контекст localhost/HTTPS, MIME `application/wasm`, COOP/COEP/CORP и отсутствие конфликтов версий адаптера и WASM. Для данных проверить identity, `206` и `416`, точность диапазонов, OPFS, холодный и тёплый запуск.

Полный список флагов, команда packager и контрольный хеш приведены в [BUILD-LINUX.md upstream](https://github.com/caruno-git/playgta5-to-rust/blob/6cdaf150d02f51dd467f0df550293d158906bf0a/BUILD-LINUX.md). Этот рецепт на Linux остаётся условным. В Codex проверены независимые тесты, полный браузерный артефакт не собран.

## Сервер Launcher

В отдельном checkout нужен JDK 17+ с `javac` и Python. Upstream собирает JAR через `python3 tools/build_multiplayer_server.py` без Maven. Затем `server/Start-Server.sh --host 127.0.0.1 --port 8787 --world-data none`. Этот режим позволяет проверить HTTP и WebSocket до входа, сервер отклоняет вход без геометрии персонажей. В Codex проверена компиляция через Eclipse ECJ и запуск классов под OpenJDK 21.

## Готовый браузерный комплект

Релиз от 5 ноября позволяет сократить путь до запуска при наличии разрешённого комплекта и совместимых данных. Состав, версия manifest и проверка описаны в [RELEASE.md](RELEASE.md).
