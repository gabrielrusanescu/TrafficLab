from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

caleapp = Path(__file__).resolve().parents[1] / "app.py"


def gasestewidget(lista, eticheta):
    for w in lista:
        if w.label == eticheta:
            return w
    return None


@pytest.fixture
def aplicatie():
    app = AppTest.from_file(str(caleapp), default_timeout=120)
    app.run()
    # pun durata mica ca sa nu dureze testele o vesnicie
    slider = gasestewidget(app.slider, "Durata simulată (minute)")
    slider.set_value(5)
    app.run()
    return app


def test_pornestecupatrupagini(aplicatie):
    assert not aplicatie.exception
    pagini = []
    for tab in aplicatie.tabs:
        pagini.append(tab.label)
    assert pagini == ["Simulare", "Comparație strategii", "Optimizare", "Cerere și validare"]


def test_sidebaraslidere(aplicatie):
    etichete = []
    for s in aplicatie.sidebar.slider:
        etichete.append(s.label)
    assert "Număr de intersecții" in etichete
    assert "Durata ciclului (s)" in etichete
    assert "Nivelul cererii (1 = normal)" in etichete


def test_simularearuleazasiaratametrici(aplicatie):
    buton = gasestewidget(aplicatie.button, "Rulează simularea")
    buton.click()
    aplicatie.run()
    assert not aplicatie.exception

    etichete = []
    for m in aplicatie.metric:
        etichete.append(m.label)
    # textul e exact ca in app.py,
    for nume in ["Vehicule", "Timp mediu de parcurs", "Întârziere medie", "Coadă maximă"]:
        assert nume in etichete


def test_comparatiesioptimizarefaraanaliza(aplicatie):
    gasit = False
    for mesaj in aplicatie.info:
        if "modulului de analiză" in mesaj.value:
            gasit = True
    assert gasit