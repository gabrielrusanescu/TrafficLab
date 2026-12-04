https://github.com/gabrielrusanescu/TrafficLab

Simulator de trafic pe un coridor urban cu mai multe intersectii cu semafoare,
care compara strategii de coordonare/aprindere a semafoarelor (sunt mai multe moduri - cum se pune rosu/verde, durata dintre ele, ambuteiaje, etc.).

TrafficLab simulează un drum cu doua sensuri si 4-6 intersectii (se alege un numar din acest interval) cu semafoare.
Fiecare semafor are un ciclu fix (verde, apoi rosu), iar decalajul(offset-ul)
lui stabilește momentul in care incepe verdele. Practic, rolul aplicatiei este de a raspunde la intrebarea: cum trebuie decalate semafoarele astfel încât mașinile să aștepte cât mai puțin?

Aplicatia face:
1) genereaza cererea de trafic;
2) simuleaza traficul (microscopic - adica fiecare masina e urmarita individual);
3) compara diverse strategii de sincronizare a semafoarelor;
4) optimizeaza decalajele;

Limbaje si tehnologii folosite:
Python 3.12, NumPy, pandas, SciPy, SymPy, Streamlit, Plotly, pytest, Docker.

Rulare:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

sau cu Docker
```bash
docker build -t trafficlab .
docker run -p 8501:8501 trafficlab
```

Se verifica localhost:8501

Testele: python -m pytest



## Contributii individuale:
### Gabriel RUSĂNESCU
- motorul de simulare (engine): semaforul cu ciclu fix, modelul microscopic cu tracking-ul masinilor,
- bucla de simulare si tabelele de rezultate;
- generatorul de cerere cu profil zilnic (demand);
- teste si configurarea pytest;
- integrarea finala: legarea modulelor intre ele, corectarea importurilor si a erorilor gasite de teste, rescrierea strategiilor si a paginilor interfetei.

### Iustin-Cătălin DABU
- stratul de analiza (analysis): strategiile de coordonare, diferențe pe perechi;
- optimizatorii;
- teste.

### Traian-Florian-Alin MOLDOVEANU
- interfața Streamlit (trafficlab/ui și app.py): bara laterala, cele patru pagini si etichetele in limba romana;
- graficele Plotly: animatia traficului, diagrama spatiu-timp, cozile, comparatia strategiilor;
- testele pentru grafice si pentru aplicatie;
- Dockerfile.


# Dificultati intampinate si solutii
- Module scrise separat care nu se legau intre ele. Fiecare a lucrat pe partea lui, iar la final unele importuri cautau fisiere mutate (chair si alte nume) sau lipsa. Am stabilit aceleasi intrari si iesiri pentru functii si am reparat pe rand, pana au trecut toate testele.
- Rezultate influentate de noroc. Traficul e aleator, asa ca am testat toate strategiile pe acelasi trafic si am facut media pe mai multe rulari.
- Eroare la SciPy. Functia apelata la fiecare pas al optimizarii trebuia sa aiba un parametru numit exact intermediate_result (pentru assert-urile testelor). L-am redenumit.
