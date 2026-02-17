import Dispenser_Manager
import gas_station
from typing import Dict, List, Any
import ru_local as ru


def run_simulation(dispensers: Dict[int, Dict[str, Any]], arrival_events: List[Dict[str, Any]], 
                   prices: Dict[str, float], simulation_days: int = 1) -> Dict[str, Any]:
    """
    Main simulation function.
    
    Args:
        dispensers: Dictionary of dispensers
        arrival_events: List of arrival events
        prices: Dictionary of fuel prices
        simulation_days: Number of days for simulation
        
    Returns:
        dict: Gas station operation statistics with keys:
            - sales: Dict of fuel type -> liters sold
            - revenue: Total revenue
            - rejected: Number of rejected clients
            - total_waiting_time: Cumulative waiting time
            - served_clients: Number of served clients
            - dispenser_stats: Dict of dispenser_id -> statistics
    """
    stats = {
        "sales": {ru.FUEL_AI_80: 0, ru.FUEL_AI_92: 0, ru.FUEL_AI_95: 0, ru.FUEL_AI_98: 0},
        "revenue": 0,
        "rejected": 0,
        "total_waiting_time": 0,
        "served_clients": 0,
        "dispenser_stats": {}
    }

    for disp_id in dispensers.keys():
        stats["dispenser_stats"][disp_id] = {
            "idle_time": 0,
            "busy_time": 0,
            "served_count": 0,
            "rejected_count": 0
        }

    events = arrival_events.copy()

    current_time = 0
    end_time = 24 * 60 * simulation_days

    last_time_update = 0

    while events and current_time < end_time:
        events = gas_station.sort_events(events)

        event = events.pop(0)
        current_time = event["time"]

        time_diff = current_time - last_time_update
        for disp_id, dispenser in dispensers.items():
            if Dispenser_Manager.is_dispenser_busy(dispensers, disp_id):
                stats["dispenser_stats"][disp_id]["busy_time"] += time_diff
            else:
                stats["dispenser_stats"][disp_id]["idle_time"] += time_diff
        last_time_update = current_time

        if event["type"] == "arrival":
            client_id = event["client_id"]
            fuel_type = event["fuel"]
            liters = event["liters"]

            time_str = gas_station.format_time(current_time)

            dispenser_id, message = Dispenser_Manager.find_best_dispenser(dispensers, fuel_type)
            
            if dispenser_id is not None:
                car_data = {
                    "time": current_time,
                    "time_str": time_str,
                    "fuel": fuel_type,
                    "liters": liters,
                    "client_id": client_id
                }
                
                Dispenser_Manager.add_car_to_dispenser(dispensers, dispenser_id, car_data)

                print(ru.NEW_CLIENT_ARRIVAL.format(
                    time=time_str,
                    fuel=fuel_type,
                    liters=liters,
                    dispenser=dispenser_id
                ))

                if not Dispenser_Manager.is_dispenser_busy(dispensers, dispenser_id):
                    car = Dispenser_Manager.start_fueling(
                        dispensers, 
                        dispenser_id, 
                        current_time, 
                        gas_station.calculate_service_time(liters)
                    )
                    if car:
                        finish_time, service_time = gas_station.add_departure_event(
                            events, current_time, car, dispenser_id
                        )
                        stats["total_waiting_time"] += (current_time - car["time"])
                        stats["dispenser_stats"][dispenser_id]["served_count"] += 1
                
                stats["dispenser_stats"][dispenser_id]["rejected_count"] = 0
            else:
                print(ru.CLIENT_REJECTED.format(
                    time=time_str,
                    fuel=fuel_type,
                    liters=liters,
                    reason=message
                ))
                stats["rejected"] += 1

                for disp_id, dispenser in dispensers.items():
                    if fuel_type in dispenser["fuels"]:
                        stats["dispenser_stats"][disp_id]["rejected_count"] += 1

        elif event["type"] == "departure":
            dispenser_id = event["dispenser_id"]
            client = event["client"]
            service_time = event["service_time"]

            time_str = gas_station.format_time(current_time)

            completed_car = Dispenser_Manager.remove_car_from_dispenser(dispensers, dispenser_id)
            
            if completed_car:
                fuel_type = completed_car["fuel"]
                liters = completed_car["liters"]
                
                stats["sales"][fuel_type] += liters
                stats["revenue"] += liters * prices[fuel_type]
                stats["served_clients"] += 1

                print(ru.CLIENT_DEPARTURE.format(
                    time=time_str,
                    arrival_time=completed_car['time_str'],
                    fuel=fuel_type,
                    liters=liters
                ))

            dispenser = dispensers[dispenser_id]
            if dispenser["queue"]:
                next_car = dispenser["queue"][0]
                car = Dispenser_Manager.start_fueling(
                    dispensers, 
                    dispenser_id, 
                    current_time,
                    gas_station.calculate_service_time(next_car["liters"])
                )
                if car:
                    finish_time, service_time = gas_station.add_departure_event(
                        events, current_time, car, dispenser_id
                    )
                    stats["total_waiting_time"] += (current_time - car["time"])
                    stats["dispenser_stats"][dispenser_id]["served_count"] += 1

        print_state(dispensers, current_time)

    if current_time < end_time:
        time_diff = end_time - last_time_update
        for disp_id, dispenser in dispensers.items():
            if Dispenser_Manager.is_dispenser_busy(dispensers, disp_id):
                stats["dispenser_stats"][disp_id]["busy_time"] += time_diff
            else:
                stats["dispenser_stats"][disp_id]["idle_time"] += time_diff
    
    return stats


