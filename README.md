# Mihomo Rulesets

Стартовый шаблон библиотеки правил Mihomo: YAML-исходники → автоматическая сборка MRS → публикация в GitHub.

## Структура

- `rules/services/` — домены отдельных сервисов.
- `rules/countries/` — домены стран; IP-наборы именуйте `*-ip.yaml`.
- `rules/privacy/` — реклама, трекеры и телеметрия.
- `rules/custom/` — пользовательские доменные наборы.
- `release/yaml/` и `release/mrs/` — генерируются автоматически.
- `scripts/build.py` — сборщик.
- `.github/workflows/build.yml` — GitHub Actions.

## Важно о форматах

MRS поддерживает только `domain` и `ipcidr`. Смешанные правила `classical` оставляйте в YAML/TEXT и не передавайте текущему сборщику. Доменные YAML-файлы используют `payload` со значениями вида `+.example.com`. IP-файлы `*-ip.yaml` должны содержать только CIDR-сети.

Примеры в `rules/` — демонстрационные и не являются полными списками доменов сервисов или стран. Проверяйте каждое добавление.

## Публикация

1. Создайте публичный GitHub-репозиторий.
2. Загрузите содержимое этого проекта в ветку `main`.
3. Убедитесь, что в Settings → Actions → General разрешены Actions и workflow имеет право записывать содержимое репозитория (workflow задаёт `contents: write`).
4. Откройте Actions → Build Mihomo Rulesets → Run workflow.
5. После успешной сборки проверьте `release/`.

Workflow запускается при изменении `rules/`, `scripts/`, самого workflow, вручную и ежедневно по расписанию.

## Raw URL

После первой успешной сборки:

`https://raw.githubusercontent.com/USERNAME/REPOSITORY/main/release/mrs/services/youtube.mrs`

Замените `USERNAME` и `REPOSITORY` на свои значения.

## Подключение в Mihomo

```yaml
rule-providers:
  youtube:
    type: http
    behavior: domain
    format: mrs
    url: https://raw.githubusercontent.com/USERNAME/REPOSITORY/main/release/mrs/services/youtube.mrs
    path: ./ruleset/youtube.mrs
    interval: 86400

rules:
  - RULE-SET,youtube,PROXY
  - MATCH,DIRECT
```

`PROXY` должен совпадать с именем вашей существующей proxy-группы. Размещайте `RULE-SET` до общих правил, которые могут совпасть раньше.

## Локальная сборка

Нужны Python 3 и актуальный Mihomo CLI в `PATH`:

```bash
mihomo -v
python scripts/build.py
```

Для IP-наборов используйте имя с суффиксом `-ip.yaml`, например `rules/countries/example-ip.yaml`, и только реальные проверенные CIDR-диапазоны. Не используйте тестовые диапазоны RFC 5737 как географические IP-данные.

## Проверка

Проверьте конфигурацию Mihomo штатной командой `mihomo -t -f config.yaml` (если ваша сборка поддерживает этот режим), затем изучите логи загрузки providers. Сначала тестируйте на копии конфига.
