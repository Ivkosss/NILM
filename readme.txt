# NILM Sistem za Detekciju Vampirske Energije
**Predmet:** Napredni infrastrukturni sistemi
**Autor:** Ivan Dolenac

## 📝 Opis projekta
Ovaj projekat predstavlja AI sistem za detekciju "vampirske energije" (potrošnje u standby režimu) koristeći koncept **Non-Intrusive Load Monitoring (NILM)**. Sistem analizira vremenske serije ukupne potrošnje objekta prikupljene sa pametnih brojila i identifikuje stabilne nivoe potrošnje koji ukazuju na prisustvo neaktivnih uređaja.

## 🚀 Ključne Karakteristike
- **Automatizovana Detekcija:** Primena K-Means algoritma za izolaciju *Base Load* opterećenja.
- **Vizuelna Analiza:** Detaljan prikaz krive opterećenja u 15-minutnim intervalima.
- **Kvantifikacija Gubitaka:** Proračun ušteda u kWh i lokalnoj valuti (RSD).
- **Edukativni Panel:** Identifikacija tipičnih uređaja koji doprinose standby potrošnji (ruteri, TV, adapteri).

## 🛠️ Tehnološki Stack
- **Frontend:** React.js, Recharts (za naprednu vizuelizaciju vremenskih serija).
- **Backend:** FastAPI (Python), SQLAlchemy.
- **Baza podataka:** PostgreSQL (optimizovana za logovanje merenja).
- **AI/ML:** Scikit-learn (K-Means klasterizacija za NILM analizu).

## 📊 Algoritam Detekcije
Sistem koristi statističku analizu distribucije snage tokom 24 sata. Algoritam identifikuje najnižu stabilnu tačku (minimum stabilnog stanja) i klasifikuje je kao vampirsku energiju. Ovaj pristup omogućava skalabilnost bez potrebe za senzorom na svakom pojedinačnom uređaju.

## 📦 Instalacija i Pokretanje
1. **Baza:** Osigurati da je PostgreSQL pokrenut.
2. **Backend:**
   ```bash
   pip install -r requirements.txt
   python api.py
3. **Analitika:**
   ```bash
   python analysis_service.py
4. **Frontend:**
   ```bash
   npm install
   npm run dev

## 📈 Primena i Značaj
Rešenje omogućava elektrodistribucijama i krajnjim korisnicima da identifikuju energetske neefikasnosti. Eliminacijom detektovane vampirske energije, korisnici mogu smanjiti svoje račune za 5-10% i doprineti smanjenju ukupnog karbonskog otiska.