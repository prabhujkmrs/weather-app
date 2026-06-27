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
        logger.info(
            f"Geocode resolved for '{location}': name={geocode.name!r} lat={geocode.latitude} lon={geocode.longitude}"
        )
        params: dict[str, object] = {
            "latitude": geocode.latitude,
            "longitude": geocode.longitude,
            "current": "temperature_2m,wind_speed_10m,wind_direction_10m,weather_code,is_day",
            "timezone": "auto",
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(settings.OPEN_METEO_BASE_URL, params=params)
            response.raise_for_status()
            data: dict = response.json()
            current = data["current"]
            logger.info(
                f"Open-Meteo API response for '{location}': {current}"
            )
            return CurrentWeather(
                temperature=current["temperature_2m"],
                windspeed=current["wind_speed_10m"],
                winddirection=current["wind_direction_10m"],
                weathercode=current["weather_code"],
                is_day=bool(current["is_day"]),
                time=current["time"],
            )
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