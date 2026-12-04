import inspect

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from trafficlab.analysis.demand import generate_demand
from trafficlab.engine.corridor import DIRECTIONS
from trafficlab.engine.simulation import run_micro
from trafficlab.analysis.strategies import STRATEGIES
from trafficlab.ui import plots
from trafficlab.ui.labels import DIRECTION_LABELS, METRIC_LABELS, STRATEGY_LABELS

ANIMATION_SECONDS = 180
DIAGRAM_SECONDS = 600


def numestrategie(nume):
    if nume in STRATEGY_LABELS:
        return STRATEGY_LABELS[nume]
    return nume


def numedirectie(directie):
    if directie in DIRECTION_LABELS:
        return DIRECTION_LABELS[directie]
    return directie


def numemetrica(metrica):
    return METRIC_LABELS[metrica]


def simulation_tab(scenario):
    strategii = list(STRATEGIES)
    aleasa = st.selectbox("Strategie de coordonare", strategii, format_func=numestrategie)

    if st.button("Rulează simularea", type="primary"):
        try:
            offsets = STRATEGIES[aleasa](scenario.corridor)
            plan = scenario.corridor.with_offsets(offsets)
            with st.spinner("Simulez traficul..."):
                rezultat = run_micro(plan, scenario.demand(), scenario.duration, keep_positions=True)
            st.session_state["trafficlab_simulation"] = (plan, rezultat)
        except Exception as eroare:
            # unele strategii inca nu sunt gata, sa nu crape toata pagina
            st.error(f"Strategia selectată nu poate fi rulată momentan: {eroare}")

    if "trafficlab_simulation" not in st.session_state:
        st.info("Alege o strategie și apasă pe „Rulează simularea”.")
        return

    plan, rezultat = st.session_state["trafficlab_simulation"]
    rezumat = _simulation_summary(rezultat, plan)
    coloane = st.columns(4)
    coloane[0].metric("Vehicule", rezumat["vehicles"])
    coloane[1].metric("Timp mediu de parcurs", f"{rezumat['travel_time']:.1f} s")
    coloane[2].metric("Întârziere medie", f"{rezumat['delay']:.1f} s")
    coloane[3].metric("Coadă maximă", f"{rezumat['max_queue']:.0f}")

    decalaje = []
    for offset in plan.offsets:
        decalaje.append(f"{offset:.1f} s")
    st.caption("Decalajele semafoarelor: " + ", ".join(decalaje))

    if rezultat.positions is None:
        st.info("Pozițiile vehiculelor nu au fost salvate pentru această simulare.")
    elif not rezultat.positions.empty:
        st.subheader("Animația traficului")
        st.caption("Pătratele reprezintă vehiculele; cercurile verzi și X-urile roșii sunt semafoarele.")
        ultimasecunda = int(rezultat.positions.time.max()) + 1
        secunde = ANIMATION_SECONDS
        if ultimasecunda < secunde:
            secunde = ultimasecunda
        fig = plots.animation(rezultat.positions, plan, seconds=secunde)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Diagrama spațiu-timp")
        st.caption("Fiecare punct arată poziția unui vehicul într-o secundă a simulării.")
        fig = plots.time_space_diagram(rezultat.positions, plan, until=DIAGRAM_SECONDS)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Cozi la intersecții")
    st.plotly_chart(plots.queue_chart(rezultat.queues), use_container_width=True)


