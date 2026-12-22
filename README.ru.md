# shifter-890m

[English version](README.md)

> [!WARNING]
> **Этот форк написан в основном ИИ-агентами («vibe coding»).** Человек не проверял правки в деталях, и автор форка не до конца понимает, как устроен движок. Тестов было мало: в основном Inkling-2-Mini на одном ноутбуке с Radeon 890M. Считайте его экспериментальным. Возможны ошибки и поломки. Оригинальный проект [`busterwood/shifter-780m`](https://github.com/busterwood/shifter-780m) — проверенная основная версия.

Форк [`busterwood/shifter-780m`](https://github.com/busterwood/shifter-780m) с поддержкой **RDNA 3.5 APU (Radeon 890M / `gfx1150`, Ryzen AI 9 HX 370)**, раздельным KV для Inkling-2-Mini, переименованным каталогом кеша и небольшим монитором состояния.

Быстрый самодостаточный **чисто-Vulkan** движок для LLM и зрения с OpenAI-совместимым сервером для **Linux на AMD Zen 4 APU (Radeon 780M / `gfx1103`, Mesa RADV)** — с автоматическим запасным путём Wave32 без WMMA для **RDNA2 APU (Radeon 680M / `gfx1033`)** и адаптированными настройками для **RDNA 3.5 APU (Radeon 890M / `gfx1150`, Ryzen AI 9 HX 370; см. [`docs/rdna35-890m.md`](docs/rdna35-890m.md))** — без ROCm, HIP и CUDA для сборки и запуска.

Основная модель — **[Qwen4-35B-A3B](https://huggingface.co/chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF)** (текст, зрение, SSD n-gram engram и спекулятивное декодирование). Рядом с ней — **[Inkling-2-Mini](https://huggingface.co/chrisjaustin/Inkling-2-Mini-SHI4-GGUF)** и **[Qwen3.6-35B-A3B](https://huggingface.co/hif1000/Qwen3.6-35B-A3B-SQ4-GGUF)**. Готовые веса GGUF лежат на Hugging Face:

- **Qwen4-35B-A3B (`SHI4 + SQ6 head`, текст + зрение):** [`chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF) *(в паре с engram и [`mmproj-F16.gguf`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF))*
- **Swift-Qwen4-35B-A3B (`SHI4`, чекпоинт от [`@luispabon`](https://github.com/luispabon)):** [`luispabon/Swift-Qwen4-35B-A3B-SHI4-GGUF`](https://huggingface.co/luispabon/Swift-Qwen4-35B-A3B-SHI4-GGUF)
- **Qwen4-35B-A3B (`EXL3`, safetensors напрямую):** [`turboderp/Qwen4-35B-A3B-exl3`](https://huggingface.co/turboderp/Qwen4-35B-A3B-exl3) *(нативный чисто-Vulkan движок `mul1` с решёткой для `4.17bpw_h5_ng8` и `3.17bpw_h4_ng8`)*
- **Inkling-2-Mini (`SHI4 + DSpark`):** [`chrisjaustin/Inkling-2-Mini-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Inkling-2-Mini-SHI4-GGUF)
- **Qwen3.6-35B-A3B (`SQ4 + MTP`):** [`hif1000/Qwen3.6-35B-A3B-SQ4-GGUF`](https://huggingface.co/hif1000/Qwen3.6-35B-A3B-SQ4-GGUF)

> [!NOTE]
> Чекпоинты [`chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF) и [`chrisjaustin/Inkling-2-Mini-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Inkling-2-Mini-SHI4-GGUF) используют нативную упаковку Shifter под RDNA3 (`SHI4` / `SQ6` / `int8-channel`) и запускаются с **`shifter-780m`**, а не с обычным `llama.cpp`.

## Что изменилось в этом форке

- **Поддержка Radeon 890M (RDNA 3.5) во время работы** — веса в буферах GTT, видимых хосту, `--layers-per-submit 1` по умолчанию, более безопасные проверки возможностей драйвера, выбор архитектуры HIP через `HIP_ARCH=gfx1150`. Подробности в [`docs/rdna35-890m.md`](docs/rdna35-890m.md).
- **Раздельный KV для Inkling-2-Mini** — слои со скользящим окном используют кольцевой буфер на 2048 позиций (320 MiB), поэтому длинные промпты (60K+ токенов) помещаются в 24 GiB GTT. `--capacity` не менялся. `ENGINE_KV_RING=0` возвращает старое поведение.
- **Каталог кеша переименован** в `~/.cache/shifter-890m/` (был `~/.cache/shifter-780m/`). Старые файлы KV-кеша и закреплений из прежней версии не загрузятся; удалите их при переходе с оригинала.
- **Монитор состояния** — небольшая веб-страница, которая показывает состояние сервера и пересылает OpenAI API (`tools/status_server.py` + `status.html`).
- **`scripts/serve-inkling.sh`** по умолчанию использует `--capacity 65536 --layers-per-submit 1`.

Все показатели и цифры ниже взяты из оригинального проекта на Radeon 780M, если не сказано другое. На этом форке их не перемеряли.

---

## Зачем запускать это на Zen 4 / Radeon 780M?

Ноутбуки и мини-ПК на Zen 4 с встроенной графикой Radeon 780M и общей памятью DDR5 без труда держат 35B MoE модели. Но обычные Vulkan-бэкенды теряют много скорости обработки промпта на больших кодовых базах и долгих диалогах.

`shifter-780m` объединяет **целочисленное квантование Shifter** и **нативную решётчатую квантизацию EXL3** с написанными вручную **Vulkan-шейдерами с кооперативными матрицами RDNA3** (включая конвейерный транспонированный FlashAttention в стиле FA3/FA4, LPT-планирование с причинной зависимостью, `V`-транспонирование в регистрах без банковских конфликтов, слитую квантизацию H512/H128+MoE по токенам, обращение блоков WMMA GDN и WMMA ViT FlashAttention). Результат — **1 005–1 026 ток/с на prefill для Qwen4** и **1 205 ток/с на prefill для Qwen3.6** (`2,8–3,4×` быстрее `llama.cpp` Vulkan на той же машине), плюс спекулятивное декодирование без потерь на **33–55 ток/с**:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/charts/prefill-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/charts/prefill-light.svg">
  <img alt="Скорость prefill на Radeon 780M: Qwen3.6 против llama.cpp Vulkan и Qwen4 EXL3 против SHI4" src="docs/charts/prefill-light.svg">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/charts/decode-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/charts/decode-light.svg">
  <img alt="Скорость декодирования и спекулятивной генерации на Radeon 780M для Qwen4, Qwen3.6 и Inkling-2-Mini" src="docs/charts/decode-light.svg">
</picture>

| Модель | Репозиторий Hugging Face | Prefill (`4K–8K`) | Декод (1 ток) | Декод (спекулятивный) | Память | Детали |
|---|---|---:|---:|---:|---|---|
| **Qwen4-35B-A3B (`EXL3 4.17bpw`)** *(текст + зрение)* | [`turboderp/Qwen4-35B-A3B-exl3`](https://huggingface.co/turboderp/Qwen4-35B-A3B-exl3) | **995–1 036 ток/с** *(прогрет)* | **25,0 ток/с** *(29,5 с `DENSE_SQ=4`)* | **43,6–47,1 ток/с** *(MTP `K=3`, 1K–4K)* | `~20,9 GiB` + `889 MB` ViT | [`docs/qwen4.md`](docs/qwen4.md) |
| **Qwen4-35B-A3B (`SHI4`)** *(текст + зрение)* | [`chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF) | **1 017–1 026 ток/с** *(прогрет)* / **807 ток/с** *(холодный)* | **22,1–22,5 ток/с** | **39,3–40,4 ток/с** *(MTP `K=3`, 1K–4K)* | `~22,9 GiB` + `889 MB` ViT | [`docs/qwen4.md`](docs/qwen4.md) |
| **Inkling-2-Mini** *(Looped MoE + DSpark)* | [`chrisjaustin/Inkling-2-Mini-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Inkling-2-Mini-SHI4-GGUF) | **702–715 ток/с** | **18,9 ток/с** | **41,7 ток/с** *(код, `DSpark K=7`)* | `16,70 GiB` + `406 MiB` | [`docs/inkling2.md`](docs/inkling2.md) |
| **Qwen3.6-35B-A3B** *(самая быстрая базовая)* | [`hif1000/Qwen3.6-35B-A3B-SQ4-GGUF`](https://huggingface.co/hif1000/Qwen3.6-35B-A3B-SQ4-GGUF) | **1 168–1 205 ток/с** *(`2,8–3,4× llama.cpp`)* | **27,4 ток/с** | **49,7–54,9 ток/с** *(код, MTP `K=3`)* | `~21,8 GiB` | [`docs/qwen36.md`](docs/qwen36.md) |

*Измерено на AMD Ryzen 7 8745HS (Zen 4 / Radeon 780M, DDR5-5600, Mesa RADV). Полные сравнения с `llama.cpp` Vulkan — в [`PERFORMANCE.md`](PERFORMANCE.md). На **RDNA2 / Radeon 680M (`gfx1033`)** (Ryzen 7 7735HS, 32 GB LPDDR5) автоматический путь Wave32 даёт **522 ток/с** на prefill (`3,67× llama.cpp` Vulkan) и **31–34 ток/с** на MTP-декоде Qwen4 EXL3 `3.17bpw` с полной поддержкой зрения ViT (вклад [`@milkboyinchina`](https://github.com/milkboyinchina), #29).*

---

## Быстрый старт

### 1. Подготовка и сборка

Нужны Linux с Mesa RADV (`libvulkan`), компилятор C++20 (`g++`), `glslc` (из `shaderc`) и Python 3.10+ с [`uv`](https://docs.astral.sh/uv/).

- **Память:** для Qwen4 и Qwen3.6 желательно ~32 GiB+ ОЗУ или UMA (`~22–23 GiB` в памяти плюс `21,76 GB` быстрого SSD NVMe под таблицу engram Qwen4). На 24 GiB ОЗУ можно запустить [`chrisjaustin/Inkling-2-Mini-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Inkling-2-Mini-SHI4-GGUF) (`~17 GiB`).

```sh
git clone https://github.com/reality52/shifter-890m.git
cd shifter-890m

make -j$(nproc)                                   # собирает build/engine и SPIR-V шейдеры
uv sync
```

*(Оригинал: `git clone https://github.com/busterwood/shifter-780m.git`.)*

### 2. Скачать модель с Hugging Face

#### Вариант A: Qwen4-35B-A3B (основная — текст, зрение, SSD engram)

Скачайте основной квантованный чекпоинт с [`chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF), а также таблицу engram (`Q8_0`, `21,76 GB`) и при желании проектор зрения (`mmproj-F16.gguf`, `899 MB`) из [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF):

```sh
# 1. Основной чекпоинт Qwen4-35B-A3B SHI4 (~20,1 GiB)
.venv/bin/hf download chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF \
  Qwen4-35B-A3B-SHI4.gguf --local-dir models/qwen4

# 2. Внешняя таблица n-gram engram на SSD (~21,8 GB)
.venv/bin/hf download unsloth/Qwen4-35B-A3B-GGUF \
  engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file --local-dir models/qwen4
mv models/qwen4/engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file models/qwen4/

# 3. По желанию: энкодер зрения для картинок (~899 MB, подхватывается сам)
.venv/bin/hf download unsloth/Qwen4-35B-A3B-GGUF \
  mmproj-F16.gguf --local-dir models/qwen4
```

Или запустите **EXL3 safetensors напрямую** (быстрее декод, на `~1,5 GiB` меньше памяти, без конвертации; используются те же engram и `mmproj-F16.gguf` в `models/qwen4/`):

```sh
.venv/bin/hf download turboderp/Qwen4-35B-A3B-exl3 \
  --revision 4.17bpw_h5_ng8 --local-dir models/qwen4-exl3-4.17bpw
.venv/bin/python serve.py --model models/qwen4-exl3-4.17bpw
# или так: ./scripts/serve-qwen4-exl3.sh
```

*(Карточка модели: [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B). Технические детали: [`docs/qwen4.md`](docs/qwen4.md).)*

#### Вариант B: Inkling-2-Mini (меньше памяти + драфтер DSpark)

Скачайте оба файла из [`chrisjaustin/Inkling-2-Mini-SHI4-GGUF`](https://huggingface.co/chrisjaustin/Inkling-2-Mini-SHI4-GGUF):

```sh
.venv/bin/hf download chrisjaustin/Inkling-2-Mini-SHI4-GGUF \
  Inkling-2-Mini-SHI4.gguf Inkling-2-Mini-DSpark.gguf --local-dir models/inkling2
```

*(Оригиналы моделей: [`thinkingmachines/Inkling-2-Mini`](https://huggingface.co/thinkingmachines/Inkling-2-Mini) и [`intuit/Inkling-2-Mini-dspark`](https://huggingface.co/intuit/Inkling-2-Mini-dspark). Технические детали: [`docs/inkling2.md`](docs/inkling2.md).)*

#### Вариант C: Qwen3.6-35B-A3B (быстрая базовая модель для кода)

Скачайте из [`hif1000/Qwen3.6-35B-A3B-SQ4-GGUF`](https://huggingface.co/hif1000/Qwen3.6-35B-A3B-SQ4-GGUF):

```sh
.venv/bin/hf download hif1000/Qwen3.6-35B-A3B-SQ4-GGUF \
  Qwen3.6-35B-A3B-SQ4.gguf --local-dir models
```

*(Оригинал модели: [`Qwen/Qwen3.6-35B-A3B`](https://huggingface.co/Qwen/Qwen3.6-35B-A3B). Технические детали: [`docs/qwen36.md`](docs/qwen36.md).)*

### 3. Запустить OpenAI-совместимый сервер

Используйте скрипт запуска для своей модели (сервер слушает `http://127.0.0.1:8000/v1`, engram Qwen4 и `mmproj-F16.gguf` подхватываются сами):

```sh
./scripts/serve-qwen4.sh     # Qwen4-35B-A3B (текст + зрение + engram + MTP)
# или:
./scripts/serve-qwen4-exl3.sh  # Qwen4-35B-A3B EXL3 4.17bpw safetensors (текст + зрение + MTP)
./scripts/serve-inkling.sh   # Inkling-2-Mini (SHI4 + DSpark K=7)
./scripts/serve-qwen36.sh    # Qwen3.6-35B-A3B (SQ4 + MTP)
```

Проверьте чат через `curl`:

```sh
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "messages": [{"role": "user", "content": "Explain why unified memory helps local MoE inference in 2 sentences."}],
    "enable_thinking": false,
    "max_tokens": 128,
    "temperature": 0
  }'
```

Если вы скачали `mmproj-F16.gguf` для **Qwen4**, можно отправлять картинки обычными частями `image_url` (`data:image/...;base64,...`, `http(s)://` или локальные `file://` на loopback):

```sh
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "messages": [{
      "role": "user",
      "content": [
        {"type": "text", "text": "What is in this screenshot?"},
        {"type": "image_url", "image_url": {"url": "file:///path/to/image.png"}}
      ]
    }],
    "enable_thinking": false,
    "max_tokens": 256
  }'
```

---

## Монитор состояния

В форке есть небольшая страница состояния. Она показывает время работы, имя модели, ёмкость, число запросов и статистику последнего запроса. Она также пересылает `/health`, `/v1/models`, `/status` и `/v1/chat/completions` движку, так что общаться в чате можно прямо со страницы.

Запустите её во втором терминале рядом с работающим движком:

```sh
python3 tools/status_server.py
```

Откройте `http://127.0.0.1:8090/status.html`. С другого компьютера в локальной сети — `http://<ip-сервера>:8090/status.html`.

По умолчанию страница слушает `0.0.0.0:8090` (все сетевые интерфейсы), движок ожидается на `127.0.0.1:8000`. Дополнительные пакеты не нужны, хватает стандартной библиотеки Python.

Смена портов и другие параметры:

```sh
python3 tools/status_server.py --port 8091          # порт страницы состояния
python3 tools/status_server.py --host 127.0.0.1    # только этот компьютер, без доступа из сети
python3 tools/status_server.py --api-port 8001     # движок работает на другом порту
```

Если движок работает на другом порту, запустите его с `--port`, например `./scripts/serve-inkling.sh --port 8001`, и передайте тот же порт монитору через `--api-port 8001`. Страница берёт адрес движка из `/status/config`, поэтому `status.html` править не нужно.

Если на Linux страница недоступна с других машин, откройте порт в файрволе: `sudo ufw allow 8090/tcp` (укажите выбранный порт).

Монитору нужен эндпоинт `/status` в `shifter_serve/http_api.py`; в этом форке он есть.

---

## Возможности сервера на каждый день

- **Автонастройка без конфигурации:** `serve.py` сам выбирает архитектуру, токенизатор, шаблон чата, разбор вызовов инструментов, настройки драфтера (`--spec-k 3` для Qwen4/Qwen3.6, `--spec-k 7` для Inkling + DSpark) и подхватывает `mmproj-F16.gguf` и engram.
- **Рабочий стол остаётся отзывчивым:** движок работает в отдельной низкоприоритетной асинхронной очереди Vulkan (`VK_QUEUE_GLOBAL_PRIORITY_LOW_KHR`), поэтому композитор не тормозит даже при prefill на 4 000 токенов.
- **Быстрое повторное использование в диалоге (4 уровня KV-кеша префиксов):** живое состояние GPU, снимки GPU, закреплённые системные промпты и дисковый кеш (`~/.cache/shifter-890m/`), включая сопоставление префиксов по `(image_token_id, sha256)` без коллизий для картинок Qwen4.
- **Прогресс prefill:** потоковый `/v1/chat/completions` примерно каждые `0,5` секунды шлёт OpenAI-совместимый фрагмент `"prefill"` (`done`, `total`, `tok_s`, `eta_s`), чтобы кодовые агенты видели прогресс и не отваливались по таймауту.
- **Разреженный страничный контекст до 200K:** физическая память KV выделяется только по мере роста диалога (`--capacity 204800` по умолчанию), с автоматическим переходом на GTT, когда локальная память устройства заполнена. Плюс необязательный Q8 KV-кеш (`ENGINE_KV_Q8=1`, `-47%` памяти KV) и SQ4/SQ5 для плотных весов (`ENGINE_DENSE_SQ=4`, `+20%` декода 1 токена, освобождает `~3 GB`) для машин с 24–32 GB памяти.

---

## Документация

- **Технические детали по моделям:**
  - **[`docs/qwen4.md`](docs/qwen4.md)** — архитектура Qwen4-35B-A3B (`qwen4exp`), SSD engram, F16 ViT + 3D MRoPE, бенчмарки и инструменты ([HF](https://huggingface.co/chrisjaustin/Qwen4-35B-A3B-SHI4-GGUF)).
  - **[`docs/inkling2.md`](docs/inkling2.md)** — архитектура Inkling-2-Mini + DSpark (`inkling2_loop`), разбор драфтера, бенчмарки и инструменты ([HF](https://huggingface.co/chrisjaustin/Inkling-2-Mini-SHI4-GGUF)).
  - **[`docs/qwen36.md`](docs/qwen36.md)** — бенчмарки Qwen3.6-35B-A3B (`qwen35`) против `llama.cpp`, разбор верификатора MTP и спецификация чекпоинта ([HF](https://huggingface.co/hif1000/Qwen3.6-35B-A3B-SQ4-GGUF)).
- **Сервер и внутреннее устройство:**
  - **[`SERVING.md`](SERVING.md)** — все флаги `serve.py` и `build/engine`, параметры thinking и сэмплинга, API картинок Qwen4, схема SSE `"prefill"` и настройка OpenCode (`opencode.json`).
  - **[`PERFORMANCE.md`](PERFORMANCE.md)** — подробные бенчмарки против `llama.cpp` Vulkan, тайминги ядер и проверки точности.
  - **[`ARCHITECTURE.md`](ARCHITECTURE.md)** — общий дизайн чисто-Vulkan шейдеров RDNA3, разреженный страничный KV и дополнительный модуль HSA.
  - **[`INT4.md`](INT4.md)** — экспериментальный нативный INT4 WMMA (`v_wmma_i32_16x16x16_iu4`) через HIP/HSA и абляции квантования.
  - **[`docs/rdna35-890m.md`](docs/rdna35-890m.md)** — отличия RDNA 3.5 / Radeon 890M (`gfx1150`, HX 370) от 780M, правки порта и настройка на 32 GB.
  - **Монитор состояния** — `tools/status_server.py` + `status.html`; см. раздел [Монитор состояния](#монитор-состояния).

---

## Благодарности и лицензия

Проект опирается на работы других авторов:

- **Yufeng Huang** ([`@yufenghuang`](https://github.com/yufenghuang) / [`hif1000`](https://huggingface.co/hif1000)) за [Shifter](https://github.com/yufenghuang/shifter), нативный целочисленный формат квантования SQ4/SHI ([arXiv:2611.33080](https://arxiv.org/abs/2611.33080)) и [`hif1000/Qwen3.6-35B-A3B-SQ4-GGUF`](https://huggingface.co/hif1000/Qwen3.6-35B-A3B-SQ4-GGUF).
- **turboderp** ([`turboderp-org/exllamav3`](https://github.com/turboderp-org/exllamav3)) за решётчатую квантизацию EXL3 (кодовая книга `mul1`) и [`turboderp/Qwen4-35B-A3B-exl3`](https://huggingface.co/turboderp/Qwen4-35B-A3B-exl3).
- **Qwen Team** за [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) и [`Qwen/Qwen3.6-35B-A3B`](https://huggingface.co/Qwen/Qwen3.6-35B-A3B).
- **Thinking Machines Lab** и **Intuit** за [`thinkingmachines/Inkling-2-Mini`](https://huggingface.co/thinkingmachines/Inkling-2-Mini) и [`intuit/Inkling-2-Mini-dspark`](https://huggingface.co/intuit/Inkling-2-Mini-dspark).
- **Unsloth** за веса engram и `mmproj-F16.gguf` для Qwen4 в [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) и [`unsloth/Inkling-2-Mini-GGUF`](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF).
- **Ashley Hart** ([`ashhart/TensorFold`](https://github.com/ashhart/TensorFold)) за транспонированный FlashAttention RDNA3 с softmax в регистрах и идею разреженного виртуального страничного KV в Vulkan.

Вклад сообщества в скорость и надёжность:

- **[`@MikManenti`](https://github.com/MikManenti)** за развёртку `gemv_i8` с 8 загрузками ILP (#12), 2-токенный MoE verify и усовершенствованные роутерные GEMV BF16 (#22), необязательную квантизацию плотных проекций `ENGINE_DENSE_SQ=4/5` (#13), необязательный Q8 KV-кеш `ENGINE_KV_Q8=1` (#19), переход разреженного KV/QSA на GTT (#10), пользовательские языковые списки `ENGINE_MTP_VOCAB_FILE` (#26), разбор строковых аргументов вызовов инструментов с учётом схемы (#20), а также приостановленные диалоги и watchdog зависаний (#23).
- **[`@crisco-13`](https://github.com/crisco-13)** за пакетную загрузку весов EXL3 через `pread()` — время холодного старта почти вдвое меньше (#31), и необязательное вытеснение prefill + восстановление кеша префиксов после прерывания (#27).
- **[`@luispabon`](https://github.com/luispabon)** за отправку ViT по слоям, что исправляет таймауты GPU watchdog на больших картинках (#25), необязательные лимиты токенов рассуждений Qwen4 (#28) и автоматическое восстановление воркера после потери контекста GPU (#17).
- **[`@takoa`](https://github.com/takoa)** за исправление гонки `sRem` между подгруппами и превышения счётчика в потоковой гистограмме QSA Top-K (#30).
- **[`@milkboyinchina`](https://github.com/milkboyinchina)** за полную поддержку RDNA2 / Radeon 680M (`gfx1033`) — динамическое отключение WMMA во время работы, prefill на Wave32 `dp4a`/FP32-FMA, плотный и QSA FlashAttention, запасные шейдеры ViT, запасные пути проверки MTP и `ENGINE_NO_WMMA=1` (#29).

Лицензия Apache 2.0 — см. [`LICENSE`](LICENSE). Сторонний файл `third_party/nlohmann/json.hpp` под лицензией MIT.
