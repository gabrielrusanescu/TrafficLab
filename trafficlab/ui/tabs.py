"""The four pages displayed by the TrafficLab Streamlit application."""

import inspect

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from trafficlab.analysis.demand import generate_demand
from trafficlab.engine.corridor import DIRECTIONS
from trafficlab.engine.simulation import run_micro
from trafficlab.strategies import STRATEGIES
from trafficlab.ui import plots
from trafficlab.ui.labels import DIRECTION_LABELS, METRIC_LABELS, STRATEGY_LABELS

ANIMATION_SECONDS = 180
DIAGRAM_SECONDS = 600


def simulation_tab(scenario):
    """Run the microscopic simulation and show its metrics and figures."""
    strategy_names = list(STRATEGIES)
    selected = st.selectbox(
        "Strategie de coordonare",
        strategy_names,
        format_func=lambda name: STRATEGY_LABELS.get(name, name),
    )

    if st.button("Rulează simularea", type="primary"):
        try:
            offsets = STRATEGIES[selected](scenario.corridor)
            plan = scenario.corridor.with_offsets(offsets)
            with st.spinner("Simulez traficul..."):
                result = run_micro(
                    plan,
                    scenario.demand(),
                    scenario.duration,
                    keep_positions=True,
                )
            st.session_state["trafficlab_simulation"] = (plan, result)
        except Exception as error:  # an in-progress strategy may not yet support Corridor
            st.error(f"Strategia selectată nu poate fi rulată momentan: {error}")

    if "trafficlab_simulation" not in st.session_state:
        st.info("Alege o strategie și apasă pe „Rulează simularea”.")
        return

    plan, result = st.session_state["trafficlab_simulation"]
    summary = _simulation_summary(result, plan)
    columns = st.columns(4)
    columns[0].metric("Vehicule", summary["vehicles"])
    columns[1].metric("Timp mediu de parcurs", f"{summary['travel_time']:.1f} s")
    columns[2].metric("Întârziere medie", f"{summary['delay']:.1f} s")
    columns[3].metric("Coadă maximă", f"{summary['max_queue']:.0f}")
    st.caption("Decalajele semafoarelor: " + ", ".join(f"{offset:.1f} s" for offset in plan.offsets))

    if result.positions is None:
        st.info("Pozițiile vehiculelor nu au fost salvate pentru această simulare.")
    elif not result.positions.empty:
        st.subheader("Animația traficului")
        st.caption("Pătratele reprezintă vehiculele; cercurile verzi și X-urile roșii sunt semafoarele.")
        last_time = int(result.positions.time.max()) + 1
        st.plotly_chart(
            plots.animation(result.positions, plan, seconds=min(ANIMATION_SECONDS, last_time)),
            use_container_width=True,
        )

        st.subheader("Diagrama spațiu-timp")
        st.caption("Fiecare punct arată poziția unui vehicul într-o secundă a simulării.")
        st.plotly_chart(
            plots.time_space_diagram(result.positions, plan, until=DIAGRAM_SECONDS),
            use_container_width=True,
        )

    st.subheader("Cozi la intersecții")
    st.plotly_chart(plots.queue_chart(result.queues), use_container_width=True)


