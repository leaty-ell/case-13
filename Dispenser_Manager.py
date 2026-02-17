import ru_local as ru 
from typing import Dict, Optional, Tuple, Any
def init_dispensers(config_file: str) -> Dict[int, Dict[str, Any]]:
    """
    Read dispenser configuration from file.
    
    Args:
        config_file: Path to configuration file
        
    Returns:
        dict: Dispensers dictionary with structure:
            {
                dispenser_id: {
                    "max_queue": int,
                    "fuels": List[str],
                    "queue": List[dict],
                    "current_car": Optional[dict],
                    "finish_time": Optional[float]
                }
            }
            Returns empty dict on error.
    """
    dispensers = {}
    valid_fuels = [ru.FUEL_AI_80, ru.FUEL_AI_92, ru.FUEL_AI_95, ru.FUEL_AI_98]
    
    try:
        with open(config_file, 'r', encoding='utf-8') as file:
            for line in file:
                line = line.strip()
                if not line: 
                    continue
                
                parts = line.split()
                if len(parts) < 3:
                    continue 
                
                dispenser_id = int(parts[0])
                max_queue = int(parts[1])
                fuel_types = parts[2:]
                
                valid_fuels_list = []
                for fuel in fuel_types:
                    if fuel in valid_fuels:
                        valid_fuels_list.append(fuel)
                
                dispensers[dispenser_id] = {
                    "max_queue": max_queue,
                    "fuels": valid_fuels_list,
                    "queue": [],
                    "current_car": None, 
                    "finish_time": None  
                }
        
        print(ru.DISPENSERS_INITIALIZED.format(count=len(dispensers), filename=config_file))
        return dispensers
    
    except FileNotFoundError:
        print(ru.ERROR_FILE_NOT_FOUND.format(filename=config_file))
        return {}
    except Exception as e:
        print(ru.ERROR_READING_FILE.format(error=e))
        return {}


def find_best_dispenser(dispensers: Dict[int, Dict[str, Any]], fuel_type: str) -> Tuple[Optional[int], str]:
    """
    Find best dispenser for given fuel type based on queue length.
    
    Args:
        dispensers: Dictionary of all dispensers
        fuel_type: Requested fuel type
        
    Returns:
        tuple: (dispenser_id or None, message)
            - dispenser_id: ID of best available dispenser, None if not available
            - message: Status message ("OK" or reason for rejection)
    """
    suitable_dispensers = []
    

    for disp_id, dispenser in dispensers.items():
        if fuel_type in dispenser["fuels"]:
            total_cars = len(dispenser["queue"])
            if dispenser["current_car"] is not None:
                total_cars += 1
            
            suitable_dispensers.append((disp_id, total_cars))
    
    if not suitable_dispensers:
        return None, ru.NO_SUITABLE_DISPENSER
    
    suitable_dispensers.sort(key=lambda x: x[1]) 
    best_id = suitable_dispensers[0][0]
    best_dispenser = dispensers[best_id]
    
    total_at_dispenser = len(best_dispenser["queue"])
    if best_dispenser["current_car"] is not None:
        total_at_dispenser += 1
    
    if total_at_dispenser >= best_dispenser["max_queue"]:
        return None, ru.QUEUE_FULL
    
    return best_id, "OK"


def add_car_to_dispenser(dispensers: Dict[int, Dict[str, Any]], dispenser_id: int, car_data: Dict[str, Any]) -> bool:
    """
    Add car to dispenser queue.
    
    Args:
        dispensers: Dictionary of all dispensers
        dispenser_id: Target dispenser ID
        car_data: Car information dictionary with keys:
            - time: arrival time in minutes
            - time_str: formatted time string
            - fuel: fuel type
            - liters: fuel amount
            - client_id: client identifier
        
    Returns:
        bool: True if car was added successfully, False if dispenser not found
    """
    if dispenser_id not in dispensers:
        return False
    
    dispensers[dispenser_id]["queue"].append(car_data)
    return True