def comparison_tab(scenario):
    st.write("Fiecare strategie va fi evaluată pe aceleași scenarii de trafic, generate cu seed-uri diferite.")
    rulari = st.slider("Rulări de verificare", 3, 30, 10)
    if st.button("Compară strategiile", type="primary"):
        try:
            compare_plans, summarize_runs = _comparison_functions()
            planuri = {}
            for nume, strategie in STRATEGIES.items():
                planuri[numestrategie(nume)] = scenario.corridor.with_offsets(strategie(scenario.corridor))
            with st.spinner("Compar simulările..."):
                tabelrulari = _call_compare(compare_plans, planuri, scenario, rulari)
                rezumat = summarize_runs(tabelrulari)
            st.session_state["trafficlab_comparison"] = (tabelrulari, rezumat)
        except (ImportError, AttributeError) as eroare:
            st.info(f"Modulul de comparație nu este disponibil încă ({eroare}).")
        except Exception as eroare:
            st.error(f"Nu am putut compara strategiile: {eroare}")

    if "trafficlab_comparison" not in st.session_state:
        st.info("Rulează comparația după integrarea modulului de analiză.")
        return

    rezumat = st.session_state["trafficlab_comparison"][1]
    # arat doar metricile care chiar exista in rezultat
    optiuni = []
    for metrica in METRIC_LABELS:
        if metrica in rezumat.columns:
            optiuni.append(metrica)
    if len(optiuni) == 0:
        st.warning("Rezultatul comparației nu conține metrici care pot fi afișate.")
        return

    implicit = 0
    if "delay" in optiuni:
        implicit = optiuni.index("delay")
    metrica = st.selectbox("Metrică de comparat", optiuni, index=implicit, format_func=numemetrica)
    st.plotly_chart(plots.comparison_chart(rezumat, metrica), use_container_width=True)
    st.dataframe(rezumat, hide_index=True, use_container_width=True)


def optimization_tab(scenario):
    st.write(
        "Căutarea va regla decalajele semafoarelor, apoi va compara planurile găsite "
        "pe trafic nou, nefolosit la optimizare."
    )
    rulari = st.slider("Rulări pentru verificarea planurilor", 3, 30, 10)
    if st.button("Optimizează decalajele", type="primary"):
        try:
            st.session_state["trafficlab_optimization"] = _run_optimization(scenario, rulari)
        except (ImportError, AttributeError) as eroare:
            st.info(f"Modulul de optimizare nu este disponibil încă ({eroare}).")
        except Exception as eroare:
            st.error(f"Optimizarea nu a putut fi rulată: {eroare}")

    if "trafficlab_optimization" not in st.session_state:
        st.info("Rezultatele optimizării vor apărea aici după integrarea modulului de analiză.")
        return

    planuri, istorice, verificare = st.session_state["trafficlab_optimization"]
    st.subheader("Convergența optimizării")
    st.plotly_chart(plots.convergence_chart(istorice), use_container_width=True)

    randuri = []
    for plan in planuri.values():
        randuri.append(plan.offsets)
    offsets = pd.DataFrame(randuri, index=list(planuri))
    numecoloane = []
    for nr in range(1, len(offsets.columns) + 1):
        numecoloane.append(f"Intersecția {nr}")
    offsets.columns = numecoloane
    st.subheader("Decalajele găsite (secunde)")
    st.dataframe(offsets.round(1), use_container_width=True)

    st.subheader("Verificare pe trafic nou")
    # de obicei vine (tabel rulari, rezumat), altfel il afisez direct
    if isinstance(verificare, tuple) and len(verificare) == 2:
        rezumat = verificare[1]
        if "delay" in rezumat:
            metrica = "delay"
        else:
            metrica = rezumat.columns[1]
        st.plotly_chart(plots.comparison_chart(rezumat, metrica), use_container_width=True)
        st.dataframe(rezumat, hide_index=True, use_container_width=True)
    else:
        st.dataframe(verificare, hide_index=True, use_container_width=True)


def demand_tab(scenario):
    st.subheader("Profilul zilnic al cererii")
    fig = plots.profile_chart(scenario.profiles, scenario.start_hour, scenario.duration)
    st.plotly_chart(fig, use_container_width=True)

    debite = {}
    for directie, profil in scenario.profiles.items():
        debite[directie] = float(profil.rate(scenario.start_hour))
    coloane = st.columns(len(debite))
    i = 0
    for directie, debit in debite.items():
        coloane[i].metric(f"Cerere {numedirectie(directie)}", f"{debit:.0f} vehicule/oră")
        i += 1

    st.subheader("Validarea generatorului de cerere")
    st.write(
        "Comparăm numărul mediu de sosiri produs de mai multe seed-uri cu valoarea "
        "așteptată pentru debitul din fereastra simulată."
    )
    rulari = st.slider("Eșantioane de cerere", 5, 50, 20)
    if st.button("Validează cererea"):
        st.session_state["trafficlab_demand_validation"] = _validate_demand(scenario, rulari)

    if "trafficlab_demand_validation" in st.session_state:
        tabel = st.session_state["trafficlab_demand_validation"]
        st.dataframe(tabel, hide_index=True, use_container_width=True)
        fig = px.bar(
            tabel,
            x="sens",
            y=["așteptat", "mediu generat"],
            barmode="group",
            labels={"value": "vehicule în fereastra simulată", "variable": "mărime"},
        )
        st.plotly_chart(fig, use_container_width=True)


