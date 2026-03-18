import database
from analysis_service import AnalysisService

def main():
    print("--- POČETAK SISTEMSKE ANALIZE ---")
    
    # 1. Postoji baza?
    database.init_db()
    
    # 2. Inicijalizuj servis
    service = AnalysisService()
    
    try:
        # 3. Pokreni obradu
        service.process_history()
        print("\n--- ANALIZA ZAVRŠENA USPEŠNO ---")
        print("Rezultati su sačuvani u tabeli 'daily_analysis_results'.")
        
    except Exception as e:
        print(f"Greška tokom analize: {e}")
    finally:
        service.close()

if __name__ == "__main__":
    main()