def comparison_tab(scenario):
    """Compare coordinated plans when the analysis layer is available."""
    st.write(
        "Fiecare strategie va fi evaluată pe aceleași scenarii de trafic, generate cu seed-uri diferite."
    )
    runs = st.slider("Rulări de verificare", 3, 30, 10)
    if st.button("Compară strategiile", type="primary"):
        try:
            compare_plans, summarize_runs = _comparison_functions()
            plans = {
                STRATEGY_LABELS.get(name, name): scenario.corridor.with_offsets(strategy(scenario.corridor))
                for name, strategy in STRATEGIES.items()
            }
            with st.spinner("Compar simulările..."):
                runs_table = _call_compare(compare_plans, plans, scenario, runs)
                summary = summarize_runs(runs_table)
            st.session_state["trafficlab_comparison"] = (runs_table, summary)
        except (ImportError, AttributeError) as error:
            st.info(f"Modulul de comparație nu este disponibil încă ({error}).")
        except Exception as error:
            st.error(f"Nu am putut compara strategiile: {error}")

    if "trafficlab_comparison" not in st.session_state:
        st.info("Rulează comparația după integrarea modulului de analiză.")
        return

    _, summary = st.session_state["trafficlab_comparison"]
    metric_options = [metric for metric in METRIC_LABELS if metric in summary.columns]
    if not metric_options:
        st.warning("Rezultatul comparației nu conține metrici care pot fi afișate.")
        return
    metric = st.selectbox(
        "Metrică de comparat",
        metric_options,
        index=metric_options.index("delay") if "delay" in metric_options else 0,
        format_func=METRIC_LABELS.get,
    )
    st.plotly_chart(plots.comparison_chart(summary, metric), use_container_width=True)
    st.dataframe(summary, hide_index=True, use_container_width=True)


def optimization_tab(scenario):
    """Optimize signal offsets and show the search history and validation."""
    st.write(
        "Căutarea va regla decalajele semafoarelor, apoi va compara planurile găsite "
        "pe trafic nou, nefolosit la optimizare."
    )
    runs = st.slider("Rulări pentru verificarea planurilor", 3, 30, 10)
    if st.button("Optimizează decalajele", type="primary"):
        try:
            result = _run_optimization(scenario, runs)
            st.session_state["trafficlab_optimization"] = result
        except (ImportError, AttributeError) as error:
            st.info(f"Modulul de optimizare nu este disponibil încă ({error}).")
        except Exception as error:
            st.error(f"Optimizarea nu a putut fi rulată: {error}")

    if "trafficlab_optimization" not in st.session_state:
        st.info("Rezultatele optimizării vor apărea aici după integrarea modulului de analiză.")
        return

    plans, histories, check = st.session_state["trafficlab_optimization"]
    st.subheader("Convergența optimizării")
    st.plotly_chart(plots.convergence_chart(histories), use_container_width=True)

    offsets = pd.DataFrame([plan.offsets for plan in plans.values()], index=list(plans))
    offsets.columns = [f"Intersecția {number}" for number in range(1, len(offsets.columns) + 1)]
    st.subheader("Decalajele găsite (secunde)")
    st.dataframe(offsets.round(1), use_container_width=True)

    st.subheader("Verificare pe trafic nou")
    if isinstance(check, tuple) and len(check) == 2:
        _, summary = check
        metric = "delay" if "delay" in summary else summary.columns[1]
        st.plotly_chart(plots.comparison_chart(summary, metric), use_container_width=True)
        st.dataframe(summary, hide_index=True, use_container_width=True)
    else:
        st.dataframe(check, hide_index=True, use_container_width=True)


def demand_tab(scenario):
    """Show the daily traffic profile and validate generated demand samples."""
    st.subheader("Profilul zilnic al cererii")
    st.plotly_chart(
        plots.profile_chart(scenario.profiles, scenario.start_hour, scenario.duration),
        use_container_width=True,
    )
    current_rates = {
        direction: float(profile.rate(scenario.start_hour))
        for direction, profile in scenario.profiles.items()
    }
    columns = st.columns(len(current_rates))
    for column, (direction, rate) in zip(columns, current_rates.items()):
        column.metric(f"Cerere {DIRECTION_LABELS.get(direction, direction)}", f"{rate:.0f} vehicule/oră")

    st.subheader("Validarea generatorului de cerere")
    st.write(
        "Comparăm numărul mediu de sosiri produs de mai multe seed-uri cu valoarea "
        "așteptată pentru debitul din fereastra simulată."
    )
    runs = st.slider("Eșantioane de cerere", 5, 50, 20)
    if st.button("Validează cererea"):
        table = _validate_demand(scenario, runs)
        st.session_state["trafficlab_demand_validation"] = table

    if "trafficlab_demand_validation" in st.session_state:
        table = st.session_state["trafficlab_demand_validation"]
        st.dataframe(table, hide_index=True, use_container_width=True)
        fig = px.bar(
            table,
            x="sens",
            y=["așteptat", "mediu generat"],
            barmode="group",
            labels={"value": "vehicule în fereastra simulată", "variable": "mărime"},
        )
        st.plotly_chart(fig, use_container_width=True)


