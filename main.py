# Part of case-study #13
# Developers: Ponasenko.E, Limanova.E, Smorodina.A, Nazarenko.V
#

import simulation_and_statistics
import Dispenser_Manager
import gas_station
import copy
from typing import Dict, List, Any
import ru_local as ru



def analyze_performance(stats: Dict[str, Any], dispensers: Dict[int, Dict[str, Any]], 
                        total_minutes: int = 1440) -> Dict[str, Any]:
    """
    Analyze current configuration efficiency.
    
    Args:
        stats: Statistics from basic simulation
        dispensers: Dictionary of dispensers
        total_minutes: Total simulation time (day = 1440 minutes)
    
    Returns:
        dict: Analytical metrics with keys:
            - utilization: Dict of dispenser_id -> utilization percentage
            - lost_revenue: Estimated lost revenue from rejections
            - avg_wait_time: Average waiting time
            - bottlenecks: List of bottleneck dispensers
            - rejection_rate: Percentage of rejected clients
            - recommendations: List of recommendations
    """
    analysis = {
        "utilization": {},
        "lost_revenue": 0,
        "avg_wait_time": 0,
        "bottlenecks": [],
        "rejection_rate": 0,
        "recommendations": []
    }
    
    print(ru.HEADER_ANALYSIS)
    
    print("\n" + ru.SECTION_UTILIZATION)
    
    total_busy = 0
    for disp_id, disp_stats in stats["dispenser_stats"].items():
        busy = disp_stats["busy_time"]
        idle = disp_stats["idle_time"]
        total = busy + idle
        utilization = (busy / total * 100) if total > 0 else 0
        analysis["utilization"][disp_id] = utilization
        
        total_busy += busy
        
        if utilization > 80:
            status = ru.STATUS_OVERLOADED
        elif utilization > 30:
            status = ru.STATUS_NORMAL
        else:
            status = ru.STATUS_UNDERLOADED
        
        print(ru.UTILIZATION_FORMAT.format(id=disp_id, utilization=utilization, status=status))
        
        if utilization > 80 and stats["dispenser_stats"][disp_id]["rejected_count"] > 0:
            analysis["bottlenecks"].append({
                "dispenser_id": disp_id,
                "utilization": utilization,
                "rejections": stats["dispenser_stats"][disp_id]["rejected_count"],
                "fuels": dispensers[disp_id]["fuels"]
            })
    
    avg_utilization = total_busy / (len(dispensers) * total_minutes) * 100 if dispensers else 0
    print(ru.AVG_UTILIZATION.format(utilization=avg_utilization))
    
    print("\n" + ru.SECTION_LOST_REVENUE)
    
    lost_revenue = 0
    if stats["rejected"] > 0:
        avg_check = stats["revenue"] / stats["served_clients"] if stats["served_clients"] > 0 else 1500
        lost_revenue = stats["rejected"] * avg_check
        analysis["lost_revenue"] = lost_revenue
    
    print(ru.TOTAL_REJECTED.format(rejected=stats['rejected']))
    print(ru.LOST_REVENUE.format(revenue=lost_revenue))
    
    print("\n" + ru.SECTION_SERVICE_QUALITY)
    
    if stats["served_clients"] > 0:
        avg_wait = stats["total_waiting_time"] / stats["served_clients"]
        analysis["avg_wait_time"] = avg_wait
        print(ru.AVG_WAIT_TIME.format(time=avg_wait))
        
        if avg_wait > 10:
            print(ru.HIGH_WAIT_TIME)
    
    total_clients = stats["served_clients"] + stats["rejected"]
    if total_clients > 0:
        rejection_rate = (stats["rejected"] / total_clients) * 100
        analysis["rejection_rate"] = rejection_rate
        print(ru.REJECTION_RATE.format(rate=rejection_rate))
    
    
    if analysis["bottlenecks"]:
        for bottleneck in analysis["bottlenecks"]:
            fuels = " ".join(bottleneck["fuels"])
            print(ru.BOTTLENECK_INFO.format(
                id=bottleneck['dispenser_id'],
                fuels=fuels,
                utilization=bottleneck['utilization'],
                rejections=bottleneck['rejections']
            ))
        
        if len(analysis["bottlenecks"]) >= 1:
            print("\n" + ru.REC_ADD_DISPENSER)
            analysis["recommendations"].append("new_dispenser")
    
    if analysis["rejection_rate"] > 10:
        print(ru.REC_INCREASE_QUEUE)
        analysis["recommendations"].append("increase_queue")
    
    if avg_utilization < 50:
        print(ru.REC_EXPAND_ASSORTMENT)
        analysis["recommendations"].append("expand_assortment")
    
    return analysis


