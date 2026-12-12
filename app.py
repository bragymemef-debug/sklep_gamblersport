import streamlit as st
from magazyn import (
    generuj_towary,
    oblicz_statystyki,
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
    "♠ ♥ ♦ ♣ Etap 1 · Asortyment sportowy w stylu kasyna z Las Vegas · Dane w pamięci sesji"
)

# Inicjalizacja danych oraz stanu początkowego tylko raz na początku sesji
if "towary" not in st.session_state:
    poczatkowe_dane = generuj_towary(seed=42)
    st.session_state["towary"] = poczatkowe_dane
    st.session_state["suma_startowa"] = int(poczatkowe_dane["liczba"].sum())
    st.session_state["pozycje_startowe"] = int(len(poczatkowe_dane))

df_aktualny = st.session_state["towary"]
kpi = oblicz_statystyki(df_aktualny, prog_niski=10)
roznica_sztuk = int(kpi["suma_sztuk"]) - int(st.session_state["suma_startowa"])
roznica_pozycji = int(kpi["liczba_pozycji"]) - int(st.session_state["pozycje_startowe"])

# Wskaźniki KPI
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

# Lewa kolumna: formularz ruchu magazynowego; prawa kolumna: wykresy
kol_form, kol_wykres = st.columns([1, 1.45], gap="large")

with kol_form:
    with st.form("formularz_wms"):
        st.subheader("🎟️ Rejestracja ruchu magazynowego")

        dostepne_nazwy = df_aktualny["nazwa"].tolist()
        podpowiedz = (
            dostepne_nazwy[0]
            if dostepne_nazwy
            else "Piłka meczowa Strip Gold Edition"
        )

        towar = st.text_input(
            "Towar",
            placeholder=f"np. {podpowiedz}",
            help="Wpisz nazwę istniejącego towaru lub nowego towaru Vegas Edition.",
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
                st.session_state["towary"] = przyjecie(
                    st.session_state["towary"], towar, int(ilosc)
                )
                st.success(f"Przyjęto na stan: {towar.strip()} ({int(ilosc)} szt.).")
            else:
                st.session_state["towary"] = wydanie(
                    st.session_state["towary"], towar, int(ilosc)
                )
                st.success(f"Wydano z magazynu: {towar.strip()} ({int(ilosc)} szt.).")
            st.rerun()
        except ValueError as blad:
            st.error(str(blad))

with kol_wykres:
    st.subheader("📊 Statystyki stanów magazynowych")
    if not df_aktualny.empty:
        zakladka_slupki, zakladka_udzial = st.tabs(
            ["Stany w sztukach", "Udział w zapasie (%)"]
        )
        with zakladka_slupki:
            st.bar_chart(
                df_aktualny,
                x="nazwa",
                y="liczba",
                x_label="Towar",
                y_label="Liczba sztuk",
                horizontal=True,
                width="stretch",
            )
        with zakladka_udzial:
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
        st.info("Brak danych do wyświetlenia wykresu.")

# Tabela bieżącego stanu magazynowego pod formularzem i wykresem
st.subheader("📋 Aktualny stan magazynowy")
st.dataframe(
    st.session_state["towary"],
    width="stretch",
    hide_index=True,
)