def print_state(dispensers: Dict[int, Dict[str, Any]], current_time: float) -> None:
    """
    Display current state of all dispensers.
    
    Args:
        dispensers: Dictionary of dispensers
        current_time: Current time in minutes
    """
    time_str = gas_station.format_time(current_time)
    print(ru.TIME_PREFIX.format(time=time_str))
    
    for disp_id in sorted(dispensers.keys()):
        dispenser = dispensers[disp_id]
        fuels_str = " ".join(dispenser["fuels"])

        queue_display = ""
        for car in dispenser["queue"]:
            car_time = gas_station.calculate_service_time(car["liters"])
            queue_display += f"*{car_time}"
        
        if dispenser["current_car"] is not None:
            current_car_time = gas_station.calculate_service_time(dispenser["current_car"]["liters"])
            queue_display = f"*{current_car_time}" + queue_display
        
        print(ru.DISPENSER_STATE.format(
            id=disp_id,
            max_queue=dispenser['max_queue'],
            fuels=fuels_str,
            queue=queue_display
        ))


def print_final_report(stats: Dict[str, Any], prices: Dict[str, float]) -> None:
    """
    Display final simulation report.
    
    Args:
        stats: Gas station operation statistics from run_simulation
        prices: Dictionary of fuel prices
    """
    print("\n" + "=" * 50)
    print(ru.HEADER_FINAL_REPORT)
    print("=" * 50)

    print("\n" + ru.HEADER_SALES_BY_FUEL)
    print("-" * 40)
    
    total_liters = 0
    for fuel, liters in stats["sales"].items():
        if liters > 0:
            revenue = liters * prices[fuel]
            print(ru.FUEL_SALES.format(fuel=fuel, liters=liters, revenue=revenue))
            total_liters += liters

    print("\n" + ru.HEADER_TOTAL_STATISTICS)
    print("-" * 40)
    print(ru.TOTAL_REVENUE.format(revenue=stats['revenue']))
    print(ru.TOTAL_LITERS.format(liters=total_liters))
    print(ru.TOTAL_SERVED.format(served=stats['served_clients']))
    print(ru.TOTAL_REJECTED.format(rejected=stats['rejected']))
    
    if stats['served_clients'] > 0:
        avg_wait_time = stats['total_waiting_time'] / stats['served_clients']
        print(ru.AVG_WAIT_TIME.format(time=avg_wait_time))

    print("\n" + ru.HEADER_DISPENSER_STATS)
    print("-" * 40)
    
    for disp_id, disp_stats in stats["dispenser_stats"].items():
        total_time = disp_stats["idle_time"] + disp_stats["busy_time"]
        if total_time > 0:
            utilization = (disp_stats["busy_time"] / total_time) * 100
        else:
            utilization = 0
        
        print(ru.DISPENSER_STATS.format(
            id=disp_id,
            served=disp_stats['served_count'],
            idle_time=disp_stats['idle_time'],
            utilization=utilization,
            busy_time=disp_stats['busy_time'],
            rejected=disp_stats['rejected_count']
        ))