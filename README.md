# Mihomo Rulesets

Наборы правил для Mihomo: страны, сервисы и privacy. Исходные данные хранятся в YAML, релизы публикуются в YAML и MRS.

## Первая версия

- `country-ru-domain`, `country-ru-ipv4`, `country-ru-ipv6` → `DIRECT`
- `service-youtube`, `service-telegram`, `service-openai` → `PROXY`
- Остальное → `DIRECT`

Порядок правил важен: российские правила идут перед сервисными, поэтому имеют приоритет.

## Структура

- `rules/` — исходные YAML payloads
- `manifest.json` — имена providers, типы, пути и форматы
- `scripts/download_countries.py` — загрузка IPdeny IPv4/IPv6
- `scripts/validate.py` — проверка исходников и CIDR
- `scripts/build.py` — сборка release YAML и MRS
- `release/` — сгенерированные файлы (создаются сборкой)
- `.github/workflows/` — автоматическая сборка и обновление

## Локальная сборка

Требования: Python 3.11+, установленный бинарник `mihomo` в PATH.

```bash
python -m pip install -r requirements.txt
python scripts/download_countries.py --country ru
python scripts/validate.py
python scripts/build.py
```

Если `mihomo` не установлен, можно проверить YAML и CIDR, но сборка MRS завершится понятной ошибкой. Для сборки MRS нужен бинарник Mihomo с поддержкой `convert-ruleset`.

## Использование в конфиге Mihomo

```yaml
rule-providers:
  country-ru-domain:
    type: http
    behavior: domain
    format: mrs
    url: https://YOUR-USER.github.io/mihomo-rulesets/mrs/country-ru-domain.mrs
    path: ./ruleset/country-ru-domain.mrs
    interval: 86400

  country-ru-ipv4:
    type: http
    behavior: ipcidr
    format: mrs
    url: https://YOUR-USER.github.io/mihomo-rulesets/mrs/country-ru-ipv4.mrs
    path: ./ruleset/country-ru-ipv4.mrs
    interval: 86400

  country-ru-ipv6:
    type: http
    behavior: ipcidr
    format: mrs
    url: https://YOUR-USER.github.io/mihomo-rulesets/mrs/country-ru-ipv6.mrs
    path: ./ruleset/country-ru-ipv6.mrs
    interval: 86400

  service-youtube:
    type: http
    behavior: domain
    format: mrs
    url: https://YOUR-USER.github.io/mihomo-rulesets/mrs/service-youtube.mrs
    path: ./ruleset/service-youtube.mrs
    interval: 86400

  service-telegram:
    type: http
    behavior: domain
    format: mrs
    url: https://YOUR-USER.github.io/mihomo-rulesets/mrs/service-telegram.mrs
    path: ./ruleset/service-telegram.mrs
    interval: 86400

  service-openai:
    type: http
    behavior: domain
    format: mrs
    url: https://YOUR-USER.github.io/mihomo-rulesets/mrs/service-openai.mrs
    path: ./ruleset/service-openai.mrs
    interval: 86400

rules:
  - RULE-SET,country-ru-domain,DIRECT
  - RULE-SET,country-ru-ipv4,DIRECT,no-resolve
  - RULE-SET,country-ru-ipv6,DIRECT,no-resolve
  - RULE-SET,service-youtube,PROXY
  - RULE-SET,service-telegram,PROXY
  - RULE-SET,service-openai,PROXY
  - MATCH,DIRECT
```

## Источник IP

Российские IPv4/IPv6 CIDR загружаются из агрегированных zone-файлов IPdeny. Географическая классификация отражает страну регистрации/выделения адресного блока, а не гарантированное физическое местоположение сервера. См. условия IPdeny перед публичным распространением.

## Важно

Списки сервисов — стартовые и не претендуют на полноту. Некоторые сервисы используют общую инфраструктуру/CDN. Проверяйте маршрутизацию после обновлений. `MRS` поддерживает domain и ipcidr; для classical rules MRS не используется.
