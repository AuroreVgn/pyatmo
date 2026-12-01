# pyatmo

[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/ambv/black)
[![GitHub Actions](https://github.com/jabesq/pyatmo/workflows/Python%20package/badge.svg)](https://github.com/jabesq/pyatmo/actions?workflow=Python+package)
[![PyPi](https://img.shields.io/pypi/v/pyatmo.svg)](https://pypi.python.org/pypi/pyatmo)
[![license](https://img.shields.io/pypi/l/pyatmo.svg)](https://github.com/jabesq/pyatmo/blob/master/LICENSE.txt)

> **Warning:**
> Due to personal reasons, I am currently unable to dedicate sufficient time to effectively manage this repository. Consequently, no attention will be given to existing or forthcoming issues until further notice. **However**, I want to assure you that I will continue to merge any pull requests that are submitted, provided they successfully pass the continuous integration tests and do not exhibit any glaring issues.
>
> I apologize for any inconvenience this may cause, and I sincerely hope to have the capacity to allocate more time to this repository in the near future. Your understanding is greatly appreciated.
>
> *Hugo DUPRAS (jabesq)*

---

Simple API to access Netatmo devices and data like weather station or camera data from Python 3.
For more detailed information see [dev.netatmo.com](http://dev.netatmo.com)

This project has no relation with the Netatmo company.

## Install

To install pyatmo simply run:

    pip install pyatmo

Depending on your permissions you might be required to use sudo.
Once installed you can simply add `pyatmo` to your Python 3 scripts by including:

    import pyatmo

## Note

The module requires a valid user account and a registered application.
Be aware that the module may stop working if Netatmo decides to change their API.

## API rate limits and request coordination

Netatmo has announced a reduction in its API rate limit effective **March 1, 2027**, from **500 to 100 calls per user per hour** (see [discussion of the announcement](https://github.com/philippelt/netatmo-api-python/issues/109#issuecomment-7307124321)).

To anticipate this change, pyatmo applies a conservative local budget by default:

| Setting | Default |
| --- | ---: |
| Rolling window | 60 minutes |
| Total JSON API request budget | 90 calls |
| Budget available to non-priority requests | 70 calls |
| Capacity reserved for priority commands | 20 calls |
| Headroom below the announced server limit | 10 calls |

These local defaults are design choices, not additional limits imposed by Netatmo. They apply immediately, including before March 2027.

JSON API requests are serialized per authentication instance. Pending heating and device control commands (`setthermmode`, `setroomthermpoint`, `switchhomeschedule`, and `setstate`) take precedence over queued non-priority requests without interrupting an active request. Identical concurrent thermostat mode commands on the same home share a single operation; later commands are not suppressed.

HTTP 429 responses establish a shared cooldown using the server's `Retry-After` header when available. Known concurrency errors may be retried with bounded exponential backoff and jitter when no server hint is available. Server hints longer than 60 seconds are not retried inline; the full cooldown is retained. Other HTTP 429 errors are not automatically retried. Requests exceeding the local budget raise a `LocalRateLimitError` (a subclass of `ApiError`) with status 429 without sending an HTTP request.

### Configuring the budget

Applications can override the defaults on their existing `AbstractAsyncAuth` instance:

```python
auth.configure_request_budget(hourly_limit=90, command_reserve=20)
```

The reserve is part of the total budget, not an additional allowance. To disable the local budget explicitly:

```python
auth.configure_request_budget(None)
```

Disabling the budget does not disable request serialization or server cooldown handling. The rolling count of JSON HTTP attempts, including retries, is available through `auth.calls_in_last_hour`.

The delay before a local request can be dispatched is available through `auth.request_retry_after()` (or `auth.request_retry_after(priority=True)` for control commands). HTTP 403 with Netatmo code 26 also establishes a shared cooldown, defaulting to 60 seconds when no server hint is available.

### Limitations

The budget and cooldown are local to an authentication instance and are not persisted across restarts. OAuth token requests, camera image requests and requests made by other applications or instances are not included in the counter. Consequently, the 10-call headroom cannot guarantee compliance with the account-wide server quota or eliminate all HTTP 429 responses. Applications such as Home Assistant should adapt their polling frequency to the available budget and handle local rate-limit errors appropriately.

## Development

Prerequisits:

    uv
    python >=3.11

Clone the repo, install dependencies and install pre-commit hooks:

    git clone
    cd pyatmo
    uv sync
    pre-commit install

## Testing

To run the full suite simply run the following command from within the virtual environment:

    pytest

or

    python -m pytest tests/

To generate code coverage xml (e.g. for use in VSCode) run

    python -m pytest --cov-report xml:cov.xml --cov pyatmo --cov-append tests/

Another way to run the tests is by using `tox`. This runs the tests against the installed package and multiple versions of python.

    tox

or by specifying a python version

    tox -e py310

## Releasing

Maintainers: see [docs/release-process.md](docs/release-process.md).
