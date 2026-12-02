# Сервис оценки кредитных заявок

Практическая работа № 6, вариант 5.

Участники: Малецкая Мария, Мороз Артём, Тинякова Мирослава.

Сервис принимает заявку на кредит, запрашивает кредитный рейтинг и признак просроченной задолженности во внешнем Credit Score Service и возвращает решение `APPROVED` или `REJECTED` со списком причин отказа.

## Запуск тестов

Нужен Python 3.10 или новее. Используется только стандартная библиотека. Тесты запускаются из корня проекта:

```bash
python -m unittest discover -v
```

## Правила оценки

| Проверка | Условие одобрения | Причина отказа |
| --- | --- | --- |
| Возраст | от 21 до 65 лет включительно | `AGE_OUT_OF_RANGE` |
| Ежемесячный доход | не меньше 30 000 | `INCOME_TOO_LOW` |
| Сумма кредита | больше 0 | `INVALID_AMOUNT` |
| Сумма кредита | не больше 12 ежемесячных доходов | `AMOUNT_TOO_HIGH` |
| Кредитный рейтинг | не меньше 600 | `LOW_CREDIT_SCORE` |
| Просроченная задолженность | отсутствует | `OVERDUE_DEBT` |

Правила находятся в `credit/rules.py`. Каждая функция возвращает список причин отказа, пустой список означает, что проверка пройдена.

## Контракт Credit Score Service

```
GET {CREDIT_SERVICE_URL}/credit-scores/{applicantId}
Accept: application/json

200 OK
{"applicantId": "user-123", "creditScore": 600, "hasOverdueDebt": false}
```

- `applicantId` в пути кодируется как сегмент URL и должен совпасть с `applicantId` в ответе.
- `creditScore` — целое число, `hasOverdueDebt` — boolean.
- Ответ с другим заявителем, недостающим полем или полем неверного типа отклоняется `InvalidCreditResponseError`.
- Ошибка соединения, таймаут (по умолчанию 2 с), HTTP-код не 2xx или не JSON — `CreditServiceUnavailableError`.

Клиент — `HttpCreditScoreClient` в `credit/credit_client.py`. В тестах вместо настоящего сервиса поднимается HTTP-заглушка `tests/stubs.py:StubCreditServer`: она записывает входящие запросы и отвечает заданным телом, кодом или задержкой.

## HTTP API

```
POST /applications/evaluate
Content-Type: application/json

{"applicantId": "user-123", "age": 30, "monthlyIncome": 50000, "amount": 300000}
```

| Ответ | Когда |
| --- | --- |
| `200 {"decision": "APPROVED", "reasons": []}` | все правила пройдены |
| `200 {"decision": "REJECTED", "reasons": ["OVERDUE_DEBT"]}` | хотя бы одно правило не пройдено; перечисляются все причины в порядке: возраст, доход, сумма, рейтинг, просрочка |
| `400 {"error": "INVALID_REQUEST", "message": "..."}` | тело не JSON-объект, `applicantId` пустой или не строка, числа не целые |
| `503 {"error": "CREDIT_SERVICE_UNAVAILABLE"}` | Credit Score Service не ответил, ответил ошибкой или некорректными данными; решение не выносится и не сохраняется |
| `404 {"error": "NOT_FOUND"}` | другой путь |

Credit Score Service вызывается для каждой корректной заявки, даже если локальные правила уже дали отказ, — чтобы в ответе были все причины.

Сервер создаётся функцией `credit.create_server(service, host, port)`. `ApplicationService(credit_client, repository)` получает отчёт кредитного сервиса, применяет правила и сохраняет `EvaluationRecord` (заявка, кредитные данные, решение) через `ApplicationRepository`.

## Запуск сервиса

```bash
CREDIT_SERVICE_URL=http://localhost:9000 DB_PATH=credit.sqlite3 python -m credit.app
```

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `CREDIT_SERVICE_URL` | обязательна | адрес Credit Score Service |
| `DB_PATH` | `credit.sqlite3` | файл SQLite |
| `HOST`, `PORT` | `127.0.0.1`, `8080` | адрес HTTP API |
| `CREDIT_TIMEOUT` | `2.0` | таймаут запроса к Credit Score Service, секунды |

Пример запроса:

```bash
curl -X POST localhost:8080/applications/evaluate \
  -H 'Content-Type: application/json' \
  -d '{"applicantId": "user-123", "age": 30, "monthlyIncome": 50000, "amount": 300000}'
```

Каждая оценённая заявка сохраняется в таблицу `evaluations`: данные заявки, `credit_score`, `has_overdue_debt`, `decision` и `reasons` (JSON-массив). При ответе 503 ничего не сохраняется.

## Границы тестов

