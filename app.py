import pandas as pd
import streamlit as st
from magazyn import (
    dopisz_ruch_do_historii,
    filtruj_towary,
    generuj_towary,
    oblicz_statystyki,
    pobierz_stan_towaru,
    przyjecie,
    przygotuj_udzial_zapasow,
    wydanie,
)

st.set_page_config(
    page_title="VEGAS SPORTS WMS",
    page_icon="🎰",
    layout="wide",
)

st.title("🎰 System WMS – Magazyn Sklepu Sportowego (Las Vegas Edition)")
st.caption(
    "♠ ♥ ♦ ♣ Etap 1 · Asortyment sportowy w klimacie kasyna z Las Vegas · Dane w pamięci sesji"
)

# Inicjalizacja danych magazynowych i historii tylko raz na początku sesji
if "towary" not in st.session_state:
    poczatkowe_dane = generuj_towary(seed=42)
    st.session_state["towary"] = poczatkowe_dane
    st.session_state["suma_startowa"] = int(poczatkowe_dane["liczba"].sum())
    st.session_state["pozycje_startowe"] = int(len(poczatkowe_dane))

if "historia" not in st.session_state:
    st.session_state["historia"] = pd.DataFrame(
        columns=["czas", "operacja", "towar", "ilosc", "stan_po"]
    )

df_aktualny = st.session_state["towary"]
df_historia = st.session_state["historia"]

# Panel boczny: wyszukiwarka towaru oraz historia ruchów magazynowych
with st.sidebar:
    st.header("🔍 Wyszukiwarka i podgląd")
    szukana_fraza = st.text_input(
        "Szukaj towaru",
        placeholder="np. Royal Flush, Mata...",
    )
    tylko_niski = st.checkbox("Tylko niski stan (≤ 10 szt.)", value=False)

    dostepne_nazwy = df_aktualny["nazwa"].tolist()
    if dostepne_nazwy:
        wybrany_podglad = st.selectbox("Szybki podgląd SKU", dostepne_nazwy)
        stan_wybranego = pobierz_stan_towaru(df_aktualny, wybrany_podglad)
        st.info(f"**{wybrany_podglad}**\n\nStan bieżący: **{stan_wybranego} szt.**")

    st.divider()
    st.header("🕒 Ostatnie ruchy")
    if df_historia.empty:
        st.caption("Brak zarejestrowanych ruchów w tej sesji.")
    else:
        st.dataframe(
            df_historia.head(6),
            width="stretch",
            hide_index=True,
        )
        if st.button("Wyczyść historię sesji", width="stretch"):
            st.session_state["historia"] = pd.DataFrame(
                columns=["czas", "operacja", "towar", "ilosc", "stan_po"]
            )
            st.rerun()

# Zakładki o odrębnych zadaniach
zakladka_operacje, zakladka_analityka, zakladka_historia = st.tabs(
    ["🎟️ Operacje WMS", "📊 Analityka i KPI", "📜 Dziennik ruchów"]
)

with zakladka_operacje:
    kol_form, kol_tabela = st.columns([1, 1.45], gap="large")

    with kol_form:
        with st.form("formularz_wms"):
            st.subheader("Rejestracja ruchu magazynowego")
            podpowiedz = dostepne_nazwy[0] if dostepne_nazwy else "Piłka meczowa Strip Gold Edition"

            towar = st.text_input(
                "Towar",
                placeholder=f"np. {podpowiedz}",
                help="Wpisz nazwę istniejącego towaru lub nowego asortymentu Vegas Edition.",
            )
            ilosc = st.number_input("Ilość", min_value=1, step=1, value=1)
            operacja = st.radio(
                "Rodzaj operacji",
                ["Przyjęcie", "Wydanie"],
                horizontal=True,
            )

            zatwierdz = st.form_submit_button("Zatwierdź dokument", width="stretch")

        if zatwierdz:
            try:
                if operacja == "Przyjęcie":
                    zaktualizowany_df = przyjecie(
                        st.session_state["towary"], towar, int(ilosc)
                    )
                else:
                    zaktualizowany_df = wydanie(
                        st.session_state["towary"], towar, int(ilosc)
                    )

                nowy_stan = pobierz_stan_towaru(zaktualizowany_df, towar) or 0
                st.session_state["towary"] = zaktualizowany_df
                st.session_state["historia"] = dopisz_ruch_do_historii(
                    st.session_state["historia"],
                    rodzaj=operacja,
                    nazwa=towar,
                    n=int(ilosc),
                    stan_po=nowy_stan,
                )
                st.success(
                    f"Zarejestrowano {operacja.lower()}: {towar.strip()} ({int(ilosc)} szt.)."
                )
                st.rerun()
            except ValueError as blad:
                st.error(str(blad))

    with kol_tabela:
        st.subheader("Aktualny stan magazynowy")
        df_widok = filtruj_towary(
            df_aktualny,
            fraza=szukana_fraza,
            tylko_niski_stan=tylko_niski,
            prog=10,
        )
        if szukana_fraza.strip() or tylko_niski:
            st.caption(
                f"Aktywny filtr – wyświetlono {len(df_widok)} z {len(df_aktualny)} pozycji."
            )
        st.dataframe(
            df_widok,
            width="stretch",
            hide_index=True,
        )

