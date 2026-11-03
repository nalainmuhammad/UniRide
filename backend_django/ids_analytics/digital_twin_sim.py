"""Reproducible SimPy queue simulation with passenger conservation."""
import random
from collections import deque
import simpy


class DigitalTwinSimulator:
    def run_scenario(self, num_buses=12, passenger_arrival_rate_per_hour=450, traffic_congestion_factor=1.0, rain_disruption=False, simulated_duration_minutes=180):
        rng = random.Random(42)
        env = simpy.Environment()
        queues = [deque() for _ in range(6)]
        metrics = {"arrived": 0, "boarded": 0, "wait": 0.0, "hops": 0, "full": 0}
        traffic = traffic_congestion_factor * (1.35 if rain_disruption else 1)
        def arrivals():
            if passenger_arrival_rate_per_hour <= 0:
                return
            while True:
                yield env.timeout(rng.expovariate(passenger_arrival_rate_per_hour / 60))
                queues[rng.randrange(6)].append(env.now)
                metrics["arrived"] += 1
        def bus(index):
            yield env.timeout(index * 48 * traffic / max(1, num_buses))
            while True:
                occupied = 0
                for stop in range(6):
                    yield env.timeout(8 * traffic)
                    metrics["hops"] += 1
                    boarded = 0
                    while queues[stop] and occupied < 50:
                        metrics["wait"] += env.now - queues[stop].popleft()
                        metrics["boarded"] += 1
                        occupied += 1
                        boarded += 1
                    metrics["full"] += int(occupied == 50)
                    yield env.timeout(.08 * boarded)
        env.process(arrivals())
        for index in range(num_buses):
            env.process(bus(index))
        env.run(until=simulated_duration_minutes)
        waiting = sum(len(queue) for queue in queues)
        assert metrics["arrived"] == metrics["boarded"] + waiting
        average = metrics["wait"] / metrics["boarded"] if metrics["boarded"] else 0
        distance = metrics["hops"] * 4.2
        return {"digital_twin_status": "COMPLETED", "source": "SIMULATION", "seed": 42,
            "assumptions": "Six stops, 50 seats, 4.2 km per segment, exponential passenger arrivals, unloading at the end of each loop. Fuel price is a scenario assumption.",
            "parameters": {"num_buses": num_buses, "arrival_rate": passenger_arrival_rate_per_hour, "traffic_factor": traffic_congestion_factor, "rain": rain_disruption},
            "kpis": {"total_passengers_arrived": metrics["arrived"], "total_passengers_served": metrics["boarded"],
                "unserved_stranded_passengers": waiting, "average_passenger_wait_minutes": round(average, 2),
                "service_level_percent": round(100 * metrics["boarded"] / max(1, metrics["arrived"]), 1),
                "overcrowding_probability": round(metrics["full"] / max(1, metrics["hops"]), 3),
                "fleet_total_distance_km": round(distance, 1), "estimated_fuel_burn_liters": round(distance * .28, 1),
                "estimated_fuel_expenditure_pkr": round(distance * .28 * 285)},
            "scenario_recommendation": "Compare a scenario with more buses or less traffic." if waiting > 50 else "This scenario served most arrivals; inspect the wait time too."}


digital_twin = DigitalTwinSimulator()