| Вид | Что настоящее | Что заменено |
| --- | --- | --- |
| Unit (`test_rules.py`) | функции правил | всё остальное не участвует |
| Contract (`test_contract.py`) | `HttpCreditScoreClient`, HTTP | Credit Score Service — HTTP-заглушка `StubCreditServer` |
| API (`test_api.py`) | HTTP-сервер, `ApplicationService`, правила, HTTP-клиент | Credit Score Service — заглушка, хранилище — в памяти |
| System (`test_system.py`) | собранное приложение `CreditApp`, SQLite-файл, перезапуск | только Credit Score Service — заглушка |

## Тесты PR 1

[PR 1 — правила оценки и контракт Credit Score Service](https://github.com/mariamalet/test-lab-6-variant5/pull/1) · автор: Малецкая Мария

| Сценарии | Файл | Что проверяется |
| --- | --- | --- |
| U1–U4 | `tests/test_rules.py` | Границы возраста 20/21/65/66, дохода 29 999/30 000, суммы −1/0/1 и 12 доходов, рейтинга 599/600, просрочка при любом рейтинге. Функции правил вызываются напрямую. |
| C1–C4 | `tests/test_contract.py` | Метод, путь и заголовок запроса, разбор успешного ответа, совпадение `applicantId`, тип `hasOverdueDebt`; отказ на неверных полях, ошибках, таймауте и недоступности. Настоящий клиент против HTTP-заглушки. |

- [Red — правила](https://github.com/mariamalet/test-lab-6-variant5/commit/61a966dd3a338211a27b4cae500f9674cb58fa4a)
- [Green — правила](https://github.com/mariamalet/test-lab-6-variant5/commit/05e9498b1b3ff22516f24c02a2e768c1accf1706)
- [Red — контракт](https://github.com/mariamalet/test-lab-6-variant5/commit/76b07bbbb66f790cad777efee16f2d42315637ae)
- [Green — HTTP-клиент](https://github.com/mariamalet/test-lab-6-variant5/commit/27675884f6d4767481eb0a8ffcc7e39b8de99f72)

## Тесты PR 2

[PR 2 — оценка заявки через HTTP API](https://github.com/mariamalet/test-lab-6-variant5/pull/2) · автор: Мороз Артём

| Сценарии | Файл | Что проверяется |
| --- | --- | --- |
| A1–A4 | `tests/test_api.py` | Одобрение на границах и сохранение записи, 503 при таймауте/ошибке/чужом отчёте без сохранения, отказ из-за просрочки, все пять причин в порядке; 400 на некорректные заявки без обращения к внешнему сервису, 404 на чужой путь. Настоящий HTTP-сервер, сервис и клиент; Credit Score Service — HTTP-заглушка, хранилище — в памяти. |

- [Red — API](https://github.com/mariamalet/test-lab-6-variant5/commit/4c10e74e683bcf1df5da7f55861330cdbc7c4ae4)
- [Green — API](https://github.com/mariamalet/test-lab-6-variant5/commit/b42646fea4bb04e8256b8d4dd575696a7f4945b7)
- [Refactor — сбор причин в модуле правил](https://github.com/mariamalet/test-lab-6-variant5/commit/4b12d7e422c6b75fc2ac1743ce2e013d54819be0)

## Тесты PR 3

[PR 3 — хранение в SQLite и системные сценарии](https://github.com/mariamalet/test-lab-6-variant5/pull/3) · автор: Тинякова Мирослава

| Сценарии | Файл | Что проверяется |
| --- | --- | --- |
| S1–S4 | `tests/test_system.py` | Одобрение и сохранение заявки с кредитными данными, отказ из-за просрочки с причиной в БД, все пять причин в ответе и в БД, одинаковое решение для повторной заявки в том числе после перезапуска с той же БД; при недоступном внешнем сервисе в БД ничего нет; чтение настроек из окружения. Собранное приложение и SQLite-файл, Credit Score Service — HTTP-заглушка. |

- [Red — системные сценарии](https://github.com/mariamalet/test-lab-6-variant5/commit/bcc963b4d411bf3a1396a5b788a40a764d623eeb)
- [Green — SQLite и сборка приложения](https://github.com/mariamalet/test-lab-6-variant5/commit/9c5240b5bbd2a40b5071cfc3d880136521e0d86b)

## Pull requests и итоговый коммит

| PR | Автор | Что сделано |
| --- | --- | --- |
| [PR 1](https://github.com/mariamalet/test-lab-6-variant5/pull/1) | Малецкая Мария | правила оценки (U1–U4), клиент и контракт Credit Score Service (C1–C4) |
| [PR 2](https://github.com/mariamalet/test-lab-6-variant5/pull/2) | Мороз Артём | сервис оценки и HTTP API (A1–A4) |
| [PR 3](https://github.com/mariamalet/test-lab-6-variant5/pull/3) | Тинякова Мирослава | хранение в SQLite, сборка приложения, системные сценарии (S1–S4) |

Итоговый коммит с реализацией: [`d54184a523c99940d0637585432f6ff98d869507`](https://github.com/mariamalet/test-lab-6-variant5/commit/d54184a523c99940d0637585432f6ff98d869507) — слияние PR 3, на нём проходят все 29 тестов.