def _simulation_summary(result, corridor):
    # daca modulul de metrici nu e gata inca, calculez eu ce imi trebuie
    try:
        from trafficlab.analysis.metrics import summarize
        brut = summarize(result, corridor)
    except (ImportError, AttributeError, TypeError):
        drumuri = result.trips
        brut = {"vehicles": len(drumuri), "travel_time": 0.0, "delay": 0.0, "max_queue": 0.0}
        if not drumuri.empty:
            timpmediu = drumuri.travel_time.mean()
            brut["travel_time"] = float(timpmediu)
            brut["delay"] = float(timpmediu - corridor.free_flow_time())
        if not result.queues.empty:
            brut["max_queue"] = float(result.queues.queue.max())

    # modulul de metrici poate folosi alte nume (cars, longest_queue)
    if "vehicles" in brut:
        vehicule = brut["vehicles"]
    elif "cars" in brut:
        vehicule = brut["cars"]
    else:
        vehicule = len(result.trips)

    timp = brut.get("travel_time", 0.0)
    if not timp:
        timp = 0.0

    intarziere = brut.get("delay", 0.0)
    if not intarziere:
        intarziere = 0.0

    if "max_queue" in brut:
        coada = brut["max_queue"]
    elif "longest_queue" in brut:
        coada = brut["longest_queue"]
    else:
        coada = 0.0
    if not coada:
        coada = 0.0

    return {
        "vehicles": int(vehicule),
        "travel_time": float(timp),
        "delay": float(intarziere),
        "max_queue": float(coada),
    }


def _comparison_functions():
    from trafficlab.analysis.experiments import compare_plans, summarize_runs
    return compare_plans, summarize_runs


def nimic(*args, **kwargs):
    return None


def _call_compare(compare_plans, plans, scenario, runs):
    # dau parametrii optionali doar daca functia ii accepta
    parametri = inspect.signature(compare_plans).parameters
    extra = {}
    if "model" in parametri:
        extra["model"] = "micro"
    if "progress" in parametri:
        extra["progress"] = nimic
    if "seed" in parametri:
        extra["seed"] = scenario.seed
    return compare_plans(plans, scenario.profiles, scenario.start_hour, scenario.duration, runs, **extra)


def _run_optimization(scenario, runs):
    from trafficlab.analysis.optimize import OPTIMIZERS, best_strategy, training_demands

    antrenare = training_demands(scenario.profiles, scenario.start_hour, scenario.duration)
    numestart = best_strategy(scenario.corridor, antrenare)
    start = scenario.corridor.with_offsets(STRATEGIES[numestart](scenario.corridor))
    planuri = {numestrategie(numestart): start}
    istorice = {}
    for nume, optimizator in OPTIMIZERS.items():
        rezultat = optimizator(start, antrenare)
        planuri[nume] = start.with_offsets(rezultat.offsets)
        istorice[nume] = rezultat.history

    # verificarea se face cu seed-ul scenariului, separat de cele de antrenare
    compare_plans, summarize_runs = _comparison_functions()
    rulari = _call_compare(compare_plans, planuri, scenario, runs)
    return planuri, istorice, (rulari, summarize_runs(rulari))


def _validate_demand(scenario, runs):
    asteptat = {}
    numarari = {}
    for directie, profil in scenario.profiles.items():
        # debitul e pe ora, duration e in secunde
        asteptat[directie] = float(profil.rate(scenario.start_hour)) * scenario.duration / 3600
        numarari[directie] = []

    for seed in range(scenario.seed, scenario.seed + runs):
        sosiri = generate_demand(scenario.profiles, scenario.start_hour, scenario.duration, seed)
        for directie in numarari:
            numarari[directie].append(len(sosiri[directie]))

    randuri = []
    for directie in numarari:
        randuri.append({
            "sens": numedirectie(directie),
            "debit estimat (vehicule/oră)": float(scenario.profiles[directie].rate(scenario.start_hour)),
            "așteptat": asteptat[directie],
            "mediu generat": float(np.mean(numarari[directie])),
            "eșantioane": runs,
        })
    return pd.DataFrame(randuri)