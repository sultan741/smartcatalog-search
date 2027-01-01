# Материалы для сообществ / Community materials

## Русский

**Готовый текст для публикации.** Выпустили SmartCatalog Search 0.1.0, открытый поисковый движок для технических каталогов. Он превращает запросы на русском и английском в проверяемые условия. Например, «стабилизатор 150–250 В» должен покрывать весь диапазон, а «генератор 8 кВт на бензине или дизеле» сохраняет мощность в обоих вариантах. Для выдачи доступны причины совпадений. Ядру достаточно Python 3.11+, REST API устанавливается отдельно. [Репозиторий](https://github.com/sultan741/smartcatalog-search) · [Сборки и демо](https://github.com/sultan741/smartcatalog-search/releases/tag/v0.1.0).

**Быстрый запуск.** Выполните команды ниже и откройте [локальное демо](http://127.0.0.1:8000). Пример для магазина преобразует выгрузку ноутбуков в каталог, пригодный для запроса «ноутбук от 16 ГБ».

**Приглашение к тестированию.** Попробуйте несколько обезличенных товарных запросов на своём каталоге. В issue укажите запрос, ожидаемый и фактический SKU и минимальные синтетические данные для воспроизведения. Особенно интересны ложные совпадения, единицы измерения и формулировки, где непонятна область действия условий. [Шаблон и правила участия](../CONTRIBUTING.md).

## English

**Post draft.** SmartCatalog Search 0.1.0 is a local open-source engine for Russian and English technical product search. It turns phrases into typed predicates and explains the results. Searching for “generator 8 kW on petrol or diesel” keeps the power requirement for both fuels. The core needs Python 3.11+ and has no runtime dependencies. A REST API and a browser demonstration are available. [Repository](https://github.com/sultan741/smartcatalog-search) · [Downloads and demo](https://github.com/sultan741/smartcatalog-search/releases/tag/v0.1.0).

**Quick start.** Run the commands below and open the [local demo](http://127.0.0.1:8000). The store example maps a laptop export to a catalog queryable with “laptop from 16 GB”.

**Invitation.** Try a few sanitized product searches against your catalog. File an issue with one query, expected and actual SKU IDs, and a minimal synthetic fixture. Reports about false positives, unit ambiguity, or condition scope are particularly useful. [Contribution guide](../CONTRIBUTING.md).

## Команды / Commands

```sh
git clone --branch v0.1.0 --depth 1 https://github.com/sultan741/smartcatalog-search.git
cd smartcatalog-search
python -m venv .venv
. .venv/bin/activate
pip install '.[api]'
smartcatalog examples/catalog.json
```

```sh
smartcatalog-adapt examples/vendor-export.csv examples/vendor-mapping.json \
  --config examples/industry-config.json > shop-catalog.json
smartcatalog shop-catalog.json --config examples/industry-config.json
# Run in another terminal. Expected match: DX16.
curl -G http://127.0.0.1:8000/search --data-urlencode 'q=laptop from 16 GB'
```

Stop the first server before starting the second. Перед запуском второго сервера остановите первый. Подробнее / [Integration guide](integration.md).

## Следующие 30 дней / Next 30 days

| Период / Period | По-русски | English |
| --- | --- | --- |
| Дни / Days 1–7 | Получить обратную связь по запуску и обработать воспроизводимые ошибки. | Collect installation feedback and triage reproducible bugs. |
| Дни / Days 8–14 | Проверить подключение ещё одного каталога. Добавить согласованные примеры ошибок в отдельный набор оценки. | Trial one more catalog. Add consented or synthetic failing cases to a separate evaluation set. |
| Дни / Days 15–21 | Перепроверить точность по категориям, числовым условиям и отказам. | Measure exact SKU sets by category, numeric intent and unsupported syntax. |
| Дни / Days 22–30 | Подготовить исправления с тестами. Решить по данным, начинать ли работу над индексом кандидатов. | Prepare fixes with regressions. Use measurements to decide whether to start a candidate index. |
