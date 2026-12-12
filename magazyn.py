import random
import pandas as pd


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje początkowy stan magazynu sklepu sportowego."""
    rng = random.Random(seed)

    # Przykładowy asortyment sklepu sportowego (7 pozycji)
    asortyment = [
        "Piłka nożna meczowa",
        "Rakieta tenisowa",
        "Hantle żeliwne 10 kg",
        "Mata do jogi",
        "Kask rowerowy MTB",
        "Buty do biegania",
        "Plecak trekkingowy 40L",
    ]

    # Losujemy początkowe stany magazynowe (liczby całkowite >= 0)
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

    # Pracujemy na kopii, aby nie modyfikować oryginalnej tabeli
    nowy_df = df.copy()

    # Sprawdzamy, czy towar istnieje już w kartotece (ignorując wielkość liter)
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if maska.any():
        # Zgodne z pandas 3.x (Copy-on-Write): jednoetapowe przypisanie przez .loc
        nowy_df.loc[maska, "liczba"] = nowy_df.loc[maska, "liczba"] + int(n)
    else:
        # Dopisanie nowej pozycji przez pd.concat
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

    # Aktualizacja stanu przez .loc (przy stanie 0 wiersz pozostaje w tabeli)
    nowy_df.loc[maska, "liczba"] = aktualny_stan - int(n)
    nowy_df["liczba"] = nowy_df["liczba"].astype(int)
    return nowy_df


def oblicz_statystyki(df: pd.DataFrame, prog_niski: int = 10) -> dict[str, float | int]:
    """Oblicza podstawowe wskaźniki KPI na podstawie bieżącego DataFrame."""
    if df.empty:
        return {
            "suma_sztuk": 0,
            "liczba_pozycji": 0,
            "sredni_stan": 0.0,
            "niski_stan": 0,
            "stan_zerowy": 0,
        }

    suma_sztuk = int(df["liczba"].sum())
    liczba_pozycji = int(len(df))
    sredni_stan = round(float(df["liczba"].mean()), 1)
    niski_stan = int((df["liczba"] <= prog_niski).sum())
    stan_zerowy = int((df["liczba"] == 0).sum())

    return {
        "suma_sztuk": suma_sztuk,
        "liczba_pozycji": liczba_pozycji,
        "sredni_stan": sredni_stan,
        "niski_stan": niski_stan,
        "stan_zerowy": stan_zerowy,
    }
