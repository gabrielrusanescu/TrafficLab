from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def widget(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


@pytest.fixture
def app():
    instance = AppTest.from_file(str(APP), default_timeout=120).run()
    widget(instance.slider, "Durata simulată (minute)").set_value(5)
    return instance.run()


def test_app_starts_with_four_pages(app):
    assert not app.exception
    assert [tab.label for tab in app.tabs] == [
        "Simulare",
        "Comparație strategii",
        "Optimizare",
        "Cerere și validare",
    ]


def test_sidebar_exposes_scenario_controls(app):
    labels = {item.label for item in app.sidebar.slider}
    assert "Număr de intersecții" in labels
    assert "Durata ciclului (s)" in labels
    assert "Nivelul cererii (1 = normal)" in labels


def test_simulation_page_runs_and_shows_metrics(app):
    widget(app.button, "Rulează simularea").click().run()

    assert not app.exception
    assert {metric.label for metric in app.metric} >= {
        "Vehicule",
        "Timp mediu de parcurs",
        "Întârziere medie",
        "Coadă maximă",
    }


def test_comparison_and_optimization_pages_explain_missing_analysis(app):
    assert any("modulului de analiză" in item.value for item in app.info)
