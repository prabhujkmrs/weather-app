import asyncio

import pytest

from app.domain.chat import CurrentWeather, GeocodeResult
from app.infra.exceptions import WeatherServiceException
from app.services import weather_service


class _FakeResponse:
	def __init__(self, payload):
		self._payload = payload

	def raise_for_status(self) -> None:
		return None

	def json(self):
		return self._payload


class _FakeAsyncClient:
	def __init__(self, *args, **kwargs):
		self.calls: list[tuple[str, dict | None]] = []

	async def __aenter__(self):
		return self

	async def __aexit__(self, exc_type, exc, tb) -> None:
		return None

	async def get(self, url: str, params=None):
		await asyncio.sleep(0)
		self.calls.append((url, params))
		if params and "name" in params:
			return _FakeResponse(
				{
					"results": [
						{
							"latitude": 51.5072,
							"longitude": -0.1276,
							"name": "London",
						}
					]
				}
			)

		return _FakeResponse(
			{
				"current": {
					"temperature_2m": 18.5,
					"wind_speed_10m": 8.0,
					"wind_direction_10m": 180,
					"weather_code": 1,
					"is_day": 1,
					"time": "2024-01-01T12:00",
				}
			}
		)


def test_get_geocode_returns_location(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(weather_service.httpx, "AsyncClient", _FakeAsyncClient)

	result = asyncio.run(weather_service.get_geocode("London"))

	assert isinstance(result, GeocodeResult)
	assert result.name == "London"
	assert result.latitude == pytest.approx(51.5072)


def test_get_geocode_missing_location_raises(monkeypatch: pytest.MonkeyPatch) -> None:
	class _MissingLocationClient(_FakeAsyncClient):
		async def get(self, url: str, params=None):
			await asyncio.sleep(0)
			self.calls.append((url, params))
			return _FakeResponse({"results": []})

	monkeypatch.setattr(weather_service.httpx, "AsyncClient", _MissingLocationClient)

	with pytest.raises(WeatherServiceException) as exc_info:
		asyncio.run(weather_service.get_geocode("Unknown City"))

	assert "Location not found" in exc_info.value.message


def test_get_weather_returns_current_weather(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(weather_service.httpx, "AsyncClient", _FakeAsyncClient)

	result = asyncio.run(weather_service.get_weather("London"))

	assert isinstance(result, CurrentWeather)
	assert result.temperature == pytest.approx(18.5)
	assert result.weathercode == 1