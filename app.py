import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from magazyn import (
    dopisz_ruch_do_historii,
    filtruj_towary,
    formatuj_numer_dokumentu,
    generuj_pdf_pz_wz,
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
    "♠ ♥ ♦ ♣ Etap 1 · Asortyment sportowy w stylu kasyna z Las Vegas · Dane w pamięci sesji"
)

# Inicjalizacja danych magazynowych, historii oraz liczników dokumentów PZ/WZ w sesji
if "towary" not in st.session_state:
    poczatkowe_dane = generuj_towary(seed=42)
    st.session_state["towary"] = poczatkowe_dane
    st.session_state["suma_startowa"] = int(poczatkowe_dane["liczba"].sum())
    st.session_state["pozycje_startowe"] = int(len(poczatkowe_dane))

if "historia" not in st.session_state:
    st.session_state["historia"] = pd.DataFrame(
        columns=["numer_dok", "czas", "operacja", "towar", "ilosc", "stan_po"]
    )

if "licznik_pz" not in st.session_state:
    st.session_state["licznik_pz"] = 0

if "licznik_wz" not in st.session_state:
    st.session_state["licznik_wz"] = 0

if "ostatni_dokument" not in st.session_state:
    st.session_state["ostatni_dokument"] = None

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
                columns=["numer_dok", "czas", "operacja", "towar", "ilosc", "stan_po"]
            )
            st.rerun()

# Zakładki o odrębnych zadaniach
zakladka_operacje, zakladka_analityka, zakladka_historia, zakladka_pdf = st.tabs(
    [
        "🎟️ Operacje WMS",
        "📊 Analityka i KPI",
        "📜 Dziennik ruchów",
        "📄 Dokumenty PZ / WZ",
    ]
)

with zakladka_operacje:
    kol_form, kol_tabela = st.columns([1, 1.45], gap="large")

    with kol_form:
        with st.form("formularz_wms"):
            st.subheader("Rejestracja ruchu magazynowego")
            podpowiedz = (
                dostepne_nazwy[0]
                if dostepne_nazwy
                else "Piłka meczowa Strip Gold Edition"
            )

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

with zakladka_pdf:
    st.subheader("Generowanie i wydruk dokumentów PZ / WZ (PDF)")
    st.caption(
        "Każdy wygenerowany dokument otrzymuje unikalny numer w bieżącej sesji."
    )

    kol_dok_form, kol_dok_podglad = st.columns([1.1, 1], gap="large")

    with kol_dok_form:
        with st.form("formularz_pdf_pz_wz"):
            typ_dok = st.radio(
                "Typ dokumentu",
                ["PZ", "WZ"],
                horizontal=True,
                help="PZ – Przyjęcie Zewnętrzne, WZ – Wydanie Zewnętrzne",
            )
            towar_dok = st.selectbox(
                "Towar",
                dostepne_nazwy if dostepne_nazwy else ["Piłka meczowa Strip Gold Edition"],
            )
            ilosc_dok = st.number_input(
                "Ilość na dokumencie", min_value=1, step=1, value=1
            )
            kontrahent_dok = st.text_input(
                "Kontrahent / Punkt magazynowy",
                value="Las Vegas Strip Pit #07",
            )
            uwagi_dok = st.text_input(
                "Uwagi",
                placeholder="np. Dostawa poranna / Wydanie na strefę VIP",
            )
            ksieguj_stan = st.checkbox(
                "Zaktualizuj również stan w magazynie i dopisz do historii",
                value=True,
            )
            generuj_btn = st.form_submit_button(
                "Generuj dokument PDF", width="stretch"
            )

        if generuj_btn:
            try:
                stan_po_dok = pobierz_stan_towaru(df_aktualny, towar_dok) or 0
                nowy_df = df_aktualny

                if ksieguj_stan:
                    if typ_dok == "PZ":
                        nowy_df = przyjecie(df_aktualny, towar_dok, int(ilosc_dok))
                        rodzaj_ruchu = "Przyjęcie"
                    else:
                        nowy_df = wydanie(df_aktualny, towar_dok, int(ilosc_dok))
                        rodzaj_ruchu = "Wydanie"
                    stan_po_dok = pobierz_stan_towaru(nowy_df, towar_dok) or 0

                if typ_dok == "PZ":
                    st.session_state["licznik_pz"] += 1
                    numer_dok = formatuj_numer_dokumentu(
                        "PZ", st.session_state["licznik_pz"]
                    )
                else:
                    st.session_state["licznik_wz"] += 1
                    numer_dok = formatuj_numer_dokumentu(
                        "WZ", st.session_state["licznik_wz"]
                    )

                pdf_bytes = generuj_pdf_pz_wz(
                    numer_dok=numer_dok,
                    typ_dok=typ_dok,
                    towar=towar_dok,
                    ilosc=int(ilosc_dok),
                    stan_po=stan_po_dok,
                    kontrahent=kontrahent_dok,
                    uwagi=uwagi_dok,
                )

                if ksieguj_stan:
                    st.session_state["towary"] = nowy_df
                    st.session_state["historia"] = dopisz_ruch_do_historii(
                        st.session_state["historia"],
                        rodzaj=rodzaj_ruchu,
                        nazwa=towar_dok,
                        n=int(ilosc_dok),
                        stan_po=stan_po_dok,
                        numer_dok=numer_dok,
                    )

                nazwa_pliku = f"{numer_dok.replace('/', '_')}.pdf"
                st.session_state["ostatni_dokument"] = {
                    "numer_dok": numer_dok,
                    "typ_dok": typ_dok,
                    "towar": towar_dok,
                    "ilosc": int(ilosc_dok),
                    "stan_po": int(stan_po_dok),
                    "nazwa_pliku": nazwa_pliku,
                    "pdf_bytes": pdf_bytes,
                }
                st.success(f"Wygenerowano dokument **{numer_dok}**.")
                st.rerun()
            except ValueError as blad:
                st.error(str(blad))

    with kol_dok_podglad:
        st.subheader("Podgląd, pobieranie i wydruk")
        ostatni = st.session_state.get("ostatni_dokument")
        if ostatni is None:
            st.info(
                "Wypełnij formularz po lewej stronie i kliknij **Generuj dokument PDF**, "
                "aby nadać numer dokumentowi i przygotować plik do pobrania lub druku."
            )
        else:
            st.markdown(
                f"**Numer dokumentu:** `{ostatni['numer_dok']}`  \n"
                f"**Typ:** `{ostatni['typ_dok']}` | **Towar:** {ostatni['towar']} | "
                f"**Ilość:** {ostatni['ilosc']} szt. | **Stan po:** {ostatni['stan_po']} szt."
            )

            st.download_button(
                label=f"⬇️ Pobierz PDF ({ostatni['numer_dok']})",
                data=ostatni["pdf_bytes"],
                file_name=ostatni["nazwa_pliku"],
                mime="application/pdf",
                width="stretch",
            )

            # Przycisk otwierający okno dialogowe drukowania przeglądarki
            components.html(
                """
                <button
                    onclick="window.parent.print();"
                    style="
                        width: 100%;
                        padding: 0.55rem 1rem;
                        border-radius: 0.5rem;
                        border: 1px solid rgba(128, 128, 128, 0.4);
                        background-color: transparent;
                        color: inherit;
                        font-weight: 600;
                        cursor: pointer;
                    "
                >
                    🖨️ Drukuj widok / dokument
                </button>
                """,
                height=52,
            )
            st.caption(
                "Wskazówka: pobrany plik PDF możesz otworzyć i wydrukować bezpośrednio w czytniku PDF "
                "lub użyć przycisku drukowania przeglądarki."
            )
