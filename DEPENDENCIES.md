# Зависимости и лицензии

| Компонент | Зависимость / версия | Лицензия или условие |
|---|---|---|
| PlayGTA5 to Rust | Авторские инструменты и обвязка | Репозиторий содержит MIT. Происхождение машинного перевода и сторонних компонентов следует оценивать отдельно. |
| Оригинальный браузерный движок | Парные `game.wasm` / `game.js`, точная ревизия | Внешний вход. Права на использование и распространение совместимой пары документально не подтверждены. |
| Игровые данные | RPF, карты, модели, текстуры, аудио, скрипты, шейдеры и производная геометрия | Отдельные сторонние материалы. Исходный дистрибутив и права не поставляются с исходниками проектов. |
| Rust и std | Upstream указывает Rust / rust-src 1.99.1 для WASM64. Для независимых тестов использован 1.100.1. | MIT или Apache-2.0, компоненты LLVM имеют собственные уведомления. |
| Перепаковка | wasmparser / wasm-encoder 0.240.0, serde_json 1.x, sha2 0.10.x | wasm-tools — Apache-2.0 с LLVM exception, Apache-2.0 или MIT. serde_json и sha2 — MIT или Apache-2.0. |
| JS-адаптер | Node.js, npm, Acorn 8.17.0 | Node.js и Acorn — MIT с применимыми уведомлениями зависимостей. npm CLI — Artistic-2.0. |
| Скрипты | Python 3.12, PowerShell для Windows | PSF-2.0 и MIT соответственно. |
| Вспомогательные инструментальные цепочки | WABT 1.0.39 использовался Launcher для round trip. Binaryen и Emscripten отсутствуют в обязательных командах Linux-сборки. | WABT и Binaryen — Apache-2.0, Emscripten — MIT / University of Illinois/NCSA с отдельными уведомлениями. |
| Launcher | Собственные Java, JS, Rust и WAT исходники | MIT в пределах оригинальных вкладов. См. [NOTICE](https://github.com/AliYa-chen/gtav-web-multiplayer-launcher/blob/9726fa0219120cafce8e26bc37eb3c01126df00e/NOTICE.md). |
| Java-сервер | JDK/JRE 17+, только стандартные Java API. В проверке ECJ 3.40.0. | OpenJDK — GPL-2.0 с Classpath Exception. ECJ — EPL-2.0. Серверный код имеет собственную MIT. |
| Desktop Launcher | Node 24 в Release CI, Tauri API/CLI 2.12.1, Vite 8.3.3, системный WebView | Tauri — MIT или Apache-2.0, Vite — MIT, WebView зависит от платформы. Этот путь не нужен для прототипа. |
| Сетевой прототип | ws 8.23.1, Playwright 1.65.1 для CI и Chromium | ws — MIT, Playwright — Apache-2.0, Chromium — BSD и лицензии входящих компонентов. Точные npm-версии в lockfile. |
| PostgreSQL | Возможная будущая зависимость | PostgreSQL License. |

Версии и полный перечень транзитивных пакетов движка указаны в [корневом Cargo.lock](https://github.com/caruno-git/playgta5-to-rust/blob/6cdaf150d02f51dd467f0df550293d158906bf0a/Cargo.lock), [linked/Cargo.lock](https://github.com/caruno-git/playgta5-to-rust/blob/6cdaf150d02f51dd467f0df550293d158906bf0a/linked/Cargo.lock) и [packager Cargo.lock](https://github.com/caruno-git/playgta5-to-rust/blob/6cdaf150d02f51dd467f0df550293d158906bf0a/tools/wasm-package/Cargo.lock). [Desktop Cargo.lock](https://github.com/AliYa-chen/gtav-web-multiplayer-launcher/blob/9726fa0219120cafce8e26bc37eb3c01126df00e/desktop/src-tauri/Cargo.lock) относится к отдельному приложению. Таблица охватывает прямые зависимости и внешние входы. Индивидуальная лицензионная проверка всех транзитивных пакетов и состава релизного архива ещё требуется перед дистрибуцией.

В рабочий репозиторий включены только собственный прототип, документация и конфигурация CI. Копий исходного движка, его сгенерированного перевода, бинарных ресурсов и пользовательских файлов в поставке нет.
