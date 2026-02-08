# Dodawanie do bazy danych agenta (rag_agent_db)

Kompletny system RAG (Retrieval-Augmented Generation) z interfejsem graficznym do zarządzania dokumentami i testowania agenta AI. Projekt wykorzystuje lokalną bazę wektorową Qdrant oraz lokalny model Ollama.

## ✨ Funkcje
- **Obsługa plików**: Wgrywanie PDF, DOCX oraz TXT.
- **Lokalna baza wektorowa**: Qdrant działający w trybie dyskowym (nie wymaga dockera).
- **Deduplikacja**: Haszowanie MD5 zapobiega powtórnemu przetwarzaniu tych samych plików.
- **Dashboard**: Nowoczesny interfejs (Vanilla JS/CSS) do:
    - Zarządzania plikami w folderze `data/`.
    - Skanowania i synchronizacji bazy.
    - Przeglądania, edycji i usuwania fragmentów (chunków).
    - Chatowania z agentem (RAG) z podglądem źródeł.
- **Prywatność**: Wszystkie dane i modele (Ollama) działają lokalnie na Twoim komputerze.

## ⚙️ Konfiguracja Bazy Qdrant
Program domyślnie używa lokalnego folderu `qdrant_storage`. Możesz to zmienić w pliku `config.py` lub przez zmienne środowiskowe:

- **Tryb lokalny (domyślny)**: 
  `QDRANT_MODE="path"`
  Dane są zapisywane w folderze projektu.
- **Instancja zewnętrzna (np. Docker)**: 
  `QDRANT_MODE="url"`
  `QDRANT_URL="http://localhost:6333"`
  Pozwala to na podpięcie się do już działającego kontenera lub serwera Qdrant.

## 🚀 Instalacja

### 1. Wymagania systemowe
- Python 3.10+
- [Ollama](https://ollama.com/) (z zainstalowanym modelem `gemma3:4b`)

### 2. Konfiguracja środowiska
Sklonuj repozytorium i zainstaluj zależności:
```bash
pip install -r requirements.txt
```

### 3. Pobranie modelu AI
W konsoli Ollama wykonaj:
```bash
ollama pull gemma3:4b
```

## 🛠 Uruchomienie

1. **Uruchom serwer API:**
   ```bash
   python api.py
   ```
   Serwer wystartuje na porcie `8001`.

2. **Otwórz Dashboard:**
   Przejdź pod adres: [http://localhost:8001/dashboard](http://localhost:8001/dashboard)

## 📁 Struktura plików
- `api.py` - Główny serwer FastAPI (obsługuje dashboard i chat).
- `ingestor.py` - Logika przetwarzania dokumentów i tworzenia wektorów.
- `config.py` - Ustawienia ścieżek, modeli i bazy.
- `index.html`, `main.js`, `style.css` - Frontend dashboardu.
- `data/` - Folder na Twoje dokumenty źródłowe.
- `qdrant_storage/` - Lokalna baza danych wektorowych.

## 📝 Uwagi
- Domyślny model embeddingów to `bge-small-en-v1.5` (FastEmbed).
- Interfejs jest w pełni przetłumaczony na język polski.