def remove_car_from_dispenser(dispensers: Dict[int, Dict[str, Any]], dispenser_id: int) -> Optional[Dict[str, Any]]:
    """
    Remove car after fueling completion.
    
    Args:
        dispensers: Dictionary of all dispensers
        dispenser_id: Dispenser ID
        
    Returns:
        dict or None: Completed car data if dispenser exists and had a car,
                     None otherwise
    """
    if dispenser_id not in dispensers:
        return None
    
    car = dispensers[dispenser_id]["current_car"]
    
    dispensers[dispenser_id]["current_car"] = None
    dispensers[dispenser_id]["finish_time"] = None
    
    return car


def is_dispenser_busy(dispensers: Dict[int, Dict[str, Any]], dispenser_id: int) -> bool:
    """
    Check if dispenser is currently busy with a car.
    
    Args:
        dispensers: Dictionary of all dispensers
        dispenser_id: Dispenser ID
        
    Returns:
        bool: True if dispenser is busy, False if free or dispenser not found
    """
    if dispenser_id not in dispensers:
        return False
    
    return dispensers[dispenser_id]["current_car"] is not None


def get_dispenser_status(dispensers: Dict[int, Dict[str, Any]], dispenser_id: int) -> Optional[Dict[str, Any]]:
    """
    Get dispenser status information.
    
    Args:
        dispensers: Dictionary of all dispensers
        dispenser_id: Dispenser ID
        
    Returns:
        dict or None: Status dictionary with keys:
            - queue_size: number of cars in queue
            - is_busy: whether dispenser is currently fueling
            - current_car: current car data or None
            - finish_time: expected finish time or None
            - max_queue: maximum queue length
            - fuels: list of supported fuel types
            Returns None if dispenser not found
    """
    if dispenser_id not in dispensers:
        return None
    
    dispenser = dispensers[dispenser_id]
    return {
        "queue_size": len(dispenser["queue"]),
        "is_busy": dispenser["current_car"] is not None,
        "current_car": dispenser["current_car"],
        "finish_time": dispenser["finish_time"],
        "max_queue": dispenser["max_queue"],
        "fuels": dispenser["fuels"]
    }


def start_fueling(dispensers: Dict[int, Dict[str, Any]], dispenser_id: int, 
                  current_time: float, fueling_duration: float) -> Optional[Dict[str, Any]]:
    """
    Start fueling next car in queue.
    
    Args:
        dispensers: Dictionary of all dispensers
        dispenser_id: Dispenser ID
        current_time: Current simulation time (minutes)
        fueling_duration: Time needed for fueling (minutes)
        
    Returns:
        dict or None: Started car data if successful, None if dispenser not found
                     or queue is empty
    """
    if dispenser_id not in dispensers:
        return None
    
    dispenser = dispensers[dispenser_id]
    
    if not dispenser["queue"]:
        return None
    
    car = dispenser["queue"].pop(0)
    dispenser["current_car"] = car
    
    dispenser["finish_time"] = current_time + fueling_duration
    
    return car


def print_dispensers_summary(dispensers: Dict[int, Dict[str, Any]]) -> None:
    """Print summary information for all dispensers."""
    print("\n" + "=" * 60)
    print(ru.HEADER_DISPENSER_SUMMARY)
    print("=" * 60)
    
    for disp_id in sorted(dispensers.keys()):
        dispenser = dispensers[disp_id]
        
        status = ru.DISPENSER_BUSY if dispenser["current_car"] else ru.DISPENSER_FREE
        
        queue_display = "*" * len(dispenser["queue"]) if dispenser["queue"] else ru.QUEUE_EMPTY
        
        fuels_str = " ".join(dispenser["fuels"])
        
        print(ru.DISPENSER_INFO.format(
            id=disp_id, 
            status=status, 
            queue=queue_display,
            max_queue=dispenser['max_queue'],
            fuels=fuels_str
        ))