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
