from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

class GeocodeResult(BaseModel):
    latitude: float
    longitude: float
    name: str

class CurrentWeather(BaseModel):
    temperature: float
    windspeed: float
    winddirection: int
    weathercode: int
    is_day: bool
    time: str