def simulate_new_dispenser(dispensers: Dict[int, Dict[str, Any]], arrival_events: List[Dict[str, Any]], 
                           prices: Dict[str, float], new_dispenser_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Scenario: Adding a new dispenser.
    
    Args:
        dispensers: Base dispensers configuration
        arrival_events: Client arrival events
        prices: Fuel prices
        new_dispenser_config: New dispenser configuration with keys:
            - max_queue: maximum queue length
            - fuels: list of supported fuel types
    
    Returns:
        dict: Statistics for the new scenario
    """
    print(ru.SCENARIO_NEW_DISPENSER)
    print(ru.NEW_DISPENSER_CONFIG.format(
        max_queue=new_dispenser_config['max_queue'],
        fuels=' '.join(new_dispenser_config['fuels'])
    ))
    
    new_dispensers = copy.deepcopy(dispensers)
    
    new_id = max(new_dispensers.keys()) + 1
    
    new_dispensers[new_id] = {
        "max_queue": new_dispenser_config["max_queue"],
        "fuels": new_dispenser_config["fuels"],
        "queue": [],
        "current_car": None,
        "finish_time": None
    }
    
    print(ru.DISPENSER_ADDED.format(id=new_id))
    
    new_stats = simulation_and_statistics.run_simulation(new_dispensers, arrival_events, prices, simulation_days=1)
    
    return new_stats


def simulate_assortment_change(dispensers: Dict[int, Dict[str, Any]], arrival_events: List[Dict[str, Any]], 
                               prices: Dict[str, float], dispenser_id: int, 
                               new_fuels: List[str]) -> Dict[str, Any]:
    """
    Scenario: Changing assortment on existing dispenser.
    
    Args:
        dispensers: Base dispensers configuration
        arrival_events: Client arrival events
        prices: Fuel prices
        dispenser_id: ID of dispenser to modify
        new_fuels: List of new fuel types to add
    
    Returns:
        dict: Statistics for the new scenario
    """
    print(ru.SCENARIO_ASSORTMENT.format(dispenser=dispenser_id))
    print(ru.ADDING_FUELS.format(fuels=' '.join(new_fuels)))
    
    new_dispensers = copy.deepcopy(dispensers)
    
    current_fuels = set(new_dispensers[dispenser_id]["fuels"])
    current_fuels.update(new_fuels)
    new_dispensers[dispenser_id]["fuels"] = list(current_fuels)
    
    print(ru.ASSORTMENT_CHANGED.format(
        id=dispenser_id,
        fuels=' '.join(new_dispensers[dispenser_id]['fuels'])
    ))
    
    new_stats = simulation_and_statistics.run_simulation(new_dispensers, arrival_events, prices, simulation_days=1)
    
    return new_stats


def simulate_queue_expansion(dispensers: Dict[int, Dict[str, Any]], arrival_events: List[Dict[str, Any]], 
                             prices: Dict[str, float], dispenser_id: int, 
                             new_max_queue: int) -> Dict[str, Any]:
    """
    Scenario: Increasing maximum queue length for a dispenser.
    
    Args:
        dispensers: Base dispensers configuration
        arrival_events: Client arrival events
        prices: Fuel prices
        dispenser_id: ID of dispenser to modify
        new_max_queue: New maximum queue length
    
    Returns:
        dict: Statistics for the new scenario
    """
    print(ru.SCENARIO_QUEUE.format(dispenser=dispenser_id))
    print(ru.QUEUE_EXPANDED.format(
        new=new_max_queue,
        old=dispensers[dispenser_id]['max_queue']
    ))

    new_dispensers = copy.deepcopy(dispensers)
    
    new_dispensers[dispenser_id]["max_queue"] = new_max_queue
    
    print(ru.QUEUE_INCREASED)
    
    new_stats = simulation_and_statistics.run_simulation(new_dispensers, arrival_events, prices, simulation_days=1)
    
    return new_stats


def compare_scenarios(base_stats: Dict[str, Any], scenario_stats: Dict[str, Any], 
                      scenario_name: str) -> Dict[str, float]:
    """
    Compare base scenario with alternative scenario.
    
    Args:
        base_stats: Statistics from base scenario
        scenario_stats: Statistics from alternative scenario
        scenario_name: Name of the scenario
    
    Returns:
        dict: Comparison metrics with keys:
            - revenue_change: Change in revenue
            - rejected_change: Change in number of rejections
            - served_change: Change in number of served clients
    """
    print("-"*40)
    print(f"\n{scenario_name}")

    
    comparison = {
        "revenue_change": scenario_stats["revenue"] - base_stats["revenue"],
        "rejected_change": scenario_stats["rejected"] - base_stats["rejected"],
        "served_change": scenario_stats["served_clients"] - base_stats["served_clients"]
    }
    
    revenue_change = comparison["revenue_change"]
    revenue_percent = (revenue_change / base_stats["revenue"] * 100) if base_stats["revenue"] > 0 else 0

    print(ru.REVENUE_CHANGE.format(
        old=base_stats['revenue'],
        new=scenario_stats['revenue'],
        change=revenue_change,
        percent=revenue_percent
    ))
    
    rejected_change = comparison["rejected_change"]
    print(ru.REJECTED_CHANGE.format(
        old=base_stats['rejected'],
        new=scenario_stats['rejected'],
        change=rejected_change
    ))
    
    served_change = comparison["served_change"]
    print(ru.SERVED_CHANGE.format(
        old=base_stats['served_clients'],
        new=scenario_stats['served_clients'],
        change=served_change
    ))
    
    if rejected_change < 0:
        saved_clients = -rejected_change
        avg_check = base_stats["revenue"] / base_stats["served_clients"] if base_stats["served_clients"] > 0 else 0
        saved_revenue = saved_clients * avg_check
        print(ru.ECONOMIC_EFFECT.format(saved=saved_clients, revenue=saved_revenue))
    
    if ru.KEYWORD_NEW_DISPENSER in scenario_name.lower() or ru.KEYWORD_COLUMN in scenario_name.lower():
        monthly_benefit = revenue_change * 30
        payback_months = 500000 / monthly_benefit if monthly_benefit > 0 else float('inf')
        
        verdict = ru.PROFITABLE if payback_months < 12 else ru.NOT_PROFITABLE
        
        print(ru.PROFITABILITY_EVAL.format(
            monthly=monthly_benefit,
            payback=payback_months,
            verdict=verdict
        ))
    
    return comparison


def run_all_scenarios(dispensers: Dict[int, Dict[str, Any]], arrival_events: List[Dict[str, Any]], 
                      prices: Dict[str, float]) -> Dict[str, Any]:
    """
    Run all scenarios and output final recommendations.
    
    Args:
        dispensers: Base dispensers configuration
        arrival_events: Client arrival events
        prices: Fuel prices
    
    Returns:
        dict: Results of all scenarios
    """
    print("\n" + "-" * 60)
    print(ru.HEADER_SCENARIOS)
    print("-" * 60)
    
    base_dispensers = copy.deepcopy(dispensers)
    
    original_print_state = simulation_and_statistics.print_state
    
    def silent_print_state(dispensers: Dict[int, Dict[str, Any]], current_time: float) -> None:
        pass
    
    scenarios_results = {}
    
    try:
        globals()['print_state'] = silent_print_state
        
        print(ru.PROGRESS_BASE_SCENARIO, end='', flush=True)
        base_stats = simulation_and_statistics.run_simulation(base_dispensers, arrival_events, prices, simulation_days=1)

        print(ru.PROGRESS_SCENARIO_11, end='', flush=True)
        new_dispenser1 = {"max_queue": 3, "fuels": [ru.FUEL_AI_92, ru.FUEL_AI_95, ru.FUEL_AI_98]}
        scenario1_stats = simulate_new_dispenser(dispensers, arrival_events, prices, new_dispenser1)

        print(ru.PROGRESS_SCENARIO_12, end='', flush=True)
        new_dispenser2 = {"max_queue": 4, "fuels": [ru.FUEL_AI_95, ru.FUEL_AI_98]}
        scenario2_stats = simulate_new_dispenser(dispensers, arrival_events, prices, new_dispenser2)

        print(ru.PROGRESS_SCENARIO_2, end='', flush=True)
        disp_id = 1 
        scenario3_stats = simulate_assortment_change(dispensers, arrival_events, prices, 
                                                    disp_id, [ru.FUEL_AI_92])

        print(ru.PROGRESS_SCENARIO_3, end='', flush=True)
        scenario4_stats = simulate_queue_expansion(dispensers, arrival_events, prices, 
                                                3, 6)
        
    finally:
        globals()['print_state'] = original_print_state

    print("\n" + "-" * 70)
    print(" " * 20 + ru.HEADER_PROFITABILITY)
    print("-" * 70)
    
    analysis = analyze_performance(base_stats, dispensers)
    
    print("\n" + "-" * 40)
    print(ru.HEADER_COMPARISON)
    
    comp1 = compare_scenarios(base_stats, scenario1_stats, ru.SCENARIO_UNIVERSAL)
    scenarios_results["new_dispenser_universal"] = comp1
    
    comp2 = compare_scenarios(base_stats, scenario2_stats, ru.SCENARIO_PREMIUM)
    scenarios_results["new_dispenser_premium"] = comp2
    
    comp3 = compare_scenarios(base_stats, scenario3_stats, ru.SCENARIO_ASSORTMENT_DETAIL)
    scenarios_results["expand_assortment"] = comp3
    
    comp4 = compare_scenarios(base_stats, scenario4_stats, ru.SCENARIO_QUEUE_DETAIL)
    scenarios_results["increase_queue"] = comp4
    
    print("\n" + "-" * 50)
    print(ru.HEADER_RECOMMENDATIONS)
    print("-" * 50)
    
    best_scenario = None
    best_revenue_gain = -float('inf')
    best_scenario_name = ""
    
    scenario_names = {
        "new_dispenser_universal": ru.SCENARIO_UNIVERSAL_NAME,
        "new_dispenser_premium": ru.SCENARIO_PREMIUM_NAME,
        "expand_assortment": ru.SCENARIO_ASSORTMENT_NAME,
        "increase_queue": ru.SCENARIO_QUEUE_NAME
    }
    
    for name, comp in scenarios_results.items():
        if comp["revenue_change"] > best_revenue_gain:
            best_revenue_gain = comp["revenue_change"]
            best_scenario = name
            best_scenario_name = scenario_names.get(name, name)
    
    if best_scenario:
        print(ru.BEST_SCENARIO.format(
            name=best_scenario_name,
            gain=best_revenue_gain,
            monthly=best_revenue_gain * 30,
            yearly=best_revenue_gain * 365
        ))
    
    print("\n" + ru.HEADER_PROFITABILITY_ASSESSMENT)
    
    if base_stats["rejected"] > 0:
        lost_per_day = analysis['lost_revenue']
        lost_per_month = lost_per_day * 30
        lost_per_year = lost_per_day * 365
        
        print(ru.CURRENT_LOSSES.format(
            rejected=base_stats['rejected'],
            daily=lost_per_day,
            monthly=lost_per_month,
            yearly=lost_per_year
        ))
        
        if best_revenue_gain > 0:
            efficiency = (best_revenue_gain / lost_per_day) * 100
            
            if efficiency > 80:
                level = ru.EFFICIENCY_HIGH
            elif efficiency > 50:
                level = ru.EFFICIENCY_MEDIUM
            else:
                level = ru.EFFICIENCY_LOW
            
            print(ru.EFFICIENCY.format(
                gain=best_revenue_gain,
                lost=lost_per_day,
                percent=efficiency,
                level=level
            ))
    
    print("\n" + "-" * 50)
    print(ru.HEADER_PAYBACK)
    print("-" * 50)
    
    costs = {
        "new_dispenser_universal": 1500000,
        "new_dispenser_premium": 1200000,
        "expand_assortment": 300000,
        "increase_queue": 50000
    }
    
    for name, comp in scenarios_results.items():
        if comp["revenue_change"] > 0:
            cost = costs.get(name, 100000)
            daily_profit = comp["revenue_change"]
            
            payback_days = cost / daily_profit if daily_profit > 0 else float('inf')
            payback_months = payback_days / 30
            
            if payback_months < 6:
                payback_text = ru.PAYBACK_FAST
            elif payback_months < 12:
                payback_text = ru.PAYBACK_MEDIUM
            else:
                payback_text = ru.PAYBACK_SLOW
            
            display_name = scenario_names.get(name, name.replace('_', ' ').title())
            
            print(ru.INVESTMENT_INFO.format(
                name=display_name,
                cost=cost,
                profit=daily_profit,
                days=payback_days,
                months=payback_months,
                payback=payback_text
            ))
    
    print("\n" + "-" * 70)
    print(" " * 20 + ru.HEADER_FINAL)
    print("-" * 70)
    
    if base_stats["rejected"] == 0:
        print(ru.PERFECT_OPERATION)
        print(ru.INVESTMENT_NOT_NEEDED)
    elif best_revenue_gain > lost_per_day * 0.5:
        print(ru.INVESTMENT_REQUIRED)
        print(ru.BEST_SOLUTION.format(name=best_scenario_name))
        print(ru.EXPECTED_EFFECT.format(gain=best_revenue_gain))
        print(ru.LOSS_REDUCTION.format(percent=efficiency))
    else:
        print(ru.INVESTMENT_NOT_REQUIRED)
        print(ru.COSTS_LESS)
        print(ru.LEAVE_CURRENT_CONFIG)
    
    return scenarios_results


def main() -> None:
    """
    Main function with analysis and scenarios.
    """
    print("=" * 60)
    print(ru.HEADER_MAIN)
    print("=" * 60)

    prices = {
        ru.FUEL_AI_80: ru.PRICE_AI_80,
        ru.FUEL_AI_92: ru.PRICE_AI_92,
        ru.FUEL_AI_95: ru.PRICE_AI_95,
        ru.FUEL_AI_98: ru.PRICE_AI_98
    }

    config_file = "dispensers.txt"
    dispensers = Dispenser_Manager.init_dispensers(config_file)
    
    if not dispensers:
        print(ru.ERROR_NO_DISPENSERS)
        return

    input_file = "input.txt"
    arrival_events = gas_station.read_clients(input_file)
    
    if not arrival_events:
        print(ru.ERROR_NO_CLIENTS)
        return
    
    print(f"\n{ru.CLIENTS_LOADED.format(count=len(arrival_events))}")
    print(ru.DISPENSERS_COUNT.format(count=len(dispensers)))

    print("\n" + "=" * 60)
    print(ru.HEADER_BASE_SCENARIO)
    print("=" * 60)
    
    base_stats = simulation_and_statistics.run_simulation(copy.deepcopy(dispensers), arrival_events, prices, simulation_days=1)
    simulation_and_statistics.print_final_report(base_stats, prices)
    
    run_all_scenarios(dispensers, arrival_events, prices)


if __name__ == "__main__":
    main()