# Mihomo Rulesets

Публичные наборы правил для Mihomo: географические правила, маршрутизация сервисов, privacy-фильтры и внешние списки. Исходные правила хранятся в YAML или загружаются из внешних источников. Релизы публикуются в форматах YAML и MRS.

## Маршрутизация

Рекомендуемый порядок правил:

```yaml
rules:
  # Российские назначения всегда DIRECT
  - RULE-SET,country-ru-domain,DIRECT
  - RULE-SET,country-ru-ipv4,DIRECT,no-resolve
  - RULE-SET,country-ru-ipv6,DIRECT,no-resolve

  # Выбранные сервисы через прокси
  - RULE-SET,service-youtube,PROXY
  - RULE-SET,service-telegram,PROXY
  - RULE-SET,service-openai,PROXY
  - RULE-SET,service-discord,PROXY
  - RULE-SET,service-discord-voice,PROXY

  # Остальной трафик
  - MATCH,DIRECT
```

Российские правила должны находиться выше сервисных: при совпадении с российским набором используется `DIRECT`.

## Наборы правил

### Страны

- `country-ru-domain` — российские домены.
- `country-ru-ipv4` — российские IPv4-сети.
- `country-ru-ipv6` — российские IPv6-сети.

IP-списки загружаются из агрегированных zone-файлов IPdeny.

### Сервисы

- `service-youtube` — YouTube.
- `service-telegram` — Telegram.
- `service-openai` — OpenAI.
- `service-discord` — домены Discord.
- `service-discord-voice` — Classical YAML-правила для UDP-трафика голосовых серверов Discord.

Для голосовых правил используется YAML, а не MRS: набор содержит правила типа `classical`.

### Privacy

Публикуются четыре отдельных списка OISD:

- `oisd-small`
- `oisd-big`
- `oisd-nsfw-small`
- `oisd-nsfw-big`

Это списки блокировки доменов. В примере ниже включена только пара `small` и `nsfw-small`. Не подключайте одновременно `small` и `big` или обе NSFW-версии без необходимости.

### Внешние списки

Дополнительно публикуются внешние MRS-файлы:

- `itdoginfo-inside-russia`
- `no-russia-hosts`
- `antifilter-community`
- `discord-voice-ip`
- `youtube-upstream`
- `telegram-upstream`
- `openai-upstream`

Они доступны отдельно и не добавляются автоматически в правила маршрутизации. Перед подключением изучите назначение и содержимое каждого источника.

## Использование в конфиге Mihomo

Пример ниже подключает основные наборы, Discord voice и одну пару OISD. Замените `anaconduit-dev`, если используете собственный форк.

```yaml
rule-providers:
  country-ru-domain:
    type: http
    behavior: domain
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/country-ru-domain.mrs
    path: ./ruleset/country-ru-domain.mrs
    interval: 86400

  country-ru-ipv4:
    type: http
    behavior: ipcidr
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/country-ru-ipv4.mrs
    path: ./ruleset/country-ru-ipv4.mrs
    interval: 86400

  country-ru-ipv6:
    type: http
    behavior: ipcidr
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/country-ru-ipv6.mrs
    path: ./ruleset/country-ru-ipv6.mrs
    interval: 86400

  service-youtube:
    type: http
    behavior: domain
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/service-youtube.mrs
    path: ./ruleset/service-youtube.mrs
    interval: 86400

  service-telegram:
    type: http
    behavior: domain
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/service-telegram.mrs
    path: ./ruleset/service-telegram.mrs
    interval: 86400

  service-openai:
    type: http
    behavior: domain
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/service-openai.mrs
    path: ./ruleset/service-openai.mrs
    interval: 86400

  service-discord:
    type: http
    behavior: domain
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/service-discord.mrs
    path: ./ruleset/service-discord.mrs
    interval: 86400

  service-discord-voice:
    type: http
    behavior: classical
    format: yaml
    url: https://anaconduit-dev.github.io/mihomo-rulesets/yaml/service-discord-voice.yaml
    path: ./ruleset/service-discord-voice.yaml
    interval: 86400

  oisd-small:
    type: http
    behavior: domain
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/oisd-small.mrs
    path: ./ruleset/oisd-small.mrs
    interval: 86400

  oisd-nsfw-small:
    type: http
    behavior: domain
    format: mrs
    url: https://anaconduit-dev.github.io/mihomo-rulesets/mrs/oisd-nsfw-small.mrs
    path: ./ruleset/oisd-nsfw-small.mrs
    interval: 86400

rules:
  - RULE-SET,country-ru-domain,DIRECT
  - RULE-SET,country-ru-ipv4,DIRECT,no-resolve
  - RULE-SET,country-ru-ipv6,DIRECT,no-resolve

  - RULE-SET,service-youtube,PROXY
  - RULE-SET,service-telegram,PROXY
  - RULE-SET,service-openai,PROXY
  - RULE-SET,service-discord,PROXY
  - RULE-SET,service-discord-voice,PROXY

  - RULE-SET,oisd-small,REJECT
  - RULE-SET,oisd-nsfw-small,REJECT

  - MATCH,DIRECT
```

Privacy-правила здесь стоят после маршрутизации сервисов. Если нужно блокировать домены независимо от назначения, перенесите OISD выше сервисных правил. Учитывайте, что порядок правил определяет результат при совпадениях.

## Локальная сборка

Требования: Python 3.11+, Go и бинарник Mihomo в `PATH` для сборки локальных MRS.

```bash
python -m pip install -r requirements.txt

# Обновить российские IP-списки
python scripts/download_countries.py --country ru

# Скачать и преобразовать OISD
python scripts/download_oisd.py

# Скачать внешние MRS
python scripts/download_external.py

# Проверить источники и собрать релиз
python scripts/validate.py
python scripts/build.py
```

Результат сборки находится в `release/`:

- `release/yaml/` — YAML-наборы.
- `release/mrs/` — MRS-наборы, включая внешние файлы.
- `release/index.html` — страница со списком опубликованных файлов.

Скачанные OISD-файлы и внешние MRS не хранятся в Git: они загружаются заново при сборке.

## Источники и ограничения

Российские IPv4/IPv6 CIDR загружаются из агрегированных списков IPdeny. Географическая классификация отражает страну регистрации или выделения адресного блока, а не гарантированное физическое местоположение сервера.

Списки сервисов не претендуют на абсолютную полноту. Некоторые сервисы используют общую инфраструктуру и CDN. Широкие диапазоны общих провайдеров не добавляются без достаточных оснований, чтобы снизить риск ложной маршрутизации.

Перед использованием внешних источников ознакомьтесь с их содержимым, условиями распространения и лицензиями.

## Структура проекта

- `rules/` — локальные YAML payloads.
- `sources/` — каталоги внешних источников.
- `manifest.json` — описание локальных providers.
- `scripts/` — загрузка, проверка и сборка.
- `.github/workflows/` — автоматическая сборка и обновление.
- `release/` — локальный результат сборки, не предназначенный для коммита.
