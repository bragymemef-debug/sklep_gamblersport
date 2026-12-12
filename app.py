import streamlit as st
from magazyn import generuj_towary, przyjecie, wydanie

st.set_page_config(page_title="WMS - Sklep Sportowy", page_icon="📦")
st.title("📦 System WMS – Magazyn Sklepu Sportowego")
st.caption("Etap 1: Ewidencja stanów magazynowych w pamięci operacyjnej sesji")

# Inicjalizacja danych magazynowych tylko raz na początku sesji użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

# Formularz operacji magazynowych (przyjęcia i wydania)
with st.form("formularz_wms"):
    st.subheader("Rejestracja ruchu magazynowego")
    
    towar = st.text_input("Towar", placeholder="np. Piłka nożna meczowa")
    ilosc = st.number_input("Ilość", min_value=1, step=1, value=1)
    operacja = st.radio("Rodzaj operacji", ["Przyjęcie", "Wydanie"], horizontal=True)
    
    zatwierdz = st.form_submit_button("Zatwierdź dokument")

# Obsługa kliknięcia przycisku w formularzu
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
    except ValueError as blad:
        st.error(str(blad))

# Wyświetlenie aktualnego stanu magazynowego pod formularzem
st.subheader("Aktualny stan magazynowy")
st.dataframe(
    st.session_state["towary"],
    use_container_width=True,
    hide_index=True,
)
