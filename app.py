import streamlit as st
from magazyn import generuj_towary, oblicz_statystyki, przyjecie, wydanie

st.set_page_config(
    page_title="WMS - Sklep Sportowy",
    page_icon="📦",
    layout="wide",
)

st.title("📦 System WMS – Magazyn Sklepu Sportowego")
st.caption("Etap 1: Ewidencja stanów magazynowych i wskaźniki w pamięci operacyjnej sesji")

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

# Sekcja wskaźników KPI (4 karty obok siebie)
k1, k2, k3, k4 = st.columns(4)
k1.metric(
    label="Łączny zapas",
    value=f"{kpi['suma_sztuk']} szt.",
    delta=f"{roznica_sztuk:+d} szt. vs start",
)
k2.metric(
    label="Liczba pozycji (SKU)",
    value=kpi["liczba_pozycji"],
    delta=f"{roznica_pozycji:+d} vs start",
)
k3.metric(
    label="Średni stan / pozycję",
    value=f"{kpi['sredni_stan']} szt.",
)
k4.metric(
    label="Niski stan (≤ 10 szt.)",
    value=kpi["niski_stan"],
    delta=f"W tym 0 szt.: {kpi['stan_zerowy']}",
    delta_color="off",
)

st.divider()

# Lewa kolumna: formularz operacji; prawa kolumna: wykres stanów magazynowych
kol_form, kol_wykres = st.columns([1, 1.4], gap="large")

with kol_form:
    with st.form("formularz_wms"):
        st.subheader("Rejestracja ruchu magazynowego")

        dostepne_nazwy = df_aktualny["nazwa"].tolist()
        podpowiedz = dostepne_nazwy[0] if dostepne_nazwy else "Piłka nożna meczowa"

        towar = st.text_input(
            "Towar",
            placeholder=f"np. {podpowiedz}",
            help="Wpisz nazwę istniejącego towaru lub nowego asortymentu przy przyjęciu.",
        )
        ilosc = st.number_input("Ilość", min_value=1, step=1, value=1)
        operacja = st.radio("Rodzaj operacji", ["Przyjęcie", "Wydanie"], horizontal=True)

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
    st.subheader("Rozkład stanów magazynowych")
    if not df_aktualny.empty:
        st.bar_chart(
            df_aktualny,
            x="nazwa",
            y="liczba",
            x_label="Towar",
            y_label="Liczba sztuk",
            horizontal=True,
            width="stretch",
        )
    else:
        st.info("Brak danych do wyświetlenia wykresu.")

# Tabela bieżącego stanu magazynowego pod formularzem i wykresem
st.subheader("Aktualny stan magazynowy")
st.dataframe(
    st.session_state["towary"],
    width="stretch",
    hide_index=True,
)