def _simulation_summary(result, corridor):
    """Use analysis metrics if available, with a small UI fallback meanwhile."""
    try:
        from trafficlab.analysis.metrics import summarize

        raw = summarize(result, corridor)
    except (ImportError, AttributeError, TypeError):
        trips = result.trips
        raw = {
            "vehicles": len(trips),
            "travel_time": float(trips.travel_time.mean()) if not trips.empty else 0.0,
            "delay": (
                float(trips.travel_time.mean() - corridor.free_flow_time())
                if not trips.empty
                else 0.0
            ),
            "max_queue": float(result.queues.queue.max()) if not result.queues.empty else 0.0,
        }
    return {
        "vehicles": int(raw.get("vehicles", raw.get("cars", len(result.trips)))),
        "travel_time": float(raw.get("travel_time", 0.0) or 0.0),
        "delay": float(raw.get("delay", 0.0) or 0.0),
        "max_queue": float(raw.get("max_queue", raw.get("longest_queue", 0.0)) or 0.0),
    }


def _comparison_functions():
    from trafficlab.analysis.experiments import compare_plans, summarize_runs

    return compare_plans, summarize_runs


def _call_compare(compare_plans, plans, scenario, runs):
    """Call the comparison API, passing optional parameters only if supported."""
    parameters = inspect.signature(compare_plans).parameters
    kwargs = {}
    if "model" in parameters:
        kwargs["model"] = "micro"
    if "progress" in parameters:
        kwargs["progress"] = lambda *_args, **_kwargs: None
    if "seed" in parameters:
        kwargs["seed"] = scenario.seed
    return compare_plans(
        plans,
        scenario.profiles,
        scenario.start_hour,
        scenario.duration,
        runs,
        **kwargs,
    )


def _run_optimization(scenario, runs):
    """Use the optimization module's public API when it has been added."""
    from trafficlab.analysis.optimize import OPTIMIZERS, best_strategy, training_demands

    training = training_demands(scenario.profiles, scenario.start_hour, scenario.duration)
    start_name = best_strategy(scenario.corridor, training)
    start = scenario.corridor.with_offsets(STRATEGIES[start_name](scenario.corridor))
    plans = {STRATEGY_LABELS.get(start_name, start_name): start}
    histories = {}
    for name, optimizer in OPTIMIZERS.items():
        outcome = optimizer(start, training)
        plan = start.with_offsets(outcome.offsets)
        shown_name = name
        plans[shown_name] = plan
        histories[shown_name] = outcome.history

    # Verification uses fresh, reproducible traffic seeds, separate from training.
    compare_plans, summarize_runs = _comparison_functions()
    verification_scenario = scenario
    comparison_runs = _call_compare(compare_plans, plans, verification_scenario, runs)
    return plans, histories, (comparison_runs, summarize_runs(comparison_runs))


def _validate_demand(scenario, runs):
    """Compare sampled arrival counts with the profile's expected counts."""
    expected = {
        direction: float(profile.rate(scenario.start_hour)) * scenario.duration / 3600
        for direction, profile in scenario.profiles.items()
    }
    counts = {direction: [] for direction in scenario.profiles}
    for seed in range(scenario.seed, scenario.seed + runs):
        arrivals = generate_demand(
            scenario.profiles,
            scenario.start_hour,
            scenario.duration,
            seed,
        )
        for direction in counts:
            counts[direction].append(len(arrivals[direction]))
    return pd.DataFrame(
        [
            {
                "sens": DIRECTION_LABELS.get(direction, direction),
                "debit estimat (vehicule/oră)": float(scenario.profiles[direction].rate(scenario.start_hour)),
                "așteptat": expected[direction],
                "mediu generat": float(np.mean(counts[direction])),
                "eșantioane": runs,
            }
            for direction in counts
        ]
    )
