import math
import random
from typing import Dict, List, Tuple, Any
import ru_local as ru


def read_clients(input_file: str) -> List[Dict[str, Any]]:
    """
    Read client arrival events from input file.
    
    Args:
        input_file: Path to input file with client data
        
    Returns:
        list: List of arrival events, each event is a dictionary with keys:
            - time: arrival time in minutes
            - type: "arrival"
            - fuel: fuel type
            - liters: fuel amount in liters
            - client_id: client identifier
            - time_str: formatted time string
    """
    events = []
    client_id = 1
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split()
                if len(parts) < 3:
                    continue
                time_str = parts[0]
                hours, minutes = map(int, time_str.split(':'))
                time_minutes = hours * 60 + minutes
                liters = int(parts[1])
                fuel = parts[2]
                event = {
                    "time": time_minutes,
                    "type": "arrival",
                    "fuel": fuel,
                    "liters": liters,
                    "client_id": client_id,
                    "time_str": time_str
                }
                events.append(event)
                client_id += 1
    except FileNotFoundError:
        print(ru.ERROR_FILE_NOT_FOUND.format(filename=input_file))
        return []
    return events


def calculate_service_time(liters: int) -> int:
    """
    Calculate fueling service time in minutes.
    
    Args:
        liters: Amount of fuel in liters
        
    Returns:
        int: Service time in minutes (base_time = ceil(liters/10) + random variation [-1,1])
    """
    base_time = math.ceil(liters / 10)
    random_change = random.randint(-1, 1)
    service_time = base_time + random_change
    if service_time < 1:
        service_time = 1
    return service_time


def add_departure_event(events: List[Dict[str, Any]], current_time: float, 
                        client: Dict[str, Any], dispenser_id: int) -> Tuple[float, int]:
    """
    Add departure event to events queue.
    
    Args:
        events: List of events to append to
        current_time: Current simulation time (minutes)
        client: Client data dictionary
        dispenser_id: Dispenser ID
        
    Returns:
        tuple: (finish_time, service_time)
            - finish_time: Expected departure time (minutes)
            - service_time: Service duration (minutes)
    """
    service_time = calculate_service_time(client["liters"])
    finish_time = current_time + service_time
    departure_event = {
        "time": finish_time,
        "type": "departure",
        "client": client,
        "dispenser_id": dispenser_id,
        "service_time": service_time
    }
    events.append(departure_event)
    return finish_time, service_time


def format_time(minutes: float) -> str:
    """
    Convert minutes since midnight to HH:MM format.
    
    Args:
        minutes: Time in minutes since midnight
        
    Returns:
        str: Formatted time string (HH:MM)
    """
    hours = int(minutes // 60)
    mins = int(minutes % 60)
    return f"{hours:02d}:{mins:02d}"


def sort_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Sort events by time (departures before arrivals when times equal).
    
    Args:
        events: List of events to sort
        
    Returns:
        list: Sorted events list
    """
    events.sort(key=lambda x: (x["time"], 0 if x["type"] == "departure" else 1))
    return events