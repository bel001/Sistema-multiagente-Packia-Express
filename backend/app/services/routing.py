import math
import httpx
from sqlalchemy.orm import Session
from ..config import settings
from ..models import CityCoordinate


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    radius = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius * c


def estimate_hours(distance_km: float, priority: str) -> str:
    avg_speed = 60 if priority.lower() == "urgente" else 48
    hours = max(distance_km / avg_speed, 1)
    if priority.lower() == "urgente":
        hours *= 0.85
    if hours < 24:
        return f"{round(hours, 1)} horas"
    return f"{round(hours / 24, 1)} días"


def get_city(db: Session, city: str) -> CityCoordinate | None:
    return db.query(CityCoordinate).filter(CityCoordinate.city.ilike(city.strip())).first()


async def calculate_route(db: Session, origin_city: str, destination_city: str, priority: str = "normal") -> dict:
    origin = get_city(db, origin_city)
    destination = get_city(db, destination_city)
    if not origin or not destination:
        raise ValueError("Ciudad de origen o destino no registrada")

    url = (
        f"{settings.osrm_base_url}/route/v1/driving/"
        f"{origin.longitude},{origin.latitude};{destination.longitude},{destination.latitude}"
        f"?overview=false"
    )
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            if data.get("code") == "Ok" and data.get("routes"):
                route = data["routes"][0]
                distance = round(route["distance"] / 1000, 2)
                duration_hours = round(route["duration"] / 3600, 1)
                if priority.lower() == "urgente":
                    duration_hours = round(duration_hours * 0.85, 1)
                return {"distance_km": distance, "estimated_time": f"{duration_hours} horas", "source": "OSRM"}
    except Exception:
        pass

    distance = round(haversine_km(origin.latitude, origin.longitude, destination.latitude, destination.longitude) * 1.28, 2)
    return {"distance_km": distance, "estimated_time": estimate_hours(distance, priority), "source": "HAVERSINE_FALLBACK"}
