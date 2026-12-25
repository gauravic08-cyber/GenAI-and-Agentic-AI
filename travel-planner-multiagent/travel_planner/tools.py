"""Tools used by the agents: web search (Tavily), flights & hotels (SerpAPI), ask_user (human-in-the-loop)."""
import json
import os
from typing import Optional

from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from pydantic import BaseModel, Field
from serpapi import GoogleSearch

# ---------------------------------------------------------------------------
# Web search (Tavily)
# ---------------------------------------------------------------------------
internet_search = TavilySearch(
    max_results=5,
    topic="general",
    include_images=True,
    include_image_descriptions=True,
    search_depth="advanced",
)


# ---------------------------------------------------------------------------
# Flight search (SerpAPI - Google Flights)
# ---------------------------------------------------------------------------
class FlightSearchInput(BaseModel):
    """Input schema for flight search."""

    departure_airport: str = Field(..., description="Departure airport code (e.g., 'JFK')")
    arrival_airport: str = Field(..., description="Arrival airport code (e.g., 'LAX')")
    outbound_date: str = Field(..., description="Departure date (YYYY-MM-DD)")
    return_date: Optional[str] = Field(None, description="Return date (YYYY-MM-DD)")
    adults: int = Field(1, description="Number of adults")
    children: int = Field(0, description="Number of children")
    stops: Optional[int] = Field(None, description="0=Any, 1=Nonstop, 2=1 stop or fewer")


@tool(args_schema=FlightSearchInput)
def search_flights(
    departure_airport: str,
    arrival_airport: str,
    outbound_date: str,
    return_date: Optional[str] = None,
    adults: int = 1,
    children: int = 0,
    stops: Optional[int] = None,
) -> str:
    """Search for flights between airports."""
    params = {
        "api_key": os.environ.get("SERPAPI_API_KEY"),
        "engine": "google_flights",
        "departure_id": departure_airport.upper(),
        "arrival_id": arrival_airport.upper(),
        "outbound_date": outbound_date,
        "adults": adults,
        "children": children,
        "currency": "USD",
        "type": 1 if return_date else 2,  # 1 = round trip, 2 = one way
    }
    if return_date:
        params["return_date"] = return_date
    if stops is not None:
        params["stops"] = stops

    try:
        results = GoogleSearch(params).get_dict()
        if "error" in results:  # surface API errors (bad key, quota) instead of "No flights found"
            return json.dumps({"error": results["error"]})

        flights = results.get("best_flights", []) + results.get("other_flights", [])
        if not flights:
            return json.dumps({"message": "No flights found"})

        output = []
        for f in flights[:10]:
            output.append({
                "price": f.get("price"),
                "duration_mins": f.get("total_duration"),
                "airline_logo": f.get("airline_logo"),
                "legs": [{
                    "airline": leg.get("airline"),
                    "flight_number": leg.get("flight_number"),
                    "departure": f"{leg.get('departure_airport', {}).get('id')} {leg.get('departure_airport', {}).get('time')}",
                    "arrival": f"{leg.get('arrival_airport', {}).get('id')} {leg.get('arrival_airport', {}).get('time')}",
                    "airline_logo": leg.get("airline_logo"),
                } for leg in f.get("flights", [])],
            })
        return json.dumps(output, indent=2)

    except Exception as e:
        return json.dumps({"error": str(e)})


# ---------------------------------------------------------------------------
# Hotel search (SerpAPI - Google Hotels)
# ---------------------------------------------------------------------------
class HotelSearchInput(BaseModel):
    """Input schema for hotel search."""

    location: str = Field(..., description="Location (e.g., 'New York', 'Paris')")
    check_in_date: str = Field(..., description="Check-in date (YYYY-MM-DD)")
    check_out_date: str = Field(..., description="Check-out date (YYYY-MM-DD)")
    adults: int = Field(1, description="Number of adults")
    children: int = Field(0, description="Number of children")
    rooms: int = Field(1, description="Number of rooms")
    hotel_class: Optional[str] = Field(None, description="Star rating (e.g., '3,4,5')")
    max_price: Optional[int] = Field(None, description="Maximum price per night in USD. Use this for the traveler's budget.")
    sort_by: int = Field(8, description=(
        "8=Rating (default - use this for budgets too, together with max_price), 13=Reviews, "
        "3=Lowest price (ONLY if the traveler explicitly asks for the cheapest option - it surfaces hostel dorm beds)"
    ))


@tool(args_schema=HotelSearchInput)
def search_hotels(
    location: str,
    check_in_date: str,
    check_out_date: str,
    adults: int = 1,
    children: int = 0,
    rooms: int = 1,
    hotel_class: Optional[str] = None,
    max_price: Optional[int] = None,
    sort_by: int = 8,
) -> str:
    """Search for hotels in a location."""
    params = {
        "api_key": os.environ.get("SERPAPI_API_KEY"),
        "engine": "google_hotels",
        "q": location,
        "check_in_date": check_in_date,
        "check_out_date": check_out_date,
        "adults": adults,
        "children": children,
        "rooms": rooms,
        "sort_by": sort_by,
        "currency": "USD",
        "hl": "en",
        "gl": "us",
    }
    if hotel_class:
        params["hotel_class"] = hotel_class
    if max_price:
        params["max_price"] = max_price

    try:
        results = GoogleSearch(params).get_dict()
        if "error" in results:  # surface API errors (bad key, quota) instead of "No hotels found"
            return json.dumps({"error": results["error"]})

        properties = results.get("properties", [])
        if not properties:
            return json.dumps({"message": "No hotels found"})

        output = []
        for h in properties[:5]:
            output.append({
                "name": h.get("name"),
                "price": h.get("rate_per_night", {}).get("lowest"),
                "rating": h.get("overall_rating"),
                "reviews": h.get("reviews"),
                "stars": h.get("hotel_class"),
                "thumbnail": h.get("images", [{}])[0].get("thumbnail") if h.get("images") else None,
            })
        return json.dumps(output, indent=2)

    except Exception as e:
        return json.dumps({"error": str(e)})


search_tools = [search_flights, search_hotels]


# ---------------------------------------------------------------------------
# Human-in-the-loop tool
# ---------------------------------------------------------------------------
@tool
def ask_user(question: str) -> str:
    """Ask the traveler a clarification question when REQUIRED details are missing or
    ambiguous (e.g. which airport, travel dates, number of guests). Returns their answer."""
    # Never executed directly: search_tool_node intercepts this call and pauses the graph with interrupt()
    return "ask_user is handled by the graph"
