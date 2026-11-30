# TrafficLab

Simulator de trafic pe un coridor urban cu mai multe intersecții semaforizate,
care compară strategii de coordonare a semafoarelor.

## Rulare

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

Aplicația se deschide la http://localhost:8501.

Cu Docker:

```bash
docker build -t trafficlab .
docker run -p 8501:8501 trafficlab
```

## Teste

```bash
python -m pytest
```

## Interfață

Bara laterală definește scenariul (coridor, semafoare, cerere), iar aplicația
are patru pagini:

- Simulare: animație cu redare/pauză, diagrama spațiu-timp și cozile;
- Comparație strategii;
- Optimizare;
- Cerere și validare.

## Structură

```
app.py                  aplicația Streamlit
trafficlab/engine/      coridorul, semafoarele și simularea
trafficlab/analysis/    cererea de trafic
trafficlab/ui/          bara laterală, paginile, graficele și etichetele
tests/                  teste pytest
```
