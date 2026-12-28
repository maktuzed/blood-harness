# blood-harness

Максимально минималистичный харнесс для кодинг-агента на [Blood](https://github.com/anomalyco/blood) (`0.0.25`).

- **Один инструмент:** `bash`.
- **Чёрно-белый веб-интерфейс:** серверный HTML + обычный CSS, без JavaScript-фреймворков; слева список сессий с переключением, новый чат и сброс активной сессии.
- **Append-only журнал:** `.blood-harness/session.jsonl` хранит историю для UI (`user`, `assistant`, `tool`, `meter`, `transcript_edit`, `error`). Ошибки агента сохраняются в журнале и видны после перезагрузки страницы.
- **Редактируемый моделью контекст:** `.blood-harness/transcript.json` пишет харнесс, а модель может менять его через `bash`; изменённая валидная версия отправляется следующим запросом, а сломанный JSON или правка, отклонённая API, откатываются к `transcript.last_good.json` с пометкой `[harness]`.
- **Условный промпт:** минимальное ядро плюс необязательные секции, которые появляются только при наличии: проектный `AGENTS.md`, каталог видимых скиллов, именованные MCP-серверы, окружение. Если видимых скиллов нет, в промпте нет даже слова `skill`.
- **Скиллы:** frontmatter в `skills/<name>/SKILL.md` (`name`, `description`, `disable-model-invocation`); обычные скиллы показываются только как имя, описание и путь; `/skill:name ...` разворачивает полный текст скилла в сообщение пользователя.
- **Метр:** после каждого хода в транскрипт и журнал добавляется строка `[harness] turn N | context X tok | in ... / out ... | elapsed ...ms`, которая отображается в UI.
- **MCP:** MCP stdio-сервер, отдающий `bash`; маленький MCP stdio-клиент для внешних серверов; `.blood-harness/mcp.json` перечисляет именованные серверы для промпта.

Blood находится в pre-alpha; его крипто/TLS-стек не проходил аудит. Не выставляйте этот сервер в недоверенные сети.

## Сборка

Нужен `blood-0.0.25`:

```sh
blood-0.0.25 pkg lock
blood-0.0.25 check
blood-0.0.25 test
blood-0.0.25 build        # -> ./blood_harness
```

## Запуск одной командой

После сборки установите launcher в `~/.local/bin` (каталог уже в `PATH`):

```sh
ln -sfn "$(pwd)/bloodharness" ~/.local/bin/bloodharness
```

Теперь из любой директории проекта:

```sh
bloodharness              # запустит сервер и напечатает локальную ссылку
# bloodharness: http://127.0.0.1:8787/
```

Откройте напечатанную ссылку в браузере. Сервер работает в текущей директории, поэтому `bash` и `AGENTS.md` относятся к проекту, откуда вы запустили команду; состояние лежит в `./.blood-harness/`. Остановить сервер — `Ctrl+C`.

`bloodharness` работает как dev-супервизор: при изменении `main.blood`, `package.blood` или `package.lock` он сам пересобирает бинарник и перезапускает сервер на том же порту. В терминале перезапускать ничего не нужно — достаточно обновить страницу в браузере (UI серверный, без JavaScript). Если автопересборка не нужна, запустите `BLOODHARNESS_NO_RELOAD=1 bloodharness`.

Настройки по умолчанию (URL API, ключ, модель) launcher читает из `~/.config/bloodharness/env` (можно переопределить путь через `BLOODHARNESS_ENV`). Если `BLOOD_HARNESS_SKILLS` не задан, используется каталог `skills/` из репозитория. Другие режимы работают как раньше:

```sh
bloodharness help
bloodharness skills
BLOOD_HARNESS_PORT=8788 bloodharness
```

## Веб-интерфейс

```sh
export BLOOD_HARNESS_BASE_URL=http://127.0.0.1:16000/v1
export BLOOD_HARNESS_API_KEY=...
export BLOOD_HARNESS_MODEL=deepseek-v4.1-flash-free

./blood_harness serve
# открыть http://127.0.0.1:8787/
```

Страница отправляет сообщение, добавляет событие пользователя, запускает цикл модели (вызов модели → необязательные вызовы инструмента `bash` → повтор, максимум 12 шагов), дописывает события в JSONL-журнал и перенаправляет обратно к последнему сообщению. Интерфейс адаптивный, с системным шрифтом, фиксированным полем ввода, тёмной темой через `prefers-color-scheme` и базовым рендером Markdown в ответах ассистента (заголовки, списки, inline-код, блоки кода), без JavaScript.

Слева находится список сессий: `main` (сессия по умолчанию из `BLOOD_HARNESS_SESSION`) и именованные сессии из `<session-dir>/sessions/<id>/session.jsonl`. Кнопка **+ Новый чат** создаёт отдельную сессию со своим журналом, транскриптом, `last_good` и логами `bash`; **Очистить** очищает только активную сессию. Переключение и отправка — обычные ссылки и формы, поэтому работают нативно и без скриптов.

Маршруты: `GET /` и `GET /s/<id>` — просмотр, `POST /` и `POST /s/<id>` — сообщение, `POST /new` — новая сессия, `POST /reset` и `POST /s/<id>/reset` — сброс, `GET /health` — проверка живости.

На каждом ходу харнесс синхронизирует `transcript.json` с версией модели и сохраняет `transcript.last_good.json` после принятого хода. `AGENTS.md` (в `BLOOD_HARNESS_CWD` или текущем cwd), каталог скиллов и `.blood-harness/mcp.json` добавляются в первый запрос только если реально существуют.

### Надёжность и эксплуатация

- `GET /health` возвращает `200` и `{"ok":true}` — удобно для проверки живости.
- HTML-ответы отдаются с `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- Временные ошибки модели (сеть, `408`, `429`, `5xx`) повторяются до трёх попыток с короткой задержкой; окончательная ошибка сохраняется событием `error` в журнале и показывается в UI.
- Неизвестный инструмент или пустые/невалидные аргументы `bash` не запускают команду: модель получает ошибочный результат инструмента и может исправиться.
- `timeout_s` ограничен сверху 86400 секундами; размер POST-тела ограничен 1 МиБ.

### Переменные окружения

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `BLOOD_HARNESS_BASE_URL` | `$OPENAI_BASE_URL` или `https://api.openai.com/v1` | Базовый URL OpenAI-совместимого API |
| `BLOOD_HARNESS_API_KEY` | `$OPENAI_API_KEY` или пусто | Bearer-токен |
| `BLOOD_HARNESS_MODEL` | `gpt-4o-mini` | Идентификатор модели |
| `BLOOD_HARNESS_SESSION` | `.blood-harness/session.jsonl` | Путь к JSONL-сессии |
| `BLOOD_HARNESS_CWD` | текущий cwd процесса | Рабочая директория для `bash` |
| `BLOOD_HARNESS_PORT` | `8787` | Порт веб-интерфейса |
| `BLOOD_HARNESS_BASH_TIMEOUT_MS` | `30000` | Таймаут `bash` по умолчанию |
| `BLOOD_HARNESS_SKILLS` | `skills` | Каталог скиллов |

### Формат событий JSONL

Один JSON-объект на строку в append-only журнале:

```json
{"kind":"user","text":"...","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
{"kind":"assistant","text":"...","reasoning":"...","tool_calls":[{"id":"...","name":"bash","arguments":"{\"command\":\"...\"}"}],"tool_call_id":"","command":"","exit_code":0,"prompt_tokens":30,"completion_tokens":7,"cached_tokens":0,"elapsed_ms":12}
{"kind":"tool","text":"exit_code: 0\ntimed_out: false\nelapsed_ms: 4\noutput_path: .blood-harness/log/outputs/t1_c0.txt\noutput:\n...","reasoning":"","tool_calls":[],"tool_call_id":"...","command":"...","exit_code":0,"elapsed_ms":4,"output_path":".blood-harness/log/outputs/t1_c0.txt"}
{"kind":"meter","text":"[harness] turn 1 | context 37 tok | in 30 / out 7 | elapsed 25ms","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
{"kind":"transcript_edit","text":"adopted model transcript edit (3 messages)","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
{"kind":"error","text":"model HTTP 400: ...","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
```

Запросы к модели собираются из `transcript.json` (`{"messages":[ ... ]}`) и динамического системного промпта, а не из журнала. Журнал — это append-only история для UI и статистики использования. Поле `reasoning` сохраняется как `reasoning_content` для моделей, которые его используют.

### Редактирование транскрипта и откат

- Модель может менять `.blood-harness/transcript.json` через `bash`; харнесс принимает изменённый валидный файл и дописывает к нему результаты инструментов и строку метра.
- Сломанный JSON или сообщение без `role` восстанавливают предыдущий транскрипт и добавляют модели пометку `[harness]`.
- Валидная правка, отклонённая API с кодом 4xx, восстанавливает `transcript.last_good.json`, добавляет пометку и один раз повторяет запрос.
- Полный вывод `bash` сохраняется в `.blood-harness/log/outputs/`; модель видит усечённый фрагмент с кодом выхода, временем выполнения и путём к файлу.

### Промпт, скиллы и контекст

Ядро промпта называет `bash`, путь к редактируемому транскрипту, строку метра и правило завершения без вызова инструментов. Необязательные секции:

- `<project_instructions>` — `AGENTS.md`, если есть, не больше 40000 байт.
- `<skills>` — только обычные видимые скиллы, каждый как `name: description — path`; скиллы с `disable-model-invocation: true` скрыты. Запрос, начинающийся с `/skill:name ...`, добавляет `<skill name=... location=...>полный текст</skill>` и оставшийся текст.
- `<mcp_servers>` — именованные серверы из `.blood-harness/mcp.json` с командами `blood-harness mcp-client`.
- `<environment>` — cwd и модель.

## MCP

### Сервер (отдаёт `bash`)

```sh
./blood_harness mcp
```

Newline-delimited JSON-RPC 2.0 поверх stdio на `mcp.stdio` / `mcp` / `jsonrpc`. Целевой протокол — `2026-07-28` (упрощённый `server/discover` без handshake, `tools/list`, `tools/call`), также поддерживаются `2025-11-25` / `2025-06-18` для legacy-клиентов с `initialize`.

Пример (современный протокол):

```sh
printf '%s\n' \
'{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
'{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"bash","arguments":{"command":"echo hi"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
| ./blood_harness mcp
```

### Клиент (для внешних MCP stdio-серверов)

```sh
./blood_harness mcp-client list <program> [args...]
./blood_harness mcp-client call <tool> <json-args> <program> [args...]
```

Пример:

```sh
./blood_harness mcp-client list ./blood_harness mcp
./blood_harness mcp-client call bash '{"command":"echo client-ok"}' ./blood_harness mcp
```

Клиент выполняет `initialize` → `notifications/initialized` → `tools/list` или `tools/call` и печатает сырой JSON `result` (или ошибку в stderr с кодом выхода 1).

## Скиллы

```sh
./blood_harness skills          # list skills/<name>/SKILL.md
./blood_harness help
```

Обычные видимые скиллы попадают в промпт как `name: description — path`; модель читает `SKILL.md` через `bash`, когда нужно. Добавьте `disable-model-invocation: true` во frontmatter, чтобы скрыть скилл из каталога; отправьте `/skill:name ...`, чтобы внедрить его полный текст в запрос.

### Именованная конфигурация MCP

Необязательный `.blood-harness/mcp.json`:

```json
{
  "servers": {
    "fs": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "."]}
  }
}
```

Промпт перечисляет имя каждого сервера и команду `blood-harness mcp-client list|call`; инструменты MCP остаются доступны через `bash`.

См. [`skills/README.md`](skills/README.md). Канонический скилл синтаксиса Blood лежит в [`skills/blood/`](skills/blood/) и повторяет [`anomalyco/blood` `skills/blood`](https://github.com/anomalyco/blood/tree/dev/skills/blood).

## Структура

- `main.blood` — всё в одном файле: конфиг, вызов модели (OpenAI-совместимый chat/completions через `http`), инструмент `bash`, веб-UI, MCP-сервер/клиент, поиск скиллов, тесты.
- `package.blood` / `package.lock` — зависимости: `mcp.stdio`, `http` (+ `html`, `schedule`, `tls`, `tls.io`); `skills/**` выгружены, чтобы примеры из upstream Blood не компилировались в пакет.
- `skills/` — каталог скиллов (`skills/blood` взят из upstream).
- `.blood-harness/session.jsonl` — append-only журнал сессии `main` (не коммитится).
- `.blood-harness/transcript.json` / `transcript.last_good.json` — редактируемый моделью контекст `main` и копия для отката (не коммитятся).
- `.blood-harness/log/outputs/` — полные выводы `bash` сессии `main` (не коммитятся).
- `.blood-harness/sessions/<id>/` — отдельные журнал, транскрипт, `last_good` и `log/outputs/` для именованных сессий.
- `.blood-harness/mcp.json` — необязательная именованная конфигурация MCP-серверов.
- `scripts/smoke_fake_model.py` — smoke на фейковой OpenAI-модели для правок транскрипта, откатов, метра и событий UI.

## Ограничения (намеренные, P0/P1)

- Только один инструмент: `bash`. Нет инструментов edit/read.
- Нет стриминга; один синхронный вызов `bash` на tool call, комбинированный вывод обрезается до 64 КиБ в том, что видит модель; полный вывод сохраняется в `.blood-harness/log/outputs/`.
- Таймаут (`timeout_s` в аргументах инструмента или `BLOOD_HARNESS_BASH_TIMEOUT_MS` по умолчанию) убивает группу процессов; частичный вывод сохраняется; при таймауте возвращается `exit_code: 124`, `timed_out: true`.
- Максимум 12 шагов агента на один веб-запрос.
- У веб-UI нет авторизации; слушайте только на localhost.
- Не готово к продакшену: Blood `0.0.25` — pre-alpha.
