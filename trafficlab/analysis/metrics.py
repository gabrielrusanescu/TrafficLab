def summarize(result, corridor):
    "Get the road trip summary statistics."
    trips = result.trips
    travel_time = trips.travel_time.mean()
    return {
        "vehicles": len(trips),
        "travel_time": travel_time,
        "delay": travel_time - corridor.free_flow_time(),
        "stops": trips.stops.mean(),
        "mean_queue": result.queues.queue.mean(),
        "max_queue": result.queues.queue.max(),
    }

def summary_by_direction(result, corridor):
    table = result.trips.groupby("direction").agg(
        vehicles = ("vehicle", "count"),
        travel_time = ("travel_time", "mean"),
        stops = ("stops", "mean"),
    )
    table["delay"] = table.travel_time - corridor.free_flow_time()
    return table.reset_index()

def queues_by_intersection(result):
    grouped = result.queues.groupby(["intersection", "direction"]).queue
    return grouped.agg(mean_queue="mean", max_queue="max").reset_index()

def travel_time_by_minute(result):
    trips = result.trips
    minute = (trips.entered_at // 60).astype(int)
    table = trips.groupby([minute, "direction"]).travel_time.mean()
    return table.rename_axis(["minute", "direction"]).reset_index()

def percentile_travel_time(result, q=95):
    "Road time which (100-q)% of the cars exceed."
    return float(result.trips.travel_time.quantile(q / 100))


def stops_distribution(result):
    "How many cars had x stops (x = 1, 2, ...)."
    counts = result.trips.stops.value_counts().sort_index()
    return counts.rename_axis("stops").reset_index(name="vehicles")


def throughput_per_minute(result):
    "How many cars left corridor every minute"
    minute = (result.trips.exited_at // 60).astype(int)
    table = result.trips.groupby([minute, "direction"]).size()
    return table.rename_axis(["minute", "direction"]).reset_index(name="vehicles")