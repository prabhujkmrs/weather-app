import httpx
from app.config import get_settings
from app.domain.chat import CurrentWeather, GeocodeResult
from app.infra.logging import get_logger
from app.infra.exceptions import WeatherServiceException

logger = get_logger(__name__)

settings = get_settings()

async def get_weather(location: str) -> CurrentWeather:
    try:
        geocode: GeocodeResult = await get_geocode(location)
        params: dict[str, object] = {
            "latitude": geocode.latitude,
            "longitude": geocode.longitude,
            "current_weather": True,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "hourly": "temperature_2m,precipitation"
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(settings.OPEN_METEO_BASE_URL, params=params)
            response.raise_for_status()
            data: dict = response.json()
            return CurrentWeather(**data["current_weather"])
    except WeatherServiceException:
        raise
    except Exception as e:
        logger.exception(f"Trouble connecting to weather API: {e}")
        raise WeatherServiceException(
            message="Call to weather API failed",
            details=str(e)
        )

async def get_geocode(location: str) -> GeocodeResult:
    try:
        params: dict[str, str] = {"name": location}
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(settings.OPEN_METEO_GEOCODE_BASE_URL, params=params)
            response.raise_for_status()
            data: dict = response.json()
            results = data.get("results")
            if results:
                return GeocodeResult(**results[0])
            raise WeatherServiceException(
                message="Location not found in geocoding service.",
                details=f"location={location}",
            )
    except WeatherServiceException:
        raise
    except Exception as e:
        logger.exception(f"Trouble connecting to geocode API: {e}")
        raise WeatherServiceException(
            message="Call to geocode API failed",
            details=str(e)
        )