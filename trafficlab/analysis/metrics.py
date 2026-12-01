def summarize(result, corridor):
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