with zakladka_analityka:
    kpi = oblicz_statystyki(df_aktualny, prog_niski=10)
    roznica_sztuk = int(kpi["suma_sztuk"]) - int(st.session_state["suma_startowa"])
    roznica_pozycji = int(kpi["liczba_pozycji"]) - int(st.session_state["pozycje_startowe"])

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(
        label="🪙 Łączny zapas",
        value=f"{kpi['suma_sztuk']} szt.",
        delta=f"{roznica_sztuk:+d} szt. vs start",
        border=True,
    )
    k2.metric(
        label="🃏 Pozycje w kartotece (SKU)",
        value=kpi["liczba_pozycji"],
        delta=f"{roznica_pozycji:+d} vs start",
        border=True,
    )
    k3.metric(
        label="🎲 Średni stan / pozycję",
        value=f"{kpi['sredni_stan']} szt.",
        delta=f"Max w pozycji: {kpi['lider_liczba']} szt.",
        delta_color="off",
        border=True,
    )
    k4.metric(
        label="🚨 Niski stan (≤ 10 szt.)",
        value=kpi["niski_stan"],
        delta=f"Stan 0 szt.: {kpi['stan_zerowy']}",
        delta_color="off",
        border=True,
    )

    st.divider()

    if not df_aktualny.empty:
        kol_w1, kol_w2 = st.columns(2, gap="large")
        with kol_w1:
            st.subheader("Stany w sztukach")
            st.bar_chart(
                df_aktualny,
                x="nazwa",
                y="liczba",
                x_label="Towar",
                y_label="Liczba sztuk",
                horizontal=True,
                width="stretch",
            )
        with kol_w2:
            st.subheader("Udział w zapasie (%)")
            df_udzial = przygotuj_udzial_zapasow(df_aktualny)
            st.bar_chart(
                df_udzial,
                x="nazwa",
                y="udzial_pct",
                x_label="Towar",
                y_label="Udział (%)",
                horizontal=True,
                width="stretch",
            )
    else:
        st.info("Brak danych do wyświetlenia wykresów.")

with zakladka_historia:
    st.subheader("Pełna historia ruchów magazynowych (pamięć sesji)")
    if df_historia.empty:
        st.info(
            "W tej sesji nie wykonano jeszcze żadnego przyjęcia ani wydania. "
            "Zarejestruj dokument w zakładce **Operacje WMS**."
        )
    else:
        filtr_typ = st.selectbox(
            "Filtruj typ dokumentu",
            ["Wszystkie", "Przyjęcie", "Wydanie"],
        )
        if filtr_typ == "Wszystkie":
            df_hist_widok = df_historia
        else:
            df_hist_widok = df_historia.loc[df_historia["operacja"] == filtr_typ]

        suma_przyjec = int(
            df_historia.loc[df_historia["operacja"] == "Przyjęcie", "ilosc"].sum()
        )
        suma_wydan = int(
            df_historia.loc[df_historia["operacja"] == "Wydanie", "ilosc"].sum()
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Liczba wpisów", len(df_hist_widok), border=True)
        m2.metric("Suma przyjęć", f"{suma_przyjec} szt.", border=True)
        m3.metric("Suma wydań", f"{suma_wydan} szt.", border=True)

        st.dataframe(
            df_hist_widok,
            width="stretch",
            hide_index=True,
        )
