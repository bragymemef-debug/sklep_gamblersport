from datetime import datetime
import random
import unicodedata
from fpdf import FPDF
import pandas as pd


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje początkowy stan magazynu sportowego w klimacie Las Vegas."""
    rng = random.Random(seed)

    asortyment = [
        "Piłka meczowa Strip Gold Edition",
        "Rakieta tenisowa Royal Flush Pro",
        "Hantle żeliwne 10 kg High-Roller",
        "Mata do jogi Velvet Roulette",
        "Kask rowerowy MTB Neon Mirage",
        "Buty do biegania Ace of Spades",
        "Plecak trekkingowy 40L Jackpot Vault",
    ]

    dane = [{"nazwa": produkt, "liczba": rng.randint(5, 30)} for produkt in asortyment]

    df = pd.DataFrame(dane)
    df["nazwa"] = df["nazwa"].astype(str)
    df["liczba"] = df["liczba"].astype(int)
    return df


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje przyjęcie n sztuk towaru do magazynu."""
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba przyjmowanych sztuk musi być większa od zera.")

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if maska.any():
        nowy_df.loc[maska, "liczba"] = nowy_df.loc[maska, "liczba"] + int(n)
    else:
        nowy_wiersz = pd.DataFrame([{"nazwa": nazwa_czysta, "liczba": int(n)}])
        nowy_df = pd.concat([nowy_df, nowy_wiersz], ignore_index=True)

    nowy_df["liczba"] = nowy_df["liczba"].astype(int)
    return nowy_df


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje wydanie n sztuk towaru z magazynu."""
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba wydawanych sztuk musi być większa od zera.")

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if not maska.any():
        raise ValueError(f"Brak towaru '{nazwa_czysta}' w ewidencji magazynowej.")

    aktualny_stan = int(nowy_df.loc[maska, "liczba"].iloc[0])

    if aktualny_stan < n:
        raise ValueError(
            f"Niewystarczający stan towaru '{nazwa_czysta}'. "
            f"Dostępne: {aktualny_stan} szt., próba wydania: {n} szt."
        )

    nowy_df.loc[maska, "liczba"] = aktualny_stan - int(n)
    nowy_df["liczba"] = nowy_df["liczba"].astype(int)
    return nowy_df


def pobierz_stan_towaru(df: pd.DataFrame, nazwa: str) -> int | None:
    """Zwraca bieżący stan towaru (bez względu na wielkość liter) lub None."""
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta or df.empty:
        return None
    maska = df["nazwa"].str.lower() == nazwa_czysta.lower()
    if not maska.any():
        return None
    return int(df.loc[maska, "liczba"].iloc[0])


def filtruj_towary(
    df: pd.DataFrame, fraza: str = "", tylko_niski_stan: bool = False, prog: int = 10
) -> pd.DataFrame:
    """Filtruje tabelę towarów po nazwie oraz progu niskiego stanu."""
    wynik = df.copy()
    fraza_czysta = fraza.strip().lower()

    if fraza_czysta:
        wynik = wynik.loc[wynik["nazwa"].str.lower().str.contains(fraza_czysta, na=False)]

    if tylko_niski_stan:
        wynik = wynik.loc[wynik["liczba"] <= prog]

    return wynik.reset_index(drop=True)


def formatuj_numer_dokumentu(typ_dok: str, kolejny_numer: int) -> str:
    """Buduje unikalny numer dokumentu PZ lub WZ, np. PZ/2026/12/0001."""
    skrot = "PZ" if typ_dok.upper() == "PZ" else "WZ"
    teraz = datetime.now()
    return f"{skrot}/{teraz:%Y}/{teraz:%m}/{int(kolejny_numer):04d}"


def dopisz_ruch_do_historii(
    historia_df: pd.DataFrame,
    rodzaj: str,
    nazwa: str,
    n: int,
    stan_po: int,
    numer_dok: str = "-",
) -> pd.DataFrame:
    """Dopisuje wpis ruchu magazynowego do tabeli historii w pamięci."""
    nowy_wpis = pd.DataFrame(
        [
            {
                "numer_dok": numer_dok,
                "czas": datetime.now().strftime("%H:%M:%S"),
                "operacja": rodzaj,
                "towar": nazwa.strip(),
                "ilosc": int(n),
                "stan_po": int(stan_po),
            }
        ]
    )
    if historia_df.empty:
        return nowy_wpis
    return pd.concat([nowy_wpis, historia_df], ignore_index=True)


def oblicz_statystyki(df: pd.DataFrame, prog_niski: int = 10) -> dict[str, float | int]:
    """Oblicza wskaźniki KPI na podstawie bieżącego DataFrame."""
    if df.empty:
        return {
            "suma_sztuk": 0,
            "liczba_pozycji": 0,
            "sredni_stan": 0.0,
            "niski_stan": 0,
            "stan_zerowy": 0,
            "lider_liczba": 0,
        }

    return {
        "suma_sztuk": int(df["liczba"].sum()),
        "liczba_pozycji": int(len(df)),
        "sredni_stan": round(float(df["liczba"].mean()), 1),
        "niski_stan": int((df["liczba"] <= prog_niski).sum()),
        "stan_zerowy": int((df["liczba"] == 0).sum()),
        "lider_liczba": int(df["liczba"].max()),
    }


def przygotuj_udzial_zapasow(df: pd.DataFrame) -> pd.DataFrame:
    """Przygotowuje tabelę z udziałem procentowym każdej pozycji w zapasie."""
    if df.empty:
        return pd.DataFrame(columns=["nazwa", "liczba", "udzial_pct"])

    wynik = df[["nazwa", "liczba"]].copy()
    suma = int(wynik["liczba"].sum())
    if suma > 0:
        wynik["udzial_pct"] = (wynik["liczba"] / suma * 100).round(1)
    else:
        wynik["udzial_pct"] = 0.0
    return wynik.sort_values(by="liczba", ascending=False, ignore_index=True)


def _bezpieczny_tekst_pdf(tekst: str) -> str:
    """Zamienia polskie znaki na bezpieczne znaki dla podstawowej czcionki PDF."""
    zamiany = str.maketrans(
        {
            "ą": "a",
            "ć": "c",
            "ę": "e",
            "ł": "l",
            "ń": "n",
            "ó": "o",
            "ś": "s",
            "ź": "z",
            "ż": "z",
            "Ą": "A",
            "Ć": "C",
            "Ę": "E",
            "Ł": "L",
            "Ń": "N",
            "Ó": "O",
            "Ś": "S",
            "Ź": "Z",
            "Ż": "Z",
        }
    )
    oczyszczony = tekst.translate(zamiany)
    normalizowany = unicodedata.normalize("NFKD", oczyszczony)
    return normalizowany.encode("latin-1", errors="replace").decode("latin-1")


def generuj_pdf_pz_wz(
    numer_dok: str,
    typ_dok: str,
    towar: str,
    ilosc: int,
    stan_po: int,
    kontrahent: str = "Magazyn Centralny Vegas Sports",
    uwagi: str = "",
) -> bytes:
    """Generuje dokument PDF (PZ lub WZ) w pamięci i zwraca zawartość jako bytes."""
    if not numer_dok.strip():
        raise ValueError("Numer dokumentu nie może być pusty.")
    if not towar.strip():
        raise ValueError("Nazwa towaru nie może być pusta.")
    if ilosc <= 0:
        raise ValueError("Ilość na dokumencie musi być większa od zera.")

    skrot = "PZ" if typ_dok.upper() == "PZ" else "WZ"
    pelna_nazwa_dok = (
        "PRZYJECIE ZEWNĘTRZNE (PZ)" if skrot == "PZ" else "WYDANIE ZEWNĘTRZNE (WZ)"
    )
    data_wystawienia = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, _bezpieczny_tekst_pdf("VEGAS SPORTS WMS - DOKUMENT MAGAZYNOWY"), ln=True)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, _bezpieczny_tekst_pdf(f"{pelna_nazwa_dok} | Nr: {numer_dok}"), ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _bezpieczny_tekst_pdf(f"Data wystawienia: {data_wystawienia}"), ln=True)
    pdf.cell(
        0,
        6,
        _bezpieczny_tekst_pdf(
            f"Kontrahent / Punkt: {kontrahent.strip() or 'Nie wskazano'}"
        ),
        ln=True,
    )
    if uwagi.strip():
        pdf.cell(0, 6, _bezpieczny_tekst_pdf(f"Uwagi: {uwagi.strip()}"), ln=True)

    pdf.ln(6)

    pdf.set_fill_color(230, 232, 238)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(12, 8, "Lp.", border=1, fill=True, align="C")
    pdf.cell(98, 8, _bezpieczny_tekst_pdf("Nazwa towaru"), border=1, fill=True)
    pdf.cell(25, 8, _bezpieczny_tekst_pdf("Ilosc"), border=1, fill=True, align="R")
    pdf.cell(25, 8, "J.m.", border=1, fill=True, align="C")
    pdf.cell(30, 8, _bezpieczny_tekst_pdf("Stan po"), border=1, fill=True, align="R")
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(12, 8, "1", border=1, align="C")
    pdf.cell(98, 8, _bezpieczny_tekst_pdf(towar.strip()), border=1)
    pdf.cell(25, 8, str(int(ilosc)), border=1, align="R")
    pdf.cell(25, 8, "szt.", border=1, align="C")
    pdf.cell(30, 8, str(int(stan_po)), border=1, align="R")
    pdf.ln(16)

    pdf.set_font("Helvetica", "", 9)
    pdf.cell(90, 6, "..................................................", align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, "..................................................", align="C")
    pdf.ln()
    pdf.cell(90, 5, _bezpieczny_tekst_pdf("Osoba wydająca / przyjmująca"), align="C")
    pdf.cell(10, 5, "")
    pdf.cell(90, 5, _bezpieczny_tekst_pdf("Osoba odbierająca / zatwierdzająca"), align="C")

    return bytes(pdf.output())
