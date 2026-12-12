from datetime import datetime
import random
import pandas as pd


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje początkowy stan magazynu sportowego w klimacie Las Vegas."""
    rng = random.Random(seed)

    # 7 pozycji łączących asortyment sportowy i wizerunek kasyna rodem z Las Vegas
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


def dopisz_ruch_do_historii(
    historia_df: pd.DataFrame,
    rodzaj: str,
    nazwa: str,
    n: int,
    stan_po: int,
) -> pd.DataFrame:
    """Dopisuje wpis ruchu magazynowego do tabeli historii w pamięci."""
    nowy_wpis = pd.DataFrame(
        [
            {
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
